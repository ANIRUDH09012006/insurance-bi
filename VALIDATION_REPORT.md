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
