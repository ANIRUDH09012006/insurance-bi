# Insurance Business Intelligence & Data Quality Warehouse | Python, SQLite/SQL, pandas, Streamlit, Plotly

- Processed 1.20M public synthetic Medicare records from five CMS archives in 60.8 seconds using a streaming SQLite ETL pipeline.
- Quarantined 11,795 incomplete or out-of-window claim rows by auditing six data-quality dimensions before warehouse loading.
- Reconciled 847,261 accepted claim segments and their exact payment totals across six year-by-service groups with an independent source CSV check.
- Built five interactive BI dashboards spanning 17 SQL-backed KPIs with validated filters and downloadable aggregate reports.

Numbers describe a local benchmark on official synthetic CMS data, not an
insurer's real operations. Runtime is one recorded Linux cloud CPU run; two
runs are published. No Power BI Desktop claim.
