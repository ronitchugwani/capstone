"""Sentence segmentation and report-specific preprocessing utilities."""

from __future__ import annotations

import re
from hashlib import sha1

from app.core.logging import get_logger
from app.domain.models import ExtractedDocument, SentenceChunk

LOGGER = get_logger(__name__)


class BRSRSegmenter:
    """Clean extracted text and break it into sentence-level units."""

    SENTENCE_BOUNDARY_PATTERN = re.compile(
        r"(?<=[.!?])\s+(?=[A-Z0-9])|(?<=;)\s+(?=[A-Z])|\n(?=[A-Z][^\n]{5,})"
    )
    SECTION_B_PATTERN = re.compile(
        r"section\s+b|management\s+and\s+process\s+disclosures|principle[-\s]wise",
        re.IGNORECASE,
    )
    SECTION_END_PATTERN = re.compile(
        r"section\s+c|annexure|assurance|independent\s+assurance",
        re.IGNORECASE,
    )

    def prepare_sentences(self, document: ExtractedDocument) -> list[SentenceChunk]:
        """Return cleaned sentence chunks, prioritizing the substantive disclosure sections."""

        LOGGER.info("Preparing sentence chunks for %s", document.source_path)
        relevant_pages = self._filter_relevant_pages(document.pages)
        sentences: list[SentenceChunk] = []

        for page_number, page_text in relevant_pages:
            normalized = self._normalize_text(page_text)
            for sentence in self._split_into_sentences(normalized):
                cleaned = self._clean_sentence(sentence)
                if not self._is_candidate_sentence(cleaned):
                    continue

                sentence_id = sha1(f"{page_number}:{cleaned}".encode("utf-8")).hexdigest()[:16]
                sentences.append(
                    SentenceChunk(
                        sentence_id=sentence_id,
                        text=cleaned,
                        page_number=page_number,
                        section="section_b_or_principle_disclosure",
                    )
                )

        LOGGER.info("Generated %s sentence chunks", len(sentences))
        return sentences

    def _filter_relevant_pages(self, pages: list[str]) -> list[tuple[int, str]]:
        """Heuristically prioritize disclosure-heavy pages from BRSR reports."""

        if not pages:
            return []

        relevant_pages: list[tuple[int, str]] = []
        section_started = False

        for page_number, page_text in enumerate(pages, start=1):
            lowered = page_text.lower()
            if self.SECTION_B_PATTERN.search(lowered):
                section_started = True

            if section_started and self.SECTION_END_PATTERN.search(lowered):
                break

            if section_started or "principle" in lowered or "esg" in lowered:
                relevant_pages.append((page_number, page_text))

        return relevant_pages if relevant_pages else list(enumerate(pages, start=1))

    def _split_into_sentences(self, text: str) -> list[str]:
        """Split normalized report text into approximate sentence units."""

        text = re.sub(r"(?m)^[\-\u2022•]\s*", "", text)
        chunks = re.split(self.SENTENCE_BOUNDARY_PATTERN, text)
        return [chunk.strip(" -\n\t") for chunk in chunks if chunk.strip()]

    @staticmethod
    def _normalize_text(text: str) -> str:
        """Apply broad cleanup before sentence splitting."""

        text = text.replace("\r", "\n")
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{2,}", "\n", text)
        text = re.sub(r"(?i)page\s+\d+\s+of\s+\d+", "", text)
        return text.strip()

    @staticmethod
    def _clean_sentence(sentence: str) -> str:
        """Clean sentence fragments and remove table artifacts."""

        sentence = re.sub(r"\s+", " ", sentence)
        sentence = re.sub(r"\|", " ", sentence)
        sentence = re.sub(r"\s+[,;:]", lambda match: match.group(0).strip(), sentence)
        return sentence.strip()

    @staticmethod
    def _is_candidate_sentence(sentence: str) -> bool:
        """Filter out low-information fragments and table rows."""

        tokens = sentence.split()
        if len(tokens) < 5 or len(sentence) < 30:
            return False
        if sum(character.isalpha() for character in sentence) < 12:
            return False
        if re.fullmatch(r"[\d\s.,%()-]+", sentence):
            return False
        return True
