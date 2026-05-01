"""Rule-based and NLI-assisted greenwashing detection."""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from itertools import combinations

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from app.core.logging import get_logger
from app.domain.models import (
    AnalyzedSentence,
    ClassifiedSentence,
    GreenwashingAssessment,
)

LOGGER = get_logger(__name__)


class GreenwashingEngine:
    """Detect vague claims, quantitative substantiation, and contradictions."""

    HEDGE_PATTERNS = [
        r"\bmay\b",
        r"\bmight\b",
        r"\bcan help\b",
        r"\bcontinue to\b",
        r"\bseek to\b",
        r"\bstrive to\b",
        r"\baim to\b",
        r"\bendeavour to\b",
        r"\bcommitted to\b",
        r"\baspire to\b",
        r"\bwhere possible\b",
    ]
    KPI_PATTERN = re.compile(
        r"\b(?:\d+(?:\.\d+)?)\s*(?:%|percent|mt|tonnes?|tco2e|kwh|mwh|gj|litres?|kl|"
        r"crore|lakhs?|million|billion|employees|suppliers|hours|cases|sites|plants)\b",
        re.IGNORECASE,
    )
    VAGUE_ADJECTIVE_PATTERN = re.compile(
        r"\b(significant|substantial|robust|strong|best[- ]in[- ]class|meaningful|leading|"
        r"progressive|responsible|sustainable|impactful|notable)\b",
        re.IGNORECASE,
    )
    CLAIM_PATTERN = re.compile(
        r"\b(reduce|improve|increase|decrease|achieve|deliver|ensure|strengthen|support|"
        r"promote|enable|advance|commit|pledge|target|mitigate|eliminate)\b",
        re.IGNORECASE,
    )
    TOKEN_PATTERN = re.compile(r"[a-z]{4,}")

    def __init__(
        self,
        nli_model_dir: str,
        contradiction_threshold: float = 0.80,
        batch_size: int = 8,
        max_pairs_per_principle: int = 10,
    ) -> None:
        self.contradiction_threshold = contradiction_threshold
        self.batch_size = batch_size
        self.max_pairs_per_principle = max_pairs_per_principle
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        LOGGER.info("Loading NLI model from %s on %s", nli_model_dir, self.device)
        self.tokenizer = AutoTokenizer.from_pretrained(nli_model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(nli_model_dir)
        self.model.to(self.device)
        self.model.eval()

    def analyze(self, sentences: Sequence[ClassifiedSentence]) -> list[AnalyzedSentence]:
        """Run rule-based and contradiction analysis across classified sentences."""

        contradiction_map = self._detect_contradictions(sentences)
        findings: list[AnalyzedSentence] = []

        for sentence in sentences:
            hedge_terms = self._find_hedge_terms(sentence.text)
            kpi_matches = self.KPI_PATTERN.findall(sentence.text)
            contradiction_info = contradiction_map.get(sentence.sentence_id)

            claim_type = self._claim_type(sentence.text, hedge_terms, kpi_matches)
            label, explanation = self._label_sentence(
                sentence.text,
                claim_type,
                hedge_terms,
                kpi_matches,
                contradiction_info,
            )

            findings.append(
                AnalyzedSentence(
                    sentence_id=sentence.sentence_id,
                    text=sentence.text,
                    page_number=sentence.page_number,
                    section=sentence.section,
                    principle_label=sentence.principle_label,
                    confidence=sentence.confidence,
                    probabilities=sentence.probabilities,
                    greenwashing=GreenwashingAssessment(
                        label=label,
                        claim_type=claim_type,
                        hedge_terms=hedge_terms,
                        kpi_matches=list(kpi_matches),
                        contradiction_score=(
                            contradiction_info["score"] if contradiction_info else None
                        ),
                        contradiction_with=(
                            contradiction_info["counterpart"] if contradiction_info else None
                        ),
                        explanation=explanation,
                    ),
                )
            )

        LOGGER.info("Completed greenwashing analysis for %s sentences", len(findings))
        return findings

    def _find_hedge_terms(self, text: str) -> list[str]:
        """Return matched hedging phrases in the sentence."""

        matches: list[str] = []
        for pattern in self.HEDGE_PATTERNS:
            found = re.findall(pattern, text, flags=re.IGNORECASE)
            matches.extend(found)
        return sorted({match.lower() for match in matches})

    def _claim_type(self, text: str, hedge_terms: list[str], kpi_matches: list[str]) -> str:
        """Categorize disclosure evidence style for a sentence."""

        is_claim = bool(self.CLAIM_PATTERN.search(text) or self.VAGUE_ADJECTIVE_PATTERN.search(text))
        has_quant = bool(kpi_matches)

        if has_quant and hedge_terms:
            return "mixed"
        if has_quant:
            return "quantitative"
        if is_claim and hedge_terms:
            return "vague"
        if is_claim:
            return "qualitative"
        return "contextual"

    def _label_sentence(
        self,
        text: str,
        claim_type: str,
        hedge_terms: list[str],
        kpi_matches: list[str],
        contradiction_info: dict[str, str | float] | None,
    ) -> tuple[str, list[str]]:
        """Map raw signals into an interpretable greenwashing label."""

        explanation: list[str] = []
        if kpi_matches:
            explanation.append("Contains quantitative KPI evidence.")
        if hedge_terms:
            explanation.append("Contains hedging or aspirational language.")
        if self.VAGUE_ADJECTIVE_PATTERN.search(text):
            explanation.append("Uses promotional or vague descriptors.")
        if contradiction_info:
            explanation.append("Potential contradiction found against a related sentence.")

        if contradiction_info or (claim_type == "vague" and not kpi_matches):
            return "high_risk", explanation or ["Potentially vague or contradictory claim."]
        if claim_type == "mixed" or (hedge_terms and kpi_matches):
            return "medium_risk", explanation or ["Claim mixes evidence with soft qualifiers."]
        if claim_type == "quantitative":
            return "low_risk", explanation or ["Claim is backed by measurable evidence."]
        return "review", explanation or ["Requires analyst review for stronger grounding."]

    def _detect_contradictions(
        self, sentences: Sequence[ClassifiedSentence]
    ) -> dict[str, dict[str, str | float]]:
        """Use the NLI model to detect contradictions among related disclosures."""

        grouped: dict[str, list[ClassifiedSentence]] = defaultdict(list)
        for sentence in sentences:
            if self.CLAIM_PATTERN.search(sentence.text) or self.KPI_PATTERN.search(sentence.text):
                grouped[sentence.principle_label].append(sentence)

        pair_records: list[tuple[str, str, str, str]] = []
        for principle_sentences in grouped.values():
            principle_pair_count = 0
            for left, right in combinations(principle_sentences, 2):
                if principle_pair_count >= self.max_pairs_per_principle:
                    break
                if self._lexical_overlap(left.text, right.text) < 0.18:
                    continue
                pair_records.append((left.sentence_id, right.sentence_id, left.text, right.text))
                principle_pair_count += 1

        results: dict[str, dict[str, str | float]] = {}
        for batch_start in range(0, len(pair_records), self.batch_size):
            batch = pair_records[batch_start : batch_start + self.batch_size]
            premises = [item[2] for item in batch]
            hypotheses = [item[3] for item in batch]

            encoded = self.tokenizer(
                premises,
                hypotheses,
                truncation=True,
                padding=True,
                return_tensors="pt",
            )
            encoded = {key: value.to(self.device) for key, value in encoded.items()}

            with torch.no_grad():
                logits = self.model(**encoded).logits
                probabilities = torch.softmax(logits, dim=-1).cpu()

            id2label = {int(key): value for key, value in self.model.config.id2label.items()}
            contradiction_index = next(
                index
                for index, label in id2label.items()
                if label.lower().startswith("contradiction")
            )

            for sentence_pair, probability_vector in zip(batch, probabilities, strict=True):
                score = float(probability_vector[contradiction_index].item())
                if score < self.contradiction_threshold:
                    continue

                left_id, right_id, left_text, right_text = sentence_pair
                results[left_id] = {
                    "score": score,
                    "counterpart": right_text[:220],
                }
                results[right_id] = {
                    "score": score,
                    "counterpart": left_text[:220],
                }

        return results

    def _lexical_overlap(self, left: str, right: str) -> float:
        """Compute a simple token overlap ratio to prune unrelated pairs."""

        left_tokens = set(self.TOKEN_PATTERN.findall(left.lower()))
        right_tokens = set(self.TOKEN_PATTERN.findall(right.lower()))
        if not left_tokens or not right_tokens:
            return 0.0
        intersection = len(left_tokens & right_tokens)
        return intersection / min(len(left_tokens), len(right_tokens))
