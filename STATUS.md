# Insurance BI status

- [x] Official CMS archives downloaded and matched to one year/sample cohort
- [x] Full benchmark over Sample 2, 2008–2010
- [x] SQLite warehouse / row and exact-cent reconciliation
- [x] Six data-quality dimensions applied to eligible inputs
- [x] Business KPIs, five functional Streamlit dashboard tabs and CSV exports
- [x] Regression tests and reproducible aggregate evidence
- [ ] Power BI Desktop verified native workbook: deliberately deferred

Fresh Windows verification (Python 3.12.10): `.venv/Scripts/python.exe -m pytest -q` -> 14 passed. The official 64-bit Power BI Desktop installer was downloaded and installed, and the process launched. The managed computer surface did not expose a controllable native window, so no PBIX or DAX execution was claimed. A portable Google Cloud CLI 596.0.1 and BigQuery CLI 2.1.43 now run from a user-local directory. `gcloud auth list` returned no accounts and no project is configured, so BigQuery execution remains blocked by authorization.

Backlog audit: `export_power_bi()` already writes direct beneficiary-year, claim-fact, and date-dimension CSVs with stable keys and measures. The export checker now validates physical counts, duplicate keys, and orphan relationships. Native PBIX/DAX execution is not claimed.

## Advanced upgrade
- Forecasting, segmentation, anomaly monitoring, and three local BI CSV exports.
- PostgreSQL star warehouse with append-by-sample and repeat checks.
- Native Power BI Desktop, cloud BigQuery, and alternate Delta Lake remain unverified/deferred.
