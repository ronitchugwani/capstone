"""PDF extraction layer supporting both digital text and OCR fallback."""

from __future__ import annotations

import re
from pathlib import Path

import pdfplumber
import pytesseract
from pdf2image import convert_from_path

from app.core.logging import get_logger
from app.domain.models import ExtractedDocument

LOGGER = get_logger(__name__)


class PDFExtractionError(RuntimeError):
    """Raised when a PDF cannot be extracted successfully."""


class PDFExtractor:
    """Extract clean text from digital and scanned PDF reports."""

    def __init__(self, tesseract_cmd: str | None = None, min_text_threshold: int = 50) -> None:
        self.min_text_threshold = min_text_threshold
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    def extract(self, pdf_path: str | Path) -> ExtractedDocument:
        """Extract text from a report and fall back to OCR for sparse pages."""

        source = Path(pdf_path)
        if not source.exists():
            raise PDFExtractionError(f"PDF file not found: {source}")

        LOGGER.info("Starting PDF extraction for %s", source)
        pages: list[str] = []
        metadata: dict[str, str | int] = {}

        try:
            with pdfplumber.open(source) as pdf:
                metadata = {
                    "page_count": len(pdf.pages),
                    "pdf_metadata": str(pdf.metadata or {}),
                }
                for page_number, page in enumerate(pdf.pages, start=1):
                    text = page.extract_text(x_tolerance=2, y_tolerance=2) or ""
                    cleaned = self._clean_page_text(text)
                    if self._needs_ocr(cleaned):
                        LOGGER.info("Falling back to OCR for page %s", page_number)
                        cleaned = self._ocr_page(source, page_number)
                    pages.append(cleaned)
        except Exception as exc:  # pragma: no cover - defensive runtime protection
            raise PDFExtractionError(f"Failed to extract PDF {source}: {exc}") from exc

        full_text = "\n".join(page for page in pages if page.strip())
        if not full_text.strip():
            raise PDFExtractionError(f"No extractable text found in {source}")

        LOGGER.info("Completed PDF extraction for %s with %s pages", source, len(pages))
        return ExtractedDocument(
            source_path=str(source),
            full_text=full_text,
            pages=pages,
            metadata=metadata,
        )

    def _ocr_page(self, pdf_path: Path, page_number: int) -> str:
        """Run OCR against a single PDF page."""

        images = convert_from_path(
            pdf_path,
            dpi=250,
            first_page=page_number,
            last_page=page_number,
        )
        if not images:
            return ""

        raw_text = pytesseract.image_to_string(images[0], lang="eng")
        return self._clean_page_text(raw_text)

    def _needs_ocr(self, text: str) -> bool:
        """Determine whether a page likely requires OCR fallback."""

        normalized = text.strip()
        alpha_count = sum(character.isalpha() for character in normalized)
        return len(normalized) < self.min_text_threshold or alpha_count < 20

    @staticmethod
    def _clean_page_text(text: str) -> str:
        """Normalize extracted page text for downstream segmentation."""

        text = text.replace("\x00", " ")
        text = re.sub(r"-\s*\n\s*", "", text)
        text = re.sub(r"\n{2,}", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"(?m)^\s*\d+\s*$", "", text)
        return text.strip()
