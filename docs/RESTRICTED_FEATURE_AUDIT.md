# Restricted-Feature Audit — Confounded Negative Result

**Status:** Post-hoc ablation, 2026-11-28; corrected 2026-11-29. **Not a clean
feature-removal experiment.**
**Purpose:** test whether removing BAF protected attributes preserves the
reliability conclusions.
**Result:** the restricted run fails on the OpenML copy, but the
**protected-inclusive** run on the same copy fails too. The original Kaggle
protected frame passes 15/15 at 100 replications. The comparison therefore does
**not isolate protected-attribute removal**; it exposes source-copy/rebuild
sensitivity.

---

## 1. What was changed

BAF names **age, employment status, and income** as protected attributes. The
original scores used all three because `scripts/prepare_baf.py` did not exclude
them.

The restricted run:

- rebuilds the BAF Base frame from the public OpenML copy of the same rows;
- removes `customer_age`, `employment_status`, and `income` from the score
  features;
- uses a restricted outcome-model feature set without `customer_age`;
- keeps the same split, costs, observation simulation, and policies.

The processed frame matches the original on all 227,491 rows for label, amount,
month, age, employment status, and income. The raw-file hash differs because the
source file is a different public copy; the exact Kaggle version remains unpinned.
This is therefore **not a bitwise same-source ablation**: it removes protected
features but also changes the raw public copy.

## 2. Source and rebuild control

All runs use the same 100-replication `frej_050` design:

| Scores | Raw copy | True decision | A/B releases | Correct | False cert. |
|---|---|---|---:|---:|---:|
| Archived protected (`f5ef?`) | Kaggle | keep incumbent (100/100) | **15** | **15** | **0** |
| Current protected (`7365?`) | Kaggle, same raw | prefer candidate (100/100) | **14** | **0** | **14** |
| Current restricted (`f37e?`) | Kaggle, same raw | prefer candidate (100/100) | **13** | **0** | **13** |
| OpenML protected | OpenML | prefer candidate (100/100) | **14** | **0** | **14** |
| OpenML restricted | OpenML | prefer candidate (100/100) | **13** | **0** | **13** |

**Read:** the current deterministic rebuild from the same Kaggle raw file fails
with and without protected attributes. The archived frame passes, but it is
**not reproducible** with the current builder. The true ranking flips between the
archived and rebuilt protected scores, so the candidate policy itself is unstable
to retraining. This is not a clean protected-attribute effect, and it is not
evidence that the archived pass generalizes.

## 3. Main scenario, 100 replications

| Metric | Original scores | Restricted scores |
|---|---|---|
| DR max absolute relative bias | 0.94% | **1.33%** |
| DR mean coverage | 96.0% | **92–95%** |
| DR P(select true best) | 72% | **60%** |
| DR mean inversions | 0.29 | **0.41** |
| Naive max absolute relative bias | 278% | **288%** |
| Naive P(select true best) | 0% | **0%** |

**Read:** the large naive-bias contrast survives; the DR ranking is weaker but
still far better than naive. Removing protected attributes does not destroy the
point-estimate result in the main scenario.

## 4. Reliability audit, 60 replications (OpenML restricted)

| Metric | Result |
|---|---|
| Grades | **5 A, 35 C, 20 D** |
| A/B releases | **5 of 60** |
| Correct A/B releases | **0 of 5** |
| False certifications | **5 of 5** (95% lower bound 55%) |
| Identified directional accuracy | **1 of 8 (12%)** |

The 100-replication OpenML restricted run releases **13 A/B decisions, all 13
wrong** (95% lower bound 79%); a new-seed OpenML run releases **14, all 14 wrong**
(95% lower bound 81%). These are real failures **of the OpenML-copy pipeline**,
not a clean test of feature removal.

## 5. Interpretation

This is not evidence that the code has a bug, and it is not evidence that
removing protected attributes causes false certifications. It is evidence that
the **raw source and score-rebuild pipeline are first-order reliability
variables**.

The controls show:

1. the archived Kaggle frame produced 15/15 correct releases;
2. a deterministic rebuild from the same raw file fails with and without
   protected attributes;
3. the true ranking itself changes across the archived and rebuilt scores.

The cause is not isolated. Candidate causes are the BAF version/source
differences, score-retraining differences, or a true-ranking change between
copies. A clean test requires rebuilding **both** feature sets from the same
pinned raw file.

## 6. Consequence

- **Do not claim** that removing protected attributes caused the 13/13 failure.
- **Do not enable** the 10% materiality guard on this evidence; the proposal is
  withdrawn until a clean same-source ablation exists.
- **Do not run the BAF suite** until the raw source is pinned and both feature
  sets are rebuilt from it.
- The paper must report the source-copy control, not only the 13/13 number.

## 7. Artifacts

- `reports/restricted_main100/`
- `reports/reliability_audit_restricted/`
- `reports/reliability_audit_restricted_frej100/`
- `reports/reliability_audit_restricted_seed2_frej100/`
- `reports/reliability_audit_openml_protected_frej100/`
- `reports/reliability_audit_original_frej100/`
- `configs/pilot_restricted.yaml`
- `configs/reliability_audit_restricted.yaml`
- `configs/reliability_audit_restricted_seed2.yaml`
- `configs/reliability_audit_openml_protected.yaml`
- `configs/reliability_audit.yaml` (legacy original)
