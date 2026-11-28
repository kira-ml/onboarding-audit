"""End-to-end PostgreSQL integration test for the real report pipeline."""

from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from onboarding_audit.app import api, service
from onboarding_audit.app.db import create_schema
from onboarding_audit.app.service import EvaluationService

TEST_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_URL, reason="TEST_DATABASE_URL is not configured"
)


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    engine = create_engine(TEST_URL)
    with engine.begin() as conn:
        conn.execute(
            text("truncate table run_events, evaluation_runs restart identity cascade")
        )
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    api.SESSION_FACTORY = factory
    api.SERVICE = EvaluationService(factory)
    artifacts = tmp_path_factory.mktemp("artifacts")
    api.ARTIFACT_ROOT = artifacts
    service.ARTIFACT_ROOT = artifacts
    api.init_db = lambda: create_schema(engine)
    with TestClient(api.app) as test_client:
        yield test_client
    with engine.begin() as conn:
        conn.execute(
            text("truncate table run_events, evaluation_runs restart identity cascade")
        )
    engine.dispose()


def test_demo_runs_real_pipeline_and_persists_result(client: TestClient) -> None:
    response = client.post("/api/demo")
    assert response.status_code == 200, response.text
    created = response.json()
    run_id = created["id"]
    assert created["status"] == "queued"

    detail = client.get(f"/api/runs/{run_id}")
    assert detail.status_code == 200, detail.text
    body = detail.json()
    assert body["status"] == "completed", body.get("error")
    assert body["decision"] == "prefer candidate"
    assert isinstance(body["comparison"]["difference"], float)
    assert isinstance(
        body["reliability"]["bootstrap"]["p_candidate_better_boot"], float
    )
    assert str(body["grade"]).startswith("A")
    assert body["n_rows"] == 20_000
    assert body["p0_n"] > 0
    assert body["observed_n"] > 0
    assert body["duration_ms"] is not None and body["duration_ms"] >= 0

    reliability = body["reliability"]
    assert reliability["profile"]["dimensions"]
    assert reliability["bootstrap"]["available"] is True
    assert reliability["cost_stress"]["available"] is True
    assert body["memo_md"].startswith("#") or len(body["memo_md"]) > 200
    assert (body["result_json"].get("result") or {}).get("estimates")

    memo = client.get(f"/api/runs/{run_id}/memo")
    assert memo.status_code == 200
    assert len(memo.text) > 200

    events = client.get(f"/api/runs/{run_id}/events").json()
    assert [e["message"] for e in events][-1].startswith("Evaluation completed")

    stats = client.get("/api/stats").json()
    assert stats["total"] == 1
    assert stats["by_status"]["completed"] == 1


def test_demo_files_are_hashed(client: TestClient) -> None:
    response = client.post("/api/demo")
    assert response.status_code == 200
    body = client.get(f"/api/runs/{response.json()['id']}").json()
    assert len(body["log_sha256"]) == 64
    assert len(body["candidate_sha256"]) == 64
    assert body["log_sha256"] != body["candidate_sha256"]
