"""FastAPI backend for the onboarding-audit web MVP."""

from __future__ import annotations

import hashlib
import hmac
import logging
import shutil
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import (
    BackgroundTasks,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError

from .config import (
    ARTIFACT_ROOT,
    ROOT,
    allowed_configs,
    api_token,
    config_path,
    ensure_dirs,
    max_rows,
    max_upload_mb,
)
from .db import get_engine, get_session_factory, init_db
from .models import EvaluationRun
from .repository import RunRepository, detail, summary
from .service import EvaluationService
from .validation import preflight_candidate, preflight_log

logger = logging.getLogger(__name__)

SESSION_FACTORY = get_session_factory()
SERVICE = EvaluationService(SESSION_FACTORY)


@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_dirs()
    init_db()
    yield


app = FastAPI(
    title="Onboarding Audit API",
    version="0.1.0",
    description="Evaluation runs, decision-reliability profiles, and audit history.",
    lifespan=lifespan,
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id(request: Request, call_next):
    rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


@app.middleware("http")
async def security_boundary(request: Request, call_next):
    path = request.url.path
    token = api_token()
    if (
        token
        and request.method != "OPTIONS"
        and path.startswith("/api")
        and not hmac.compare_digest(
            request.headers.get("authorization", ""), f"Bearer {token}"
        )
    ):
        return JSONResponse({"detail": "unauthorized"}, status_code=401)

    if path == "/api/runs" and request.method == "POST":
        raw_length = request.headers.get("content-length")
        if raw_length:
            try:
                length = int(raw_length)
            except ValueError:
                length = 0
            limit = max_upload_mb() * 2 * 1024 * 1024 + 1024 * 1024
            if length > limit:
                return JSONResponse(
                    {"detail": "request body exceeds the configured upload limit"},
                    status_code=413,
                )

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    if path.startswith("/api"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


def _safe_name(name: str, fallback: str) -> str:
    base = Path(name or fallback).name
    return base.replace(" ", "_")[:120] or fallback


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _save_upload(upload: UploadFile, target: Path) -> None:
    suffix = target.suffix.lower()
    if suffix not in {".csv", ".parquet"}:
        raise HTTPException(400, "only .csv or .parquet files are supported")
    limit = max_upload_mb() * 1024 * 1024
    target.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    try:
        with target.open("wb") as out:
            while chunk := upload.file.read(1 << 20):
                total += len(chunk)
                if total > limit:
                    raise HTTPException(
                        413, f"{upload.filename} exceeds the {max_upload_mb()} MB limit"
                    )
                out.write(chunk)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    if total == 0:
        target.unlink(missing_ok=True)
        raise HTTPException(400, f"{upload.filename} is empty")


def _run_record(run_id: uuid.UUID):
    with SESSION_FACTORY() as session:
        run = RunRepository(session).get(run_id)
        if run is None:
            raise HTTPException(404, "run not found")
        return run


def _run_detail(run_id: uuid.UUID) -> dict:
    return detail(_run_record(run_id))


def _preflight(log_path: Path, candidate_path: Path) -> None:
    limit = max_upload_mb() * 1024 * 1024
    try:
        preflight_log(log_path, max_rows=max_rows(), max_bytes=limit)
        preflight_candidate(candidate_path, max_rows=max_rows(), max_bytes=limit)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/")
def root():
    return {"service": "onboarding-audit", "docs": "/docs", "health": "/health"}


@app.get("/health")
def health():
    try:
        with get_engine().connect() as conn:
            conn.execute(text("select 1"))
            schema = bool(
                conn.execute(
                    text("select to_regclass('public.evaluation_runs') is not null")
                ).scalar_one()
            )
            schema_version = None
            if schema:
                try:
                    schema_version = conn.execute(
                        text("select version_num from alembic_version")
                    ).scalar_one_or_none()
                except SQLAlchemyError:
                    schema_version = None
    except SQLAlchemyError:
        logger.exception("health check failed")
        raise HTTPException(503, "database unavailable") from None
    return {
        "status": "ok",
        "database": "ok",
        "schema": schema,
        "schema_version": schema_version,
    }


@app.get("/api/configs")
def configs():
    return {"configs": allowed_configs()}


@app.get("/api/stats")
def stats():
    with SESSION_FACTORY() as session:
        total = session.scalar(select(func.count()).select_from(EvaluationRun)) or 0
        by_status = {
            status: count
            for status, count in session.execute(
                select(EvaluationRun.status, func.count()).group_by(
                    EvaluationRun.status
                )
            )
        }
        avg_duration = session.scalar(select(func.avg(EvaluationRun.duration_ms)))
        last = session.scalar(select(func.max(EvaluationRun.created_at)))
    return {
        "total": total,
        "by_status": by_status,
        "avg_duration_ms": float(avg_duration) if avg_duration is not None else None,
        "last_run_at": last.isoformat() if last else None,
    }


@app.get("/api/runs")
def list_runs(limit: int = Query(50, ge=1, le=200)):
    with SESSION_FACTORY() as session:
        return [summary(r) for r in RunRepository(session).list(limit)]


@app.get("/api/runs/{run_id}")
def get_run(run_id: uuid.UUID):
    return _run_detail(run_id)


@app.get("/api/runs/{run_id}/events")
def get_events(run_id: uuid.UUID):
    with SESSION_FACTORY() as session:
        repo = RunRepository(session)
        if repo.get(run_id) is None:
            raise HTTPException(404, "run not found")
        return [
            {
                "created_at": e.created_at.isoformat() if e.created_at else None,
                "level": e.level,
                "message": e.message,
            }
            for e in repo.events(run_id)
        ]


@app.get("/api/runs/{run_id}/memo", response_class=PlainTextResponse)
def get_memo(run_id: uuid.UUID):
    run = _run_record(run_id)
    if not run.memo_md:
        raise HTTPException(404, "memo not available")
    return run.memo_md


@app.get("/api/runs/{run_id}/json")
def get_json(run_id: uuid.UUID):
    run = _run_record(run_id)
    if not run.result_json:
        raise HTTPException(404, "result not available")
    return JSONResponse(run.result_json)


@app.post("/api/runs")
async def create_run(
    background: BackgroundTasks,
    log: UploadFile = File(...),  # noqa: B008
    candidate: UploadFile = File(...),  # noqa: B008
    config_name: str = Form("case_study.yaml"),
    capacity: float = Form(0.05, gt=0, le=1),
    observation_assumption: str = Form("action"),
    propensity_model: str = Form("action"),
    reliability_boot: int = Form(100, ge=1, le=2000),
):
    if observation_assumption not in {"action", "outcome", "unknown"}:
        raise HTTPException(400, "invalid observation_assumption")
    if propensity_model not in {"action", "covariate"}:
        raise HTTPException(400, "invalid propensity_model")
    try:
        cfg = config_path(config_name)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    run_id = uuid.uuid4()
    run_root = ARTIFACT_ROOT / "runs" / str(run_id)
    run_dir = run_root / "inputs"
    log_name = _safe_name(log.filename or "log.csv", "log.csv")
    candidate_name = _safe_name(candidate.filename or "candidate.csv", "candidate.csv")
    log_path = run_dir / f"log_{log_name}"
    candidate_path = run_dir / f"candidate_{candidate_name}"
    try:
        _save_upload(log, log_path)
        _save_upload(candidate, candidate_path)
        _preflight(log_path, candidate_path)
        with SESSION_FACTORY() as session:
            RunRepository(session).create(
                run_id=run_id,
                config_name=cfg.name,
                capacity=capacity,
                observation_assumption=observation_assumption,
                propensity_model=propensity_model,
                reliability_boot=reliability_boot,
                source="upload",
                log_name=log_name,
                candidate_name=candidate_name,
                log_sha256=_sha256(log_path),
                candidate_sha256=_sha256(candidate_path),
                parameters={
                    "capacity": capacity,
                    "observation_assumption": observation_assumption,
                    "propensity_model": propensity_model,
                    "reliability_boot": reliability_boot,
                    "config": cfg.name,
                },
            )
    except Exception:
        shutil.rmtree(run_root, ignore_errors=True)
        raise

    background.add_task(
        SERVICE.run,
        run_id,
        log_path=log_path,
        candidate_path=candidate_path,
        config_path=cfg,
        capacity=capacity,
        observation_assumption=observation_assumption,
        propensity_model=propensity_model,
        reliability_boot=reliability_boot,
    )
    return _run_detail(run_id)


@app.post("/api/demo")
def create_demo(background: BackgroundTasks):
    """Queue the committed synthetic case study."""
    run_id = uuid.uuid4()
    run_root = ARTIFACT_ROOT / "runs" / str(run_id)
    run_dir = run_root / "inputs"
    log_path = run_dir / "log_case_log.csv"
    candidate_path = run_dir / "candidate_case_candidate.csv"
    try:
        run_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "examples" / "case_log.csv", log_path)
        shutil.copyfile(ROOT / "examples" / "case_candidate.csv", candidate_path)
        _preflight(log_path, candidate_path)
        cfg = config_path("case_study.yaml")
        with SESSION_FACTORY() as session:
            RunRepository(session).create(
                run_id=run_id,
                config_name=cfg.name,
                capacity=0.05,
                observation_assumption="action",
                propensity_model="action",
                reliability_boot=100,
                source="demo",
                log_name=log_path.name,
                candidate_name=candidate_path.name,
                log_sha256=_sha256(log_path),
                candidate_sha256=_sha256(candidate_path),
                parameters={
                    "capacity": 0.05,
                    "observation_assumption": "action",
                    "propensity_model": "action",
                    "reliability_boot": 100,
                    "config": cfg.name,
                },
            )
    except Exception:
        shutil.rmtree(run_root, ignore_errors=True)
        raise

    background.add_task(
        SERVICE.run,
        run_id,
        log_path=log_path,
        candidate_path=candidate_path,
        config_path=cfg,
        capacity=0.05,
        observation_assumption="action",
        propensity_model="action",
        reliability_boot=100,
    )
    return _run_detail(run_id)
