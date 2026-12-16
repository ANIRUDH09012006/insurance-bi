# Insurance BI, Data Quality & Claims Forecasting | Python, PostgreSQL, SQLite, SQL, pandas, Streamlit, Plotly

- Processed 1.20M official synthetic Medicare records in 60.8 seconds using a streaming SQLite ETL pipeline and six data-quality checks.
- Reconciled 847,261 accepted claim segments and exact payment totals across six year-by-service groups in a PostgreSQL star warehouse.
- Achieved 20.0% inpatient and 17.5% outpatient WAPE on 24 rolling holdout predictions using a prior-only seasonal-level forecasting method.
- Built five SQL-backed BI dashboards covering 17 KPIs and segmented 343,858 beneficiary-years into four utilization groups.

Performance measured on a local single-worker cloud CPU run. Data are
synthetic; no clinical, fraud, Power BI Desktop or BigQuery validation claim.
