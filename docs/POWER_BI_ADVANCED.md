# Power BI advanced integration (Desktop not executed)
The advanced analytics command can export three local CSV tables from the verified synthetic warehouse. Import via Get Data > Text/CSV; set service_date to Date, coverage_year to Whole Number, and payment_cents to Whole Number. Create single-direction many-to-one relationships from BI_Claims to BI_Date on service_date and to BI_BeneficiaryYear on beneficiary_year_key. Mark BI_Date as the date table and avoid connecting the dimensions to each other. Native .pbix and DAX runtime evidence remain pending until Power BI Desktop is available.

DAX measures (add individually; untested in Desktop):
```dax
Claim Segments = COUNTROWS(BI_Claims)
Unique Claims = DISTINCTCOUNT(BI_Claims[claim_key])
Record Payments USD = DIVIDE(SUM(BI_Claims[payment_cents]), 100)
Mean Record Payment USD = DIVIDE([Record Payments USD], [Claim Segments])
Beneficiary Years = COUNTROWS(BI_BeneficiaryYear)
Negative Adjustments Count = CALCULATE([Claim Segments], BI_Claims[payment_cents] < 0)
```
The keys are unique for a single benchmark source cohort. Prefix with a sample ID before appending BI exports from multiple CMS samples.

## Reconcile with Delta or BigQuery

The reusable claims export stores cents as integers. For a locally verified
Delta fact, run the following with a fresh output directory.

```bash
python -m pip install -r requirements-delta.txt
python -m src.delta_fact outputs/runs/cms-advanced/BI_Claims.csv outputs/runs/cms-delta-fact
```

The command recalculates six year/type totals independently from the CSV and
only publishes the Delta directory after the table matches them. To check
the same counts in BigQuery, first load the CSV into an operator-authorized
dataset. Import identifiers and segment as STRING, service date as DATE and
payment cents as INT64. Replace the table reference with the authorized table.

```sql
SELECT
  CAST(SPLIT(beneficiary_year_key, ':')[OFFSET(0)] AS INT64) AS coverage_year,
  claim_type,
  COUNT(*) AS segments,
  SUM(payment_cents) AS payment_cents
FROM `project.dataset.BI_Claims`
GROUP BY coverage_year, claim_type
ORDER BY coverage_year, claim_type
```

Compare every result row to the local Delta control report and save the
BigQuery job ID. Coverage year comes from the beneficiary-year key. Service
year remains available separately on the date dimension.

## KPI parity checklist

The extended export includes beneficiary IDs, coverage year, provider code
and billed span in calendar days. Keep beneficiary IDs and provider codes
as text. Use coverage year from the beneficiary-year dimension when
checking enrollment and claims totals in the same denominator.

| SQL KPI | Draft Power BI measure |
|---|---|
| enrolled_people | `DISTINCTCOUNT(BI_BeneficiaryYear[beneficiary_id])` |
| enrolled_beneficiary_years | `COUNTROWS(BI_BeneficiaryYear)` |
| claim_segments | `COUNTROWS(BI_Claims)` |
| unique_claims | `DISTINCTCOUNT(BI_Claims[claim_key])` |
| claiming_people | `DISTINCTCOUNT(BI_Claims[beneficiary_id])` |
| claiming_beneficiary_years | `DISTINCTCOUNT(BI_Claims[beneficiary_year_key])` |
| record_payment_cents | `SUM(BI_Claims[payment_cents])` |
| mean_segment_cents | `AVERAGE(BI_Claims[payment_cents])` |
| median_segment_cents | `MEDIAN(BI_Claims[payment_cents])` |
| zero_payment_segments | `CALCULATE(COUNTROWS(BI_Claims), BI_Claims[payment_cents] = 0)` |
| negative_adjustment_segments | `CALCULATE(COUNTROWS(BI_Claims), BI_Claims[payment_cents] < 0)` |
| negative_adjustment_cents | `CALCULATE(SUM(BI_Claims[payment_cents]), BI_Claims[payment_cents] < 0)` |
| identified_providers | `DISTINCTCOUNTNOBLANK(BI_Claims[provider_code])` |
| mean_span_days | `AVERAGE(BI_Claims[span_days])` |
| segments_per_beneficiary_year | `DIVIDE([Claim Segments], [Enrolled Beneficiary Years])` |
| claims_per_beneficiary_year | `DIVIDE([Unique Claims], [Enrolled Beneficiary Years])` |
| claiming_beneficiary_year_share_pct | `100 * DIVIDE([Claiming Beneficiary Years], [Enrolled Beneficiary Years])` |

Cast empty provider codes to null during CSV import. Compare all measures
to the unfiltered `kpis.csv` and then apply an aligned coverage-year
filter. Keep enrollment-based rates off pages where a service-date or
claim-type filter changes only the claim numerator. Use `holdout_months.csv`
for the actual, seasonal-naive and seasonal-level forecast series, and
`dq_metrics.csv` for the six quality dimensions. Create report pages for
executive overview, claims, beneficiary segmentation, expenditures and
data quality. Execute and verify every measure in Desktop before describing
the result as a native Power BI report.
