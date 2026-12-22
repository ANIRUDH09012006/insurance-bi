# Upgrade backlog

- Native Power BI Desktop verification: no Windows/Desktop available; recreate from SQL exports and validate against the actual evidence ([handoff](docs/POWER_BI.md)). No verified PBIX.
- [x] Direct fact/dimension/date CSV export for a temporal Power BI star model is implemented by `src/advanced_analytics.py --export-star`; native PBIX/DAX execution remains external.
- Queue carrier and prescription events only as an explicit separate schema/grain. The benchmark covers two facility claim types, not the entire CMS sample's eight files or all Medicare.
- Add dictionary-backed reference code checks, independent claim ground truth (not public), unit-level accuracy, ongoing source freshness and verified true clinical length of stay. IQR signals are not a substitute for accuracy or fraud detection.
- Include per-field completeness/validity cause breakdowns, row-level quarantine export to local-only storage, and source-specific quality files if needed. Currently separate rule traces are in SQLite.
- Include independently selected enrollment age filters and optional diagnostic mapping. Current page shows age at service, not enrollment age.
- Add further hardware/repeated performance runs, full browser visual regression and a laptop/Windows reproducibility run if required. No comparative speed-up claim.

## Advanced path limitations
- No real anomaly labels are available, so no precision, recall or fraud claim.
- Forecasting reports one fixed historical holdout from a synthetic extract;
  sparse series and modern, real-world deployment remain unvalidated.
- The PostgreSQL path incrementally adds strict sample batches; no CDC,
  updates/deletion of previous batches, or Delta Lake evaluation. On this
  tested single-node workload PostgreSQL's manifest and transaction cover replay.
- The three local CSV relationship keys are checked; Power BI Desktop and
  BigQuery runtime, DAX execution and cloud deployment remain unverified.
