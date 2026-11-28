# Decision Reliability Audit

**Status:** Post-hoc, 2026-11-28. **Not a pre-registered headline.**

100 replications per scenario; 100 bootstrap replicates per replication.
A **false certification** is a wrong directional decision graded A/B.
**Abstention** means the decision was withheld from release (not
necessarily that the point estimate was inconclusive).

## Overall

- n = **100**
- grades: **A 12 / B 2 / C 86**
- released A/B directional decisions: **14** of **100** (14%)
- directional decisions withheld: **2** of **16** (12%)
- identified directional accuracy (excluding gate-failed D): **0**/**16** (0%)
- all directional decisions, including gate-failed D: **16**, P0-correct **0** (0%)
- false certifications (released A/B and wrong): **14** of **14**; one-sided 95% bounds **[81%, 100%]**
- no A/B release (not a directional-decision rate): **86%**

## By scenario

| Scenario | n | Grades | Released | Released P0 acc. | False cert. | No A/B release |
|---|---:|---|---:|---:|---:|---:|
| `frej_050` | 100 | A 12 / B 2 / C 86 | 14 | 0% | 14 | 86% |

**Read:** the profile made **14 false certifications out of 14 releases**.
It withheld many close calls. That is the reliability trade-off: the
cost of caution is decision volume, not a confident wrong decision.
The sample is 100 replications per scenario; do not over-read the percentages.
