"""Application configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    app_name: str = "BRSR Greenwashing Detection & Transparency API"
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/brsr",
        alias="DATABASE_URL",
    )
    esg_bert_model_dir: Path = Field(
        default=Path("local_models/esg-bert"),
        alias="ESG_BERT_MODEL_DIR",
    )
    nli_model_dir: Path = Field(
        default=Path("local_models/bart-large-mnli"),
        alias="NLI_MODEL_DIR",
    )
    tesseract_cmd: str | None = Field(default=None, alias="TESSERACT_CMD")
    max_sequence_length: int = Field(default=256, alias="MAX_SEQUENCE_LENGTH")
    classifier_batch_size: int = Field(default=16, alias="CLASSIFIER_BATCH_SIZE")
    contradiction_batch_size: int = Field(default=8, alias="CONTRADICTION_BATCH_SIZE")
    contradiction_threshold: float = Field(default=0.80, alias="CONTRADICTION_THRESHOLD")
    analysis_tmp_dir: Path = Field(default=Path("tmp"), alias="ANALYSIS_TMP_DIR")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        populate_by_name=True,
        extra="ignore",
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached settings instance."""

    return Settings()
