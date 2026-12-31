# Marketplace Experimentation Intelligence

**Explore online:** [Intelligence Hub](https://sammiclever9.github.io/studios/marketplace-experimentation-intelligence/index.html) · [Launch Studio](https://sammiclever9.github.io/studios/marketplace-experimentation-intelligence/studio.html)

**Would a dispatch change be worth testing more widely if it increased both orders and late deliveries?** This independent, fully synthetic marketplace study uses a randomized switchback to examine that trade-off. It is not affiliated with an employer, and none of its figures are production or customer results.

![Paired estimates and 95% intervals: conversion gained 2.23 percentage points while late orders per arrival rose 0.39 points. The upper service-risk limit exceeds the permitted margin.](assets/findings.png)

### Try the project
Download the repository ZIP from **Code → Download ZIP** and extract it. Open **[Intelligence Hub](web/index.html)** for the two-minute decision brief, or **[Launch Studio](web/studio.html)** to change the metric, washout and zone type. On GitHub these relative links display source; the extracted pages run in any modern browser without a server, login, tracking or internet connection. **[Study protocol](docs/protocol.md) · [Data contract & BI guide](docs/data-contract.md) · [20-minute teaching lab](docs/teaching-lab.md)**

## V1.1: Plan the next experiment

**[Open the interactive design planner](https://sammiclever9.github.io/studios/marketplace-experimentation-intelligence/planner.html)** or open [the offline copy](web/planner.html) after downloading the repository. Choose the number of independent zone-day pairs, a true conversion change, a true late-order change and a variability setting. The planner asks how often a future synthetic trial would establish **both** benefit and acceptable service risk. It does not reconsider the V1 decision.

![Joint gate clearance rises more slowly under stress. At +1.50 pp conversion and +0.15 pp late orders, 480 pairs clear the reference planning screen, while even 640 do not clear it under stress.](assets/design-assurance.png)

At **+1.50 pp conversion** and **+0.15 pp late orders per arrival**, the reference model clears both gates in **33.64%** of trials with 160 pairs. At 480 pairs it clears them in **86.18%** (pointwise 95% Monte Carlo interval: 85.20% to 87.11%). This is the first tested size whose lower simulation bound reaches the 80% planning screen. In the stress case, even 640 pairs yield only **68.52%**. These results assume independent pairs and the chosen synthetic noise distribution, not a universal minimum sample size.

A larger trial is not a fix for a harmful policy. With 640 reference pairs, +1.50 pp conversion and a true +0.50 pp late-order increase, **0 of 5,000** simulated trials cleared both gates. The upper Monte Carlo bound is still about 0.08%, not zero risk.

[Method and interview Q&A](docs/planner-protocol.md) · [All 224 scenarios](results/planner/scenarios.csv) · [160 paired input contrasts](results/planner/pair_bank.csv) · [Replicate audit excerpt](results/planner/audit_draws.csv) · [Release history](CHANGELOG.md)

## Decision and evidence

| Stabilized B minus A | Estimate | 95% paired interval | Gate |
|---|---:|---:|---|
| Orders per 100 eligible arrivals | +2.23 pp | +1.31 to +3.14 | Lower bound above zero: passed |
| Late orders per 100 eligible arrivals | +0.39 pp | +0.17 to +0.62 | Upper bound below +0.35 pp: not passed |

**Hold expansion.** The estimated conversion gain is about two additional orders per 100 arrivals in an equally weighted shift. The data do not rule out a rise in late deliveries above the illustrative margin. That is not proof the true harm exceeds the margin. In a real study, investigate courier capacity and promise accuracy before designing a second test; do not re-label the exploratory segment as a successful rollout.

**Why switch rather than randomize shoppers?** Shoppers in the same small marketplace share couriers. Our hypothetical policy changes dispatch and promise-setting for *everyone in the zone* during a shift. We compare its two policies within each of 160 independently randomized zone-day pairs. The synthetic traffic totals 325,019 eligible arrivals; 250,598 remain after discarding the first 30 minutes of each shift for carryover. There are 160 coins, not 250,598 independent assignments.

## What the design changes

- **Randomization inference:** re-flipping AB/BA inside each zone-day (19,999 simulated schedules) gives a two-sided sharp-null conversion p-value of 0.00005, the Monte Carlo resolution. The interval above is an approximate paired, design-based interval for the *average* effect, not an inversion of that test.
- **Naive precision:** assuming the retained arrivals are independent gives +2.22 pp (95% interval +1.83 to +2.61), a much narrower interval. This benchmark also weights high-traffic periods more heavily; its agreement on the point estimate in this realization is incidental.
- **Transition sensitivity:** equal-shift conversion is +2.02 pp with no washout, +2.23 pp with 30 minutes and +2.21 pp with 60 minutes. Keeping the transition bin mixes previous and current policies; increasing the washout drops more clock time. Only the 30-minute result governs the decision.
- **Heterogeneity:** estimated conversion gains are +2.85 pp in tight-capacity zones versus +1.61 pp in balanced zones. The estimated *difference* is +1.24 pp (exploratory 95% interval −0.59 to +3.07), so the ordering is uncertain. Pooled descriptive late-order shares among orders were 11.74% (A) and 12.11% (B); these condition on an outcome affected by dispatch and are not the guardrail.

### Calibration: did the analysis respect the 160 coins?
We fixed one synthetic world, exposed its potential outcomes for validation only, and redrew 5,000 assignments. The primary estimator never uses unobserved potential outcomes in the example. Below are calibration results for the paired t interval/test and the deliberately naive pooled Wald benchmark; the sharp-null randomization p-value above is a separate test.

| Scenario | Paired analysis | Pooled-arrival benchmark |
|---|---:|---:|
| Sharp null: false-positive rate (nominal 5%) | 4.64% | 40.14% |
| Simulated alternative: covers equal-shift effect | 95.52% | Not comparable: different target |
| Simulated alternative: rejection at zero | 93.92% | 99.90% (test not calibrated) |

The fixed-world alternative has an equal-shift effect of **+1.63 pp**. The mean matched estimate over schedules is +1.62 pp; the displayed experiment's +2.23 pp is one possible realization. Monte Carlo standard errors for the two null rejection rates are 0.30 and 0.69 percentage points. Power of 93.92% is conditional on this world, effect and design, not a forecast for another experiment.

## Reproduce

Python 3.12; the exact library versions used are in `requirements.txt`. The data generator needs no downloads. Install the listed packages once in a virtual environment; subsequent runs can be offline.

```bash
python -m pip install -r requirements.txt
python run.py
python run_planner.py
python -m unittest discover -s tests -v
```

The original study entry point overwrites only the generated CSV, JSON, chart, HTML and checksum files listed in `results/SHA256SUMS.txt`. The chart's byte checksum can vary with rendering libraries/fonts; compare numeric outputs first. Data seed 27183; assignment seed 4487; permutation seed 8291; calibration seed 13731. Tests cover one assignment per pair, exposure mapping, fixed eligibility, counts, exact toy expectations, permutation boundaries and calibration.

| Location | Contents |
|---|---|
| `src/experiment.py` | Potential outcomes, paired allocation, exposure history, estimators, randomization test and calibration |
| `src/planner.py`, `src/planner_web.py` | Prospective paired simulator and self-contained design planner |
| `results/planner/` | Scenario counts, joint simulation intervals, paired inputs, audit excerpt and checksums |
| `src/publish.py` | Generates the two offline exhibits and PNG from the numerical results |
| `data/synthetic_zone_bins.csv` | 1,280 zone-shift-bin facts, including current and preceding policy |
| `results/` | Full-precision outputs, 160 pair differences, 18 explorer cells, calibration, checksums |
| `docs/` | Protocol, data dictionary, Power BI import notes and teaching activity |

### Assumptions and boundaries
The generator includes fixed pregiven arrivals, a shared demand shock within each shift, a zone-day shock, two capacity classes, and a one-bin carryover when dispatch policy switches. Synthetic potential counts share random numbers between arms, permitting finite-population truth checks. Within-bin individual competition is summarized by a shared policy response rather than an explicit courier network. There is no cross-zone movement, demand feedback, adaptive assignment, contagion beyond 30 minutes, absenteeism or learning. These simplifying assumptions make the demonstration auditable; real decisions require diagnostics and a new design validated on the target marketplace.

### Source notes
No outside dataset is used. The study design and implementation are original teaching examples, informed by:
- Bojinov, Simchi-Levi and Zhao, [Design and Analysis of Switchback Experiments](https://arxiv.org/abs/2009.00148): carryover, assignment-aware inference and design choices. This repository does **not** implement their minimax-optimal design.
- DoorDash Engineering, [Switchback Tests and Randomized Experimentation Under Network Effects](https://careersatdoordash.com/blog/switchback-tests-and-randomized-experimentation-under-network-effects-at-doordash/): an industry account of region-by-time randomization and marketplace interference. Reference for context, not an affiliation or source of numbers.

