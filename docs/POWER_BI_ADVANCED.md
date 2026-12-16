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
