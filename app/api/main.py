"""FastAPI application entrypoint."""

from __future__ import annotations

import tempfile
from collections.abc import Generator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.schemas import AnalysisResponse, BenchmarkResponse, RiskAlertResponse
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.extraction.pdf_extractor import PDFExtractionError, PDFExtractor
from app.models.classifier import SentenceClassifier
from app.models.greenwashing import GreenwashingEngine
from app.pipeline.pipeline import BRSRAnalysisPipeline
from app.preprocessing.segmenter import BRSRSegmenter
from app.scoring.scoring import TransparencyScorer
from app.storage.database import create_engine_and_session_factory, create_tables, get_session
from app.storage.repository import AnalysisRepository

LOGGER = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize logging, database, and model pipeline on startup."""

    settings = get_settings()
    configure_logging(settings.log_level)
    settings.analysis_tmp_dir.mkdir(parents=True, exist_ok=True)

    engine, session_factory = create_engine_and_session_factory(settings)
    create_tables(engine)

    extractor = PDFExtractor(tesseract_cmd=settings.tesseract_cmd)
    segmenter = BRSRSegmenter()
    classifier = SentenceClassifier(
        model_dir=str(settings.esg_bert_model_dir),
        batch_size=settings.classifier_batch_size,
        max_length=settings.max_sequence_length,
    )
    greenwashing_engine = GreenwashingEngine(
        nli_model_dir=str(settings.nli_model_dir),
        contradiction_threshold=settings.contradiction_threshold,
        batch_size=settings.contradiction_batch_size,
    )
    scorer = TransparencyScorer()
    repository = AnalysisRepository()

    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.repository = repository
    app.state.pipeline = BRSRAnalysisPipeline(
        extractor=extractor,
        segmenter=segmenter,
        classifier=classifier,
        greenwashing_engine=greenwashing_engine,
        scorer=scorer,
        repository=repository,
    )

    LOGGER.info("Application startup complete")
    try:
        yield
    finally:
        engine.dispose()
        LOGGER.info("Application shutdown complete")


app = FastAPI(
    title="BRSR Greenwashing Detection & Transparency API",
    version="1.0.0",
    lifespan=lifespan,
)


def get_db_session() -> Generator[Session, None, None]:
    """Provide a database session dependency."""

    session_factory = app.state.session_factory
    yield from get_session(session_factory)


def get_pipeline() -> BRSRAnalysisPipeline:
    """Return the initialized analysis pipeline."""

    return app.state.pipeline


@app.get("/health")
def health() -> dict[str, str]:
    """Basic health check endpoint."""

    return {"status": "ok"}


@app.post("/analyze", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def analyze_report(
    pdf_file: UploadFile = File(...),
    company: str | None = Form(default=None),
    session: Session = Depends(get_db_session),
    pipeline: BRSRAnalysisPipeline = Depends(get_pipeline),
) -> AnalysisResponse:
    """Analyze an uploaded BRSR PDF report and persist the result."""

    if pdf_file.content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF uploads are supported.",
        )

    suffix = Path(pdf_file.filename or "report.pdf").suffix or ".pdf"
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            tmp_file.write(await pdf_file.read())
            tmp_path = Path(tmp_file.name)

        result = pipeline.analyze_pdf(
            pdf_path=tmp_path,
            company_name=company,
            report_name=pdf_file.filename,
            session=session,
        )
        return _to_analysis_response(result)
    except PDFExtractionError as exc:
        LOGGER.exception("PDF extraction failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:  # pragma: no cover - runtime safety net
        LOGGER.exception("Unexpected analysis failure: %s", exc)
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Analysis failed. Check server logs for more details.",
        ) from exc
    finally:
        await pdf_file.close()
        if tmp_path and tmp_path.exists():
            tmp_path.unlink(missing_ok=True)


@app.get("/benchmark/{company}", response_model=BenchmarkResponse)
def benchmark_company(
    company: str,
    session: Session = Depends(get_db_session),
) -> BenchmarkResponse:
    """Return a benchmark view for the given company."""

    try:
        payload = app.state.repository.get_company_benchmark(session, company)
        return BenchmarkResponse(**payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@app.get("/risk-alert/{company}", response_model=RiskAlertResponse)
def risk_alert(
    company: str,
    session: Session = Depends(get_db_session),
) -> RiskAlertResponse:
    """Return the latest greenwashing risk alert for the given company."""

    try:
        payload = app.state.repository.get_risk_alert(session, company)
        return RiskAlertResponse(**payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


def _to_analysis_response(result) -> AnalysisResponse:
    """Convert internal pipeline output to the public API schema."""

    return AnalysisResponse(
        company_name=result.company_name,
        report_name=result.report_name,
        analyzed_at=result.analyzed_at,
        total_sentences=result.total_sentences,
        principle_distribution=result.principle_distribution,
        transparency={
            "coverage_score": result.transparency.coverage_score,
            "specificity_score": result.transparency.specificity_score,
            "verifiability_score": result.transparency.verifiability_score,
            "greenwashing_guardrail_score": result.transparency.greenwashing_guardrail_score,
            "total_score": result.transparency.total_score,
            "supporting_metrics": result.transparency.supporting_metrics,
        },
        greenwashing_risk=result.greenwashing_risk,
        findings=[
            {
                "sentence_id": finding.sentence_id,
                "text": finding.text,
                "page_number": finding.page_number,
                "section": finding.section,
                "principle_label": finding.principle_label,
                "confidence": finding.confidence,
                "greenwashing_label": finding.greenwashing.label,
                "claim_type": finding.greenwashing.claim_type,
                "hedge_terms": finding.greenwashing.hedge_terms,
                "kpi_matches": finding.greenwashing.kpi_matches,
                "contradiction_score": finding.greenwashing.contradiction_score,
                "contradiction_with": finding.greenwashing.contradiction_with,
                "explanation": finding.greenwashing.explanation,
            }
            for finding in result.findings
        ],
    )
