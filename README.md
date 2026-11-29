<div align="center">

# Onboarding Audit

**Reliable decisions or confident errors? Account-opening fraud policy evaluation under selective and delayed labels.**

[![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![CI](https://github.com/kira-ml/onboarding-audit/actions/workflows/ci.yml/badge.svg)](https://github.com/kira-ml/onboarding-audit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f?style=flat-square)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-148%20passed-2ea44f?style=flat-square)](tests/)
[![Version](https://img.shields.io/badge/version-1.1.0-6f42c1?style=flat-square)](CHANGELOG.md)
[![Status](https://img.shields.io/badge/status-review%20release-f59e0b?style=flat-square)](docs/ROADMAP.md)

*A decision-reliability layer for the question every onboarding team asks:*
**if we change the policy, will it catch more fraud without rejecting more good customers — and is the decision stable enough to trust?**

**Specialization: Decision Reliability for Financial ML.** The point estimate is
not the product. The report returns a **Decision Reliability Profile** covering
identification, bootstrap decision stability, model calibration, cost stress,
full-policy fragility, and operational readiness, with an explicit A–D grade.

[The problem](#the-problem) · [Headline results](#headline-results) · [Quickstart](#quickstart) · [Research design](#research-design) · [Documentation](#documentation) · [Roadmap](#roadmap)

</div>

---

> **Status:** `v1.1.0` Decision Reliability pre-release. **148 tests pass.** The
> documentation is research-ready; the revised IEEEtran draft is in
> [`paper/main.pdf`](paper/main.pdf). This is a simulation on public
> synthetic data — **not** a production system, **not** a Philippine bank
> deployment, and **not** a causal claim. **“Audit-ready” means the memo exposes
> its evidence and assumptions; it is not an audit opinion or a compliance
> certification.**
>
> **Public-release gate:** the two external readers required by the V1
> definition of done are still open. `v1.1.0` is a pre-release **by owner
> decision**; the gate is not met, so this is not an externally validated
> release. See [`docs/RELEASE_STATUS.md`](docs/RELEASE_STATUS.md).
>
> **v1.1.0 Decision Reliability pre-release:** makes the Decision Reliability
> Profile the product spine. `validate` reports reliability readiness; `report`
> returns an A–D grade in the memo and JSON; `pilot --reliability-boot` records
> per-replication grades. The 60-replication audit released only 2/60 A/B
> directional decisions, both P0-correct, with **no false certification observed** (0/2; 95% upper bound 78%); **9 of
> 11 directional decisions were withheld (82%)**. The paper is refocused on decision reliability and
> remains 6 body pages plus references. See
> [`docs/RELEASE_NOTES_v1.1.0.md`](docs/RELEASE_NOTES_v1.1.0.md),
> [`docs/RELIABILITY.md`](docs/RELIABILITY.md), and
> [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md).
>
> **Source/rebuild control (2026-11-29):** the archived Kaggle frame released
> **15/15 A/B decisions correct**, but it is **not reproducible** with the
> current deterministic builder. Rebuilding the protected scores from the same
> raw file released **14/14 wrong**; removing protected attributes released
> **13/13 wrong**. The feature effect is not identified; source and score
> rebuild are first-order reliability variables. Do not treat A/B as validated.
> See [`docs/RESTRICTED_FEATURE_AUDIT.md`](docs/RESTRICTED_FEATURE_AUDIT.md).

## Why this exists

Every bank and e-wallet makes the same decision: **approve, review, or reject** a
new account. The current policy decides which applications get a fast manual
review and which are approved and only sometimes labeled later. Rejected
applicants are never observed. The data used to test a new policy is therefore
selected by the old policy.

A normal backtest on the labeled data answers a different question. In this
project's simulation, it **overstated cost by 112–278%** in the main scenario
and ranked the better model **below** the incumbent — the naive evaluation would
reject the better policy. A 12-cell observation-rate sweep shows the maximum
bias across policies is **7.8–538.5%** and exceeds 5% in **every** cell; the
incumbent's own bias is **1.5–218%**, above 5% in 11/12 cells. The direction is
robust; the magnitude is conditional.

The ranking is also **cost-dependent**. At the highest false-reject cost
(`frej_050`), the naive rule ranked the true best policy first in **100%** of
replications while DR ranked it first in **58%**, even though the naive point
estimate was still biased by 163–291%. The point estimate and the ranking are
different objects; the tool reports both.

This repository builds the missing measurement layer: a decision-log schema,
selection- and delay-aware estimators, a capacity-constrained review model, a
defensible audit design, and an audit-ready policy-change memo. It is tested
on the public **BAF account-opening benchmark** with known ground truth.

## The problem in one picture

```mermaid
flowchart TD
    A["New application"] --> B{"Incumbent policy"}
    B -->|"Approve"| C["Late / incomplete label"]
    B -->|"Review"| D["Fast label"]
    B -->|"Reject"| E["No outcome"]
    C --> F["Selected, delayed sample"]
    D --> F
    F --> G["Naive backtest<br/>biased"]
    F --> H["IPW / DR / audit-only<br/>P0 policy value"]
    E --> I["Reject margin<br/>not identified"]
    I --> J["Partial-identification bounds"]
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#7f1d1d;
    classDef good fill:#dcfce7,stroke:#16a34a,color:#14532d;
    class E,I bad;
    class H,J good;
```

**Green:** the project's output — a `P0` estimate and full-population bounds.
**Red:** structurally unobserved. The project's job is to be explicit about
which is which.

## At a glance

| Item | Detail |
|---|---|
| **Decision** | Approve / review / reject a new account application |
| **Primary estimand** | Policy value on `P0` — the logging non-rejected population |
| **Reject margin** | Partial-identification bounds, a full-policy difference bound, and a break-even rejected-fraud rate |
| **Estimators** | Naive, IPW-HT, IPW-Hájek, doubly robust, audit-only, bounds |
| **Propensity modes** | Oracle, action-level estimated, noisy, covariate |
| **Benchmark** | BAF account-opening test window: 227,491 applications, 1.2576% fraud |
| **Audit design** | Random post-hoc verification of approved applications + shadow scoring |
| **Decision reliability** | Bootstrap P(better)/stability, calibration, cost-stress stability, full-policy grade |
| **Interface** | Python package + `pilot`, `report`, `sensitivity`, `validate` CLI |
| **Status** | v1.1.0 Decision Reliability pre-release · 148 tests · external review open · not production |

## Headline results

Measured on the BAF account-opening test window, 100 replications for the main
scenario and 50 for the sweeps and sensitivity studies.

**All numbers below are simulation results on public synthetic BAF data. None is
a bank estimate, a production result, or a causal effect.** Point estimates from
50–100 replications are sample proportions/means, not certainties; Wilson and
Monte Carlo intervals are in [`docs/RESULTS.md`](docs/RESULTS.md).

| Finding | Result | Reading |
|---|---|---|
| Reliability audit (archived frame) | 2/60 A/B decisions released, both P0-correct; **no false certification observed** (0/2; 95% upper bound 78%); archived 100-rep `frej_050` extension 15/15 correct | historical; not reproducible with current code |
| Source/rebuild control | Archived Kaggle **15/15** but not reproducible; current protected **14/14 wrong**; restricted **13/13 wrong** | source and score pin are first-order reliability variables |
| Naive evaluation bias | **+111.6% to +278.5%** main; **+7.8% to +538.5%** sweep (max across policies) | relative bias; **12/12** cells >5% for at least one policy; incumbent **1.5–218%**, 11/12 |
| Naive ranking | **1.00 / 0%** main; **0.00 / 100%** at `frej_050` | mean pairwise inversions / P(select true best); ranking is cost-dependent |
| Action-weighted baseline | main **2.9% / 62%**; `frej_050` **2.4% / 58%** | max relative bias / P(select true best); the naive gap is not just an unweighted-mean artifact |
| Label-holdout | main naive **275% / 0%** vs action-weighted **4.2% / 56%**, DR **2.8% / 52%**; `frej_050` naive **286% / 100%** vs action-weighted **6.1% / 58%**, DR **4.5% / 70%** | correction survives a disjoint label half; ranking remains noisy |
| Model/score ablation | candidate AUC **0.883** vs incumbent **0.873**; retrained HistGB **0.877** vs logistic **0.875** | the better-model premise is supported but modest; no isolation from model class |
| Observation-rate sweep | **12/12** cells >5% (max across policies); DR worst cell ≤1.89% (known `e`) | 12 cells, 50 reps; magnitude conditional |
| Doubly robust (DR) | **0.94% / 96.0%** | max absolute relative bias (mean 0.69%) / mean coverage; 95% MC upper bound on \|bias\| **3.8%** |
| Double robustness | DR **+0.14%** (wrong outcome model), **+0.36%** (wrong propensity) | known-truth test; IPW **−36.7%** with wrong `e`, plug-in **+5.1%** with wrong outcome |
| IPW | **1.18% / 94.5%** | max relative bias / mean coverage |
| Audit-only at 1% | **2.98% / 84.5% / 1,271** | max bias / coverage / mean ESS |
| Outcome-dependent labels | audit-only **−2.37% to −1.98%**; IPW **+43.9% to +368.3%**; DR **+596.4% to +1301.5%** | relative bias |
| Reject-margin bounds | **0.009942** main; **0.203** in `frej_002`; incumbent coverage **34%**; F5 **failed** for the narrow interval (**15/88**), **passed** for the widened interval (**77/88**) | width / coverage of true full value — the narrow interval is **not** a confidence interval |
| DR ranking at low approve-label rate | **64%** [50–76%] vs naive **0%** | P(select the true best policy), 95% Wilson interval |
| Case study | naive **+6.3% worse**; true **−12.4% better**; report **P=0.985** | a synthetic oracle candidate; the naive backtest would keep the worse policy |
| Temporal stability | naive **230% / 255%**; DR **0.89% / 0.43%**; naive P(best) **0% / 0%** | month 5 vs month 6, 100 reps each |
| Estimated action-level `e` | DR **1.43% / 93.5%**; IPW **2.92% / 92.0%** | max relative bias / mean coverage |
| Covariate-dependent observation | action IPW **67.52%**, DR **21.25%**; covariate model **1.97% / 2.48%** (delay 0.5) and **3.35% / 3.68%** (delay 45); coverage **89–91.5%** | relative bias; coverage is reported separately |

> **Caveat:** these are simulation results on public synthetic data, not a
> production estimate. The cost matrix is a normalized assumption. The covariate
> model is a logistic approximation, and heavy weights can undercover the
> interval. Every public number traces to
> [`reports/pilot.json`](reports/pilot.json),
> [`reports/propensity_sensitivity.json`](reports/propensity_sensitivity.json),
> or [`reports/obs_sweep/pilot.json`](reports/obs_sweep/pilot.json) and appears
> in [`docs/CLAIMS.md`](docs/CLAIMS.md).

## What you can do today

| Command | What it does | Output |
|---|---|---|
| `onboarding-audit validate` | Check a decision log against the schema and report estimator readiness | Console / JSON diagnostics |
| `onboarding-audit demo` | Run the end-to-end report on the synthetic demo log | `report.md` + `report.json` |
| `onboarding-audit report` | Evaluate a candidate policy, compare it with the incumbent, and grade decision reliability | `report.md` + `report.json` with reliability profile |
| Case study | Run the reproducible case where the naive ranking flips | [`docs/CASE_STUDY.md`](docs/CASE_STUDY.md) |
| `onboarding-audit pilot` | Run the full configured BAF benchmark (22 scenarios) | `pilot.md` + `pilot.json` |
| `onboarding-audit sensitivity` | Run the 11 propensity and covariate sensitivity scenarios | `propensity_sensitivity.md` + `.json` |
| Reliability audit | Run `pilot --config configs/reliability_audit.yaml --reliability-boot 100` | `reports/reliability_audit/` grades, false-certification, abstention |

## Quickstart

```bash
git clone https://github.com/kira-ml/onboarding-audit.git
cd onboarding-audit
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# 1. Run the test suite
pytest -q
```

### Explore the CLI without the pilot data

```bash
# Run the end-to-end demo (2,500-row synthetic log, no propensity column)
onboarding-audit demo --out reports/demo_reliability

# Validate the 20-row schema smoke log
onboarding-audit validate --log examples/sample_log.csv

# Generate an audit-ready memo from the 20-row smoke log
onboarding-audit report \
  --log examples/sample_log.csv \
  --candidate examples/sample_candidate.csv \
  --config configs/pilot.yaml \
  --capacity 0.10 \
  --out reports/sample_report
```

The `demo` command uses `examples/demo_log.csv` and `examples/demo_candidate.csv`;
it exercises the estimated-propensity path and the identification gate. The
20-row sample log is a schema smoke example; at that size the gate correctly
reports **“Not identified”** and withholds the point estimates.

### Run the web MVP

The repository includes a local PostgreSQL + FastAPI + Streamlit application
around the same report pipeline. The API owns validation, execution, persistence,
and the audit trail; Streamlit is a thin client.

```bash
pip install -e ".[app,dev]"
cp .env.example .env                 # set DATABASE_URL and TEST_DATABASE_URL
alembic upgrade head
uvicorn onboarding_audit.app.api:app --reload --port 8000
# second terminal
streamlit run --server.address 127.0.0.1 streamlit_app.py
```

Open `http://127.0.0.1:8501` and run the synthetic demo. The database contract,
security boundary, runbook, and verification record are in
[`docs/WEB_MVP.md`](docs/WEB_MVP.md). The app is local research software: no
authentication by default, no durable worker, and no production-readiness claim.

### Streamlit Cloud demo

A separate cloud entrypoint, `app/streamlit_app.py`, runs the same UI with an
in-process `DemoClient` and the committed synthetic case files. It does **not**
require the local FastAPI server or PostgreSQL. Runs are session-only. The full
PostgreSQL + FastAPI stack remains the root `streamlit_app.py` path.

```bash
streamlit run app/streamlit_app.py
```

Deployed demo: **https://decision-reliability-audit.streamlit.app/** (session-only; synthetic data).

Deployment details are in the handoff [`TODO.md`](TODO.md) and
[`docs/WEB_MVP.md`](docs/WEB_MVP.md).

### Reproduce the benchmark

The BAF test file is **local and gitignored** (see [`docs/DATA.md`](docs/DATA.md)).
BAF is **synthetic** and licensed **CC BY-NC-SA 4.0**; it is not redistributed,
and the project's use is non-commercial research only (see
[`docs/DATA_USE_PLAN.md`](docs/DATA_USE_PLAN.md)). The BAF-suite expansion is on
hold pending that plan's gates and a restricted-feature review.

> **Legacy config:** `configs/pilot.yaml` reproduces the original
> protected-feature results for the v1.1.0 record. New work must use
> `configs/pilot_restricted.yaml`; `prepare_baf.py` now excludes protected
> attributes by default.

```bash
# Build the restricted-feature frame (default excludes protected attributes)
python scripts/prepare_baf.py --raw Base.csv --out data/scored_test_restricted.parquet

# ~19 min CPU, ~31 min wall-clock on the reference machine
onboarding-audit pilot --config configs/pilot_restricted.yaml --out reports

# ~16 min on the reference machine
onboarding-audit sensitivity --config configs/pilot_restricted.yaml --out reports --reps 50
```

## How it works

| Layer | What it does | Where |
|---|---|---|
| **1. Log** | Record the decision, observation, and label fields the evaluation needs | [`docs/SCHEMA.md`](docs/SCHEMA.md) |
| **2. Estimate** | Build capacity-constrained policies; estimate `P0` with naive, IPW, DR, or bounds; estimate the approved population with audit-only | `src/onboarding_audit/estimators.py` |
| **3. Audit** | Design a defensible post-hoc verification sample and shadow scoring | [`docs/AUDIT_DESIGN.md`](docs/AUDIT_DESIGN.md) |
| **4. Decide** | Grade decision reliability, then write a memo that separates measured, assumed, and unverifiable claims | `src/onboarding_audit/reliability.py`, `src/onboarding_audit/report.py` |

The core design choice is the **estimand split**:

- **`P0`** — applications the incumbent did not reject. This is the part the log
  can identify under positivity and no unmeasured confounding of observation.
- **Reject margin** — applications the incumbent rejected. Their outcome is never
  observed, so the honest output is a **partial-identification interval**, not a
  point estimate.

The report also computes the **full-policy difference** between the candidate and
the incumbent over the reject margin, and a **break-even rejected-fraud rate**.
If a directional `P0` recommendation does not survive the reject margin, the memo
flags it instead of presenting it as a full-policy decision.

### Why this is decision reliability

A point estimate and an interval are not a decision. The report adds:

- **Decision-level bootstrap:** would the same decision survive a resample of
  applications? `P(candidate cheaper)`, same-direction share, regret.
- **Calibration at the decision boundary:** Brier/ECE for the outcome model,
  observed/expected and ECE for the propensity.
- **Cost-stress stability:** the decision is re-evaluated over a 3×3 cost grid.
- **Structural reliability:** the unlogged reject margin is a separate dimension,
  not a footnote.
- **Operational readiness:** labels, ESS, gate warnings, and label maturity.
- **An explicit A–D grade:** A/B are decision-grade with stated caveats; C means
  collect more evidence; D means not identified.

The grade is a decision aid, not a certification. See
[`docs/RELIABILITY.md`](docs/RELIABILITY.md).

## Project structure

```text
onboarding-audit/
├── src/onboarding_audit/
│   ├── config.py          # typed YAML configuration
│   ├── data.py            # BAF frame loading, decision days, feature scaling
│   ├── policies.py        # approve/review/reject + review capacity
│   ├── observation.py     # selection, delay, audit, label draws
│   ├── propensity.py      # action-level, noisy, and covariate e
│   ├── estimators.py      # naive, IPW-HT, IPW-Hájek, DR, audit-only, bounds
│   ├── metrics.py         # bias, RMSE, coverage, ESS, ranking, bounds
│   ├── pilot.py           # scenario runner + pilot report
│   ├── sensitivity.py     # propensity/covariate sensitivity
│   ├── report.py          # arbitrary-log report + memo
│   ├── reliability.py     # bootstrap, calibration, cost stress, A–D profile
│   ├── schema.py          # decision-log validation
│   └── cli.py             # pilot / report / sensitivity / validate
├── configs/pilot.yaml     # pre-registered pilot configuration
├── docs/                  # research, methods, schema, audit, engineering
├── reports/               # committed pilot and sensitivity outputs
├── tests/                 # 148 tests, including negative controls
├── examples/              # synthetic log + CLI walkthrough
├── paper/                 # research notes; not a paper draft
├── data/                  # local processed BAF file (gitignored)
├── pyproject.toml
├── CITATION.cff
└── LICENSE
```

The application layer lives in `src/onboarding_audit/app/`, with `alembic.ini`,
`migrations/`, and `streamlit_app.py` at the repository root. See
[`docs/WEB_MVP.md`](docs/WEB_MVP.md).

## Research design

| Component | Design |
|---|---|
| **Primary estimand** | `V_P0(pi) = E[C(pi(X), Y) \| i in P0]` — policy value on the logging non-rejected population |
| **Secondary estimands** | Approved-population value (audit-only); full-population partial-identification bounds |
| **Identification** | Consistency, positivity, no unmeasured confounding of observation, a credible observation model, a stable cost model, no interference |
| **Estimators** | Naive, IPW-HT, IPW-Hájek, doubly robust (cross-fitted outcome model), audit-only, bounds |
| **Propensity modes** | Oracle (benchmark isolation), action-level estimated, lognormal noise, cross-fitted per-action covariate model |
| **Audit** | Random post-hoc verification of approved applications; shadow scoring; **no random approvals/rejections** |
| **Metrics** | Relative bias, RMSE, coverage, ESS, max weight, rank inversions, P(select true best), cost of misranking, bounds width |
| **Stress tests** | Audit size 0–2%, review capacity 1–10%, delay 0.5–90 days, false-reject cost 0.02–0.50, outcome-dependent labels, covariate-dependent observation, observation-rate sweep (12 cells) |

### Why this is not just another fraud model

| Typical fraud project | This project |
|---|---|
| Trains a classifier | Evaluates a **decision policy** |
| Reports AUC / F1 | Reports **policy value, bias, coverage, ranking** |
| Treats the labeled sample as random | Models **selection, delay, and capacity** |
| Optimizes accuracy | Optimizes **cost under a review budget** |
| Reports a point estimate | Reports **`P0` plus bounds for the reject margin** |
| Treats the audit as an afterthought | **Designs the audit** that identifies the approved margin |
| Hides assumptions | Publishes a **claim ledger and threats register** |

The contribution is the applied measurement layer and the identification
discipline, not a new estimator. The closest work is mapped in
[`docs/RELATED_WORK.md`](docs/RELATED_WORK.md).

## What is implemented vs planned

| Area | Status | Notes |
|---|---|---|
| Decision-log schema + validator | **Implemented** | Extends BSP 1213's 11 fields; `validate` command |
| Cost-sensitive policy construction | **Implemented** | Approve/review/reject with a hard review capacity |
| Observation model | **Implemented** | Action-dependent, delay/censoring, audit, outcome-dependent, covariate-dependent |
| Estimators | **Implemented** | Naive, IPW-HT, IPW-Hájek, DR, audit-only, bounds, full-policy difference/break-even |
| Propensity estimation | **Implemented** | Action-level, noisy, and covariate models |
| Pilot benchmark | **Implemented** | 22 configured scenarios (13 core + 9 sensitivity), 1,150 replications |
| Observation-rate sweep | **Implemented** | 12 cells, 600 replications; see `reports/obs_sweep/` |
| Propensity/covariate sensitivity | **Implemented** | 11 scenarios, 550 replications |
| Arbitrary-log report + memo | **Implemented** | `report` command with `--propensity-model covariate` |
| Decision reliability profile | **Implemented** | Bootstrap stability, calibration, cost stress, full-policy, A–D grade in memo §4.2 and JSON |
| Reliability audit | **Implemented** | Per-replication grades, false certifications, abstention; `configs/reliability_audit.yaml` |
| Documentation set | **Implemented** | Methods, results, claims, threats, decisions, reproducibility, architecture, testing |
| Test suite | **Implemented** | 148 tests, including negative controls |
| Local web MVP | **Implemented** | PostgreSQL ledger, FastAPI orchestration, Streamlit console; local-only, no durable worker |
| FiFAR capacity/analyst layer | **Planned** | Richer review-queue and analyst model |
| Real bank / Philippine log | **Planned** | Partner needed; the public benchmark is the current evidence |
| Bootstrap / randomization inference | **Planned** | Heavy-tail coverage in the covariate scenarios |
| External readers / red team | **Partial** | Red team done; external readers open (the public-release gate) |
| Paper draft / arXiv | **Draft** | Initial IEEEtran draft; not submission-ready |
| Transaction-fraud extension | **Planned** | Separate scope; not evaluated here |
| Fairness diagnostics | **Partial** | Minimal observational segment table with small-cell suppression; full fairness audit (with rejected outcomes) planned for V1.1 |
| Production integration | **Out of scope** | Not a vendor replacement or a production approval system |

## Limitations and non-claims

| Limitation | What it means |
|---|---|
| **Simulation on BAF** | Public synthetic data; the results are a benchmark, not a production estimate |
| **Protected attributes (legacy frame)** | The archived v1.1.0 frame includes `customer_age`, `employment_status`, and `income`; the current pipeline excludes them by default. The feature effect is not identified, so no deployment or fairness claim is made |
| **No Philippine bank data** | The local hook is motivational; the cost, capacity, and delay parameters are not calibrated to a specific institution |
| **Cost matrix is assumed** | Normalized and sensitivity-tested, not a bank's accounting |
| **Reject margin is bounded** | Not point-identified; the bounds are **not** confidence intervals |
| **Covariate model is logistic** | An approximation; heavy-tailed weights can undercover the interval |
| **No causal deployment claim** | Policy value under a stated observation model, not a live A/B test |
| **Audit requires legal/risk review** | Post-hoc verification and shadow scoring; no random approvals or rejections |
| **Not a fraud detector** | The project evaluates policies; it does not build a classifier |

## For a reviewer

A 10-minute path:

1. [`docs/ONE_PAGER.md`](docs/ONE_PAGER.md) — the claim in one page.
2. [`docs/RELIABILITY.md`](docs/RELIABILITY.md) — the Decision Reliability Profile.
3. [`docs/CASE_STUDY.md`](docs/CASE_STUDY.md) — the decision the tool changes.
4. [`docs/RESULTS.md`](docs/RESULTS.md) §10 — the double-robustness test.
5. [`docs/CLAIMS.md`](docs/CLAIMS.md) — every number with its evidence and status.
6. [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) — the adversarial audit, including
   the findings that changed the claims.

Then run:

```bash
pytest -q
onboarding-audit demo --out reports/demo_reliability
python scripts/check_claims.py
```

Expected: **148 passed**, the demo memo, and **88/88** claim checks.

## Documentation

| Start here | Why |
|---|---|
| [`docs/PROBLEM.md`](docs/PROBLEM.md) | The evidence-backed problem brief and the Philippine context |
| [`docs/METHODS.md`](docs/METHODS.md) | Estimand, identification, estimators, simulation, metrics |
| [`docs/WEB_MVP.md`](docs/WEB_MVP.md) | PostgreSQL schema, API/UI architecture, security boundary, runbook |
| [`docs/RELIABILITY.md`](docs/RELIABILITY.md) | The Decision Reliability Profile: dimensions, grade rules, evidence, limits |
| [`docs/TECHNICAL_NOTE.md`](docs/TECHNICAL_NOTE.md) | The identification argument, influence functions, bounds proof, and evidence tiers |
| [`docs/RESULTS.md`](docs/RESULTS.md) | Consolidated measured findings and H1–H6 verdicts |
| [`docs/CLAIMS.md`](docs/CLAIMS.md) | The claim ledger: what may be said, with evidence |
| [`docs/THREATS.md`](docs/THREATS.md) | The strongest counter-case and mitigations |
| [`docs/RELEASE_NOTES_v1.1.0.md`](docs/RELEASE_NOTES_v1.1.0.md) | The current Decision Reliability pre-release notes |
| [`docs/RELEASE_NOTES_v1.0.2.md`](docs/RELEASE_NOTES_v1.0.2.md) | The v1.0.2 corrective pre-release notes |
| [`docs/RELEASE_NOTES_v1.0.1.md`](docs/RELEASE_NOTES_v1.0.1.md) | The v1.0.1 review-update notes (superseded for the 2026 claim/paper) |
| [`docs/RELEASE_NOTES_v1.0.0.md`](docs/RELEASE_NOTES_v1.0.0.md) | The historical v1.0.0 review-release notes |
| [`paper/main.pdf`](paper/main.pdf) | The revised IEEEtran two-column draft |
| [`docs/AUDIT_REPORT.md`](docs/AUDIT_REPORT.md) | The adversarial red-team audit and verdict |
| [`docs/STRATEGIC_REVIEW_v1.md`](docs/STRATEGIC_REVIEW_v1.md) | The V1 strategic review: constraint table, pre-mortem, falsification ledger, findings |
| [`docs/EXTERNAL_CREDIBILITY_REVIEW.md`](docs/EXTERNAL_CREDIBILITY_REVIEW.md) | The pre-review fintech data-scientist critique |
| [`docs/RED_FLAG_AUDIT.md`](docs/RED_FLAG_AUDIT.md) | The red-flag audit log with severity and resolution status |
| [`docs/DECISION_MEMO_PROJECT_FUTURE.md`](docs/DECISION_MEMO_PROJECT_FUTURE.md) | The 12-week project-future decision: options, payoffs, ruin test, kill criteria |
| [`docs/RELEASE_STATUS.md`](docs/RELEASE_STATUS.md) | What is tagged, what is not, and the open public-release gate |
| [`docs/REVIEWER_PACKET.md`](docs/REVIEWER_PACKET.md) | The cover note, shortlist, agenda, and outreach tracker |
| [`docs/SCHEMA.md`](docs/SCHEMA.md) | The decision-log schema |
| [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md) | BAF licensing, privacy, permitted use, and the go/no-go |
| [`docs/DATA_USE_PLAN.md`](docs/DATA_USE_PLAN.md) | The BAF data-use, security, ethics, and publication protocol |
| [`docs/RESTRICTED_FEATURE_AUDIT.md`](docs/RESTRICTED_FEATURE_AUDIT.md) | Source/rebuild control: archived 15/15 but not reproducible; current 14/14 and 13/13 wrong |
| [`docs/BIAS_GUARD_PROPOSAL.md`](docs/BIAS_GUARD_PROPOSAL.md) | The post-hoc materiality guard candidate; not enabled |
| [`docs/CRITICAL_AUDIT_2026-11-28.md`](docs/CRITICAL_AUDIT_2026-11-28.md) | The current credibility issue log and fix status |
| [`docs/DATA_READINESS.md`](docs/DATA_READINESS.md) | Whether a real log can support the audit, and when to stop |
| [`docs/AUDIT_DESIGN.md`](docs/AUDIT_DESIGN.md) | The compliant audit design and sample-size guidance |
| [`docs/REPORT_USAGE.md`](docs/REPORT_USAGE.md) | How to run and read the arbitrary-log report |
| [`docs/REPRODUCIBILITY.md`](docs/REPRODUCIBILITY.md) | Environment, data, commands, seeds, outputs |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Code map, data flow, invariants, extension points |
| [`docs/TESTING.md`](docs/TESTING.md) | Test strategy, coverage, gaps |
| [`docs/FAQ.md`](docs/FAQ.md) | Practitioner, researcher, and interviewer questions |
| [`docs/LEARNING_GUIDE.md`](docs/LEARNING_GUIDE.md) | Plain-English concept map, practice set, and self-test |
| [`docs/V1/README.md`](docs/V1/README.md) | The credibility-first V1 release plan for December 2026 |
| [`docs/README.md`](docs/README.md) | The full documentation index and reading paths |

Generated outputs: [`reports/pilot.md`](reports/pilot.md) and
[`reports/propensity_sensitivity.md`](reports/propensity_sensitivity.md).
Research notes: [`paper/README.md`](paper/README.md).

## Roadmap

| Milestone | Status | Focus |
|---|---|---|
| **v0.1 — Pilot** | Complete | Problem, schema, estimators, 700-replication benchmark |
| **v0.2 — Usable tool** | Complete | Arbitrary-log report, propensity and covariate sensitivity |
| **v1.0.0 — Review release** | Tagged 2026-11-22 | Estimators, gate, bounds, sweep, case study, docs |
| **v1.0.1 — Decision-reliability update** | Tagged 2026-11-26 | Full-policy difference/break-even, action-weighted baseline, segment diagnostic, reviewer packet |
| **v1.0.2 — Corrective pre-release** | Tagged 2026-11-27 | Corrected 2026 research-gap claim, added closest-work citations, repositioned paper, data-readiness and red-flag audit |
| **v1.1.0 — Decision Reliability pre-release** | Tagged 2026-11-28 | Reliability profile, readiness, audit, refocused paper |
| **v1.1 — Research + external review** | Next | Paper review, second dataset, two external readers |
| **Public 1.0** | Later | After the external-review gate; arXiv, application package |

See [`docs/ROADMAP.md`](docs/ROADMAP.md) for the review dates and out-of-scope
items.

## Contributing

This is a research repository. The contribution rules are designed to protect
the credibility of the claims, not just the code.

- **No new headline without pre-registration.**
- **Every public number traces to a committed artifact** and appears in
  [`docs/CLAIMS.md`](docs/CLAIMS.md).
- **No label leakage.** Pre-decision features only.
- **No causal deployment claim.** The estimand is policy value under a stated
  observation model.
- **No random approvals/rejections.** Use post-hoc verification and shadow
  scoring.
- **No PII.** Use public or synthetic data.

Read [`CONTRIBUTING.md`](CONTRIBUTING.md) before opening a pull request.

## Citation

If you use this project, cite the software via [`CITATION.cff`](CITATION.cff):

```bibtex
@software{Talingting_Onboarding_Audit_2026,
  author  = {Talingting, Ken Ira Lacson},
  title   = {Onboarding Audit: Reliable Decisions or Confident Errors? Policy Evaluation for Account-Opening Fraud under Selective and Delayed Labels},
  version = {1.1.0},
  year    = {2026},
  license = {MIT},
  url     = {https://github.com/kira-ml/onboarding-audit}
}
```

## License

MIT covers the source code authored in this repository. See [`LICENSE`](LICENSE).

The **BAF dataset is not included** and is not MIT-licensed. It is
**CC BY-NC-SA 4.0** and used for non-commercial research only. BAF-derived
figures and reports are handled under the dataset terms; see [`NOTICE`](NOTICE)
and [`docs/DATA_SOURCES.md`](docs/DATA_SOURCES.md).

## Acknowledgements

- The **Bank Account Fraud (BAF)** dataset: Jesus et al., NeurIPS 2022,
  arXiv:2211.13358.
- The open-source scientific Python stack: NumPy, pandas, SciPy, scikit-learn,
  PyArrow, PyYAML, and pytest.
- Public BSP, AFASA, and NPC documents that inform the regulatory mapping. This
  project is not legal advice.

---

<div align="center">

**A measurement layer for onboarding fraud decisions — built to be reproducible,
auditable, and honest about what the data cannot identify.**

</div>
