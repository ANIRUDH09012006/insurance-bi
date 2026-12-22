# Validation report: official synthetic CMS Sample 2

## Workload and results

Five official archives (2008–2010 beneficiary summary files; inpatient and
outpatient claims). File provenance: [URLs and SHA-256](evidence/provenance.csv).
No raw CSV or local database is committed.

| Check | Observed |
|---|---:|
| Total rows staged | 1,202,914 |
| Raw claims | 859,056 |
| Accepted claim segments | 847,261 |
| Accepted beneficiary-years | 343,858 |
| Distinct accepted beneficiary IDs | 116,395 |
| Quarantined claim rows | 11,795 |
| Inpatient / outpatient accepted | 66,230 / 781,031 |
| Six DQ dimensions, denominator > 0 | 6 |
| IQR outlier signals kept in warehouse | 117,300 |
| Distinct year-by-service cells independently reconciled | 6 |
| Accepted source record payments in cents | 84,058,601,000 |
| SQL KPI definitions / dashboard tabs | 17 / 5 |
| SQLite foreign key violations | 0 |
| Regression tests | 7 passing |

The branch also includes a versioned correction ledger. It applies insert,
update and delete events under one SQLite transaction, ignores exact
replays, rejects stale versions, and rolls back the full batch on a conflict.
Two focused tests passed for these cases. This is a local correction engine;
it does not verify external CMS correction feeds.

The quarantined rows split into 11,261 with missing start/end fields and 534
with claim start years outside 2008–2010; neither is evidence of insurer error.
IQR outliers were 117,300 of 847,261 eligible segments (13.84%); this is an
exploratory flag, not fraud or demonstrated inaccuracy. Negative adjustments
were retained when otherwise valid. Raw, accepted and excluded counts match
for each file. The enriched join preserved fact count and integer cents.

The disjoint window/required-date exclusions were also reproduced independently
from archived CSV files; [verification](evidence/independent_verification.json)
matches both counts and exact monetary totals for all six year/type cells.
The [per-dimension audit](evidence/dq_metrics.csv), [rule counts](evidence/dq_issues_summary.csv),
[per-file counts](evidence/row_reconciliation.csv), [KPIs](evidence/kpis.csv)
and [definitions](evidence/kpi_definitions.json) are export artifacts.

## Performance

Measured twice with downloaded archives and a fresh output DB. Timer includes
Python parsing, SQLite staging and analysis, audits, verification and aggregate
exports. Excludes network download, Streamlit render and app startup. The
warehouse occupies 509,992,960 bytes; the overall Python process peak RSS is
an OS measurement, not free-memory requirements for the entire system.

- Run 1: 60.963 seconds; 104.74 MiB peak process RSS.
- Run 2: 60.811 seconds; 104.91 MiB peak process RSS.
- Run 2 phases: ingest 22.918 s; quality/warehouse 15.787 s;
  aggregate/export/verify 22.107 s. Independently rounded phases.
- Linux x86_64, Python 3.12.16, SQLite 3.55.0, AMD EPYC 9V74 cloud CPU.
  Single-process pipeline; no GPU or paid API. The benchmark is not a laptop
  SLA, speedup over an older implementation or promise of exact replay timing.
- [Benchmark table](benchmark_results.csv), [structured run](metrics.json).

## Reproduce and test

```bash
python -m src.cli download --sample 2
python -m src.cli build --sample 2 --out outputs/runs/cms-recheck
python scripts/verify_sample2.py data/cms-sample-2 outputs/runs/cms-recheck
python -m pytest -q
streamlit run app.py
```

Tests exercise independent fixture outcomes, duplicate/quarantine policies,
outlier eligibility/retention, ID/date/payment validation, exact SQL KPI tests,
bound filters and Streamlit tab/filter interaction. All metrics describe
synthetic CMS rows, not real patient records. Power BI Desktop was not tested.

## Advanced analytics evidence

The original local SQLite benchmark above is preserved. The advanced path
re-imports its verified fact and beneficiary-year grain into PostgreSQL
using streaming COPY in one transaction. Counts and integer payment totals
must match every year/type cell and beneficiary-year count. SQL timing uses
a warm-up followed by three client-observed fetches per statement. It is not
a database-only latency SLA, and it does not establish a speedup over SQLite.

