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
