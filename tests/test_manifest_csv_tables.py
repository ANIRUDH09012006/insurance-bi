import json

from scripts.manifest_csv_tables import build_manifest, validate_star_exports
from scripts.check_bigquery_result import compare, controls_from_claims, controls_from_query


def test_manifest_records_identity_counts_and_nulls(tmp_path):
    (tmp_path / "BI_Claims.csv").write_text(
        "claim_key,payment_cents\nA,100\nB,\nA,50\n", encoding="utf-8"
    )
    result = build_manifest(tmp_path, ("claim_key",))
    table = result["tables"][0]
    assert table["rows"] == 3
    assert table["distinct_keys"] == {"claim_key": 2}
    assert table["nulls"]["payment_cents"] == 1
    assert len(table["sha256"]) == 64


def test_manifest_is_json_serializable(tmp_path):
    (tmp_path / "BI_Date.csv").write_text("service_date\n2020-01-01\n", encoding="utf-8")
    result = build_manifest(tmp_path)
    assert json.loads(json.dumps(result))["tables"][0]["rows"] == 1

def test_star_validation_checks_keys_and_orphans(tmp_path):
    (tmp_path / "BI_Claims.csv").write_text("beneficiary_year_key,service_date,claim_key,payment_cents\n2020:A,2020-01-01,C1,10\n", encoding="utf-8")
    (tmp_path / "BI_BeneficiaryYear.csv").write_text("beneficiary_year_key\n2020:A\n", encoding="utf-8")
    (tmp_path / "BI_Date.csv").write_text("service_date\n2020-01-01\n", encoding="utf-8")
    result = validate_star_exports(tmp_path)
    assert result["valid"] and result["claim_rows"] == 1

def test_bigquery_result_matches_local_controls(tmp_path):
    claims = tmp_path / "BI_Claims.csv"
    result = tmp_path / "query.csv"
    claims.write_text("coverage_year,claim_type,claim_key,payment_cents\n2008,inpatient,C1,10\n2008,inpatient,C2,-2\n", encoding="utf-8")
    result.write_text("coverage_year,claim_type,claim_segments,unique_claims,payment_cents,adjustment_segments\n2008,inpatient,2,2,8,1\n", encoding="utf-8")
    assert compare(controls_from_claims(claims), controls_from_query(result))["valid"]
