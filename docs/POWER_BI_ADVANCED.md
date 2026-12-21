# Power BI advanced integration (Desktop not executed)
The advanced analytics command can export three local CSV tables from the verified synthetic warehouse. Import via Get Data > Text/CSV; set service_date to Date and payment_cents to Whole Number. Create single-direction many-to-one relationships from BI_Claims to BI_Date on service_date and to BI_BeneficiaryYear on beneficiary_year_key. Mark BI_Date as the date table; avoid connecting the dimensions to each other. Neither DAX runtime nor native .pbix was verified.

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
FROM \`project.dataset.BI_Claims\`
GROUP BY coverage_year, claim_type
ORDER BY coverage_year, claim_type
```

Compare every result row to the local Delta control report and save the
BigQuery job ID. Coverage year comes from the beneficiary-year key. Service
year remains available separately on the date dimension.
