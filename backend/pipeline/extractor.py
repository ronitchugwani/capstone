"""PDF sentence extraction utilities.

This module provides lightweight helpers to extract clean, structured
sentences from PDF files using ``pdfplumber`` and regular expressions.
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Dict, List

import pdfplumber


LOGGER = logging.getLogger(__name__)


def clean_text(text: str) -> str:
    """Clean raw PDF text into a normalized single-line string.

    The cleaning process removes non-ASCII characters, collapses repeated
    whitespace, and converts line breaks into spaces so downstream sentence
    splitting works more reliably.

    Args:
        text: Raw text extracted from a PDF page.

    Returns:
        A cleaned single-line string.
    """

    if not text:
        return ""

    cleaned = text.encode("ascii", errors="ignore").decode("ascii")
    cleaned = re.sub(r"[\r\n\t]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def split_into_sentences(text: str) -> List[str]:
    """Split cleaned text into sentences using regex heuristics.

    Sentences shorter than 20 characters are treated as noise and discarded.
    Additional cleanup is applied to remove surrounding whitespace and stray
    punctuation artifacts.

    Args:
        text: Cleaned single-line text.

    Returns:
        A list of filtered, cleaned sentence strings.
    """

    if not text:
        return []

    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)
    sentences: List[str] = []

    for part in parts:
        sentence = re.sub(r"\s+", " ", part).strip(" -;:,")
        if len(sentence) < 20:
            continue
        if not re.search(r"[A-Za-z]", sentence):
            continue
        sentences.append(sentence)

    return sentences


def extract_sentences_from_pdf(pdf_path: str) -> List[Dict]:
    """Extract structured sentences and source page numbers from a PDF.

    Each page is processed independently. Pages with no extractable text are
    skipped. Errors are logged and re-raised as ``RuntimeError`` with a clear
    message for callers.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        A list of dictionaries in the form:
        ``{"sentence": "<text>", "page": <page_number>}``

    Raises:
        FileNotFoundError: If the target PDF does not exist.
        RuntimeError: If PDF extraction fails.
    """

    pdf_file = Path(pdf_path)
    if not pdf_file.exists():
        LOGGER.error("PDF file not found: %s", pdf_file)
        raise FileNotFoundError(f"PDF file not found: {pdf_file}")

    LOGGER.info("Starting sentence extraction from PDF: %s", pdf_file)
    extracted_sentences: List[Dict] = []

    try:
        with pdfplumber.open(pdf_file) as pdf:
            for page_number, page in enumerate(pdf.pages, start=1):
                raw_text = page.extract_text() or ""
                if not raw_text.strip():
                    LOGGER.info("Skipping page %s because no text was extracted", page_number)
                    continue

                cleaned_text = clean_text(raw_text)
                if not cleaned_text:
                    LOGGER.info("Skipping page %s because cleaned text is empty", page_number)
                    continue

                sentences = split_into_sentences(cleaned_text)
                for sentence in sentences:
                    extracted_sentences.append(
                        {
                            "sentence": sentence,
                            "page": page_number,
                        }
                    )

        LOGGER.info(
            "Completed extraction from PDF: %s | pages=%s | sentences=%s",
            pdf_file,
            len(pdf.pages) if "pdf" in locals() else 0,
            len(extracted_sentences),
        )
        return extracted_sentences
    except FileNotFoundError:
        raise
    except Exception as exc:
        LOGGER.error("Failed to extract sentences from PDF %s: %s", pdf_file, exc, exc_info=True)
        raise RuntimeError(f"Failed to extract sentences from PDF: {pdf_file}") from exc
