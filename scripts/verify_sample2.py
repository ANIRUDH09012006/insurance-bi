"""Independent source-to-warehouse cross-check of this released Sample 2 benchmark.

The sample produced no duplicate/conflicting keys, orphan beneficiary-years,
or impossible chronology. An independent direct-CSV count/payment check of
known source exclusions is therefore sufficient to compare the two pipelines.
This is not a reusable replacement for the main quality engine.
"""
import argparse
import csv
from collections import Counter
from decimal import Decimal
import io
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile

def source_claims(path):
    raw=0
    counts=Counter()
    totals=Counter()
    key_seen=set()
    for kind in ("inpatient","outpatient"):
        with ZipFile(path/f"{kind}.zip") as archive:
            with archive.open(archive.namelist()[0]) as binary, io.TextIOWrapper(binary,newline="") as handle:
                for row in csv.DictReader(handle):
                    raw+=1
                    start=row["CLM_FROM_DT"]
                    year=int(start[:4]) if start else None
                    if year not in (2008,2009,2010) or not row["CLM_THRU_DT"]:
                        continue
                    key=(kind,row["CLM_ID"],row["SEGMENT"])
                    if key in key_seen:
                        raise ValueError("Unexpected duplicate CMS synthetic segment")
                    key_seen.add(key)
                    counts[(kind,year)]+=1
                    totals[(kind,year)]+=Decimal(row["CLM_PMT_AMT"])
    return raw,{key:(n,int(totals[key]*100)) for key,n in counts.items()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("data",type=Path)
    p.add_argument("run",type=Path)
    a=p.parse_args()
    raw,reference=source_claims(a.data)
    uri=(a.run/"warehouse.sqlite").resolve().as_uri()+"?mode=ro"
    with sqlite3.connect(uri,uri=True) as db:
        groups={(kind,year):(n,cents) for kind,year,n,cents in db.execute(
            "SELECT type,year,COUNT(*),SUM(cents) FROM fact GROUP BY type,year")}
        staged=db.execute("SELECT COUNT(*) FROM stg_c").fetchone()[0]
    if raw!=staged or reference!=groups:
        raise SystemExit("Independent source/warehouse reconciliation failed")
    print(json.dumps({"raw_claim_rows":raw,"verified_groups":len(reference),
       "verified_segments":sum(n for n,_ in reference.values()),
       "verified_payment_cents":sum(cents for _,cents in reference.values()),
       "exact_group_count_and_payment_match":True},indent=2))

if __name__=="__main__":
    main()
