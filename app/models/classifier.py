"""ESG-BERT based principle classifier."""

from __future__ import annotations

from collections.abc import Sequence

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from app.core.logging import get_logger
from app.domain.models import ClassifiedSentence, SEBI_PRINCIPLES, SentenceChunk

LOGGER = get_logger(__name__)


class SentenceClassifier:
    """Wrap a fine-tuned ESG-BERT classifier for nine BRSR principles."""

    def __init__(
        self,
        model_dir: str,
        batch_size: int = 16,
        max_length: int = 256,
        label_map: dict[int, str] | None = None,
    ) -> None:
        self.batch_size = batch_size
        self.max_length = max_length
        self.label_map = label_map or SEBI_PRINCIPLES
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

        LOGGER.info("Loading ESG classifier from %s on %s", model_dir, self.device)
        self.tokenizer = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir)
        self.model.to(self.device)
        self.model.eval()

    def classify(self, sentences: Sequence[SentenceChunk]) -> list[ClassifiedSentence]:
        """Classify sentence chunks into nine SEBI principles."""

        if not sentences:
            return []

        results: list[ClassifiedSentence] = []
        for batch_start in range(0, len(sentences), self.batch_size):
            batch = list(sentences[batch_start : batch_start + self.batch_size])
            batch_texts = [item.text for item in batch]

            encoded = self.tokenizer(
                batch_texts,
                truncation=True,
                padding=True,
                max_length=self.max_length,
                return_tensors="pt",
            )
            encoded = {key: value.to(self.device) for key, value in encoded.items()}

            with torch.no_grad():
                logits = self.model(**encoded).logits
                probabilities = torch.softmax(logits, dim=-1).cpu()

            for item, score_vector in zip(batch, probabilities, strict=True):
                probability_values = score_vector.tolist()
                predicted_index = int(torch.argmax(score_vector).item())
                label_probabilities = {
                    self.label_map[index]: float(probability)
                    for index, probability in enumerate(probability_values)
                }
                results.append(
                    ClassifiedSentence(
                        sentence_id=item.sentence_id,
                        text=item.text,
                        page_number=item.page_number,
                        section=item.section,
                        principle_label=self.label_map[predicted_index],
                        confidence=float(score_vector[predicted_index].item()),
                        probabilities=label_probabilities,
                    )
                )

        LOGGER.info("Classified %s sentences", len(results))
        return results
