"""Rule-based greenwashing detection utilities.

This module analyzes ESG and BRSR disclosure sentences for two explainable
signals:
1. Specificity through quantitative evidence
2. Hedging through weak or non-committal phrasing

The public functions are intentionally lightweight so this implementation can
later be augmented with model-based features such as BERT embeddings or NLI
without changing downstream pipeline interfaces.
"""

from __future__ import annotations

import logging
import re
from typing import Dict, List


LOGGER = logging.getLogger(__name__)

SPECIFIC_PATTERN = (
    r"("
    r"\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b"
    r"|"
    r"\b\d+(?:\.\d+)?\s?(?:%|percent)\b"
    r"|"
    r"\b\d+(?:\.\d+)?\s?(?:tonnes?|tons?|tco2e?|co2e|kg|kgs|mt|mmt|"
    r"kwh|mwh|gwh|mw|gw|gj|mj|litres?|kl|m3|units?)\b"
    r"|"
    r"(?:₹|\$|rs\.?)\s?\d+(?:,\d{3})*(?:\.\d+)?\s?(?:crore|lakh|million|billion)?"
    r"|"
    r"\b\d+(?:\.\d+)?\s?(?:crore|lakh|million|billion)\b"
    r"|"
    r"\b(?:fy|fy20|fy21|fy22|fy23|fy24|fy25|fy26)\b"
    r")"
)

HEDGING_PHRASES: List[str] = [
    "aim to",
    "committed to",
    "strive to",
    "plan to",
    "working towards",
    "intend to",
    "seek to",
    "focus on",
    "endeavor to",
]


def _normalize_text(text: str) -> str:
    """Normalize text for rule-based analysis.

    Args:
        text: Input sentence text.

    Returns:
        Lowercased, whitespace-normalized text.
    """

    normalized = text.lower()
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def classify_specificity(sentence: str) -> int:
    """Classify whether a sentence contains quantitative evidence.

    Args:
        sentence: Input sentence text.

    Returns:
        ``1`` if the sentence contains numeric or KPI-style evidence,
        otherwise ``0``.
    """

    if not sentence or not sentence.strip():
        LOGGER.debug("Specificity check received an empty sentence.")
        return 0

    match = re.search(SPECIFIC_PATTERN, sentence, flags=re.IGNORECASE)
    if match:
        LOGGER.debug("Specificity pattern matched: %s", match.group(0))
        return 1

    LOGGER.debug("No specificity pattern matched for sentence: %s", sentence)
    return 0


def detect_hedging(sentence: str) -> bool:
    """Detect whether a sentence contains hedging language.

    Args:
        sentence: Input sentence text.

    Returns:
        ``True`` if a hedging phrase is present, else ``False``.
    """

    if not sentence or not sentence.strip():
        LOGGER.debug("Hedging check received an empty sentence.")
        return False

    normalized_sentence = _normalize_text(sentence)
    for phrase in HEDGING_PHRASES:
        pattern = rf"(?<!\w){re.escape(phrase)}(?!\w)"
        if re.search(pattern, normalized_sentence):
            LOGGER.debug("Hedging phrase matched: %s", phrase)
            return True

    LOGGER.debug("No hedging phrase matched for sentence: %s", sentence)
    return False


def _matched_hedging_phrase(sentence: str) -> str | None:
    """Return the first matched hedging phrase, if any.

    Args:
        sentence: Input sentence text.

    Returns:
        The matched hedging phrase or ``None``.
    """

    normalized_sentence = _normalize_text(sentence)
    for phrase in HEDGING_PHRASES:
        pattern = rf"(?<!\w){re.escape(phrase)}(?!\w)"
        if re.search(pattern, normalized_sentence):
            return phrase
    return None


def analyze_greenwashing(sentence: str) -> Dict:
    """Analyze a sentence for greenwashing-related signals.

    Logic:
    - Specificity indicates whether the claim includes measurable evidence.
    - Hedging indicates whether the claim is uncertain or non-committal.
    - A sentence is flagged as greenwashing if it is vague or hedged.

    Args:
        sentence: Input sentence text.

    Returns:
        A dictionary with explainable analysis fields:
        ``{"specificity": 0, "is_hedging": True, "is_greenwashing": True, "reason": "..."}``
    """

    specificity = classify_specificity(sentence)
    matched_phrase = _matched_hedging_phrase(sentence)
    is_hedging = matched_phrase is not None
    is_greenwashing = specificity == 0 or is_hedging

    if is_hedging and specificity == 0:
        reason = f"Contains hedging phrase: {matched_phrase}; no quantitative data found"
    elif is_hedging:
        reason = f"Contains hedging phrase: {matched_phrase}"
    elif specificity == 0:
        reason = "No quantitative data found"
    else:
        reason = "Specific and measurable claim"

    return {
        "specificity": specificity,
        "is_hedging": is_hedging,
        "is_greenwashing": is_greenwashing,
        "reason": reason,
    }


def analyze_batch(sentences: List[Dict]) -> List[Dict]:
    """Analyze a batch of sentence records for greenwashing.

    Args:
        sentences: Input records in the form
            ``{"sentence": "<text>", "page": 1}``.

    Returns:
        A list of enriched records containing the original input fields plus
        specificity, hedging, greenwashing flag, and reason.
    """

    LOGGER.info("Starting greenwashing analysis for %s sentences", len(sentences))
    analyzed_results: List[Dict] = []

    for index, item in enumerate(sentences, start=1):
        sentence_text = str(item.get("sentence", ""))
        analysis = analyze_greenwashing(sentence_text)

        analyzed_record: Dict = {
            "sentence": sentence_text,
            "page": item.get("page"),
            "specificity": analysis["specificity"],
            "is_hedging": analysis["is_hedging"],
            "is_greenwashing": analysis["is_greenwashing"],
            "reason": analysis["reason"],
        }
        analyzed_results.append(analyzed_record)

        if index % 100 == 0 or index == len(sentences):
            LOGGER.info("Processed %s/%s sentences", index, len(sentences))

    LOGGER.info("Completed greenwashing analysis for %s sentences", len(analyzed_results))
    return analyzed_results
