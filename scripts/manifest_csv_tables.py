"""Create a deterministic manifest for exported BI CSV tables.

The manifest is intentionally schema-light: it records file identity, row count,
column names, null counts, and distinct counts for requested key columns. It does
not copy or publish source data.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def describe(path: Path, key_columns: tuple[str, ...] = ()) -> dict:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        columns = tuple(reader.fieldnames or ())
        missing_keys = [key for key in key_columns if key not in columns]
        if missing_keys:
            raise ValueError(f"{path.name}: missing key columns {missing_keys}")
        nulls = {column: 0 for column in columns}
        distinct = {column: set() for column in key_columns}
        rows = 0
        for row in reader:
            rows += 1
            for column in columns:
                if row.get(column, "") in (None, ""):
                    nulls[column] += 1
            for column in key_columns:
                distinct[column].add(row[column])
    return {
        "file": path.name,
        "sha256": sha256(path),
        "rows": rows,
        "columns": list(columns),
        "nulls": nulls,
        "distinct_keys": {column: len(values) for column, values in distinct.items()},
    }


def build_manifest(directory: Path, key_columns: tuple[str, ...] = ()) -> dict:
    files = sorted(directory.glob("*.csv"))
    return {"directory": str(directory), "tables": [describe(path, key_columns) for path in files]}

def validate_star_exports(directory: Path) -> dict:
    """Check physical cardinality, key uniqueness, and foreign-key coverage."""
    def rows(name):
        with (directory / name).open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))

    claims = rows("BI_Claims.csv")
    beneficiaries = rows("BI_BeneficiaryYear.csv")
    dates = rows("BI_Date.csv")
    beneficiary_keys = [row["beneficiary_year_key"] for row in beneficiaries]
    claim_keys = [row["claim_key"] for row in claims]
    date_keys = [row["service_date"] for row in dates]
    beneficiary_set, date_set = set(beneficiary_keys), set(date_keys)
    orphan_beneficiaries = sum(row["beneficiary_year_key"] not in beneficiary_set for row in claims)
    orphan_dates = sum(row["service_date"] not in date_set for row in claims)
    return {
        "claim_rows": len(claims), "beneficiary_year_rows": len(beneficiaries), "date_rows": len(dates),
        "duplicate_claim_keys": len(claim_keys) - len(set(claim_keys)),
        "duplicate_beneficiary_year_keys": len(beneficiary_keys) - len(set(beneficiary_keys)),
        "duplicate_service_dates": len(date_keys) - len(set(date_keys)),
        "orphan_beneficiary_year_keys": orphan_beneficiaries, "orphan_service_dates": orphan_dates,
        "valid": not any((len(claim_keys) - len(set(claim_keys)),
                          len(beneficiary_keys) - len(set(beneficiary_keys)),
                          len(date_keys) - len(set(date_keys)), orphan_beneficiaries, orphan_dates)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--key", action="append", default=[])
    args = parser.parse_args()
    manifest = build_manifest(args.directory, tuple(args.key))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"tables": len(manifest["tables"]), "output": str(args.output)}))


if __name__ == "__main__":
    main()
