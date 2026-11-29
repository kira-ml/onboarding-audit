# TODO — Onboarding Audit handoff

**Updated:** 2026-11-29
**Latest verified commit:** `f309170`
**State:** local PostgreSQL + FastAPI + Streamlit MVP works; the new app is
**deployed as a session-only Streamlit Cloud demo** at
`https://decision-reliability-audit.streamlit.app/`.

---

## 0. What is already done

- [x] Local app running at `http://127.0.0.1:8501` (Streamlit).
- [x] API at `http://127.0.0.1:8000` (FastAPI), docs at `/docs`.
- [x] PostgreSQL 18 on `localhost:5433`, schema `0002_integrity`.
- [x] Dedicated `onboarding_app` role; app does not use the superuser.
- [x] Run ledger, audit events, CHECK constraints, NaN/Infinity-safe JSON.
- [x] Upload preflight, 200 MB / 2M row limits, path sanitization, SHA-256 hashes.
- [x] Streamlit UI: overview, new evaluation, history, detail, memo, audit trail,
  system page, deep links (`/?run=<uuid>`), responsive stacking.
- [x] Browser upload flow verified in real Chrome: 20,000-row synthetic run,
  grade A, `prefer candidate`, 0.92 s.
- [x] 148 tests pass; 88/88 claim checks; 0 missing links; `ruff` clean;
  `alembic check` clean.
- [x] In-process Streamlit Cloud entrypoint (`app/streamlit_app.py`) and
  `DemoClient`; cloud AppTest passes without the API or PostgreSQL.
- [x] Generated report and memo are persisted in PostgreSQL and artifacts.

### Important distinction

The old app shown in Streamlit Cloud is **not this app**:

- old app: `delayed-label-fraud-decisioning` · `app/streamlit_app.py`
- new repo: `kira-ml/onboarding-audit`
- local entrypoint: `streamlit_app.py`

Streamlit Cloud only lists apps that were explicitly deployed there. Being logged
into Streamlit does **not** publish a `localhost` app. The new app needs a
cloud-compatible entrypoint or a full API/database deployment.

---

## P0 — Deploy a working Streamlit Cloud demo

Goal: a public app that opens from the Streamlit Cloud dashboard and runs the
synthetic case study without the laptop's PostgreSQL or FastAPI server.

Do **not** deploy BAF raw data. Use `examples/case_log.csv` and
`examples/case_candidate.csv` only.

### P0.1 Add an in-process demo client

- [x] Add `demo_mode()` to `src/onboarding_audit/app/config.py`
  (`ONBOARDING_DEMO`).
- [x] Add `DemoClient` to `src/onboarding_audit/app/client.py`.
  It must expose the same methods the UI uses:
  - `health`, `stats`, `configs`
  - `list_runs`, `get_run`, `get_events`, `get_memo`
  - `create_demo`, `create_run`
- [x] Store demo runs and events in `st.session_state` (per browser session).
- [x] For `create_demo`, call `run_report` on
  `examples/case_log.csv` + `examples/case_candidate.csv` with
  `configs/case_study.yaml`, `capacity=0.05`, `observation_assumption="action"`,
  `propensity_model="action"`, `reliability_n_boot=100`.
- [x] Convert the report JSON/memo into the same run shape returned by the API,
  including `decision`, `grade`, `reliability`, `comparison`, `memo_md`,
  hashes, timestamps, and events.
- [x] For `create_run`, save the Streamlit uploads to a temp directory, run the
  existing preflight checks, then call `run_report`; surface validation errors
  as `ApiError`.
- [x] Demo storage is session-only. Label this clearly: not durable, not
  PostgreSQL, not production.

### P0.2 Wire the UI

- [x] In `src/onboarding_audit/app/ui.py`, add `_make_client(url)` that returns
  `DemoClient()` when demo mode is on, otherwise `ApiClient(url)`.
- [x] Bypass `st.cache_data` for demo `health`/`stats`/`runs`/`configs`; keep the
  cached API path for local mode.
- [x] Replace `_runs.clear()` / `_stats.clear()` with a `_clear_caches()` helper
  that clears the cached API functions.
- [x] Hide the API URL input in demo mode; show `Cloud demo · in-process`.
- [x] In the System page, show the in-process architecture instead of claiming
  FastAPI/PostgreSQL, and hide the API docs button.
- [x] Keep the upload form and synthetic demo working.

### P0.3 Add the Cloud entrypoint and dependencies

- [x] Create `app/streamlit_app.py`:
  - add `src` to `sys.path`;
  - set `ONBOARDING_DEMO=1`;
  - import `onboarding_audit.app.ui.main` and call it.
- [x] `requirements.txt` for Streamlit Cloud: `numpy`, `pandas`, `scipy`,
  `scikit-learn`, `PyYAML`, `streamlit`, `plotly`, `requests`; no `pyarrow`.
- [x] Python 3.14 is the Cloud builder's current runtime; `runtime.txt` was
  removed and the demo uses CSV only. `pyarrow` is not in cloud requirements.
- [x] Remove `address` and `port` from `.streamlit/config.toml`; Cloud must bind
  its own port. Keep local loopback enforcement in `scripts/run_ui.ps1` and the
  README command:
  `streamlit run --server.address 127.0.0.1 streamlit_app.py`.
- [x] Add `tests/test_streamlit_cloud_demo.py` using `AppTest.from_file(
  "app/streamlit_app.py")`; click **Run demo**; assert no exception and that the
  detail tabs render. This test must not need the API or PostgreSQL.
