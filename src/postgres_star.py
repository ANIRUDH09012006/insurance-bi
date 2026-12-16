"""Incrementally publish an audited CMS SQLite batch into a local PostgreSQL star."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median
import sqlite3
from time import perf_counter

DDL = """
CREATE SCHEMA IF NOT EXISTS cms_star;
CREATE TABLE IF NOT EXISTS cms_star.batch(
 sample int PRIMARY KEY, fingerprint text UNIQUE NOT NULL, imported_at timestamptz DEFAULT now());
CREATE TABLE IF NOT EXISTS cms_star.date_dim(service_date date PRIMARY KEY, service_year int NOT NULL, month int NOT NULL);
CREATE TABLE IF NOT EXISTS cms_star.type_dim(claim_type text PRIMARY KEY);
CREATE TABLE IF NOT EXISTS cms_star.beneficiary_dim(
 sample int REFERENCES cms_star.batch, beneficiary text, coverage_year int, birth date, sex text, state text,
 PRIMARY KEY(sample, beneficiary, coverage_year));
CREATE TABLE IF NOT EXISTS cms_star.claim_fact(
 sample int, claim_type text REFERENCES cms_star.type_dim, claim text, segment text,
 beneficiary text, coverage_year int, service_date date REFERENCES cms_star.date_dim, end_date date,
 payment_cents bigint NOT NULL, provider text, diagnosis text,
 PRIMARY KEY(sample, claim_type, claim, segment),
 FOREIGN KEY(sample, beneficiary, coverage_year) REFERENCES cms_star.beneficiary_dim);
