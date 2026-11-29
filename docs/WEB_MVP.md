# Web MVP — PostgreSQL, FastAPI, and Streamlit

**Status:** local research MVP, verified end-to-end on 2026-11-29. Not a
production deployment, not an external validation, and not a fair-lending or
credit-decision system.

This document records the application architecture, the database contract, the
security boundary, the validation checks, and the exact verification run.

---

## 1. Architecture

```
Browser
  └─ Streamlit (127.0.0.1:8501)
       └─ HTTP ─ FastAPI (127.0.0.1:8000)
                   ├─ EvaluationService
                   │    ├─ report pipeline (onboarding_audit.report)
                   │    └─ artifacts/runs/<run_id>/
                   └─ SQLAlchemy ─ PostgreSQL (127.0.0.1:5433)
                        ├─ evaluation_runs
                        └─ run_events
```

- **Streamlit** is a thin client. It never connects to PostgreSQL directly and
  never runs the evaluation pipeline.
- **FastAPI** owns validation, orchestration, persistence, and the audit trail.
- **PostgreSQL** is the system of record for run metadata, parameters, hashes,
  decisions, reliability profiles, memos, and events.
- **Artifacts** hold uploaded inputs, the report Markdown, and the report JSON.
  They are gitignored and are not exposed through a static file server.
- **Alembic** is the only schema authority. `AUTO_CREATE_SCHEMA=false` is the
  default; normal startup verifies that the database is at the Alembic head.

Why not Streamlit-to-PostgreSQL directly? A direct connection would put
evaluation execution, validation, and database credentials inside the UI
process. The API boundary keeps the UI replaceable and gives the pipeline one
transactional entry point.

---

## 1.1 Streamlit Cloud demo

Deployed demo: **https://decision-reliability-audit.streamlit.app/** (session-only; synthetic data).


`app/streamlit_app.py` is a cloud-only entrypoint. It sets `ONBOARDING_DEMO=1`
and uses `DemoClient` instead of FastAPI. The demo runs `run_report` in-process
on `examples/case_log.csv` and `examples/case_candidate.csv`, with results kept
in `st.session_state`.

- No PostgreSQL, FastAPI, or local `.env` is required.
- Runs, uploads, memos, and events disappear when the browser session ends.
- The public demo must use synthetic data only; do not upload customer data.
- `requirements.txt` and `runtime.txt` are for Streamlit Cloud; they do not
  install the local API stack.
- The full durable stack remains `streamlit_app.py` + FastAPI + PostgreSQL.

## 2. Database contract

### 2.1 `evaluation_runs`

One row per run. Important columns:

| Column | Contract |
|---|---|
| `id` | UUID primary key |
| `created_at`, `started_at`, `finished_at` | timezone-aware timestamps |
| `duration_ms` | non-negative when present |
| `status` | `queued`, `running`, `completed`, or `failed` |
| `source` | `upload` or `demo` |
| `config_name` | whitelisted YAML filename |
| `capacity` | `(0, 1]` |
| `observation_assumption` | `action`, `outcome`, or `unknown` |
| `propensity_model` | `action` or `covariate` |
| `reliability_boot` | `1..2000` |
| `log_sha256`, `candidate_sha256` | 64 hex characters when present |
| `parameters`, `estimates`, `reliability`, `comparison`, `result_json` | JSON |
| `memo_md`, `error` | text |

Database `CHECK` constraints enforce status, capacity, assumptions, bootstrap
range, duration, and hash length. The status field is not free text.

### 2.2 `run_events`

Append-only lifecycle events: `queued`, `started`, `completed`, `failed`.
`level` is constrained to `info`, `warning`, or `error`. Events cascade on run
deletion, but the application does not expose a delete endpoint.

### 2.3 State machine

```
queued ──mark_running──> running ──complete──> completed
   │                        │
   └────────fail────────────┴────fail────────> failed
```

The repository locks the run row with `SELECT ... FOR UPDATE` and rejects invalid
transitions: a completed run cannot be restarted or overwritten by a late
failure, and a queued run cannot be completed without first being marked
running. This protects the ledger from duplicate background tasks.

### 2.4 Migrations

```
0001_initial      tables and indexes
0002_integrity    CHECK constraints
```

Run:

```powershell
alembic upgrade head
alembic check
```

`init_db()` refuses to start the API if the database is not at the Alembic head.
`AUTO_CREATE_SCHEMA=true` is an explicit local escape hatch only.

---

## 3. Upload boundary

Before a run is queued:

1. The multipart body has a content-length ceiling of twice the per-file limit
   plus 1 MB.
2. Each file is written in 1 MB chunks and aborted at `MAX_UPLOAD_MB`
   (default 200 MB).
3. The filename is reduced to its basename, spaces are replaced, and the length
   is capped. `../../evil.csv` becomes `evil.csv`.
4. Only `.csv` and `.parquet` are accepted.
5. The file is preflighted:
   - non-empty, non-duplicate column names;
   - at most `MAX_ROWS` (default 2,000,000);
   - decision log contains `application_id`, `decision_time`, `action`, `score`,
     `amount`;
   - candidate contains `application_id` plus `action` or `score`.
6. Both files are SHA-256 hashed and the hashes are stored with the run.
7. Any validation failure deletes the per-run artifact directory. No orphan run
   row and no partial upload remain.

The full report pipeline still performs schema and value validation. The
preflight is a cheap rejection layer, not a replacement for it.

---

## 4. Security boundary

