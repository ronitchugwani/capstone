"""End-to-end ESG PDF processing pipeline.

This module orchestrates sentence extraction, principle classification,
greenwashing analysis, and transparency scoring for a BRSR PDF report.
The implementation is intentionally modular so each stage can later be
replaced by model-backed components without changing the public interface.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List

try:
    from pipeline.extractor import extract_sentences_from_pdf
    from pipeline.classifier import classify_batch
    from pipeline.greenwash import analyze_batch
    from pipeline.scorer import compute_ts
except ImportError:  # pragma: no cover - compatibility fallback
    from backend.pipeline.extractor import extract_sentences_from_pdf
    from backend.pipeline.classifier import classify_batch
    from backend.pipeline.greenwash import analyze_batch
    from backend.pipeline.scorer import compute_ts


if not logging.getLogger().handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

LOGGER = logging.getLogger(__name__)


def _get_company_name(pdf_path: str) -> str:
    """Extract a company-style name from the PDF file name.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        File stem used as a company identifier.
    """

    return Path(pdf_path).stem


def _merge_analysis_results(
    classified_sentences: List[Dict],
    greenwashing_results: List[Dict],
) -> List[Dict]:
    """Merge classifier and greenwashing outputs record by record.

    Args:
        classified_sentences: Sentence records enriched with principle output.
        greenwashing_results: Sentence records enriched with greenwashing output.

    Returns:
        A merged list of sentence analysis records ready for scoring.
    """

    merged_records: List[Dict] = []
    for classified_item, greenwashing_item in zip(
        classified_sentences,
        greenwashing_results,
        strict=False,
    ):
        merged_records.append(
            {
                "sentence": classified_item.get("sentence", ""),
                "page": classified_item.get("page"),
                "principle": classified_item.get("principle", "UNKNOWN"),
                "confidence": classified_item.get("confidence", 0.0),
                "specificity": greenwashing_item.get("specificity", 0),
                "is_hedging": greenwashing_item.get("is_hedging", False),
                "is_greenwashing": greenwashing_item.get("is_greenwashing", False),
                "reason": greenwashing_item.get("reason", ""),
            }
        )

    return merged_records


def process_pdf(pdf_path: str) -> Dict:
    """Process a BRSR PDF end to end and return ESG analysis output.

    Pipeline stages:
    1. Extract structured sentences from the PDF
    2. Classify each sentence into a BRSR principle
    3. Analyze each sentence for greenwashing indicators
    4. Compute the overall transparency score
    5. Attach company metadata derived from the file name

    Args:
        pdf_path: Path to the uploaded BRSR PDF file.

    Returns:
        A result dictionary containing company metadata and scoring output.
        If processing fails, returns ``{"error": "...", "status": "failed"}``.
    """

    company_name = _get_company_name(pdf_path)
    LOGGER.info("Starting PDF processing pipeline for company=%s path=%s", company_name, pdf_path)

    try:
        LOGGER.info("Stage 1/4: Extracting sentences from PDF")
        extracted_sentences = extract_sentences_from_pdf(pdf_path)

        if not extracted_sentences:
            LOGGER.info("No sentences extracted from PDF: %s", pdf_path)
            safe_result = compute_ts([])
            safe_result["company"] = company_name
            safe_result["status"] = "success"
            return safe_result

        LOGGER.info("Stage 2/4: Classifying sentences into BRSR principles")
        classified_sentences = classify_batch(extracted_sentences)

        LOGGER.info("Stage 3/4: Detecting greenwashing signals")
        greenwashing_results = analyze_batch(extracted_sentences)

        LOGGER.info("Stage 4/4: Computing transparency score")
        merged_sentences = _merge_analysis_results(classified_sentences, greenwashing_results)
        score_result = compute_ts(merged_sentences)

        final_result: Dict = {
            "company": company_name,
            **score_result,
            "status": "success",
        }
        LOGGER.info(
            "Completed PDF processing for company=%s | TS=%s grade=%s risk=%s",
            company_name,
            final_result.get("ts"),
            final_result.get("grade"),
            final_result.get("risk"),
        )
        return final_result
    except Exception as exc:
        LOGGER.error("Pipeline processing failed for %s: %s", pdf_path, exc, exc_info=True)
        return {
            "error": str(exc),
            "status": "failed",
        }
