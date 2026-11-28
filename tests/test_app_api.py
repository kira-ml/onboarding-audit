"""API integration tests using an isolated in-memory database and fake worker."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from onboarding_audit.app import api
from onboarding_audit.app.models import Base
from onboarding_audit.app.repository import RunRepository


class FakeService:
    def __init__(self, factory):
        self.factory = factory

    def run(self, run_id, **kwargs):
        with self.factory() as session:
            repo = RunRepository(session)
            repo.mark_running(run_id)
            repo.complete(
                run_id,
                n_rows=3,
                p0_n=2,
                observed_n=1,
                grade="A — test",
                decision="prefer candidate",
                estimates={"dr": {"value": 0.1}},
                reliability={
                    "profile": {
                        "grade": "A — test",
                        "dimensions": {
                            "identification": {
                                "status": "strong",
                                "evidence": "test evidence",
                            }
                        },
                    }
                },
                comparison={
                    "decision": "prefer candidate",
                    "candidate_value": 0.1,
                    "incumbent_value": 0.2,
                    "difference": -0.1,
                },
                result_json={"result": {"bounds": {}}},
                memo_md="# Test memo",
            )


@pytest.fixture()
def client(monkeypatch, tmp_path) -> TestClient:
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(api, "SESSION_FACTORY", factory)
    monkeypatch.setattr(api, "SERVICE", FakeService(factory))
    monkeypatch.setattr(api, "ARTIFACT_ROOT", tmp_path / "artifacts")
    monkeypatch.setattr(api, "ensure_dirs", lambda: None)
    monkeypatch.setattr(api, "init_db", lambda: None)
    with TestClient(api.app) as test_client:
        yield test_client
    engine.dispose()


def _files() -> dict:
    log = (
        "application_id,decision_time,action,score,amount\n"
        "A1,2026-01-01T00:00:00Z,approve,0.10,100\n"
        "A2,2026-01-01T00:00:00Z,reject,0.90,200\n"
    )
    candidate = "application_id,score\nA1,0.10\nA2,0.90\n"
    return {
        "log": ("log.csv", log.encode(), "text/csv"),
        "candidate": ("candidate.csv", candidate.encode(), "text/csv"),
    }


def _form(**overrides) -> dict:
    data = {
        "config_name": "case_study.yaml",
        "capacity": "0.05",
        "observation_assumption": "action",
        "propensity_model": "action",
        "reliability_boot": "100",
    }
    data.update(overrides)
    return data


def test_demo_run_is_persisted_and_completed(client: TestClient) -> None:
    response = client.post("/api/demo")
    assert response.status_code == 200, response.text
    created = response.json()
    assert created["status"] == "queued"
    run_id = created["id"]

    detail = client.get(f"/api/runs/{run_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert body["status"] == "completed"
    assert body["decision"] == "prefer candidate"
    assert body["memo_md"] == "# Test memo"
    assert body["log_sha256"] is not None
    assert client.get(f"/api/runs/{run_id}/memo").text == "# Test memo"
    assert client.get(f"/api/runs/{run_id}/json").json()["result"]["bounds"] == {}

    events = client.get(f"/api/runs/{run_id}/events").json()
    assert [e["message"] for e in events] == [
        "Run queued",
        "Evaluation started",
        "Evaluation completed with grade A — test",
    ]
    stats = client.get("/api/stats").json()
    assert stats["total"] == 1
    assert stats["by_status"]["completed"] == 1
    assert len(client.get("/api/runs").json()) == 1


def test_upload_run_is_validated_and_persisted(client: TestClient) -> None:
    response = client.post("/api/runs", files=_files(), data=_form())
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["source"] == "upload"
    assert body["config_name"] == "case_study.yaml"
    assert body["status"] == "queued"
    detail = client.get(f"/api/runs/{body['id']}").json()
    assert detail["status"] == "completed"


def test_invalid_capacity_rejected_by_schema(client: TestClient) -> None:
    response = client.post("/api/runs", files=_files(), data=_form(capacity="0"))
    assert response.status_code == 422


def test_invalid_assumption_and_config_rejected(client: TestClient) -> None:
    bad_assumption = client.post(
        "/api/runs", files=_files(), data=_form(observation_assumption="magic")
    )
    assert bad_assumption.status_code == 400
    bad_config = client.post(
        "/api/runs", files=_files(), data=_form(config_name="../../secret.yaml")
    )
    assert bad_config.status_code == 400


def test_missing_columns_rejected_before_evaluation(client: TestClient) -> None:
    files = _files()
    files["log"] = ("log.csv", b"application_id,amount\nA1,100\n", "text/csv")
    response = client.post("/api/runs", files=files, data=_form())
    assert response.status_code == 400
    assert "missing required columns" in response.text


def test_oversized_upload_rejected(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(api, "max_upload_mb", lambda: 1)
    files = _files()
    files["log"] = ("big.csv", b"x" * (1024 * 1024 + 10), "text/csv")
    response = client.post("/api/runs", files=files, data=_form())
    assert response.status_code == 413


def test_filename_is_sanitized(client: TestClient) -> None:
    files = _files()
    files["log"] = ("../../evil.csv", files["log"][1], "text/csv")
    response = client.post("/api/runs", files=files, data=_form())
    assert response.status_code == 200, response.text
    assert response.json()["log_name"] == "evil.csv"


def test_bad_uuid_returns_validation_error(client: TestClient) -> None:
    response = client.get(f"/api/runs/{uuid.uuid4()}-not-a-uuid")
    assert response.status_code == 422


def test_security_headers_and_request_id(client: TestClient) -> None:
    response = client.get("/api/configs")
    assert response.status_code == 200
    assert response.headers["X-Request-ID"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"


def test_optional_bearer_token(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(api, "api_token", lambda: "secret")
    assert client.get("/api/stats").status_code == 401
    assert (
        client.get("/api/stats", headers={"Authorization": "Bearer wrong"}).status_code
        == 401
    )
    assert (
        client.get("/api/stats", headers={"Authorization": "Bearer secret"}).status_code
        == 200
    )