| Control | Status |
|---|---|
| Dedicated PostgreSQL role (`onboarding_app`) | yes; not superuser |
| App credentials in `.env` | yes; gitignored |
| Superuser credentials in app | no |
| Optional bearer token (`API_TOKEN`) | yes; blank means local unauthenticated mode |
| CORS restricted to local Streamlit origins | yes |
| Streamlit bind | `127.0.0.1` only via `.streamlit/config.toml` |
| Security headers (`nosniff`, `DENY`, `no-referrer`, `no-store`) | yes |
| Upload size / row / extension / filename checks | yes |
| SHA-256 input provenance | yes |
| SQL injection surface | ORM and parameterized statements only |
| Authentication / tenant isolation | **not implemented** |
| Encryption at rest | **not implemented** |
| Durable job queue | **not implemented**; background task is in-process |
| Static file serving of uploads | **not implemented** |

The MVP binds to `127.0.0.1` and must not be exposed to the public internet. A
real deployment needs authentication, authorization, TLS, a secret manager, a
durable worker queue, encrypted storage, retention rules, and a reviewed data
processing agreement.

### Credential note

The local PostgreSQL superuser password was recovered and verified during
development. It is weak and appears in shell history; rotate it before using
this laptop for anything sensitive. The application does not use the superuser
account. Rotate with:

```sql
ALTER ROLE postgres PASSWORD 'a-new-strong-password';
```

Then update any unrelated local projects that still use the old password.

---

## 5. Failure handling

- A validation error returns `400`/`413`/`422` and leaves no run row.
- A pipeline exception is persisted as `failed` with the error text and an
  `error` event; the Streamlit detail page shows it.
- A failure to record the failure is logged, not silently swallowed.
- A completed run cannot be overwritten by a duplicate task.
- A run with missing inputs or artifacts is visible as failed; it is not deleted.
- API health returns a generic `503` on database failure and logs the exception.

---

## 6. API surface

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/health` | database and schema version |
| `GET` | `/api/configs` | whitelisted YAML configurations |
| `GET` | `/api/stats` | run counts and average duration |
| `GET` | `/api/runs` | recent run summaries |
| `POST` | `/api/runs` | multipart log + candidate upload |
| `POST` | `/api/demo` | committed synthetic case study |
| `GET` | `/api/runs/{id}` | full run, profile, memo, JSON |
| `GET` | `/api/runs/{id}/events` | audit trail |
| `GET` | `/api/runs/{id}/memo` | Markdown memo |
| `GET` | `/api/runs/{id}/json` | report JSON |

Interactive docs: `http://127.0.0.1:8000/docs`.

---

## 7. Runbook

Prerequisites: PostgreSQL 18, Python 3.10+, the repository dependencies, and a
database role. Create the role and database as a PostgreSQL administrator:

```sql
CREATE ROLE onboarding_app LOGIN PASSWORD 'use-a-strong-password';
CREATE DATABASE onboarding_audit OWNER onboarding_app;
CREATE DATABASE onboarding_audit_test OWNER onboarding_app;
```

Copy `.env.example` to `.env` and set `DATABASE_URL`, `TEST_DATABASE_URL`, and
optionally `API_TOKEN`. Then:

```powershell
python -m pip install -e ".[app,dev]"
alembic upgrade head
```

Terminal 1:

```powershell
$env:PYTHONPATH="src"
uvicorn onboarding_audit.app.api:app --reload --port 8000
```

Terminal 2:

```powershell
$env:PYTHONPATH="src"
streamlit run --server.address 127.0.0.1 streamlit_app.py
```

Open `http://127.0.0.1:8501` and select **Run synthetic demo**.

### Tests

```powershell
pytest -q
pytest -q tests/test_app_integration.py  # requires TEST_DATABASE_URL
pytest -q tests/test_streamlit_app.py    # requires the API on :8000
```

The Streamlit test uses `streamlit.testing.v1.AppTest`, renders every page, and
renders a completed run with charts, tabs, memo, and audit trail.

---

## 8. Verification record

Verified on 2026-11-29:

| Check | Result |
|---|---|
| `pytest -q` | **148 collected**; all pass with the API running; 1 Streamlit smoke is skipped without it |
| `tests/test_app_integration.py` | 2 passed against PostgreSQL |
| `tests/test_streamlit_app.py` | 2 passed with the API running |
| Real HTTP demo | completed in ~0.5 s; `prefer candidate`; memo 9,178 chars |
| Browser upload flow | Streamlit file upload → FastAPI → completed 20,000-row run |
| Deep link | `/?run=<uuid>` opens a completed run detail |
| Database constraints | status, capacity, assumptions, boot, duration, hashes |
| Streamlit bind | `127.0.0.1:8501` only, verified with `Get-NetTCPConnection` |
| `alembic check` | no new upgrade operations |
| `ruff check` | clean for the application and tests |

Not verified: independent reproduction, external review, load testing, concurrent
worker behavior, authentication/authorization, backup and restore, TLS, and a
real bank log/schema.

---

## 9. Known gaps and next actions

1. Replace the in-process `BackgroundTasks` worker with a durable queue and a
   separate worker process. Add idempotency keys for retried submissions.
2. Add authentication, tenant isolation, and role-based access before any
   multi-user or remote deployment.
3. Add an artifact retention policy and encrypt sensitive uploads at rest.
4. Add a real-log schema conversation and a data-processing agreement before
   touching customer data.
5. Add load and failure-injection tests: worker crash, database restart, disk
   full, duplicate task, and partial upload.
6. Keep the research claims separate from the application: the app is decision
   support, not a certification, and the BAF data licence remains
   CC BY-NC-SA 4.0 / non-commercial.
