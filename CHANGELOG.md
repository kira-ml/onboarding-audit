# Changelog

**Status:** Canonical version history.

## [Unreleased] — source/rebuild control

- Archived Kaggle frame at 100 `frej_050` replications: **15/15 A/B decisions
  correct**, but **not reproducible** with the current deterministic builder.
- Current protected rebuild from the same Kaggle raw file: **14/14 wrong**.
- Current restricted rebuild: **13/13 wrong**.
- OpenML copy: 14/14 protected and 13/13 restricted wrong; new seed 14/14 wrong.
- The 13/13 result is therefore not attributable to removing protected
  attributes. Source and score rebuild are first-order reliability variables.
- BAF-suite audit stopped (D20); the 10% materiality guard is withdrawn until a
  clean same-source ablation exists.

### Added

- Local PostgreSQL + FastAPI + Streamlit MVP: persisted run ledger, append-only
  audit events, Alembic migrations, CHECK constraints, upload preflight, optional
  bearer token, and a five-page operator console.
- `docs/WEB_MVP.md`: schema contract, security boundary, runbook, and verification
  record.
- Application tests: repository constraints and state transitions, API validation
  and security, real PostgreSQL pipeline integration, and Streamlit AppTest smoke
  coverage. Current suite: **148 tests**.
- Streamlit light theme, compact run/history tables, wrapped reliability and audit
  evidence, and `/?run=<uuid>` deep links to a completed run.
- `app/streamlit_app.py` in-process cloud demo with `DemoClient`, session-scoped
  runs, `requirements.txt`, and `runtime.txt`; no PostgreSQL/FastAPI required.

## [1.1.0] — 2026-11-28

Decision Reliability for Financial ML release. The product spine is now the
reliability of the decision, not the point estimate.

### Added

- Decision Reliability Profile (`reliability.py`, memo §4.2): bootstrap
  decision stability, outcome/propensity calibration, 3×3 cost-stress stability,
  and an A–D grade combining identification, statistical, structural, model,
  cost, and operational dimensions.
- `report --reliability-boot` and a decision-reliability line in the CLI/memo;
  `validate` reports reliability readiness; `pilot --reliability-boot` writes
  per-replication grades.
- Reliability audit (`configs/reliability_audit.yaml`,
  `reports/reliability_audit/summary.*`): 2/60 A/B decisions released, both
  P0-correct, 0 false certifications, 9 of 11 directional decisions withheld (82%).
- Label-holdout baseline (`configs/holdout_baseline.yaml`,
  `reports/holdout_baseline/`): the correction survives a disjoint label half;
  the ranking remains unstable.
- Model/score ablation (`scripts/model_ablation.py`,
  `reports/model_ablation.*`): candidate AUC 0.8829 vs 0.8733; retrained HistGB
  0.8773 vs logistic 0.8754.
- Paper refocused on Decision Reliability for Financial ML: decision reliability
  formulation, profile/gate, reliability audit, and accuracy--reliability gap.
- Paper robustness paragraph; 6 pages of body + references.

### Fixed

- Grade A/B now require every measured dimension to be strong or moderate:
  weak or unavailable calibration and operational readiness block release, and
  a full-policy direction that conflicts with the `P0` decision is a blocking
  conflict, not a pass. A log with no rejected rows marks the structural
  dimension `not_applicable`.
- Propensity calibration is counted only for a provided `e`; an action-level
  estimate from the same observed rows is an identity. The case study now
  supplies its known observation probabilities.
- Reliability readiness in `validate` no longer requires a propensity column
  (it can be estimated) and no longer reports a fake missing feature name.
- The audit reports both the no-A/B-release rate (58/60) and the directional
  decisions withheld (9/11), with P0-correct accuracy; the JSON records
  `n_boot`.

### Verification

- 121 tests, 88/88 claim checks, 0 missing links, paper at 6 body pages plus
  references; the 60-replication audit is unchanged after the grading fix.

## [1.0.2] — 2026-11-27

Corrective pre-release after the external-credibility audit.

### Fixed

