# Insurance BI status

- [x] Official CMS archives downloaded and matched to one year/sample cohort
- [x] Full benchmark over Sample 2, 2008–2010
- [x] SQLite warehouse / row and exact-cent reconciliation
- [x] Six data-quality dimensions applied to eligible inputs
- [x] Business KPIs, five functional Streamlit dashboard tabs and CSV exports
- [x] Regression tests and reproducible aggregate evidence
- [ ] Power BI Desktop verified native workbook: deliberately deferred

Fresh Windows verification (Python 3.12.10): `.venv/Scripts/python.exe -m pytest -q` -> 12 passed. Native Power BI Desktop and authorized BigQuery remain blocked by unavailable external systems.

Backlog audit: `export_power_bi()` already writes direct beneficiary-year, claim-fact, and date-dimension CSVs with stable keys and measures; the direct export item is complete in source. Native PBIX/DAX execution is not claimed.

## Advanced upgrade
- Forecasting, segmentation, anomaly monitoring, and three local BI CSV exports.
- PostgreSQL star warehouse with append-by-sample and repeat checks.
- Native Power BI Desktop, cloud BigQuery, and alternate Delta Lake remain unverified/deferred.
