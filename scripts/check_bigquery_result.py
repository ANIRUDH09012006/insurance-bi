"""Compare a BigQuery aggregate result with local BI_Claims controls."""
from __future__ import annotations
import argparse
import csv
from collections import defaultdict
from pathlib import Path

FIELDS = ("coverage_year", "claim_type", "claim_segments", "unique_claims", "payment_cents", "adjustment_segments")

def controls_from_claims(path: Path) -> dict[tuple[str, str], dict[str, int]]:
    groups = defaultdict(lambda: {"claim_segments": 0, "unique_claims": set(), "payment_cents": 0, "adjustment_segments": 0})
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            key = (row["coverage_year"], row["claim_type"])
            item = groups[key]
            item["claim_segments"] += 1
            item["unique_claims"].add(row["claim_key"])
            cents = int(row["payment_cents"])
            item["payment_cents"] += cents
            item["adjustment_segments"] += cents < 0
    return {key: {"claim_segments": item["claim_segments"], "unique_claims": len(item["unique_claims"]),
                  "payment_cents": item["payment_cents"], "adjustment_segments": item["adjustment_segments"]}
            for key, item in groups.items()}

def controls_from_query(path: Path) -> dict[tuple[str, str], dict[str, int]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return {(row["coverage_year"], row["claim_type"]): {field: int(row[field]) for field in FIELDS[2:]}
                for row in csv.DictReader(handle)}

def compare(local: dict, queried: dict) -> dict:
    keys = sorted(set(local) | set(queried))
    mismatches = []
    for key in keys:
        if local.get(key) != queried.get(key):
            mismatches.append({"coverage_year": key[0], "claim_type": key[1], "local": local.get(key), "queried": queried.get(key)})
    return {"cells": len(keys), "mismatches": mismatches, "valid": not mismatches}

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("claims", type=Path)
    parser.add_argument("query_result", type=Path)
    args = parser.parse_args()
    print(compare(controls_from_claims(args.claims), controls_from_query(args.query_result)))

if __name__ == "__main__":
    main()
