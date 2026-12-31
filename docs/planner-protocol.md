# Design notebook: a second switchback trial

**Question.** If B truly changes conversion and late orders by specified amounts, how often would a *new* fixed-size trial clear both gates? This is a prospective planning exercise on synthetic inputs. Nothing here changes the V1 decision to hold expansion. The V1 calibration rerandomizes one fixed world; this planner samples future independent zone-day contrasts from a stated distribution.

## What a pair measures

In the design, one zone-day contains two adjacent shifts. One shift receives A and the other B, with a fair AB/BA assignment. Remove the first 30 minutes of both shifts. Within each retained shift, divide orders and late orders by *all eligible arrivals*. Both rates are expressed per 100 arrivals. For each metric, subtract the A rate from the B rate within the pair. The target is the equal-pair mean contrast across future zone-days; it is not a traffic-weighted shopper-level effect or a late-order rate among purchasers.

Before a real trial, fix the retained time window, the eligible population, baseline definition, estimands, harm margin, number of randomized pairs and gates. For the portfolio demonstration we carry forward the original analysis choices and specify the planning scenarios in source. This is not a claim of external preregistration. Eight zones on 20 days give 160 independent pairs only under the assumed independence; repeated zones and common calendar shocks may break that assumption in practice.

## Generating an artificial future

1. Recalculate both B minus A contrasts for the same 160 pairs from the synthetic V1 bin table. Join by pair ID and capacity class. Subtract each column's mean, so the reference distribution has exactly zero mean. The original effects are not silently reused as truth.
2. Sample zone-day rows independently and uniformly with replacement. Keep the two residuals and the capacity class together. This retains their empirical covariance, capacity mix in expectation, and non-normal shapes. A sampled pair is one future summary, **not** a literal cloned historical event. We do not regenerate arrival-level counts, refit a courier model or model day-to-day drift.
3. The reference setting uses the centered pair vectors as-is. The stress setting multiplies both by 1.35, then adds (+1.20,+0.30) pp for a tight-capacity draw or its negative for a balanced draw (the bank is split equally). Independently choose either (+0.75,+0.15) or its negative with equal probability to illustrate extra sequence-dependent variation remaining after washout. These deliberately mean-zero offsets preserve the input average effects. They are hypothetical stress settings, not estimates of persistent carryover. A persistent directional bias needs a new exposure model or a longer washout; extra pairs alone will not correct it.
4. Add the chosen true effects to the bivariate residuals: conversion in {0, 0.75, 1.50, 2.25} pp and late orders in {0, 0.15, 0.35, 0.50} pp. Sizes are 40, 80, 160, 240, 320, 480 and 640 pairs. Compute each paired mean and a two-sided 95% Student t interval using the sample standard deviation of the pair differences and n-1 degrees of freedom. This is an approximate interval for the future mean under independent pairs, not an exact randomization interval.
5. Pass benefit only when the lower conversion bound is strictly above zero. Pass safety only when the upper late-order bound is strictly below +0.35 pp. A cleared trial passes both. At a true conversion effect of zero or a true late-order increase of at least +0.35 pp, a joint pass is a false clearance. The nominal one-sided component error at its boundary is 2.5% for a calibrated two-sided 95% interval. We do not treat a joint pass as proof of safety.
6. Use 5,000 trial replicates per grid cell, seed 42613, with common random numbers across settings, effects and sizes. Sizes are nested within each replicate to stabilize comparisons; no adaptive stopping or interim assessment is simulated. Within each cell the replicate draws are independent. The 224 cells are *not* 1.12 million independent simulated data worlds. A pointwise 95% Wilson binomial interval quantifies the numerical uncertainty of the estimated joint probability, not the uncertainty in true effects, dependence or the transport of the synthetic noise bank to a live marketplace.

## Read the answer

At +1.50 pp conversion and +0.15 pp late orders, the 160-pair reference scenario passes benefit in 4,545 trials and safety in 2,073 trials. Only 1,682 trials pass both. The estimated joint clearance is 33.64% (32.34% to 34.96% Monte Carlo interval). At 480 pairs it is 86.18% (85.20% to 87.11%). This is the first **tested** reference size whose lower pointwise simulation bound reaches the 80% screen. We did not establish an exact minimum size. Under stress, even 640 pairs clear both gates in just 68.52% of trials (67.22% to 69.79%).

With 640 reference pairs and +1.50 pp conversion, true harm exactly at the +0.35 pp limit produces 117 false clearances out of 5,000 (2.34%; MC interval 1.96% to 2.80%). At +0.50 pp harm it produces zero; the two-sided Wilson interval still permits about 0.08%. The other boundary matters too: with no conversion effect and no late-order increase, 122 of 5,000 trials falsely clear (2.44%). These are scenario checks, not a bound on false-rollout risk under all possible real-world conditions.

The 80% screen is a planning aid. It evaluates only the supplied grid. Intervals across grid cells are pointwise, not a simultaneous confidence statement about the chosen size. No sample size is recommended for a policy assumed to fail a true gate.

## Audit trail

- `python run.py` reconstructs V1 from the published seeds and generates the expanded Hub and Studio links. No V1 outcome or decision was changed.
- `python run_planner.py` rebuilds the planner separately from `data/synthetic_zone_bins.csv`. Run from the repository root after installing `requirements.txt`.
- `results/planner/pair_bank.csv` contains the 160 uncentered reference contrasts. They can be checked directly against the V1 input. `scenarios.csv` gives all 224 settings, the three integer pass counts, denominator, marginal and joint probabilities, the joint Wilson interval and the false-rollout scenario flag.
- `audit_draws.csv` has the first ten replicate pairs of zero-effect interval bounds for every size and variability setting. Add the scenario effects to those zero-effect bounds to reconstruct the two pass flags. It is an audit excerpt, not the full evidence table. To reproduce every count, use `python run_planner.py --draws-file all-draws.csv.gz`; this regenerates all 70,000 trial summaries. `SHA256SUMS.txt` records the distributed outputs.
- The browser app filters precomputed results offline. It does not run new trials, request data, track users or send assumptions to a server.

## Interview questions

**Why not multiply the two gate pass rates?** The benefit and harm evidence come from the same shift pair. A high-conversion realization can also have more late orders per arrival. A product assumes independence and can give the wrong design assurance. At 160 reference pairs the product is about 37.7%; the measured joint rate is 33.64%.

**Why not add traffic instead of zone-days?** A thousand arrivals in one policy period still share the same assignment and operating environment. Added arrivals can improve measurement within that period but do not create independent policy assignments. This planner varies the number of pairs, not the number of rows.

**Could we make this a production launch recommendation?** Not from this study. Establish a tolerable harm margin with operations, check spillover and persistently shared shocks, build a representative blinded variance bank, specify analysis and a fixed sample size before collecting data, then apply the gate to the resulting trial. Estimated assurance is not a promise that customers will benefit.

**Does a failed safety gate show that the feature causes unacceptable delays?** No. A confidence interval that crosses the allowed limit does not rule out an unacceptable increase. It also does not establish that the true increase exceeds it. Report that uncertainty rather than calling the result safe or unsafe.

