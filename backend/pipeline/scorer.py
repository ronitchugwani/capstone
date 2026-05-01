"""Transparency scoring engine for ESG and BRSR sentence analysis.

This module computes an explainable Transparency Score (TS) from sentence-level
classification and greenwashing analysis outputs. The scoring design is kept
modular so weights, thresholds, and placeholder components can be replaced
later without changing the public interface.
"""

from __future__ import annotations

import logging
from collections import Counter
from typing import Dict, List


LOGGER = logging.getLogger(__name__)

TOTAL_PRINCIPLES = 9
MAX_FLAGGED_SENTENCES = 10

WEIGHT_COMPLETENESS = 0.40
WEIGHT_SPECIFICITY = 0.30
WEIGHT_CLARITY = 0.20
WEIGHT_SDG_ALIGNMENT = 0.10

GRADE_THRESHOLDS = [
    (95.0, "A+"),
    (85.0, "A"),
    (70.0, "B"),
    (55.0, "C"),
    (40.0, "D"),
    (25.0, "E"),
    (0.0, "F"),
]


def _safe_default_result() -> Dict:
    """Return a safe default score payload for empty input."""

    return {
        "ts": 0.0,
        "grade": "F",
        "risk": "Critical Risk",
        "components": {
            "C": 0.0,
            "S": 0.0,
            "V": 0.0,
            "G": 0.0,
        },
        "total_sentences": 0,
        "principles_found": [],
        "principle_distribution": {},
        "flagged_sentences": [],
    }


def _compute_completeness(principles_found: List[str]) -> float:
    """Compute completeness as percentage principle coverage."""

    return (len(principles_found) / TOTAL_PRINCIPLES) * 100


def _compute_specificity(specific_sentences: int, total_sentences: int) -> float:
    """Compute specificity as percentage of measurable sentences."""

    return (specific_sentences / total_sentences) * 100


def _compute_clarity(hedging_sentences: int, total_sentences: int) -> float:
    """Compute clarity as inverse hedging percentage."""

    return (1 - (hedging_sentences / total_sentences)) * 100


def _compute_sdg_alignment(completeness_score: float) -> float:
    """Return placeholder SDG alignment score.

    This is intentionally isolated so the placeholder can later be replaced by
    a richer SDG mapping engine without changing ``compute_ts``.
    """

    return completeness_score * 0.8


def _assign_grade(ts: float) -> str:
    """Assign a letter grade from the transparency score."""

    for threshold, grade in GRADE_THRESHOLDS:
        if ts >= threshold:
            return grade
    return "F"


def _assign_risk(ts: float) -> str:
    """Assign a risk label from the transparency score."""

    if ts < 25:
        return "Critical Risk"
    if ts < 50:
        return "High Risk"
    if ts < 70:
        return "Medium Risk"
    return "Low Risk"


def compute_ts(sentences: List[Dict]) -> Dict:
    """Compute the Transparency Score from analyzed sentence records.

    Expected input records contain at least:
    ``sentence``, ``principle``, ``specificity``, ``is_hedging``,
    and ``is_greenwashing``.

    Args:
        sentences: Sentence-level analysis records.

    Returns:
        A dictionary containing the transparency score, grade, risk,
        component breakdown, and explainability metadata.
    """

    total_sentences = len(sentences)
    if total_sentences == 0:
        LOGGER.info("No sentences provided to scorer; returning safe default.")
        return _safe_default_result()

    principle_distribution = Counter()
    specific_sentences = 0
    hedging_sentences = 0
    flagged_sentences: List[str] = []

    for item in sentences:
        principle = str(item.get("principle", "")).strip()
        if principle and principle != "UNKNOWN":
            principle_distribution[principle] += 1

        if int(item.get("specificity", 0)) == 1:
            specific_sentences += 1

        if bool(item.get("is_hedging", False)):
            hedging_sentences += 1

        if bool(item.get("is_greenwashing", False)) and len(flagged_sentences) < MAX_FLAGGED_SENTENCES:
            flagged_sentences.append(str(item.get("sentence", "")))

    principles_found = sorted(principle_distribution.keys())
    completeness_score = _compute_completeness(principles_found)
    specificity_score = _compute_specificity(specific_sentences, total_sentences)
    clarity_score = _compute_clarity(hedging_sentences, total_sentences)
    sdg_alignment_score = _compute_sdg_alignment(completeness_score)

    LOGGER.debug(
        "Intermediate scores | C=%.4f S=%.4f V=%.4f G=%.4f | specific=%s hedging=%s principles=%s",
        completeness_score,
        specificity_score,
        clarity_score,
        sdg_alignment_score,
        specific_sentences,
        hedging_sentences,
        principles_found,
    )

    transparency_score = round(
        (WEIGHT_COMPLETENESS * completeness_score)
        + (WEIGHT_SPECIFICITY * specificity_score)
        + (WEIGHT_CLARITY * clarity_score)
        + (WEIGHT_SDG_ALIGNMENT * sdg_alignment_score),
        2,
    )
    grade = _assign_grade(transparency_score)
    risk = _assign_risk(transparency_score)

    result = {
        "ts": transparency_score,
        "grade": grade,
        "risk": risk,
        "components": {
            "C": round(completeness_score, 2),
            "S": round(specificity_score, 2),
            "V": round(clarity_score, 2),
            "G": round(sdg_alignment_score, 2),
        },
        "total_sentences": total_sentences,
        "principles_found": principles_found,
        "principle_distribution": dict(principle_distribution),
        "flagged_sentences": flagged_sentences,
    }

    LOGGER.info(
        "Transparency score computed | TS=%.2f grade=%s risk=%s total_sentences=%s",
        transparency_score,
        grade,
        risk,
        total_sentences,
    )
    return result