- Removed the false “no peer-reviewed fraud-specific policy evaluation” claim
  from `CLAIMS.md` and `PROBLEM.md`.
- Added OSCAR (ICAIF 2026), Beyond Holdout Error (ICAIF 2026), DOiT (ICAIF 2026),
  JUBILEE, and selection-aware certification to the manuscript and bibliography.
- Repositioned the paper as the applied account-opening combination, not a new
  estimator or ranking phenomenon.
- Corrected the BSP 1213 date language (June 2026; 25 vs 30 June unresolved in
  secondary sources).
- Corrected related-work titles/authors/DOIs.
- Added `DATA_READINESS.md`, `RED_FLAG_AUDIT.md`, and
  `EXTERNAL_CREDIBILITY_REVIEW.md`.
- Added simulation/point-estimate caveats above the README headline and the
  “audit-ready is not an audit opinion” definition.

### Known

- Paper is 7 pages; the 6-page target requires trimming.
- No real log, external readers, model ablation, or legal review.
- The v1.0.1 release is superseded for the 2026 claim and paper.

## [1.0.1] — 2026-11-26

The decision-reliability review update. It does not close the public-release
gate; it makes the product surface safe and adds the baseline and fairness
evidence the V1 review required.

### Added

- `full_policy_difference`: bounds the candidate-vs-incumbent difference over
  the unobserved reject margin and reports the break-even rejected-fraud rate;
  memo §4.1, warnings, and seven regression tests.
- `action_weighted`: the action-weighted Hájek baseline, plus
  `configs/baseline_sensitivity.yaml` and `reports/baseline_sensitivity/`.
  Main: naive 278.5% vs action-weighted 2.9%; `frej_050`: naive 291.2% vs
  action-weighted 2.4%. The ranking effect survives (naive 100% vs 58% at
  `frej_050`).
- Observational segment diagnostic in the memo, with small-cell suppression and
  a “not a fairness certification” caveat.
- `docs/RELEASE_STATUS.md`, `docs/EXTERNAL_REVIEW.md`, `docs/REVIEWER_PACKET.md`,
  `docs/STRATEGIC_REVIEW_v1.md`, and `docs/RELEASE_NOTES_v1.0.1.md`.

### Changed

- The ranking claim is cost-dependent: `frej_050` naive P(best) is **100%** and
  DR **58%**; the main-scenario 0% is not universal.
- The audit-only target is qualified as the **logging-approved** population.
- The business case uses benchmark-consistent arithmetic instead of a
  factor-of-ten template.
- The case study is labeled as a synthetic **oracle** candidate.

### Fixed

- Full-policy attribution: a `P0` zero-crossing is no longer blamed on the
  reject margin when the reject margin cannot flip the sign at the `P0` point
  estimate.
- §4.1 is suppressed when the identification gate fails.
- Documentation counts/status; paper data-split and nuisance-model language.

## [1.0.0] — 2026-11-22

The V1 review release. A credibility-first release: the claim is conditional and
machine-checked, the benchmark is reproducible, and the adversarial audit is
published with the findings that changed the claims.

### Added

- Observation-mechanism declaration on `report` (`--observation-assumption`):
  `outcome` refuses, `unknown` marks the memo "assumption unverified".
- Propensity calibration diagnostic: observed/expected ratio, refusal when the
  observed count exceeds what the stated `e` allows, and a flag below 0.5.
- Monte Carlo bounds on every headline bias; Wilson intervals on the sweep.
- `scripts/check_claims.py`: **35 headline numbers at the v1.0.0 tag** (43 in
  the current tree) recomputed from the committed JSON; runs in CI.
- `docs/AUDIT_REPORT.md`, `docs/MODEL_CARD.md`, `docs/VALIDATION_REPORT.md`,
  `docs/PILOT_PROTOCOL.md`, `docs/BUSINESS_CASE.md`,
  `docs/BENCHMARK_PROVENANCE.md`, `docs/TECHNICAL_NOTE.md`, `docs/CASE_STUDY.md`.
