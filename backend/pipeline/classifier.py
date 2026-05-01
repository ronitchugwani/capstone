"""Rule-based classifier for SEBI BRSR principle mapping.

This module provides a lightweight, production-friendly classifier that maps
sentences to one of the nine SEBI BRSR principles using keyword matching.
The public interface is intentionally simple so the sentence-level
classification logic can later be replaced by an ESG-BERT model without
changing downstream pipeline code.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, List, Tuple


LOGGER = logging.getLogger(__name__)

UNKNOWN_LABEL = "UNKNOWN"

PRINCIPLE_LABELS: Dict[str, str] = {
    "P1": "Ethics & Governance",
    "P2": "Product Responsibility",
    "P3": "Employee Well-being",
    "P4": "Stakeholder Engagement",
    "P5": "Human Rights",
    "P6": "Environment",
    "P7": "Policy Advocacy",
    "P8": "Inclusive Growth",
    "P9": "Customer Value",
}

PRINCIPLE_KEYWORDS: Dict[str, List[str]] = {
    "P1": [
        "ethics",
        "governance",
        "compliance",
        "transparency",
        "integrity",
        "anti corruption",
        "anti-bribery",
        "board oversight",
        "risk management",
        "whistleblower",
    ],
    "P2": [
        "product safety",
        "quality",
        "quality assurance",
        "product recall",
        "packaging",
        "labelling",
        "safe products",
        "responsible sourcing",
        "life cycle",
        "product stewardship",
    ],
    "P3": [
        "employee",
        "training",
        "well-being",
        "wellbeing",
        "health and safety",
        "diversity",
        "inclusion",
        "talent",
        "workforce",
        "learning and development",
        "occupational health",
        "employee engagement",
    ],
    "P4": [
        "stakeholder",
        "community engagement",
        "materiality",
        "consultation",
        "grievance",
        "dialogue",
        "partnership",
        "feedback",
        "engagement",
        "civil society",
    ],
    "P5": [
        "human rights",
        "child labour",
        "forced labour",
        "non-discrimination",
        "equal opportunity",
        "harassment",
        "freedom of association",
        "worker rights",
        "fair treatment",
        "respect and dignity",
    ],
    "P6": [
        "emission",
        "emissions",
        "carbon",
        "ghg",
        "energy",
        "renewable",
        "water",
        "waste",
        "biodiversity",
        "climate",
        "net zero",
        "recycling",
        "pollution",
        "environment",
    ],
    "P7": [
        "policy advocacy",
        "public policy",
        "industry association",
        "trade association",
        "regulatory engagement",
        "government engagement",
        "policy dialogue",
        "advocacy",
        "representation",
        "legislative",
    ],
    "P8": [
        "inclusive growth",
        "livelihood",
        "social impact",
        "rural development",
        "financial inclusion",
        "skill development",
        "local community",
        "economic development",
        "supplier diversity",
        "underserved",
    ],
    "P9": [
        "customer value",
        "customer satisfaction",
        "consumer welfare",
        "data privacy",
        "cybersecurity",
        "customer support",
        "service quality",
        "accessible",
        "responsible marketing",
        "customer experience",
        "consumer complaint",
    ],
}


def _normalize_text(text: str) -> str:
    """Normalize text for keyword-based matching.

    Args:
        text: Raw sentence text.

    Returns:
        Lowercased, whitespace-normalized text.
    """

    normalized = text.lower()
    normalized = re.sub(r"[^a-z0-9\s%-]", " ", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def _count_keyword_matches(normalized_sentence: str, keywords: List[str]) -> Tuple[int, List[str]]:
    """Count matched keywords for a sentence against a principle keyword list.

    Args:
        normalized_sentence: Preprocessed sentence in normalized form.
        keywords: Keywords configured for a principle.

    Returns:
        A tuple of match count and the specific matched keywords.
    """

    matched_keywords: List[str] = []
    for keyword in keywords:
        pattern = rf"(?<!\w){re.escape(keyword.lower())}(?!\w)"
        if re.search(pattern, normalized_sentence):
            matched_keywords.append(keyword)

    return len(matched_keywords), matched_keywords


def classify_principle(sentence: str) -> Tuple[str, float]:
    """Classify a sentence into one SEBI BRSR principle.

    The current implementation is keyword based. The return signature is kept
    intentionally stable so this logic can later be replaced by a model-based
    classifier without changing batch classification or downstream consumers.

    Args:
        sentence: A sentence to classify.

    Returns:
        A tuple containing:
        - principle label such as ``P6`` or ``UNKNOWN``
        - confidence score between 0.0 and 1.0
    """

    if not sentence or not sentence.strip():
        LOGGER.debug("Received empty sentence for classification.")
        return UNKNOWN_LABEL, 0.0

    normalized_sentence = _normalize_text(sentence)
    principle_scores: Dict[str, int] = {}
    principle_matches: Dict[str, List[str]] = {}

    for principle, keywords in PRINCIPLE_KEYWORDS.items():
        match_count, matched_keywords = _count_keyword_matches(normalized_sentence, keywords)
        principle_scores[principle] = match_count
        principle_matches[principle] = matched_keywords

    total_keywords_matched = sum(principle_scores.values())
    if total_keywords_matched == 0:
        LOGGER.debug("No principle keywords matched for sentence: %s", sentence)
        return UNKNOWN_LABEL, 0.0

    best_principle, best_match_count = max(
        principle_scores.items(),
        key=lambda item: item[1],
    )

    if best_match_count == 0:
        LOGGER.debug("No non-zero principle score found for sentence: %s", sentence)
        return UNKNOWN_LABEL, 0.0

    confidence = round(best_match_count / total_keywords_matched, 4)
    LOGGER.debug(
        "Sentence classified as %s with confidence %.4f | matched=%s",
        best_principle,
        confidence,
        principle_matches[best_principle],
    )
    return best_principle, confidence


def classify_batch(sentences: List[Dict]) -> List[Dict]:
    """Classify a batch of sentence records.

    Args:
        sentences: Input sentence records in the form
            ``{"sentence": "<text>", "page": 1}``.

    Returns:
        A list of records enriched with principle label and confidence:
        ``{"sentence": "...", "page": 1, "principle": "P6", "confidence": 0.75}``
    """

    LOGGER.info("Starting batch classification for %s sentences", len(sentences))
    classified_results: List[Dict] = []

    for index, item in enumerate(sentences, start=1):
        sentence_text = str(item.get("sentence", ""))
        principle, confidence = classify_principle(sentence_text)

        classified_record: Dict = {
            "sentence": sentence_text,
            "page": item.get("page"),
            "principle": principle,
            "confidence": confidence,
        }
        classified_results.append(classified_record)

        if index % 100 == 0 or index == len(sentences):
            LOGGER.info("Classified %s/%s sentences", index, len(sentences))

    LOGGER.info("Completed batch classification for %s sentences", len(classified_results))
    return classified_results
