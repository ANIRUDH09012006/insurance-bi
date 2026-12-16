# Insurance Business Intelligence & Data Quality Warehouse

Local, CPU-only project using **Python, SQLite/SQL, pandas, Streamlit, and Plotly**.
It turns public synthetic CMS Medicare records into a reproducible warehouse,
quality audit, exact-cents business metrics, and five aggregate dashboards.

## Reproduce

Requires Python 3.11+ and about 1 GB free disk space for download, warehouse and
processing. Downloading official archives requires internet; after that, builds
and dashboards work offline. Tested with Python 3.12 and SQLite 3.55 on Linux.

```bash
python -m venv .venv
source .venv/bin/activate         # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m src.cli download --sample 2
python -m src.cli build --sample 2
python -m pytest -q
streamlit run app.py
```

The downloader checks the CSV member name against the selected sample before
using it. Defaults are `data/cms-sample-2` and `outputs/runs/cms-sample-2`; pass
`--data PATH` and `--out PATH` to override. Select the same run directory in the
Streamlit sidebar. Builds refuse to overwrite an existing warehouse; use a fresh
output directory for each repeat performance measurement.

## Source and scope

[CMS DE-SynPUF Sample 2](https://www.cms.gov/data-research/statistics-trends-and-reports/medicare-claims-synthetic-public-use-files/cms-2008-2010-data-entrepreneurs-synthetic-public-use-file-de-synpuf/de10-sample-2):
three annual beneficiary summary files and two facility claim files (inpatient
and outpatient). The implementation uses one consistently matched sample.
Sample 1 was not used: the 2010 beneficiary link on that CMS page redirected
to a different sample and the expected Sample 1 direct archive returned 404
when checked. SHA-256, URLs and source counts are in [evidence](evidence/).

The data was published by CMS as synthetic. Do not infer actual patient,
medical, insurance, or Medicare results; the dashboard is not a claims system.
Carrier and drug events are out of scope. Payment is the reported CLM_PMT_AMT
field and does not represent full costs. A claim span is not clinical length
of stay. Year-over-year values are descriptive of this extract, affected by
the published 2010 sample composition and attrition.

## Pipeline

1. Stream CSVs from ZIPs into SQLite staging, preserving selected raw values
   and a digest of each full source row so identical and conflicting duplicates
   are distinguishable. Normalized amounts are integer cents.
2. SQL checks source completeness, uniqueness, validity, consistency and
   referential integrity. Identical duplicate surplus is removed, conflicting
   duplicate groups are quarantined; anomalies are recorded by source-row ID.
3. Populate beneficiary-year and typed claim-segment tables. SQL foreign keys
   enforce the beneficiary + service start year relationship. Keep negative
   adjustments and IQR outliers unless another exclusion rule applies. Compute
   IQR fences per type only when there are at least 30 records and IQR > 0.
4. Reconcile counts per archive, exact accepted payment cents and one-to-one
   fact/enriched rows; verify SQLite integrity and foreign keys. Write only
   compact aggregate benchmark artifacts to GitHub.
5. Provide a read-only dashboard warehouse view, bounded SQL filters, 17
   named KPIs and CSV download of aggregate tables. The five dashboards are:
   Executive Overview, Claims Analysis, Beneficiary Segmentation, Expenditure,
   and Data Quality & Governance. Enrollment denominators are suppressed when
   age/date filters cannot be aligned with the beneficiary-year denominator.

See [validation and reproducible metrics](VALIDATION_REPORT.md),
[CV pointers](CV_POINTERS.md), and [upgrade backlog](UPGRADE_BACKLOG.md).

## Advanced PostgreSQL and analytics

The local path is **CMS archives → audited SQLite snapshot → transactional
PostgreSQL star schema → SQL aggregates**. A separate reproducible command
computes utilization segments, rolling monthly forecasts and unsupervised
anomaly flags, optionally creating three Power BI-compatible CSVs.

```bash
python -m pip install -r requirements-postgres.txt
# Start an isolated local PostgreSQL database; configure PGHOST, PGPORT,
# PGUSER and PGDATABASE for a role permitted to create a schema.
python -m src.postgres_star outputs/runs/cms-sample-2
python -m src.advanced_analytics outputs/runs/cms-sample-2 outputs/runs/cms-advanced --export-star
python -m scripts.check_advanced_run outputs/runs/cms-sample-2 outputs/runs/cms-advanced
```

PostgreSQL stores one claim segment per sample, date and claim-type dimensions,
and a beneficiary-year dimension. Identical source manifests re-run without
inserting facts, and the row, cent, and beneficiary-year controls still run.
The application rejects changed manifests under an existing sample ID; it never
replaces an existing batch silently. New-sample insertion is designed but the
published benchmark measures one Sample 2 batch and its duplicate replay.
The advanced Streamlit executive panel is separate from its five existing tabs.
The CSVs are local-only. See [Power BI](docs/POWER_BI_ADVANCED.md) and
[BigQuery SQL](sql/bigquery_facility_kpis.sql) for templates, not tested cloud integrations.
