# Critical Audit — 2026-11-28

**Scope:** current `main` after the restricted-feature negative result.
**Purpose:** record the credibility-threatening findings that a senior fintech
data scientist or ML engineer would notice first.
**Status key:** **Fixed** = corrected and verified; **Open** = still a risk;
**Blocked** = requires a person, data, or counsel.

---

## 1. Critical

### C1 — Source-copy sensitivity masqueraded as a feature-removal failure

**Finding:** the archived Kaggle protected frame at 100 `frej_050`
replications released **15 A/B decisions, all 15 correct**, but it is **not
reproducible** with the current deterministic builder. Rebuilding protected
scores from the same raw file releases **14/14 wrong**; restricted scores release
**13/13 wrong**. The OpenML copy fails with both feature sets too.
The true ranking flips between archived and rebuilt protected scores (keep
incumbent 100/100 vs prefer candidate 100/100).

**Why it matters:** the 13/13 result cannot be attributed to removing protected
attributes. The source and score-rebuild pipeline is a first-order reliability
variable, and the archived 15/15 pass is not reproducible. A reviewer will ask
which score artifact produced the headline.

**Status: Open.** The negative result is now labeled as an OpenML-copy failure,
not a clean feature-removal experiment. The exact Kaggle version and both
same-source feature sets remain unresolved.

### C2 — Protected attributes remain in the legacy feature pipeline

**Finding:** the original scores and several legacy configs use `customer_age`,
`employment_status`, and `income`. `prepare_baf.py` now excludes them by default;
`--include-protected` is legacy-only. The legacy configs still reproduce the
unsafe scores for the v1.1.0 record.

**Why it matters:** a new user following a legacy config can still reproduce the
ethically weaker model. The default preparation path is now safe.

**Status: Partially fixed.** Default preparation is safe; legacy configs are
labeled; the full restricted rerun of every paper experiment is not done.

### C3 — The BAF source version is not pinned

**Finding:** `BENCHMARK_PROVENANCE.md` records a raw SHA but not the Kaggle
version. The restricted frame came from OpenML and has a different raw hash; the
source-copy control now shows this is not cosmetic.

**Why it matters:** the source copy changes the true ranking and the audit
outcome. A reviewer cannot tell a version mismatch from a method failure.

**Status: Open; now the top release gate.** No BAF-suite run or feature claim
until both feature sets are rebuilt from one pinned raw file.

### C4 — `main` and the `v1.1.0` tag disagree

**Finding:** the title, source-copy control, license/plan changes, and paper
updates are on `main`; `v1.1.0` points to an earlier commit.

**Why it matters:** a reader who cites the tag gets different claims from a
reader who cites `main`.

**Status: Open.** No new tag was created; release decision pending.

## 2. High

### H1 — “Zero false certifications” was under-powered

**Finding:** the original audit released 2 decisions; 0/2 has a 95% upper bound
of 78%. An archived 100-replication `frej_050` frame released 15/15 correct,
but it is not reproducible and is not a certification.

**Status: Fixed.** Now reported as 0/2 with the interval, and the 15/15
extension is reported with its own limits.

### H2 — Data-use/portfolio ambiguity

**Finding:** CC BY-NC-SA 4.0 is non-commercial. Employment-directed portfolio use
is ambiguous; the project is on HOLD for that use.

**Status: Blocked.** Needs counsel or permission; recorded in D19 and
`DATA_USE_PLAN.md`.

### H3 — Publication license/availability statement is incomplete

**Finding:** the paper names the license and says data are not redistributed, but
does not give a full Kaggle data-availability statement.

**Status: Partially fixed.** A `NOTICE` and README carve-out exist; the paper
still needs the availability statement before submission.

### H4 — Default pipeline can still produce protected-feature scores

**Finding:** same root as C2. The default now excludes protected columns, but a
legacy config can still opt back in with `--include-protected`.

**Status: Partially fixed.** Safe default and explicit legacy flag exist; no
runtime refusal for a legacy config.

### H5 — Absolute local paths in provenance

**Finding:** `prepare_baf.py` writes `raw_path` and `output_path` into the
provenance sidecar; those can leak local paths.

