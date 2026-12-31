# Data contract and BI use

All records are simulated aggregate counts. There are no customer records, external datasets, or company identifiers. The source of truth is the seeded generator in `src/experiment.py`.

## Fact grain
`data/synthetic_zone_bins.csv` has one row for one fictional zone and 30-minute bin. Primary key: (pair_id, shift, bin). Pair ID encodes zone × study day. The 1,280 rows cover 8 zones × 20 days × 2 shifts × 4 time bins. A day runs from 11:00 to 15:00 local synthetic time. No calendar dates or time zone conversion required.

| Field | Type / definition |
|---|---|
| zone, zone_type | Anonymous Z01–Z08; capacity before experiment, Balanced or Tight. |
| day, pair_id | Day 1–20 and independent randomization pair 1–160. |
| shift, bin | Shift 1–2 within pair, half-hour 1–4 within shift. |
| minute_of_day | Local start in minutes since midnight; 660 = 11:00. |
| treatment | Integer policy indicator: 0 incumbent, 1 candidate. Constant within shift. |
| previous_shift_treatment | Previous shift's rule; first shift takes 0 because of overnight reset. |
| arrivals | Nonnegative, eligible sessions before treatment, fixed in potential outcomes. |
| orders, late_orders | Integer counts, 0 ≤ late_orders ≤ orders ≤ arrivals. Late means modeled missed delivery promise; no actual delivery times collected. |

## Analysis tables
- `results/model_estimates.csv`: one row per metric × washout minutes × zone group. Metric orders = conversion; late_orders = burden. Estimate, lo, hi and SE are in pp. Pairs is the number of independent zone-day coins. All is not additive to the two subgroups.
- `results/conversion_pair_effects.csv`: one row per pair at the primary washout, with the B-minus-A percentage-point difference.
- `results/calibration.csv`: one row per alternative/null × method; coverage and rejection are fractions, not percentages. Missing entries are intentional: the pooled estimator has a different target under treatment heterogeneity.
- `results/summary.json`: canonical compact report with raw-precision numbers and decision gate. `results/SHA256SUMS.txt` records generated file identities.

**Power BI or spreadsheet:** import the CSV fact table for counts and group by treatment for descriptive totals. For the matched estimate/interval chart, import model_estimates.csv, set numeric values to **Don't summarize**, select exactly one row per series, and use lo/hi for error bars. Never add subgroup estimates, average bin percentages, or compare a pooled conditional lateness rate against the +0.35 pp limit. This project ships offline HTML, PNG and CSVs, not a native Power BI report.
