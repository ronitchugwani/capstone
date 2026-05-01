"""Pydantic schemas for API responses."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class SentenceFindingResponse(BaseModel):
    """Sentence-level output returned by the API."""

    sentence_id: str
    text: str
    page_number: int | None = None
    section: str | None = None
    principle_label: str
    confidence: float
    greenwashing_label: str
    claim_type: str
    hedge_terms: list[str] = Field(default_factory=list)
    kpi_matches: list[str] = Field(default_factory=list)
    contradiction_score: float | None = None
    contradiction_with: str | None = None
    explanation: list[str] = Field(default_factory=list)


class TransparencyBreakdownResponse(BaseModel):
    """API representation of component scores."""

    coverage_score: float
    specificity_score: float
    verifiability_score: float
    greenwashing_guardrail_score: float
    total_score: float
    supporting_metrics: dict


class AnalysisResponse(BaseModel):
    """Full analysis response schema."""

    company_name: str
    report_name: str
    analyzed_at: datetime
    total_sentences: int
    principle_distribution: dict[str, int]
    transparency: TransparencyBreakdownResponse
    greenwashing_risk: str
    findings: list[SentenceFindingResponse]


class BenchmarkResponse(BaseModel):
    """Benchmark response schema."""

    company: str
    report_count: int
    latest_report: str
    latest_transparency_score: float
    average_transparency_score: float
    global_average_transparency_score: float | None = None
    latest_principle_distribution: dict[str, int]
    score_trend: list[dict]


class RiskAlertResponse(BaseModel):
    """Risk alert response schema."""

    company: str
    report_name: str
    analyzed_at: str
    risk_band: str
    transparency_score: float
    high_risk_sentences: int
    contradiction_flags: int
    supporting_metrics: dict
