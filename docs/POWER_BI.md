# Power BI Desktop handoff (not verified)
The implemented dashboards run in Streamlit. No Power BI Desktop executable,
.pbix artifact, or DAX execution was available in the Linux benchmark environment.

For a Windows follow-up, import the aggregate CSV exports as Power Query queries:
`yearly.csv`, `monthly.csv`, `service.csv`, `age.csv`, `dq_metrics.csv`,
`row_reconciliation.csv`, and `provenance.csv`. Use one result grain per visual;
do not join pre-aggregated tables or sum distinct counts across segments/years.
Set cents to Whole Number and divide by 100 only for presentation. A full
filterable BI model requires exporting the synthetic fact and beneficiary-year
dimension with the same composite join key, which is deferred.

Verify summary cards with the published SQL benchmark: 847,261 segments,
343,858 beneficiary-years, $840,586,010 in source record payments, and 11,795
quarantined claims. Do not aggregate data-quality percentages as an average;
use each row's numerator/denominator at its stated grain. Clearly retain the
synthetic-data banner and note that clinical/geographic inference is inappropriate.
