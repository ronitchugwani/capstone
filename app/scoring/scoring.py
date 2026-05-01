"""Transparency score computation."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence

from app.domain.models import AnalyzedSentence, TransparencyBreakdown


class TransparencyScorer:
    """Compute a weighted transparency score with interpretable sub-components."""

    def score(self, findings: Sequence[AnalyzedSentence]) -> TransparencyBreakdown:
        """Calculate transparency scores from analyzed sentence findings."""

        total_sentences = len(findings)
        if total_sentences == 0:
            return TransparencyBreakdown(
                coverage_score=0.0,
                specificity_score=0.0,
                verifiability_score=0.0,
                greenwashing_guardrail_score=0.0,
                total_score=0.0,
                supporting_metrics={},
            )

        principle_distribution = Counter(item.principle_label for item in findings)
        claim_sentences = [
            item for item in findings if item.greenwashing.claim_type in {"quantitative", "mixed", "vague", "qualitative"}
        ]
        evidence_sentences = [
            item for item in findings if item.greenwashing.kpi_matches
        ]
        high_risk_sentences = [
            item for item in findings if item.greenwashing.label == "high_risk"
        ]
        contradiction_sentences = [
            item for item in findings if item.greenwashing.contradiction_score is not None
        ]

        principle_coverage = len(principle_distribution) / 9.0
        average_confidence = sum(item.confidence for item in findings) / total_sentences
        coverage_score = min(1.0, (0.6 * principle_coverage) + (0.4 * average_confidence))

        if claim_sentences:
            specificity_score = sum(
                item.greenwashing.claim_type in {"quantitative", "mixed"} for item in claim_sentences
            ) / len(claim_sentences)
            verifiability_score = len(evidence_sentences) / len(claim_sentences)
            vague_ratio = sum(
                item.greenwashing.claim_type in {"vague", "qualitative"} for item in claim_sentences
            ) / len(claim_sentences)
            contradiction_ratio = len(contradiction_sentences) / len(claim_sentences)
        else:
            specificity_score = 0.0
            verifiability_score = 0.0
            vague_ratio = 1.0
            contradiction_ratio = 0.0

        greenwashing_guardrail_score = max(
            0.0,
            1.0 - min(1.0, (0.7 * vague_ratio) + (0.3 * contradiction_ratio)),
        )
        total_score = (
            0.40 * coverage_score
            + 0.30 * specificity_score
            + 0.20 * verifiability_score
            + 0.10 * greenwashing_guardrail_score
        )

        return TransparencyBreakdown(
            coverage_score=round(coverage_score, 4),
            specificity_score=round(specificity_score, 4),
            verifiability_score=round(verifiability_score, 4),
            greenwashing_guardrail_score=round(greenwashing_guardrail_score, 4),
            total_score=round(total_score, 4),
            supporting_metrics={
                "total_sentences": total_sentences,
                "claim_sentences": len(claim_sentences),
                "evidence_sentences": len(evidence_sentences),
                "high_risk_sentences": len(high_risk_sentences),
                "principle_distribution": dict(principle_distribution),
            },
        )

    @staticmethod
    def risk_band(total_score: float, high_risk_sentences: int) -> str:
        """Map the transparency score and red flags to a discrete risk label."""

        if high_risk_sentences >= 10 or total_score < 0.40:
            return "high"
        if high_risk_sentences >= 4 or total_score < 0.65:
            return "medium"
        return "low"
