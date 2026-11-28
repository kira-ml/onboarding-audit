# One-Pager — For a Fintech Research Reviewer

**Project:** Onboarding Audit — **Decision Reliability for Financial ML**:
account-opening fraud policy evaluation under selective and delayed labels.
**Author:** Ken Ira Lacson Talingting.
**Status:** Current working tree (2026-11-29); `v1.1.0` tag plus the
restricted-feature negative result. External review pending.
Results from the pre-registered pilot, the observation-rate sweep, the propensity
sensitivity, the covariate sensitivity, and the reliability audit.

---

## The problem

A bank or e-wallet decides whether to approve, review, or reject a new account.
The current onboarding policy determines which applications are reviewed and
therefore which fraud outcomes are ever observed. Approved accounts are labeled
late, if at all; rejected applicants have no outcome. The "expected impact" of a
new policy is estimated on the subset the incumbent policy produced.

## The question

> When the onboarding policy chooses its own labels, would the policy decision
> survive sampling, calibration, cost, and reject-margin uncertainty — and should
> it be released, deferred, or refused?

## The approach

- **Primary estimand:** policy value on the logging non-rejected population
  (`P0`), the part logs can identify.
- **Reject margin:** full-population bounds, not a point estimate.
- **Estimators:** naive, IPW, doubly robust, audit-only, bounds.
- **Propensities:** oracle, action-level estimated, noisy, and per-action
  covariate models.
- **Benchmark:** BAF account-opening applications with known ground truth.
- **Stress tests:** review capacity, label delay, audit size, outcome-dependent
  labels, false-reject cost.
- **Negative controls:** full observation, full audit, permutation, capacity,
  no leakage.
- **Decision reliability:** identification gate, bootstrap decision stability,
  outcome/propensity calibration, 3×3 cost stress, full-policy break-even, and
  an A–D grade. A/B are released; C/D are deferred or refused.

## The pilot result

- **Naive relative bias: +111.6% to +278.5%** across the four policies. It
  overstates cost and reverses the better-model/incumbent ranking: the naive
  estimate puts the incumbent ahead of the better model, while the true ranking
  reverses it.
- **The magnitude is conditional:** across the 12-cell observation-rate sweep,
  naive bias ranges **7.8–538.5%** (maximum across policies) and exceeds 5% in
  **12/12** cells; the incumbent's own bias is **1.5–218%**. DR with known
  propensities has a max absolute relative bias of **1.89%** (95% MC upper bound **4.3%**
  for `e>=0.05`, **9.6%** at `e=0.01`). At the lowest report probability,
  DR's P(select true best) falls to **64%**.
- **Rank inversion:** mean **1.00** pairwise inversion for the naive estimate;
  P(select true best) **0%** in the main scenario. At `frej_050` (false-reject
  cost 0.50), naive P(best) is **100%** and DR **58%**: the ranking is
  cost-dependent, not a universal correction.
- **Best corrected estimator: DR**, max |relative bias| **0.94%**, mean 95% CI
  coverage **96.0%**; IPW max **1.18%**, coverage **94.5%**.
- **Audit-only:** unbiased but high variance at 1% — max |relative bias|
  **2.98%**, coverage **84.5%**, mean ESS **1,271**. A 2% audit improves to
  **1.82% / 86.5% / 2,546**.
- **Audit value:** modest in the main scenario (DR RMSE **0.001159 → 0.001068**
  from 0% to 2%; ESS **6,610 → 9,126**), but **the only approximately unbiased
  option for the logging-approved population when approved labels are
  outcome-dependent**: audit-only bias
  **-2.37% to -1.98%**, while action-only IPW is **+43.9% to +368.3%** and DR
  **+596.4% to +1301.5%**.
- **Reject-margin bounds:** main-scenario interval **0.009942**; **0.203** in
  `frej_002` (12.3% reject share); the incumbent's narrow
  interval covers the true full value in only **34%** of replications. The narrow
  interval is not a confidence interval; the widened interval passes F5 in
  **77/88** cells but is ~4× wider.
- **Full-policy decision check:** the report bounds the candidate-vs-incumbent
  difference over the reject margin and reports the break-even rejected-fraud
  rate. A directional `P0` recommendation that does not survive the reject margin
  is flagged, not presented as a full-policy decision.