Utilization rules (0, 1–2, 3–9, or 10+ accepted facility claim segments per
beneficiary-year) reconcile exactly to 343,858 beneficiary-years and 847,261
claim segments in 12 year/bucket cells. This is a descriptive segmentation,
not a learned clinical or customer-efficiency model.

For forecasting, evaluate the first 24 months as warm-up and predict January
through December 2010 one month at a time for each claim type. Only prior
actuals are seen before a prediction. The seasonal-level variant adjusts the
prior year's equivalent month by the median of the last three prior YoY
ratios. Baselines are prior-year naive and trailing three-month mean. The
following figures are observed on this synthetic historical split:

| Claim type | Prior-year naive WAPE | Trailing mean WAPE | Seasonal-level WAPE | Seasonal-level MAE |
|---|---:|---:|---:|---:|
| Inpatient | 86.933% | 23.487% | 20.001% | 225.257 segments |
| Outpatient | 85.748% | 19.352% | 17.453% | 2,529.018 segments |

WAPE divides summed absolute errors by total observed segments. These are
retrospective baseline comparisons, not a promise of generalization or model
selection on a separate validation set. Outlier monitoring is label-free:
3 of 24 month/type observations crossed the 3.5 robust-z threshold using
past seasonal residuals. This is not a clinical, fraud, or precision metric.

## Executed PostgreSQL, dashboard and local export checks

On local PostgreSQL 17.4, SQLite-to-PostgreSQL COPY plus
control checks loaded 847,261 claim segments and 343,858
beneficiary-years in 40.886 seconds. All
6 year/type controls matched exactly. Replaying the very same
source manifest skipped insertion and reverified all controls in
0.384 seconds. A different source sample has
not been tested in this benchmark.

| SQL query | Warm median fetch time (milliseconds) |
|---|---:|
| payment by year type | 345.780 |
| monthly utilization | 2429.948 |
| beneficiary state segments | 845.656 |
| adjustment mix | 312.574 |

The full dataset AppTest covered all five dashboard tabs and the new executive
panel. Local export verification checked all 847,261 fact rows, 343,858
beneficiary-year keys and 1,096 date keys, and re-summed payment cents. Nine
regression tests passed. See [advanced evidence](evidence/advanced/).
The publish timer excludes the previous audited SQLite build, query benchmark,
and any downloads. No Power BI Desktop or BigQuery execution was performed.

## Independent cloud replay

The five downloaded archives matched the published source digests. The
independent CSV-to-SQLite check reconciled all six year/type cells at exactly
847,261 segments and 84,058,601,000 cents. The row audit accounted for
1,202,914 staged rows and 11,795 quarantined claim rows. The quality table
contains six eligible dimensions. The CSV exports passed fact-to-dimension
key checks against 343,858 beneficiary-years and 1,096 calendar days. The
five Streamlit tabs and advanced forecast panel passed AppTest.

```bash
python -m src.cli download --sample 2
python -m src.cli build --sample 2
python -m scripts.verify_sample2 data/cms-sample-2 outputs/runs/cms-sample-2
python -m src.advanced_analytics outputs/runs/cms-sample-2 outputs/runs/cms-advanced --export-star
python -m scripts.check_advanced_run outputs/runs/cms-sample-2 outputs/runs/cms-advanced
```

The native Power BI Desktop workbook, BigQuery jobs and Delta Lake parity
checks still require verification in their respective environments.

## Delta fact replay

Delta Lake version 0 was materialized from the full 847,261-segment BI CSV
with delta-rs 1.2.1. It reproduced all six independently calculated
coverage-year/type counts and 84,058,601,000 total integer cents. The
publication utility verifies parity before exposing the output directory.
Native Power BI Desktop and BigQuery execution remain external checks.
## Cloud regression checkpoint

The local CMS, quality, KPI and advanced analytics regression suite passed
9 tests in the current checkout. The PostgreSQL star replay remains covered
by the passing CI workflow linked below; native Power BI Desktop and BigQuery
execution still require their respective external runtimes.
