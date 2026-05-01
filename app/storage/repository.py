"""Persistence helpers for analysis runs and API analytics."""

from __future__ import annotations

from statistics import mean

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.domain.models import AnalysisResult
from app.storage.database import AnalysisRunORM, SentenceAnalysisORM


class AnalysisRepository:
    """Repository for persisting and querying analysis outputs."""

    def save_analysis(self, session: Session, result: AnalysisResult) -> AnalysisRunORM:
        """Persist a completed analysis run and its sentence-level findings."""

        run = AnalysisRunORM(
            company_name=result.company_name,
            report_name=result.report_name,
            analyzed_at=result.analyzed_at,
            total_sentences=result.total_sentences,
            transparency_score=result.transparency.total_score,
            coverage_score=result.transparency.coverage_score,
            specificity_score=result.transparency.specificity_score,
            verifiability_score=result.transparency.verifiability_score,
            greenwashing_guardrail_score=result.transparency.greenwashing_guardrail_score,
            greenwashing_risk=result.greenwashing_risk,
            principle_distribution=result.principle_distribution,
            supporting_metrics=result.transparency.supporting_metrics,
        )
        session.add(run)
        session.flush()

        for finding in result.findings:
            session.add(
                SentenceAnalysisORM(
                    run_id=run.id,
                    sentence_id=finding.sentence_id,
                    text=finding.text,
                    page_number=finding.page_number,
                    section=finding.section,
                    principle_label=finding.principle_label,
                    confidence=finding.confidence,
                    greenwashing_label=finding.greenwashing.label,
                    claim_type=finding.greenwashing.claim_type,
                    hedge_terms=finding.greenwashing.hedge_terms,
                    kpi_matches=finding.greenwashing.kpi_matches,
                    contradiction_score=finding.greenwashing.contradiction_score,
                    contradiction_with=finding.greenwashing.contradiction_with,
                    explanation=finding.greenwashing.explanation,
                )
            )

        session.commit()
        session.refresh(run)
        return run

    def get_company_benchmark(self, session: Session, company: str) -> dict:
        """Return aggregate company and global benchmark values."""

        company_runs = session.scalars(
            select(AnalysisRunORM)
            .where(func.lower(AnalysisRunORM.company_name) == company.lower())
            .order_by(desc(AnalysisRunORM.analyzed_at))
            .limit(5)
        ).all()

        if not company_runs:
            raise ValueError(f"No analysis runs found for company '{company}'.")

        global_scores = session.scalars(select(AnalysisRunORM.transparency_score)).all()

        return {
            "company": company_runs[0].company_name,
            "report_count": len(company_runs),
            "latest_report": company_runs[0].report_name,
            "latest_transparency_score": company_runs[0].transparency_score,
            "average_transparency_score": round(
                mean(run.transparency_score for run in company_runs), 4
            ),
            "global_average_transparency_score": round(mean(global_scores), 4)
            if global_scores
            else None,
            "latest_principle_distribution": company_runs[0].principle_distribution,
            "score_trend": [
                {
                    "report_name": run.report_name,
                    "analyzed_at": run.analyzed_at.isoformat(),
                    "transparency_score": run.transparency_score,
                    "greenwashing_risk": run.greenwashing_risk,
                }
                for run in company_runs
            ],
        }

    def get_risk_alert(self, session: Session, company: str) -> dict:
        """Return the latest greenwashing risk summary for a company."""

        run = session.scalar(
            select(AnalysisRunORM)
            .where(func.lower(AnalysisRunORM.company_name) == company.lower())
            .order_by(desc(AnalysisRunORM.analyzed_at))
            .limit(1)
        )
        if run is None:
            raise ValueError(f"No analysis runs found for company '{company}'.")

        high_risk_count = session.scalar(
            select(func.count(SentenceAnalysisORM.id)).where(
                SentenceAnalysisORM.run_id == run.id,
                SentenceAnalysisORM.greenwashing_label == "high_risk",
            )
        )
        contradiction_count = session.scalar(
            select(func.count(SentenceAnalysisORM.id)).where(
                SentenceAnalysisORM.run_id == run.id,
                SentenceAnalysisORM.contradiction_score.is_not(None),
            )
        )

        return {
            "company": run.company_name,
            "report_name": run.report_name,
            "analyzed_at": run.analyzed_at.isoformat(),
            "risk_band": run.greenwashing_risk,
            "transparency_score": run.transparency_score,
            "high_risk_sentences": int(high_risk_count or 0),
            "contradiction_flags": int(contradiction_count or 0),
            "supporting_metrics": run.supporting_metrics,
        }
