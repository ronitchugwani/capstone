"""Domain models used across extraction, inference, scoring, and persistence."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


SEBI_PRINCIPLES: dict[int, str] = {
    0: "P1 - Ethics, Transparency and Accountability",
    1: "P2 - Sustainable and Safe Goods and Services",
    2: "P3 - Employee Well-being",
    3: "P4 - Stakeholder Responsiveness",
    4: "P5 - Human Rights",
    5: "P6 - Environment",
    6: "P7 - Responsible Policy Advocacy",
    7: "P8 - Inclusive Growth and Equitable Development",
    8: "P9 - Customer Value and Consumer Welfare",
}


@dataclass(slots=True)
class ExtractedDocument:
    """Raw extracted text and metadata for a PDF report."""

    source_path: str
    full_text: str
    pages: list[str]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class SentenceChunk:
    """Preprocessed sentence-level unit produced from the report."""

    sentence_id: str
    text: str
    page_number: int | None = None
    section: str | None = None


@dataclass(slots=True)
class ClassifiedSentence:
    """Sentence enriched with principle classification output."""

    sentence_id: str
    text: str
    page_number: int | None
    section: str | None
    principle_label: str
    confidence: float
    probabilities: dict[str, float]


@dataclass(slots=True)
class GreenwashingAssessment:
    """Sentence-level greenwashing analysis signals."""

    label: str
    claim_type: str
    hedge_terms: list[str]
    kpi_matches: list[str]
    contradiction_score: float | None
    contradiction_with: str | None
    explanation: list[str]


@dataclass(slots=True)
class AnalyzedSentence:
    """Combined classification and greenwashing output for a sentence."""

    sentence_id: str
    text: str
    page_number: int | None
    section: str | None
    principle_label: str
    confidence: float
    probabilities: dict[str, float]
    greenwashing: GreenwashingAssessment


@dataclass(slots=True)
class TransparencyBreakdown:
    """Component scores and supporting metrics."""

    coverage_score: float
    specificity_score: float
    verifiability_score: float
    greenwashing_guardrail_score: float
    total_score: float
    supporting_metrics: dict[str, Any]


@dataclass(slots=True)
class AnalysisResult:
    """Top-level pipeline response."""

    company_name: str
    report_name: str
    analyzed_at: datetime
    total_sentences: int
    principle_distribution: dict[str, int]
    transparency: TransparencyBreakdown
    greenwashing_risk: str
    findings: list[AnalyzedSentence]
