"""Persistence operations for evaluation runs."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from .models import EvaluationRun, RunEvent


def _uuid(value: str | uuid.UUID) -> uuid.UUID:
    return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def summary(run: EvaluationRun) -> dict[str, Any]:
    return {
        "id": str(run.id),
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        "duration_ms": run.duration_ms,
        "status": run.status,
        "source": run.source,
        "log_name": run.log_name,
        "candidate_name": run.candidate_name,
        "config_name": run.config_name,
        "capacity": run.capacity,
        "observation_assumption": run.observation_assumption,
        "propensity_model": run.propensity_model,
        "reliability_boot": run.reliability_boot,
        "n_rows": run.n_rows,
        "p0_n": run.p0_n,
        "observed_n": run.observed_n,
        "grade": run.grade,
        "decision": run.decision,
        "error": run.error,
    }


def detail(run: EvaluationRun) -> dict[str, Any]:
    out = summary(run)
    out.update(
        {
            "log_sha256": run.log_sha256,
            "candidate_sha256": run.candidate_sha256,
            "parameters": run.parameters,
            "estimates": run.estimates,
            "reliability": run.reliability,
            "comparison": run.comparison,
            "result_json": run.result_json,
            "memo_md": run.memo_md,
        }
    )
    return out


class RunRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(
        self,
        *,
        config_name: str,
        capacity: float,
        observation_assumption: str,
        propensity_model: str,
        reliability_boot: int,
        source: str = "upload",
        run_id: uuid.UUID | None = None,
        log_name: str | None = None,
        candidate_name: str | None = None,
        log_sha256: str | None = None,
        candidate_sha256: str | None = None,
        parameters: dict | None = None,
    ) -> EvaluationRun:
        run = EvaluationRun(
            id=run_id or uuid.uuid4(),
            config_name=config_name,
            capacity=capacity,
            observation_assumption=observation_assumption,
            propensity_model=propensity_model,
            reliability_boot=reliability_boot,
            source=source,
            log_name=log_name,
            candidate_name=candidate_name,
            log_sha256=log_sha256,
            candidate_sha256=candidate_sha256,
            parameters=parameters or {},
            status="queued",
        )
        self.session.add(run)
        self.session.add(RunEvent(run_id=run.id, level="info", message="Run queued"))
        self.session.commit()
        self.session.refresh(run)
        return run

    def get(self, run_id: str | uuid.UUID) -> EvaluationRun | None:
        return self.session.get(EvaluationRun, _uuid(run_id))

    def _locked(self, run_id: str | uuid.UUID) -> EvaluationRun | None:
        stmt = (
            select(EvaluationRun)
            .where(EvaluationRun.id == _uuid(run_id))
            .with_for_update()
        )
        return self.session.scalars(stmt).one_or_none()

    def list(self, limit: int = 50) -> list[EvaluationRun]:
        stmt = (
            select(EvaluationRun).order_by(desc(EvaluationRun.created_at)).limit(limit)
        )
        return list(self.session.scalars(stmt))

    def mark_running(
        self, run_id: str | uuid.UUID, message: str = "Evaluation started"
    ) -> None:
        run = self._locked(run_id)
        if run is None:
            raise KeyError(f"run {run_id} not found")
        if run.status != "queued":
            raise ValueError(f"cannot start a run in status {run.status!r}")
        run.status = "running"
        run.started_at = _utcnow()
        run.error = None
        self.session.add(RunEvent(run_id=run.id, level="info", message=message))
        self.session.commit()

    def complete(
        self,
        run_id: str | uuid.UUID,
        *,
        n_rows: int,
        p0_n: int,
        observed_n: int,
        grade: str,
        decision: str,
        estimates: dict,
        reliability: dict,
        comparison: dict,
        result_json: dict,
        memo_md: str,
    ) -> None:
        run = self._locked(run_id)
        if run is None:
            raise KeyError(f"run {run_id} not found")
        if run.status != "running":
            raise ValueError(f"cannot complete a run in status {run.status!r}")
        finished = _utcnow()
        run.status = "completed"
        run.n_rows = n_rows
        run.p0_n = p0_n
        run.observed_n = observed_n
        run.grade = grade
        run.decision = decision
        run.estimates = estimates
        run.reliability = reliability
        run.comparison = comparison
        run.result_json = result_json
        run.memo_md = memo_md
        run.finished_at = finished
        started = _as_utc(run.started_at)
        if started:
            run.duration_ms = int((finished - started).total_seconds() * 1000)
        run.error = None
        self.session.add(
            RunEvent(
                run_id=run.id,
                level="info",
                message=f"Evaluation completed with grade {grade}",
            )
        )
        self.session.commit()

    def fail(self, run_id: str | uuid.UUID, error: str) -> None:
        run = self._locked(run_id)
        if run is None:
            return
        if run.status == "completed":
            raise ValueError("cannot fail a completed run")
        if run.status == "failed":
            return
        finished = _utcnow()
        run.status = "failed"
        run.finished_at = finished
        started = _as_utc(run.started_at)
        if started:
            run.duration_ms = int((finished - started).total_seconds() * 1000)
        run.error = error[:8000]
        self.session.add(RunEvent(run_id=run.id, level="error", message=error[:8000]))
        self.session.commit()

    def events(self, run_id: str | uuid.UUID) -> list[RunEvent]:
        stmt = (
            select(RunEvent)
            .where(RunEvent.run_id == _uuid(run_id))
            .order_by(RunEvent.created_at, RunEvent.id)
        )
        return list(self.session.scalars(stmt))
