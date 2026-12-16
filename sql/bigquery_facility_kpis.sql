-- GoogleSQL template. BigQuery deployment was not executed.
-- Replace the placeholder project and dataset yourself, after budgeting and consent.
-- Load only generated CMS synthetic BI_Claims CSV with an explicit schema
-- (beneficiary_year_key STRING, service_date DATE, claim_type STRING,
--  claim_key STRING, segment STRING, payment_cents INT64).
-- Prefer a date-partitioned table and use a dry run first.
SELECT
  DATE_TRUNC(service_date, MONTH) AS service_month,
  claim_type,
  COUNT(*) AS claim_segments,
  COUNT(DISTINCT claim_key) AS unique_claims,
  SUM(payment_cents) AS payment_cents,
  COUNTIF(payment_cents < 0) AS adjustment_segments
FROM `example_project.example_dataset.facility_claims`
WHERE service_date >= @start_date AND service_date < @end_date
GROUP BY service_month, claim_type
ORDER BY service_month, claim_type;
