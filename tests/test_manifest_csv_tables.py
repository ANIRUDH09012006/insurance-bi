import json

from scripts.manifest_csv_tables import build_manifest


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
