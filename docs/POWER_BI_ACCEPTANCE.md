# Power BI acceptance checklist

Use the three generated tables `BI_Claims`, `BI_BeneficiaryYear`, and `BI_Date`.
Create single-direction many-to-one relationships from `BI_Claims` to
`BI_BeneficiaryYear` on `beneficiary_year_key` and to `BI_Date` on
`service_date`. Keep the synthetic data banner visible on every report page.

## Required pages

1. Executive Overview
2. Claims Analysis
3. Beneficiary Segmentation
4. Expenditure
5. Data Quality and Governance

## Required measures

Verify each measure against the SQL baseline at the full dataset grain and for
each aligned coverage year.

| Measure | SQL field or rule | Parity requirement |
|---|---|---|
| enrolled_people | distinct beneficiary IDs in `BI_BeneficiaryYear` | exact integer |
| enrolled_beneficiary_years | rows in `BI_BeneficiaryYear` | exact integer |
| claim_segments | rows in `BI_Claims` | exact integer |
| unique_claims | distinct `claim_key` | exact integer |
| claiming_people | distinct beneficiary IDs in facts | exact integer |
| claiming_beneficiary_years | distinct beneficiary-year keys in facts | exact integer |
| record_payment_cents | sum of `payment_cents` | exact integer cents |
| mean_segment_cents | arithmetic mean of `payment_cents` | documented decimal tolerance |
| median_segment_cents | median of `payment_cents` | exact or documented half-cent tolerance |
| zero_payment_segments | count where cents equals zero | exact integer |
| negative_adjustment_segments | count where cents is below zero | exact integer |
| negative_adjustment_cents | sum of negative cents | exact integer cents |
| identified_providers | distinct nonblank provider codes | exact integer |
| mean_span_days | arithmetic mean of `span_days` | documented decimal tolerance |
| segments_per_beneficiary_year | claim segments divided by enrolled years | documented decimal tolerance |
| claims_per_beneficiary_year | unique claims divided by enrolled years | documented decimal tolerance |
| claiming_beneficiary_year_share_pct | claiming years divided by enrolled years times 100 | documented decimal tolerance |

## Filter policy

Coverage-year and state filters apply to both facts and beneficiary-year
dimensions. Claim-type filters apply to facts and preserve enrollment
denominators. Service-date and age filters return blank enrollment measures and
rates because the beneficiary-year denominator cannot be aligned to those
filters. The report must show the active filter state and the denominator rule.

## Evidence to save

- PBIX or PBIP report artifact
- Machine-readable result rows for all 17 measures at full scope and by aligned year
- Relationship and refresh screenshots or equivalent Desktop evidence
- Source manifest with hashes and row counts
- Exact parity report for counts and cents
- Desktop version and execution date
