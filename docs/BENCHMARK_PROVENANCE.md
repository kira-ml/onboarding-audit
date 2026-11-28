# Benchmark Provenance — Reproduced

**Status:** Verified reproduction record, 2026-11-21.
**Purpose:** Record that `scripts/prepare_baf.py` rebuilds the BAF evaluation
frame byte-for-byte from the public raw file, and pin the hashes and versions.

---

## 1. Result

| Item | Value |
|---|---|
| Command | `python scripts/prepare_baf.py --raw Base.csv --include-protected --out data/scored_test_kaggle_protected.parquet --verify` |
| Default behavior | Protected attributes are excluded; `--include-protected` is legacy-only |
| Raw input | BAF `Base.csv` |
| Raw Kaggle version | **version 2** (current public release; downloaded 2026-11-29) |
| Data license | **CC BY-NC-SA 4.0**; see [`DATA_SOURCES.md`](DATA_SOURCES.md) |
| Raw SHA-256 | `7bf10a37ce07e72e14c1b09e5efee3d27261baff4facc7da767b0474dcf9b809` |
| Current protected output | `data/scored_test_kaggle_protected.parquet` |
| Current protected SHA-256 | `73650354109463154a90c9e55e9fe16afe6f6b0ed6f3762217c33cca980b8755` |
| Current restricted output | `data/scored_test_kaggle_restricted.parquet` |
| Current restricted SHA-256 | `f37e0cfd26d68773231987389a8e2a930582ec7b3eb40aec1f15b0b6fec34100` |
| Match (current protected/restricted) | **yes** |
| Rows | 227,491 |
| Months | 5, 6 |
| Test fraud rate | 1.2576% |
| scikit-learn | 1.7.2 |
| lightgbm | 4.7.0 (deterministic, single-threaded) |

The current deterministic rebuild matches the pinned hashes. The hash covers the
full 39-column parquet, not only the score columns.

**Archived frame:** `data/scored_test.parquet` has SHA-256
`f5efd6781431f229685df6c154f1a6e124849a323e3c45d258a09cf10f331593`.
It is the v1.1.0 legacy frame and is **not reproducible** with the current
deterministic builder; it is retained for historical audit records only.

## 1.1 Source variants

| Frame | Raw copy | SHA-256 | Use |
|---|---|---|---|
| Archived protected | Kaggle `Base.csv` | `f5ef?` | v1.1.0 historical result; not reproducible |
| Current protected | Kaggle `Base.csv` | `7365?` | current same-source control |
| Current restricted | Kaggle `Base.csv` | `f37e?` | current same-source ablation |
| OpenML restricted | OpenML parquet | `9068?` | earlier restricted run; source differs |

The OpenML source is
`https://data.openml.org/datasets/0004/46646/dataset_46646.pq`; its local raw
hash is `ecf04c?`. It is not the same raw file as the Kaggle `Base.csv`.

## 2. Split

| Window | Months | Rows |
|---|---|---|
| Train | 0, 1, 2 | 397,039 |
| Validation | 3, 4 | 278,627 |
| Test | 5, 6 | 227,491 |
| Label delay | 1 month | — |

The split is chronological. The policy scores are fit on the train window; the
validation window is held out but not used for hyperparameter selection in the
reproduction script. The test window's labels are used only for the cross-fitted
nuisance outcome model in the evaluation, not for the policy scores.

## 3. Model parameters

| Model | Column | Parameters |
|---|---|---|
| Logistic regression (incumbent) | `p_fraud` | `C=10.0`, `max_iter=1000` |
| Random forest (diagnostic) | `p_fraud_rf` | `n_estimators=400`, `random_state=42` |
| LightGBM (candidate) | `p_fraud_lgbm` | `n_estimators=300`, `learning_rate=0.05`, `random_state=42`, deterministic, single-threaded |

The logistic regression is the V2 selected model; the LightGBM is the V2
candidate. The selection criterion in V2 was mean realized cost under the
policy, not classification accuracy.

## 4. Score-column hashes

| Column | SHA-256 | Mean |
|---|---|---|
| `p_fraud` | `8ee22212fb6a6a5c9b54bebc08fcf009e6508b26c4d1d09433c65cd0bfdf0996` | 0.010212 |
| `p_fraud_rf` | `6407a5c9b9328abee4fed6a24f72f86a5a44bea8657f5409e37a37455e0fa8e1` | 0.018620 |
| `p_fraud_lgbm` | `3023ad385d61e53ccb8513cbfda57829d89998465a77e717e0e7d3c87c77a035` | 0.011884 |

The per-column hashes let a reviewer check the scores even if a different
parquet writer changes the file-level hash.

## 5. Leakage controls

| Control | Implementation |
|---|---|
| Target excluded from features | `FEATURE_EXCLUDE` contains `fraud_bool` |
| Identifier excluded | `transaction_id` excluded |
| Time excluded | `month`, `label_month` excluded |
| Exposure excluded | `amount_proxy`, `proposed_credit_limit` excluded |
| Post-decision field excluded | `device_fraud_count` excluded |
| Split disjointness | train 0–2, validation 3–4, test 5–6; asserted in `tests/test_prepare_baf.py` |
| Test labels unused in fitting | the models fit on `train` only; the test frame is scored, not fitted |

The leakage controls are unit-tested in `tests/test_prepare_baf.py`.

## 6. What this does and does not prove

**Proves:** the benchmark frame is reproducible from the public raw file with the
recorded code and the recorded library versions; the split and the model
parameters are pinned; a library change that alters the scores is detectable.

**Does not prove:** that the V2 model selection was correct; that BAF resembles a
Philippine portfolio; that the scores are calibrated for a production cutoff.
Those remain limitations in [`DATA.md`](DATA.md) and [`THREATS.md`](THREATS.md).

## 7. Related documents

- Data card: [`DATA.md`](DATA.md)
- Data dictionary: [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md)
- Reproducibility: [`REPRODUCIBILITY.md`](REPRODUCIBILITY.md)
- Validation report: [`VALIDATION_REPORT.md`](VALIDATION_REPORT.md)