CREATE INDEX IF NOT EXISTS claim_type_service ON cms_star.claim_fact(sample, claim_type, service_date);
CREATE INDEX IF NOT EXISTS claim_beneficiary_year ON cms_star.claim_fact(sample, beneficiary, coverage_year);
"""
QUERIES = {
 "payment_by_year_type": """SELECT coverage_year,claim_type,COUNT(*),SUM(payment_cents)
 FROM cms_star.claim_fact WHERE sample=%s GROUP BY 1,2 ORDER BY 1,2""",
 "monthly_utilization": """SELECT d.service_year,d.month,f.claim_type,COUNT(*),COUNT(DISTINCT f.beneficiary)
 FROM cms_star.claim_fact f JOIN cms_star.date_dim d USING(service_date)
 WHERE sample=%s GROUP BY 1,2,3 ORDER BY 1,2,3""",
 "beneficiary_state_segments": """SELECT b.state,COUNT(*),SUM(f.payment_cents)
 FROM cms_star.claim_fact f JOIN cms_star.beneficiary_dim b USING(sample,beneficiary,coverage_year)
 WHERE sample=%s GROUP BY 1 ORDER BY 1""",
 "adjustment_mix": """SELECT claim_type,COUNT(*) FILTER(WHERE payment_cents<0),
 COUNT(*) FILTER(WHERE payment_cents=0),AVG(payment_cents),SUM(payment_cents) FILTER(WHERE payment_cents<0)
 FROM cms_star.claim_fact WHERE sample=%s GROUP BY 1 ORDER BY 1""",
}

def run(source, pg, repetitions=3):
    if repetitions < 1:
        raise ValueError("Repetitions must be positive")
    metadata = json.loads((source/"metrics.json").read_text())
    sample=int(metadata["sample"])
    with sqlite3.connect((source/"warehouse.sqlite").resolve().as_uri()+"?mode=ro",uri=True) as db:
        manifests=db.execute("SELECT sha256 FROM source_loads ORDER BY id").fetchall()
        fingerprint=hashlib.sha256(json.dumps(manifests).encode()).hexdigest()
        expected=db.execute("SELECT year,type,COUNT(*),SUM(cents) FROM fact GROUP BY 1,2 ORDER BY 1,2").fetchall()
        expected_dims=db.execute("SELECT COUNT(*) FROM dim").fetchone()[0]
        t=perf_counter()
        with pg.transaction(), pg.cursor() as cur:
            cur.execute("SET LOCAL max_parallel_workers_per_gather=0")
            if cur.execute("SHOW server_encoding").fetchone()[0] not in ("UTF8", b"UTF8"):
                raise ValueError("Use a PostgreSQL database created with UTF8 encoding")
            cur.execute("SELECT pg_advisory_xact_lock(48719201)")
            cur.execute(DDL)
            cur.execute("SELECT fingerprint FROM cms_star.batch WHERE sample=%s",(sample,))
            known=cur.fetchone()
            if known and known[0]!=fingerprint:
                raise ValueError("Same sample has a different source manifest; use a new warehouse for deliberate replacements")
            if not known:
                cur.execute("INSERT INTO cms_star.batch(sample,fingerprint) VALUES(%s,%s)",(sample,fingerprint))
                cur.execute("INSERT INTO cms_star.type_dim VALUES ('inpatient'),('outpatient') ON CONFLICT DO NOTHING")
                cur.execute("CREATE TEMP TABLE etl_dates (LIKE cms_star.date_dim) ON COMMIT DROP")
                with cur.copy("COPY etl_dates FROM STDIN") as copy:
                    for day, in db.execute("SELECT DISTINCT start FROM fact"):
                        copy.write_row((day,int(day[:4]),int(day[5:7])))
                cur.execute("INSERT INTO cms_star.date_dim SELECT * FROM etl_dates ON CONFLICT DO NOTHING")
                for table,sql in [
                    ("beneficiary_dim","SELECT ?,ben,year,NULLIF(birth,''),sex,state FROM dim"),
                    ("claim_fact","SELECT ?,type,claim,segment,ben,year,start,end,cents,provider,dx FROM fact")]:
                    with cur.copy(f"COPY cms_star.{table} FROM STDIN") as copy:
                        for row in db.execute(sql,(sample,)):
                            copy.write_row(row)
                cur.execute("ANALYZE cms_star.claim_fact")
                cur.execute("ANALYZE cms_star.beneficiary_dim")
            actual = cur.execute(QUERIES["payment_by_year_type"],(sample,)).fetchall()
            n=cur.execute("SELECT COUNT(*) FROM cms_star.beneficiary_dim WHERE sample=%s",(sample,)).fetchone()[0]
            if actual!=expected or n!=expected_dims:
                raise RuntimeError(f"PostgreSQL/SQLite controls do not reconcile: {actual!r} vs {expected!r}, beneficiary-years {n} vs {expected_dims}")
        seconds=perf_counter()-t
        timings={}
        with pg.transaction(), pg.cursor() as cur:
            cur.execute("SET LOCAL max_parallel_workers_per_gather=0")
            version=cur.execute("SHOW server_version").fetchone()[0]
            for name,query in QUERIES.items():
                cur.execute(query,(sample,)).fetchall() # warm-up separate
                elapsed=[]
                for _ in range(repetitions):
                    t=perf_counter()
                    rows=cur.execute(query,(sample,)).fetchall()
                    elapsed.append(round((perf_counter()-t)*1000,3))
                timings[name]={"median_client_ms":median(elapsed),"runs_ms":elapsed,"result_rows":len(rows)}
        return {"sample":sample,"status":"already_loaded" if known else "loaded",
            "postgres_version":version,"source_rows":metadata["source_rows"],
            "fact_rows":sum(r[2] for r in actual),"beneficiary_years":n,
            "payment_cents":sum(int(r[3]) for r in actual),"control_groups":len(actual),
            "reconciliation_exact":True,"publish_and_reconcile_seconds":round(seconds,3),"query_timings":timings}

def main():
    import psycopg
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path)
    p.add_argument("--repetitions",type=int,default=3)
    a=p.parse_args()
    # libpq reads PGHOST, PGPORT, PGDATABASE, PGUSER (no required credentials in code).
    with psycopg.connect() as conn:
        print(json.dumps(run(a.source,conn,a.repetitions),indent=2))

if __name__=="__main__":
    main()

