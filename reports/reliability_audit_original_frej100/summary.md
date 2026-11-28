# Decision Reliability Audit

**Status:** Post-hoc, 2026-11-28. **Not a pre-registered headline.**

100 replications per scenario; 100 bootstrap replicates per replication.
A **false certification** is a wrong directional decision graded A/B.
**Abstention** means the decision was withheld from release (not
necessarily that the point estimate was inconclusive).

## Overall

- n = **100**
- grades: **A 14 / B 1 / C 85**
- released A/B directional decisions: **15** of **100** (15%)
- directional decisions withheld: **4** of **19** (21%)
- identified directional accuracy (excluding gate-failed D): **19**/**19** (100%)
- all directional decisions, including gate-failed D: **19**, P0-correct **19** (100%)
- false certifications (released A/B and wrong): **0** of **15**; one-sided 95% bounds **[0%, 18%]**
- no A/B release (not a directional-decision rate): **85%**

## By scenario

| Scenario | n | Grades | Released | Released P0 acc. | False cert. | No A/B release |
|---|---:|---|---:|---:|---:|---:|
| `frej_050` | 100 | A 14 / B 1 / C 85 | 15 | 100% | 0 | 85% |

**Read:** the profile made no false certifications in this audit.
It withheld many close calls. That is the reliability trade-off: the
cost of caution is decision volume, not a confident wrong decision.
The sample is 100 replications per scenario; do not over-read the percentages.
