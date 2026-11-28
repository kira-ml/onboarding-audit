"""SQLAlchemy models for persisted evaluation runs and audit events."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"
    __table_args__ = (
        CheckConstraint(
            "status in ('queued', 'running', 'completed', 'failed')",
            name="ck_evaluation_runs_status",
        ),
        CheckConstraint(
            "capacity > 0 and capacity <= 1",
            name="ck_evaluation_runs_capacity",
        ),
        CheckConstraint(
            "observation_assumption in ('action', 'outcome', 'unknown')",
            name="ck_evaluation_runs_observation",
        ),
        CheckConstraint(
            "propensity_model in ('action', 'covariate')",
            name="ck_evaluation_runs_propensity",
        ),
        CheckConstraint(
            "reliability_boot between 1 and 2000",
            name="ck_evaluation_runs_boot",
        ),
        CheckConstraint(
            "duration_ms is null or duration_ms >= 0",
            name="ck_evaluation_runs_duration",
        ),
        CheckConstraint(
            "log_sha256 is null or length(log_sha256) = 64",
            name="ck_evaluation_runs_log_hash",
        ),
        CheckConstraint(
            "candidate_sha256 is null or length(candidate_sha256) = 64",
            name="ck_evaluation_runs_candidate_hash",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="queued", index=True
    )
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="upload")
    log_name: Mapped[str | None] = mapped_column(String(255))
    candidate_name: Mapped[str | None] = mapped_column(String(255))
    log_sha256: Mapped[str | None] = mapped_column(String(64))
    candidate_sha256: Mapped[str | None] = mapped_column(String(64))
    config_name: Mapped[str] = mapped_column(String(255), nullable=False)
    capacity: Mapped[float] = mapped_column(nullable=False)
    observation_assumption: Mapped[str] = mapped_column(
        String(32), nullable=False, default="unknown"
    )
    propensity_model: Mapped[str] = mapped_column(
        String(32), nullable=False, default="action"
    )
    reliability_boot: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    parameters: Mapped[dict | None] = mapped_column(JSON)
    n_rows: Mapped[int | None] = mapped_column(Integer)
    p0_n: Mapped[int | None] = mapped_column(Integer)
    observed_n: Mapped[int | None] = mapped_column(Integer)
    grade: Mapped[str | None] = mapped_column(String(255))
    decision: Mapped[str | None] = mapped_column(String(64))
    estimates: Mapped[dict | None] = mapped_column(JSON)
    reliability: Mapped[dict | None] = mapped_column(JSON)
    comparison: Mapped[dict | None] = mapped_column(JSON)
    result_json: Mapped[dict | None] = mapped_column(JSON)
    memo_md: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)

    events: Mapped[list[RunEvent]] = relationship(
        back_populates="run", cascade="all, delete-orphan"
    )


class RunEvent(Base):
    __tablename__ = "run_events"
    __table_args__ = (
        CheckConstraint(
            "level in ('info', 'warning', 'error')",
            name="ck_run_events_level",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("evaluation_runs.id", ondelete="CASCADE"),
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        nullable=False,
    )
    level: Mapped[str] = mapped_column(String(16), nullable=False, default="info")
    message: Mapped[str] = mapped_column(Text, nullable=False)

    run: Mapped[EvaluationRun] = relationship(back_populates="events")