- [x] Run the full suite; expected **148 tests** after this test is added.
- [x] Update test counts in README, `docs/RELEASE_STATUS.md`, `docs/TESTING.md`,
  `docs/WEB_MVP.md`, `CHANGELOG.md`, and `docs/WORKLOG.md`.
- [x] Commit and push.

### P0.4 Create the Cloud app

- [x] Open `https://share.streamlit.io/`.
- [x] Click **Create app**.
- [x] Repository: `kira-ml/onboarding-audit`.
- [x] Branch: `main`.
- [x] Main file path: `app/streamlit_app.py`.
- [x] App URL: `https://decision-reliability-audit.streamlit.app/`.
- [x] Deploy and watch the build logs.
- [x] Open the deployed URL and verify:
  - overview loads;
  - **Run demo** completes;
  - detail, diagnostics, memo, and audit trail render;
  - [ ] a browser upload of the two synthetic case files in the cloud demo
    (local upload is verified; cloud upload is not yet verified).
- [x] Record the final URL in README, `docs/WEB_MVP.md`, and this TODO.

If the build fails: read the Streamlit Cloud logs, pin conflicting versions in
`requirements.txt` and redeploy. Do not add local
PostgreSQL secrets to a public demo.

### P0.5 Definition of done

- [x] A public `*.streamlit.app` URL is listed under **My apps**.
- [x] It runs the synthetic demo without the laptop.
- [x] No BAF raw data, no customer data, no local `.env` secrets are deployed.
- [x] The app says "cloud demo; session-only" in the UI/documentation.

---

## P1 — Full-stack cloud deployment (optional, later)

Use only if the PostgreSQL/FastAPI architecture must be public.

- [ ] Provision hosted PostgreSQL (Neon, Supabase, RDS, or similar).
- [ ] Deploy FastAPI (Render, Railway, Fly.io, or similar) with
  `DATABASE_URL`, `API_TOKEN`, and `CORS` origins.
- [ ] Run `alembic upgrade head` against the hosted database.
- [ ] Add Streamlit Cloud secrets: `API_URL` and `API_TOKEN`.
- [ ] Set CORS to the deployed Streamlit origin only.
- [ ] Add health checks, structured logs, and a durable worker.
- [ ] Verify uploads, run history, failure paths, and a database restart.
- [ ] Do not use BAF data commercially; confirm the data-use position first.

---

## P2 — Production and security hardening

- [ ] Replace in-process `BackgroundTasks` with a durable queue and worker.
- [ ] Add idempotency keys for retried submissions.
- [ ] Add authentication, authorization, tenant isolation, and audit identity.
- [ ] Add TLS and a secret manager; remove plaintext local credentials.
- [ ] Encrypt uploads/artifacts at rest; define retention and deletion.
- [ ] Add backup/restore drills with RPO/RTO.
- [ ] Add load, duplicate-task, worker-crash, and disk-full tests.
- [ ] Add Playwright browser E2E tests.
- [ ] Add static typing (`mypy`/`pyright`) to CI.
- [ ] Rotate the recovered, weak local `postgres` superuser password. The app
  uses `onboarding_app`; changing the superuser may affect unrelated local
  projects such as `bantay_dagitab`.

---

## P3 — Research and data gates

- [ ] Root-cause why the archived BAF frame (`f5ef…`) is not reproducible from
  the same raw `Base.csv` with the current deterministic builder.
- [ ] Decide the canonical BAF frame: archived, current Kaggle rebuild, or a new
  pinned version.
- [ ] Rerun the protected/restricted ablation only on one frozen score artifact.
- [ ] Keep D20: no BAF-suite audit, no feature claim, no materiality guard until
  the source/rebuild is explained.
- [ ] Keep D21: no new release tag until the negative result, paper, and external
  review are resolved.
- [ ] Get at least one external reader, a real-log/schema conversation, legal
  counsel on CC BY-NC-SA, and owner approval of the data-use plan.
- [ ] Do not claim external validation, production readiness, or a protected
  feature effect.

---

## Verification commands

```powershell
pytest -q
ruff check .
python scripts/check_claims.py
python scripts/check_links.py
$env:PYTHONPATH="src"; alembic check
```

Current verified state: **148 passed**, **88/88** claim checks, **0 missing links**,
`ruff` clean, Alembic head `0002_integrity`. Public demo: **https://decision-reliability-audit.streamlit.app/**.

Local restart:

```powershell
.\scripts\run_api.ps1
.\scripts\run_ui.ps1
```

- UI: `http://127.0.0.1:8501`
- API: `http://127.0.0.1:8000`
- Latest demo run:
  `http://127.0.0.1:8501/?run=625fcd69-284d-42dc-9b2b-c2e6294c5a9b`

---

## Do not claim

- That the app is on Streamlit Cloud until the deployed URL is verified.
- That the local PostgreSQL/FastAPI stack is running in the Cloud demo.
- That the model or reliability profile is production-ready.
- That removing protected attributes causes or fixes the BAF result.
- That BAF may be used commercially without permission/counsel.

## First action when resuming

P0 is complete. Public demo: **https://decision-reliability-audit.streamlit.app/**. Next is the optional P1 hosted
stack or P2 hardening. Leave the old `delayed-label-fraud-decisioning` app alone
unless you deliberately replace it.
