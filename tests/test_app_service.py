"""Failure-path test for the evaluation service."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from onboarding_audit.app import service
from onboarding_audit.app.models import Base
from onboarding_audit.app.repository import RunRepository
from onboarding_audit.app.service import EvaluationService


@pytest.fixture()
def factory():
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, expire_on_commit=False)
    engine.dispose()


def test_pipeline_failure_is_persisted(factory, tmp_path, monkeypatch) -> None:
    run_id = uuid.uuid4()
    with factory() as session:
        RunRepository(session).create(
            run_id=run_id,
            config_name="case_study.yaml",
            capacity=0.05,
            observation_assumption="action",
            propensity_model="action",
            reliability_boot=2,
            log_name="case_log.csv",
            candidate_name="candidate.csv",
            log_sha256="a" * 64,
            candidate_sha256="b" * 64,
        )
    candidate = tmp_path / "candidate.csv"
    candidate.write_text("application_id,score\nNOT-IN-THE-LOG,0.5\n", encoding="utf-8")
    monkeypatch.setattr(service, "ARTIFACT_ROOT", tmp_path / "artifacts")

    with pytest.raises(ValueError):
        EvaluationService(factory).run(
            run_id,
            log_path=Path("examples/case_log.csv"),
            candidate_path=candidate,
            config_path=Path("configs/case_study.yaml"),
            capacity=0.05,
            observation_assumption="action",
            propensity_model="action",
            reliability_boot=2,
        )

    with factory() as session:
        run = RunRepository(session).get(run_id)
        assert run is not None
        assert run.status == "failed"
        assert "candidate" in (run.error or "").lower()
        events = RunRepository(session).events(run_id)
        assert events[-1].level == "error"