**Status: Fixed.** The provenance stores basenames, not absolute paths.

### H6 — CI did not run lint

**Finding:** `ruff` was not in the dev dependencies or CI, and the tree had 25
lint errors.

**Status: Fixed.** `ruff` added to dev/CI; `ruff check .` passes.

### H7 — Stale status lines and counts

**Finding:** several canonical docs still said “v1.0.0” while the tree was at
v1.1.0 plus a negative result; test counts varied.

**Status: Fixed for the current-tree status lines and test/claim counts.** Some
historical documents intentionally retain old numbers.

### H8 - Paper/README claim language overstates safety

**Finding:** "zero false certifications" and "reliability profile" language
survived after the source-copy failure.

**Status: Partially fixed.** The paper abstract, limitations, README, RESULTS,
CLAIMS, and RELEASE_STATUS now report the source-copy control; the paper's
Results section names source sensitivity as the organizing result.

### H9 - False-certification bound formula was wrong for all-failure data

**Finding:** the summary used `1 - 0.05**(1/released)` for every audit, which is
the zero-failure upper bound. On 13/13 false certifications it produced 21%
instead of the correct one-sided 95% lower bound of 79% and upper bound of 100%.
The summary also hardcoded "20 replications" and "no false certifications".

**Status: Fixed.** Clopper-Pearson bounds and dynamic replication text are
implemented; `tests/test_summarize_audit.py` covers 0/2, 5/5, and 13/13.
`check_claims.py` now asserts the correct bounds.

## 3. Medium

### M1 — 60-rep negative result vs 100-rep extension

**Finding:** the first OpenML negative result was 5/5 on 20 `frej_050` draws.
The 100-draw extension is 13/13 (first-20 reuse plus 8/8 new), and a new seed
is 14/14. The archived Kaggle frame is 15/15 correct but not reproducible.

**Status: Fixed.** Canonical docs use the 100-rep extension.

### M2 — Case study and demo artifacts use different propensity paths

**Finding:** the case study now provides the known `e`; the demo uses estimated
`e`. This is intentional but easy to misread.

**Status: Fixed/documented.** Case A uses provided `e`; demo C uses estimated
`e` and is marked unavailable for propensity calibration.

### M3 — No test for the proposed materiality guard

**Finding:** the guard is a proposal only.

**Status: Withdrawn.** The source-copy control removed the basis for the 10% guard; do not enable it.

### M4 — No independent reproduction of the false certifications

**Finding:** the source-copy control is generated by this project; no independent
reviewer has reproduced the archived 15/15, current 14/14, or OpenML 14/14 result.

**Status: Blocked.** Needs an external reviewer or a second implementation.

### M5 — `paper/brief` and outreach packet can drift

**Finding:** brief status was stale; it now includes the negative result.

**Status: Partially fixed.** A full reviewer packet update is still pending.

## 4. Low

- Historical release notes intentionally retain old numbers.
- Some docs still use “v1.0.0” in body text; those are historical references.
- `CITATION.cff` version still names 1.1.0 while `main` is ahead; release
  decision pending.

## 5. What a hostile reviewer will ask first

1. “Why did 13/13 A/B releases fail?” — **C1**.
2. “Why are protected attributes still in the default pipeline?” — **C2/H4**.
3. “Which BAF version produced these numbers?” — **C3**.
4. “What exactly is in v1.1.0 versus `main`?” — **C4**.
5. “Show me the independent reproduction.” — **M4**.

Those five must be answered before any new release or submission.

## 6. Blocked tasks

These cannot be completed from the repository alone:

| Task | Owner | Why blocked |
|---|---|---|
| Two external readers | Owner | Requires reviewer names, consent, and time |
| One real-log/schema conversation | Owner | Requires a bank or fintech contact |
| Legal/counsel on portfolio/commercial use | Owner | Requires counsel or dataset-owner permission |
| Independent reproduction of 13/13 | External reviewer | Requires a second implementation/reviewer |
| Kaggle v2 raw-hash confirmation | Owner | Requires the exact Kaggle download/version |

No automated agent should fabricate these outcomes.