- `scripts/prepare_baf.py`: rebuilds the benchmark from `Base.csv`; reproduced
  the recorded SHA-256 exactly.
- `scripts/double_robustness.py`: known-truth test of the double-robustness
  property; DR +0.14% with a wrong outcome model, +0.36% with a wrong propensity.
- Candidate-vs-incumbent decision layer: P(candidate cheaper), expected regret,
  and a recommendation.
- Reproducible case study: the naive ranking flips; the report prefers the
  candidate at P=0.984.
- Post-stratified audit-only estimate by follow-up time, with a complete-case
  fallback.
- Labels-needed (80% power) calculation in the candidate-vs-incumbent decision.
- Month-by-month stability runs (`configs/pilot_m5.yaml`, `pilot_m6.yaml`) and
  `scripts/temporal_stability.py`.
- End-to-end `demo` command and a no-propensity demo log.

### Fixed

- `fit_outcome_model` divided by zero on a labelled reject row.
- `e_approve` omitted the resolution factor on the audit channel.
- HT variance centred on the estimate; the census case now returns zero.
- `policy_bounds` dropped the `P0` SE when there were no rejected rows.
- The memo's outside-`P0` line read a non-existent key and printed 0.
- Gate silent-pass paths: NaN cost, `e > 1`, unknown action strings.
- NaN bounds were counted as coverage failures.

### Changed claims

- IPW under estimated action-level `e` is **2.92%**, not 11.19%; the old result
  was a propensity bug. DR is **1.43%**.
- DR's **0.94%** and **?1.89%** are maximum absolute relative biases
  (main mean **0.69%**); the 95% MC upper bound on |bias| is
  **3.8%** (main) and **4.3–9.6%** (sweep).
- "12/12 cells >5%" is the maximum across policies; the incumbent is **11/12**.
- The bounds are **0.009942** in the main scenario and **0.203** in `frej_002`.
- F5: the narrow interval passes **15/88**, the widened interval **77/88**.

## [0.2.1] — 2026-11-20

### Added

- Covariate-dependent observation in the pilot:
  `logit(channel) = logit(base) + beta * standardized log1p(amount)`, with
  `observation_mode: covariate` and `covariate_beta`.
- `propensity.fit_covariate_propensity`: a cross-fitted per-action logistic
  model `P(observed | action, X)`.
- Five 50-replication covariate scenarios: oracle, action-level, fitted model,
  and the two delay-45 variants.
- `--propensity-model covariate` and `--propensity-features` on
  `onboarding-audit report`.
- Observation-rate-by-amount-quintile and weight-tail diagnostics in the memo.
- Canonical documentation: `docs/METHODS.md`, `docs/RESULTS.md`,
  `docs/REPRODUCIBILITY.md`, `docs/ARCHITECTURE.md`, `docs/TESTING.md`,
  `docs/DATA_DICTIONARY.md`, `docs/PUBLICATION_CHECKLIST.md`, `docs/FAQ.md`,
  `docs/OPEN_QUESTIONS.md`, `docs/REFERENCES.md`, and `paper/README.md`.
- A documentation map with reading paths, status, precedence, and update rules
  in `docs/README.md`.

### Changed

- `README.md`, `PROBLEM.md`, `DATA.md`, `SCHEMA.md`, `MEMO_TEMPLATE.md`,
  `CONTRIBUTING.md`, `ROADMAP.md`, `DECISIONS.md` (D11/D12), `CLAIMS.md`,
  `THREATS.md`, `PILOT_SPEC.md`, `ONE_PAGER.md`, `COMMUNICATION.md`,
  `paper/brief.md`, and `paper/outline.md` updated with the covariate results
  and the documentation freeze.
- Version bumped to 0.2.1.

### Results

- Action-level covariate observation: IPW **67.52% / 1.5%** coverage; DR
  **21.25% / 72.5%** (delay 0.5). With delay 45: IPW **51.72% / 21.5%**; DR
  **17.59% / 80.0%**.
- Covariate model: IPW **1.97% / 91.5%**; DR **2.48% / 89.5%** (delay 0.5).
  With delay 45: IPW **3.35% / 90.5%**; DR **3.68% / 89.5%**.
