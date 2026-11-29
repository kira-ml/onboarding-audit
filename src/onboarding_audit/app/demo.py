"""In-process demo backend for Streamlit Community Cloud.

The cloud demo deliberately does not require FastAPI or PostgreSQL. Runs live in
the browser session; this is a demo, not a durable ledger.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import streamlit as st

from ..report import run_report
from .client import ApiError
from .config import ROOT, config_path, max_rows, max_upload_mb
from .validation import preflight_candidate, preflight_log


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime) -> str:
    return value.isoformat()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _safe_name(name: str, fallback: str) -> str:
    base = Path(name or fallback).name
    return base.replace(" ", "_")[:120] or fallback


class DemoClient:
    """A small, session-scoped implementation of the API surface used by the UI."""

    def _runs(self) -> dict[str, dict[str, Any]]:
        return st.session_state.setdefault("oa_demo_runs", {})

    def _events(self) -> dict[str, list[dict[str, Any]]]:
        return st.session_state.setdefault("oa_demo_events", {})

    def health(self) -> dict[str, Any]:
        return {
            "status": "ok",
            "database": "session",
            "schema": True,
            "schema_version": "cloud-demo",
        }

    def stats(self) -> dict[str, Any]:
        runs = list(self._runs().values())
        durations = [r["duration_ms"] for r in runs if r.get("duration_ms") is not None]
        created = [r["created_at"] for r in runs if r.get("created_at")]
        return {
            "total": len(runs),
            "by_status": dict(Counter(r.get("status", "unknown") for r in runs)),
            "avg_duration_ms": sum(durations) / len(durations) if durations else None,
            "last_run_at": max(created) if created else None,
        }

    def configs(self) -> list[str]:
        return ["case_study.yaml"]

    def list_runs(self, limit: int = 50) -> list[dict[str, Any]]:
        runs = sorted(
            self._runs().values(),
            key=lambda run: run.get("created_at", ""),
            reverse=True,
        )
        return [self._summary(run) for run in runs[: max(1, limit)]]

    def get_run(self, run_id: str) -> dict[str, Any]:
        run = self._runs().get(run_id)
        if run is None:
            raise ApiError("404: run not found", 404)
        return dict(run)

    def get_events(self, run_id: str) -> list[dict[str, Any]]:
        if run_id not in self._runs():
            raise ApiError("404: run not found", 404)
        return list(self._events().get(run_id, []))

    def get_memo(self, run_id: str) -> str:
        run = self.get_run(run_id)
        if not run.get("memo_md"):
            raise ApiError("404: memo not available", 404)
        return run["memo_md"]

    def create_demo(self) -> dict[str, Any]:
        return self._execute(
            source="demo",
            log_path=ROOT / "examples" / "case_log.csv",
            candidate_path=ROOT / "examples" / "case_candidate.csv",
            config_name="case_study.yaml",
            capacity=0.05,
            observation_assumption="action",
            propensity_model="action",
            reliability_boot=100,
        )

    def create_run(
        self,
        *,
        log,
        candidate,
        config_name: str,
        capacity: float,
        observation_assumption: str,
        propensity_model: str,
        reliability_boot: int,
    ) -> dict[str, Any]:
        if not 0.0 < capacity <= 1.0:
            raise ApiError("capacity must be in (0, 1]")
        if observation_assumption not in {"action", "outcome", "unknown"}:
            raise ApiError("invalid observation_assumption")
        if propensity_model not in {"action", "covariate"}:
            raise ApiError("invalid propensity_model")
        if not 1 <= reliability_boot <= 2000:
            raise ApiError("reliability_boot must be between 1 and 2000")
        try:
            config_path(config_name)
        except ValueError as exc:
            raise ApiError(str(exc)) from exc

        upload_dir = Path(tempfile.mkdtemp(prefix="oa_cloud_inputs_"))
        log_name = _safe_name(log.name, "log.csv")
        candidate_name = _safe_name(candidate.name, "candidate.csv")
        log_path = upload_dir / f"log_{log_name}"
        candidate_path = upload_dir / f"candidate_{candidate_name}"
        for upload, target in ((log, log_path), (candidate, candidate_path)):
            suffix = target.suffix.lower()
            if suffix not in {".csv", ".parquet"}:
                raise ApiError("only .csv or .parquet files are supported")
            data = upload.getvalue() if hasattr(upload, "getvalue") else upload.read()
            if len(data) > max_upload_mb() * 1024 * 1024:
                raise ApiError(f"{target.name} exceeds the upload limit")
            target.write_bytes(data)

        try:
            preflight_log(
                log_path, max_rows=max_rows(), max_bytes=max_upload_mb() * 1024 * 1024
            )
            preflight_candidate(
                candidate_path,
                max_rows=max_rows(),
                max_bytes=max_upload_mb() * 1024 * 1024,
            )
        except ValueError as exc:
            raise ApiError(str(exc)) from exc

        return self._execute(
            source="upload",
            log_path=log_path,
            candidate_path=candidate_path,
            config_name=config_name,
            capacity=capacity,
            observation_assumption=observation_assumption,
            propensity_model=propensity_model,
            reliability_boot=reliability_boot,
        )

    def _summary(self, run: dict[str, Any]) -> dict[str, Any]:
        keys = (
            "id",
            "created_at",
            "started_at",
            "finished_at",
            "duration_ms",
            "status",
            "source",
            "log_name",
            "candidate_name",
            "config_name",
            "capacity",
            "observation_assumption",
            "propensity_model",
            "reliability_boot",
            "n_rows",
            "p0_n",
            "observed_n",
            "grade",
            "decision",
            "error",
        )
        return {key: run.get(key) for key in keys}

    def _execute(
        self,
        *,
        source: str,
        log_path: Path,
        candidate_path: Path,
        config_name: str,
        capacity: float,
        observation_assumption: str,
        propensity_model: str,
        reliability_boot: int,
    ) -> dict[str, Any]:
        run_id = str(uuid.uuid4())
        created = _now()
        run: dict[str, Any] = {
            "id": run_id,
            "created_at": _iso(created),
            "started_at": None,
            "finished_at": None,
            "duration_ms": None,
            "status": "queued",
            "source": source,
            "log_name": log_path.name,
            "candidate_name": candidate_path.name,
            "config_name": config_name,
            "capacity": capacity,
            "observation_assumption": observation_assumption,
            "propensity_model": propensity_model,
            "reliability_boot": reliability_boot,
            "n_rows": None,
            "p0_n": None,
            "observed_n": None,
            "grade": None,
            "decision": None,
            "error": None,
            "log_sha256": _sha256(log_path),
            "candidate_sha256": _sha256(candidate_path),
            "parameters": {
                "capacity": capacity,
                "observation_assumption": observation_assumption,
                "propensity_model": propensity_model,
                "reliability_boot": reliability_boot,
                "config": config_name,
            },
            "estimates": {},
            "reliability": {},
            "comparison": {},
            "result_json": {},
            "memo_md": "",
        }
        events = self._events().setdefault(run_id, [])
        events.append(
            {"created_at": _iso(created), "level": "info", "message": "Run queued"}
        )
        runs = self._runs()
        runs[run_id] = run

        started = _now()
        run["status"] = "running"
        run["started_at"] = _iso(started)
        events.append(
            {
                "created_at": _iso(started),
                "level": "info",
                "message": "Evaluation started",
            }
        )

        out_dir = Path(tempfile.mkdtemp(prefix="oa_cloud_run_"))
        started_clock = time.perf_counter()
        try:
            result = run_report(
                log_path,
                candidate_path,
                config_path(config_name),
                out_dir,
                capacity=capacity,
                observation_assumption=observation_assumption,
                propensity_model=propensity_model,
                reliability_n_boot=reliability_boot,
            )
            payload = json.loads(Path(result.report_path).read_text(encoding="utf-8"))
            result_json = payload.get("result", payload)
            diagnostics = result_json.get("diagnostics", {})
            reliability = diagnostics.get("reliability", {})
            profile = reliability.get("profile", {})
            comparison = result_json.get("comparison", {}) or {}
            memo = Path(result.memo_path).read_text(encoding="utf-8")
            finished = _now()
            run.update(
                {
                    "status": "completed",
                    "finished_at": _iso(finished),
                    "duration_ms": int((time.perf_counter() - started_clock) * 1000),
                    "n_rows": int(result.n),
                    "p0_n": int(result.p0_n),
                    "observed_n": int(result.observed_n),
                    "grade": str(profile.get("grade", "not available")),
                    "decision": str(comparison.get("decision", "not identified")),
                    "estimates": result_json.get("estimates", {}),
                    "reliability": reliability,
                    "comparison": comparison,
                    "result_json": payload,
                    "memo_md": memo,
                }
            )
            events.append(
                {
                    "created_at": _iso(finished),
                    "level": "info",
                    "message": f"Evaluation completed with grade {run['grade']}",
                }
            )
        except Exception as exc:  # noqa: BLE001
            finished = _now()
            run.update(
                {
                    "status": "failed",
                    "finished_at": _iso(finished),
                    "duration_ms": int((time.perf_counter() - started_clock) * 1000),
                    "error": str(exc)[:8000],
                }
            )
            events.append(
                {
                    "created_at": _iso(finished),
                    "level": "error",
                    "message": str(exc)[:8000],
                }
            )
        return dict(run)
