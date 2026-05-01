"""End-to-end orchestration for BRSR PDF analysis."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.domain.models import AnalysisResult
from app.extraction.pdf_extractor import PDFExtractor
from app.models.classifier import SentenceClassifier
from app.models.greenwashing import GreenwashingEngine
from app.preprocessing.segmenter import BRSRSegmenter
from app.scoring.scoring import TransparencyScorer
from app.storage.repository import AnalysisRepository

LOGGER = get_logger(__name__)


class BRSRAnalysisPipeline:
    """Coordinate extraction, preprocessing, inference, scoring, and persistence."""

    def __init__(
        self,
        extractor: PDFExtractor,
        segmenter: BRSRSegmenter,
        classifier: SentenceClassifier,
        greenwashing_engine: GreenwashingEngine,
        scorer: TransparencyScorer,
        repository: AnalysisRepository,
    ) -> None:
        self.extractor = extractor
        self.segmenter = segmenter
        self.classifier = classifier
        self.greenwashing_engine = greenwashing_engine
        self.scorer = scorer
        self.repository = repository

    def analyze_pdf(
        self,
        pdf_path: str | Path,
        company_name: str | None = None,
        report_name: str | None = None,
        session: Session | None = None,
    ) -> AnalysisResult:
        """Run the complete analysis pipeline for a single BRSR report."""

        LOGGER.info("Launching pipeline for %s", pdf_path)
        source_path = Path(pdf_path)
        document = self.extractor.extract(source_path)
        sentences = self.segmenter.prepare_sentences(document)
        classified_sentences = self.classifier.classify(sentences)
        findings = self.greenwashing_engine.analyze(classified_sentences)
        transparency = self.scorer.score(findings)
        high_risk_count = sum(item.greenwashing.label == "high_risk" for item in findings)

        result = AnalysisResult(
            company_name=company_name or source_path.stem,
            report_name=report_name or source_path.name,
            analyzed_at=datetime.utcnow(),
            total_sentences=len(findings),
            principle_distribution=dict(Counter(item.principle_label for item in findings)),
            transparency=transparency,
            greenwashing_risk=self.scorer.risk_band(
                transparency.total_score,
                high_risk_count,
            ),
            findings=findings,
        )

        if session is not None:
            LOGGER.info("Persisting analysis result for %s", result.company_name)
            self.repository.save_analysis(session, result)

        return result
