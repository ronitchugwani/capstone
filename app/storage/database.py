"""Database setup and ORM models for PostgreSQL persistence."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

from app.core.config import Settings


class Base(DeclarativeBase):
    """Base ORM class."""


class AnalysisRunORM(Base):
    """Persisted top-level analysis run."""

    __tablename__ = "analysis_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    company_name: Mapped[str] = mapped_column(String(255), index=True)
    report_name: Mapped[str] = mapped_column(String(255))
    analyzed_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)
    total_sentences: Mapped[int] = mapped_column(Integer)
    transparency_score: Mapped[float] = mapped_column(Float)
    coverage_score: Mapped[float] = mapped_column(Float)
    specificity_score: Mapped[float] = mapped_column(Float)
    verifiability_score: Mapped[float] = mapped_column(Float)
    greenwashing_guardrail_score: Mapped[float] = mapped_column(Float)
    greenwashing_risk: Mapped[str] = mapped_column(String(50))
    principle_distribution: Mapped[dict] = mapped_column(JSON)
    supporting_metrics: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)

    sentences: Mapped[list["SentenceAnalysisORM"]] = relationship(
        back_populates="analysis_run",
        cascade="all, delete-orphan",
    )


class SentenceAnalysisORM(Base):
    """Persisted sentence-level analysis records."""

    __tablename__ = "sentence_analyses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    run_id: Mapped[str] = mapped_column(ForeignKey("analysis_runs.id", ondelete="CASCADE"), index=True)
    sentence_id: Mapped[str] = mapped_column(String(64), index=True)
    text: Mapped[str] = mapped_column(String)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section: Mapped[str | None] = mapped_column(String(120), nullable=True)
    principle_label: Mapped[str] = mapped_column(String(255))
    confidence: Mapped[float] = mapped_column(Float)
    greenwashing_label: Mapped[str] = mapped_column(String(32))
    claim_type: Mapped[str] = mapped_column(String(32))
    hedge_terms: Mapped[list] = mapped_column(JSON)
    kpi_matches: Mapped[list] = mapped_column(JSON)
    contradiction_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    contradiction_with: Mapped[str | None] = mapped_column(String, nullable=True)
    explanation: Mapped[list] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=False), default=datetime.utcnow)

    analysis_run: Mapped[AnalysisRunORM] = relationship(back_populates="sentences")


def create_engine_and_session_factory(settings: Settings) -> tuple[Engine, sessionmaker[Session]]:
    """Create the SQLAlchemy engine and session factory."""

    engine = create_engine(settings.database_url, future=True, pool_pre_ping=True)
    return engine, sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def create_tables(engine: Engine) -> None:
    """Create all tables if they do not already exist."""

    Base.metadata.create_all(bind=engine)


def get_session(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Yield a database session for FastAPI dependencies."""

    session = session_factory()
    try:
        yield session
    finally:
        session.close()