- **Case study:** a 20,000-row synthetic log where the naive backtest says the
  candidate is **6.3% worse** and the truth is **12.4% better**. The candidate is
  a synthetic oracle, not a trained model; the case isolates the evaluation bias.
  The report returns **P(candidate cheaper) = 0.985** and recommends the
  candidate. Fully reproducible; see `CASE_STUDY.md`.
- **Reliability audit:** 60 replications across main, low-label, and high
  false-reject-cost scenarios. Only **2/60** A/B directional decisions were
  released; both were P0-correct; **0 of 2 false certifications** (95% upper bound 78%); **9 of
  11 directional decisions withheld (82%)**. The profile is conservative; the
  cost of caution is decision volume.
- **Restricted-feature negative result:** removing `customer_age`,
  `employment_status`, and `income` preserved the main point estimates, but the
  100-replication `frej_050` audit released **13 A/B decisions, all 13 wrong** (95% lower bound 79%); a new-seed
  replication released **14, all 14 wrong** (lower bound 81%). The grade is not a
  certification. See `RESTRICTED_FEATURE_AUDIT.md`.
- **Propensity sensitivity:** with estimated action-level `e`, DR stays within
  **1.43%** with **93.5%** coverage; IPW **2.92% / 92.0%**. Under
  outcome-dependent labels with estimated `e`, only audit-only is honest
  (**2.58% / 82.5%**; IPW/DR fail). Prefer DR when `e` is noisy.
- **Covariate-dependent observation:** action-level IPW is **67.52%** biased and
  action-level DR **21.25%** biased; a fitted per-action covariate propensity
  model recovers the oracle (**1.97% / 2.48%**, or **3.35% / 3.68%** with the
  45-day delay). Coverage is **89–91.5%**, below nominal 95%, because the
  weights are heavy-tailed. See `RESULTS.md`.

**What this means:** the naive evaluation is not a small approximation; in the
main scenario it would reject the better policy. But the ranking is
cost-dependent: at a high false-reject cost the naive rule can rank correctly
while DR does not. Doubly robust estimation recovers the identified value more
reliably than the ranking, and the reject margin still requires bounds or a
controlled approval design. The audit is a validation and outcome-dependent-label
tool, not a universal bias fix. When `e` is estimated from a log, use DR rather
than IPW. When the observation rate varies with application features, use the
covariate propensity model; DR alone is not enough.

## What a team gets

- A **decision-log schema** that extends BSP 1213's 11 fields with the missing
  decision/observation/label fields.
- A **schema validator** that says which estimators the log can support.
- An **audit design**: random post-hoc verification of approved applications and
  shadow scoring; no random approvals/rejections.
- An **audit-ready memo** separating measured, assumed, and unverifiable claims.
- A **full-policy decision check** with reject-margin bounds and a break-even
  rejected-fraud rate.
- **Action-level and covariate propensity models** with weight/ESS diagnostics.
- A **public benchmark** and reproducible pilot.

## Why it matters

BSP Circular 1213 requires continuous calibration, stress testing, and
independent review/audit of fraud systems — but its mandated log schema contains
no decision, score, or outcome. AFASA s.6 ties inadequate controls to
restitution. BSP Project Sapiens names sampling bias and labelling bias. The
project supplies the missing measurement layer.

## What it is not

- Not a fraud detector or a new classifier.
- Not a production system or a claim about a specific bank.
- Not a causal deployment effect.
- Not a point estimate for the unobserved reject margin.

## Limits

- The observation mechanism and review capacity are simulated.
- BAF is synthetic; no Philippine bank data.
- The cost matrix is a normalized assumption.
- The pilot's main run uses oracle propensities; the sensitivity tests estimated,
  noisy, and covariate propensities. The covariate model is a logistic
  approximation, and heavy-tailed weights can undercover the interval.
- The audit design requires legal/risk review.
- The reject margin is bounded, not point-identified.
- The A-D reliability grade is a decision aid, not a certification; the
  observation model and cost matrix remain assumptions.
- The restricted-feature audit released **13/13 wrong A/B decisions** (and 14/14 on a new seed); the
  profile is under revision and is not safe for near-ties without a bias guard.

## Reproduce

```bash
pip install -e ".[dev]"
pytest -q
onboarding-audit pilot --config configs/pilot.yaml --out reports
onboarding-audit sensitivity --config configs/pilot.yaml --out reports --reps 50
```