- Oracle: IPW **3.01% / 90.0%**; DR **2.63% / 89.0%**.
- The covariate model recovers the oracle; action-level weighting does not.
  Coverage is 89–91.5%, below nominal 95%, because the weights are heavy-tailed.

### Notes

- The paper is not drafted. The canonical documentation is the source of truth;
  `paper/` contains research notes only.
- 47 tests pass, including the covariate gradient recovery and the report's
  covariate path.

## [0.2.0] — 2026-11-20

### Added

- `onboarding-audit report`: arbitrary-log policy evaluation. It validates the
  decision log, uses a provided propensity or estimates an action-level
  propensity, derives candidate actions, computes naive/IPW/DR/audit-only
  estimates and reject-margin bounds, reports overlap/ESS/label-maturity
  diagnostics, sizes a post-hoc verification audit, and writes an audit-ready
  memo (`report.md`) and JSON.
- `onboarding-audit sensitivity`: pre-declared propensity sensitivity with
  estimated, noisy (sigma 0.10/0.25), and outcome-dependent-label scenarios.
- `src/onboarding_audit/propensity.py`: action-level propensity estimation and
  lognormal noise for the sensitivity.
- `docs/REPORT_USAGE.md`: how to run and read the arbitrary-log report.
- `examples/sample_candidate.csv` and an updated CLI walkthrough.
- Tests for the report's known-ground-truth check, missing-propensity
  estimation, no-audit behavior, missing candidate IDs, invalid logs, and the
  propensity helpers. 39 tests pass.

### Changed

- README quickstart now covers `pilot`, `report`, `sensitivity`, and `validate`.
- Roadmap v0.2 items updated: the report and propensity sensitivity are
  implemented; FiFAR remains the next capacity layer.
- Version bumped to 0.2.0.

### Notes

- The report is still a pilot: it does not prove the observation model is
  correct, and the reject margin is bounded, not point-identified.
- The sensitivity uses action-level propensities; a covariate propensity model
  is the v0.3 extension. (Implemented in 0.2.1.)
- Sensitivity result: DR survives estimated `e` (**2.67% / 91.0%**); IPW does
  not (**11.19% / 73.0%**); outcome-dependent labels with estimated `e` require
  audit-only (**2.58% / 82.5%**). The paper claims DR robustness, not IPW
  robustness.

## [0.1.0] — 2026-11-19

### Added

- Account-opening reframing of the flagship: audit-ready evaluation of
  approve/review/reject policies under selective and delayed labels.
- Decision-log schema (`docs/SCHEMA.md`) extending BSP Circular 1213's 11
  mandated fields with decision/observation/label/eKYC fields.
- Audit design (`docs/AUDIT_DESIGN.md`): random post-hoc verification of
  approved applications and shadow scoring; no random approvals/rejections.
- BSP/AFASA/NPC mapping (`docs/BSP_MAPPING.md`).
- Pre-registered pilot (`docs/PILOT_SPEC.md`): estimand on the logging
  non-rejected population, full-population bounds, estimators, scenarios,
  negative controls, kill criteria.
- Simulation and estimators: policy construction, review capacity, observation
  model, naive/IPW/DR/audit-only, partial-identification bounds, metrics.
- Pilot CLI and schema validator (`onboarding-audit pilot`,
  `onboarding-audit validate`).
- Negative-control tests: full observation, full audit, propensity recovery,
  bounds validity, capacity, no leakage, schema validation.
- Data card, claim ledger, decision journal, threats to validity, related-work
  map, communication plan, one-pager, glossary, memo template, roadmap.

### Changed

- Archived the origin repository as `v2.1.0` with `ARCHIVE.md`.
- Marked the transaction-framed V3 proposal/pilot as superseded.

### Notes

- The pilot uses public BAF account-opening data; no proprietary bank data.
- The cost matrix is a normalized assumption, not a production estimate.
- The pilot uses oracle propensities to isolate estimator behavior; estimated
  propensities are the v0.2 study.
