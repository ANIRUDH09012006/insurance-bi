-- GoogleSQL template. BigQuery deployment was not executed.
-- Replace the placeholder project and dataset after authorization.
-- Load generated CMS synthetic BI_Claims CSV with this explicit schema
-- (beneficiary_year_key STRING, service_date DATE, claim_type STRING,
--  claim_key STRING, segment STRING, payment_cents INT64,
--  beneficiary_id STRING, coverage_year INT64, provider_code STRING,
--  span_days INT64).
-- Prefer a date-partitioned table and use a dry run first.
SELECT
  coverage_year,
  claim_type,
  COUNT(*) AS claim_segments,
  COUNT(DISTINCT claim_key) AS unique_claims,
  SUM(payment_cents) AS payment_cents,
  COUNTIF(payment_cents < 0) AS adjustment_segments
FROM `example_project.example_dataset.facility_claims`
GROUP BY coverage_year, claim_type
ORDER BY coverage_year, claim_type;
