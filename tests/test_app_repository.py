"""Unit tests for the application repository and database constraints."""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from onboarding_audit.app.models import Base, EvaluationRun
from onboarding_audit.app.repository import RunRepository, detail, summary


@pytest.fixture()
def session() -> Session:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as db:
        yield db
    engine.dispose()


def _create(repo: RunRepository, **overrides) -> EvaluationRun:
    params = {
        "config_name": "case_study.yaml",
        "capacity": 0.05,
        "observation_assumption": "action",
        "propensity_model": "action",
        "reliability_boot": 100,
        "log_name": "log.csv",
        "candidate_name": "candidate.csv",
        "log_sha256": "a" * 64,
        "candidate_sha256": "b" * 64,
        "parameters": {"config": "case_study.yaml"},
    }
    params.update(overrides)
    return repo.create(**params)


def _finish(repo: RunRepository, run_id) -> None:
    repo.complete(
        run_id,
        n_rows=1,
        p0_n=1,
        observed_n=1,
        grade="A — test",
        decision="prefer candidate",
        estimates={},
        reliability={},
        comparison={},
        result_json={},
        memo_md="# Memo",
    )


def test_create_queues_run_and_event(session: Session) -> None:
    repo = RunRepository(session)
    run = _create(repo)
    assert run.status == "queued"
    assert run.id is not None
    assert summary(run)["id"] == str(run.id)
    events = repo.events(run.id)
    assert [e.message for e in events] == ["Run queued"]
    assert events[0].level == "info"


def test_lifecycle_records_duration_and_events(session: Session) -> None:
    repo = RunRepository(session)
    run = _create(repo)
    repo.mark_running(run.id)
    repo.complete(
        run.id,
        n_rows=100,
        p0_n=80,
        observed_n=40,
        grade="A — decision-grade",
        decision="prefer candidate",
        estimates={"dr": {"value": 1.0}},
        reliability={"profile": {"grade": "A — decision-grade"}},
        comparison={"decision": "prefer candidate"},
        result_json={"result": {"n": 100}},
        memo_md="# Memo",
    )
    updated = repo.get(run.id)
    assert updated is not None
    assert updated.status == "completed"
    assert updated.started_at is not None
    assert updated.finished_at is not None
    assert updated.duration_ms is not None and updated.duration_ms >= 0
    assert updated.n_rows == 100
    assert detail(updated)["memo_md"] == "# Memo"
    assert [e.message for e in repo.events(run.id)][-1].startswith(
        "Evaluation completed"
    )


def test_failure_is_visible(session: Session) -> None:
    repo = RunRepository(session)
    run = _create(repo)
    repo.mark_running(run.id)
    repo.fail(run.id, "ValueError: missing label_time")
    updated = repo.get(run.id)
    assert updated is not None
    assert updated.status == "failed"
    assert "missing label_time" in (updated.error or "")
    events = repo.events(run.id)
    assert events[-1].level == "error"


def test_list_returns_newest_first(session: Session) -> None:
    repo = RunRepository(session)
    first = _create(repo)
    second = _create(repo)
    listed = repo.list()
    assert [r.id for r in listed[:2]] == [second.id, first.id]


def test_capacity_constraint_rejects_invalid_value(session: Session) -> None:
    repo = RunRepository(session)
    with pytest.raises(IntegrityError):
        _create(repo, capacity=0.0)
    session.rollback()


def test_hash_constraint_rejects_wrong_length(session: Session) -> None:
    repo = RunRepository(session)
    with pytest.raises(IntegrityError):
        _create(repo, log_sha256="short")
    session.rollback()


def test_event_level_constraint(session: Session) -> None:
    repo = RunRepository(session)
    run = _create(repo)
    from onboarding_audit.app.models import RunEvent

    session.add(RunEvent(run_id=run.id, level="fatal", message="bad level"))
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()


def test_missing_run_raises_key_error(session: Session) -> None:
    repo = RunRepository(session)
    with pytest.raises(KeyError):
        repo.mark_running(uuid.uuid4())


def test_complete_requires_running_state(session: Session) -> None:
    repo = RunRepository(session)
    run = _create(repo)
    with pytest.raises(ValueError):
        _finish(repo, run.id)
    session.rollback()


def test_completed_run_cannot_be_restarted_or_failed(session: Session) -> None:
    repo = RunRepository(session)
    run = _create(repo)
    repo.mark_running(run.id)
    _finish(repo, run.id)
    with pytest.raises(ValueError):
        repo.mark_running(run.id)
    session.rollback()
    with pytest.raises(ValueError):
        repo.fail(run.id, "late failure")
    session.rollback()
