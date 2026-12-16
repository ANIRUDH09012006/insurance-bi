"""Streaming CMS DE-SynPUF load, SQL validation, and aggregate exports."""
import csv
import hashlib
import io
import json
import math
import platform
import sqlite3
import time
import zipfile
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
try:
    import resource
except ImportError:
    resource = None

from .cms_bi import DEFINITIONS, prepare
from .cms_sources import CMS_DOWNLOADS, CMS_PAGE, inputs, member

SQL = Path(__file__).resolve().parent.parent/"sql"
BEN_FIELDS = ("DESYNPUF_ID","BENE_BIRTH_DT","BENE_SEX_IDENT_CD","SP_STATE_CODE",
              "BENE_HI_CVRAGE_TOT_MONS","BENE_SMI_CVRAGE_TOT_MONS")
CLAIM_FIELDS = ("DESYNPUF_ID","CLM_ID","SEGMENT","CLM_FROM_DT","CLM_THRU_DT","CLM_PMT_AMT",
                "PRVDR_NUM","ICD9_DGNS_CD_1")

@lru_cache(maxsize=60000)
def iso(raw):
    if len(raw)!=8 or not raw.isascii() or not raw.isdecimal():
        return None
    try:
        return date(int(raw[:4]),int(raw[4:6]),int(raw[6:])).isoformat()
    except ValueError:
        return None

@lru_cache(maxsize=50000)
def cents(raw):
    # Source field is decimal dollars; disallow non-finite, overprecise or unreasonable values.
    if not raw:
        return None
    try:
        value=Decimal(raw)
        if not value.is_finite() or abs(value)>Decimal("1000000000"):
            return None
        exact=value*100
        return int(exact) if exact==exact.to_integral_value() else None
    except (InvalidOperation,ValueError,OverflowError):
        return None

def months(raw):
    return int(raw) if raw in {str(n) for n in range(13)} else None

def load(db, root, sample):
    for kind, year, filename, stem in inputs(sample):
        path=root/filename
        with path.open("rb") as file:
            digest=hashlib.file_digest(file,"sha256").hexdigest()
        with zipfile.ZipFile(path) as archive:
            csvname=member(archive,stem)
            with archive.open(csvname) as raw, io.TextIOWrapper(raw,encoding="utf-8-sig",newline="") as handle:
                reader=csv.DictReader(handle)
                fields=BEN_FIELDS if kind=="beneficiary" else CLAIM_FIELDS
                missing=set(fields)-set(reader.fieldnames or ())
                if missing:
                    raise ValueError(f"{csvname} missing {', '.join(sorted(missing))}")
                load_id=db.execute("INSERT INTO source_loads(type,year,member,sha256,compressed_bytes,rows) VALUES(?,?,?,?,?,0)",
                            (kind,year,csvname,digest,path.stat().st_size)).lastrowid
                processed=0
                def rows():
                    nonlocal processed
                    for row in reader:
                        if None in row or any(row.get(f) is None for f in fields):
                            raise ValueError(f"{csvname}: malformed CSV width at line {reader.line_num}")
                        values=[row[f].strip() for f in fields]
                        # Keep raw source values for exact/conflicting-duplicate distinction across all fields.
                        payload=hashlib.sha256(json.dumps(list(row.values()),ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
                        processed+=1
                        if kind=="beneficiary":
                            b,birth,sex,state,a,bb=values
                            yield (load_id,b.upper(),year,birth,iso(birth),sex,state,a,bb,months(a),months(bb),payload)
                        else:
                            b,claim,segment,start,end,amount,provider,dx=values
                            a,z=iso(start),iso(end)
                            yield (load_id,kind,claim,segment,b.upper(),start,end,amount,a,z,int(a[:4]) if a else None,
                                   cents(amount),provider,dx,payload)
                names=("load_id,ben,year,raw_birth,birth,sex,state,raw_part_a,raw_part_b,part_a,part_b,payload"
                    if kind=="beneficiary" else
                    "load_id,type,claim,segment,ben,raw_start,raw_end,raw_payment,start,end,year,cents,provider,dx,payload")
                marks=",".join("?" for _ in names.split(","))
                table="stg_b" if kind=="beneficiary" else "stg_c"
                db.executemany(f"INSERT INTO {table}({names}) VALUES({marks})",rows())
                db.execute("UPDATE source_loads SET rows=? WHERE id=?",(processed,load_id))
    db.commit()

def quality(db):
    db.executescript((SQL/"cms_audit.sql").read_text())
    outlier_eligible=0
    fences=[]
    for kind,n in db.execute("SELECT type,COUNT(*) FROM fact GROUP BY type").fetchall():
        if n<30:
            continue
        def quantile(p):
            index=p*(n-1)
            low=math.floor(index)
            frac=index-low
            vals=[r[0] for r in db.execute(
              "SELECT cents FROM fact WHERE type=? ORDER BY cents LIMIT ? OFFSET ?",
              (kind,2 if frac else 1,low))]
            return vals[0]+frac*(vals[-1]-vals[0])
        q1,q3=quantile(.25),quantile(.75)
        if q3<=q1:
            continue
        low,high=q1-1.5*(q3-q1),q3+1.5*(q3-q1)
        fences.append(dict(type=kind,segments=n,q1_cents=q1,q3_cents=q3,lower_cents=low,upper_cents=high))
        outlier_eligible+=n
        db.execute("""INSERT INTO issues SELECT 'claim',src,'payment_iqr_fence','outlier_monitoring','warning'
                   FROM fact WHERE type=? AND (cents<? OR cents>?)""",(kind,low,high))
    db.commit()
    def count(sql, bindings=()):
        return db.execute(sql,bindings).fetchone()[0]
    rules = [
        ("completeness","beneficiary","stg_b","1"), ("completeness","claim","stg_c","1"),
        ("uniqueness","beneficiary","stg_b","ben<>'' AND year IS NOT NULL"),
        ("uniqueness","claim","stg_c","claim<>'' AND segment<>''"),
        ("validity","beneficiary","stg_b","1"),("validity","claim","stg_c","1"),
        ("consistency","claim","stg_c","start IS NOT NULL AND end IS NOT NULL"),
        ("referential_integrity","claim","stg_c","ben<>'' AND year BETWEEN 2008 AND 2010"),
        ("outlier_monitoring","claim",None,None),
    ]
    dimensions=[]
    for dim,kind,table,where in rules:
        eligible=count(f"SELECT COUNT(*) FROM {table} WHERE {where}") if table else outlier_eligible
        affected=count("SELECT COUNT(DISTINCT row_id) FROM issues WHERE dimension=? AND kind=?",(dim,kind))
        item=dict(dimension=dim,kind=kind,affected=affected,eligible=eligible,
                  rate_pct=100*affected/eligible if eligible else None)
        if dim=="uniqueness":
            dup="b_dups" if kind=="beneficiary" else "c_dups"
            item.update(duplicate_groups=count(f"SELECT COUNT(*) FROM {dup}"),
                surplus_rows=count(f"SELECT COALESCE(SUM(n-1),0) FROM {dup}"))
        dimensions.append(item)
    return dimensions, fences

def dictrows(db, sql, bindings=()):
    cur=db.execute(sql,bindings)
    keys=[col[0] for col in cur.description]
    return [dict(zip(keys,row)) for row in cur]

def csv_export(path, rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w",newline="",encoding="utf-8") as handle:
        writer=csv.DictWriter(handle,fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)

def run(root, out, sample=2):
    """Build a new auditable warehouse. Reuse source archives, not a prior output DB."""
    out.mkdir(parents=True,exist_ok=True)
    dbpath=out/"warehouse.sqlite"
    if dbpath.exists():
        raise FileExistsError(f"Refusing to overwrite {dbpath}; select a new run directory")
    t0=time.perf_counter()
    with closing(sqlite3.connect(dbpath)) as db:
        db.executescript((SQL/"cms_schema.sql").read_text())
        load(db,root,sample)
        t1=time.perf_counter()
        dimensions,fences=quality(db)
        t2=time.perf_counter()
        analyses=prepare(db)
        if db.execute("PRAGMA integrity_check").fetchone()!=("ok",) or db.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError("SQLite integrity check failed")
        sources=dictrows(db,"SELECT * FROM source_loads ORDER BY id")
        for source,(_,_,filename,stem) in zip(sources,inputs(sample),strict=True):
            source.update(filename=filename,url=f"{CMS_DOWNLOADS}/{stem}.zip")
        reconciliation=dictrows(db,"""SELECT s.id,s.type,s.year,s.member,s.rows raw,
          CASE WHEN s.type='beneficiary' THEN (SELECT COUNT(*) FROM dim WHERE load_id=s.id)
          ELSE (SELECT COUNT(*) FROM fact WHERE load_id=s.id) END accepted,
          CASE WHEN s.type='beneficiary' THEN (SELECT COUNT(DISTINCT b.id) FROM stg_b b JOIN issues q
           ON q.kind='beneficiary' AND q.row_id=b.id AND q.severity='error' WHERE b.load_id=s.id)
          ELSE (SELECT COUNT(DISTINCT c.id) FROM stg_c c JOIN issues q
           ON q.kind='claim' AND q.row_id=c.id AND q.severity='error' WHERE c.load_id=s.id) END quarantined
          FROM source_loads s ORDER BY s.id""")
        if any(s["raw"]!=s["accepted"]+s["quarantined"] for s in reconciliation):
            raise RuntimeError("Source-level count reconciliation failed")
        db_counts = db.execute("""SELECT (SELECT COUNT(*) FROM fact),(SELECT COUNT(*) FROM enriched),
            (SELECT COALESCE(SUM(cents),0) FROM fact),
            (SELECT COALESCE(SUM(s.cents),0) FROM stg_c s WHERE NOT EXISTS
            (SELECT 1 FROM issues WHERE kind='claim' AND row_id=s.id AND severity='error'))""").fetchone()
        if db_counts[0]!=db_counts[1] or db_counts[2]!=db_counts[3]:
            raise RuntimeError("Join or staged/accepted payment reconciliation failed")
        split=dictrows(db,"""SELECT (SELECT COALESCE(SUM(cents),0) FROM stg_c) raw_parseable_cents,
            (SELECT COALESCE(SUM(c.cents),0) FROM stg_c c WHERE EXISTS
             (SELECT 1 FROM issues WHERE kind='claim' AND row_id=c.id AND severity='error')) quarantined_parseable_cents,
            (SELECT COUNT(*) FROM stg_c WHERE cents IS NULL) nonparseable_or_blank_payments""")[0]
        if split["raw_parseable_cents"]!=db_counts[2]+split["quarantined_parseable_cents"]:
            raise RuntimeError("Raw payment reconciliation failed")
        checks=dict(integrity_check="ok",foreign_key_violations=0,
            fact_segments=db_counts[0],enriched_segments=db_counts[1],accepted_cents=db_counts[2],
            accepted_staged_cents=db_counts[3],**split)
        issues=dictrows(db,"""SELECT kind,dimension,rule,severity,COUNT(*) affected FROM issues
                              GROUP BY kind,dimension,rule,severity ORDER BY dimension,kind,rule""")
        for name,rows in {**analyses,"dq_metrics":dimensions,"dq_issues_summary":issues,
                "provenance":sources,"row_reconciliation":reconciliation,"iqr_fences":fences}.items():
            csv_export(out/(name+".csv"),rows if isinstance(rows,list) else [rows])
        (out/"kpi_definitions.json").write_text(json.dumps(DEFINITIONS,indent=2)+"\n")
        t3=time.perf_counter()
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if resource else None
    ram=(rss/1024 if platform.system()=="Linux" else rss/(1024**2)) if rss is not None and platform.system() in {"Linux","Darwin"} else None
    metrics=dict(source="CMS DE-SynPUF 2008–2010 (public synthetic, not actual patient records)",
      source_page=f"{CMS_PAGE}/de10-sample-{sample}",sample=sample, source_rows=sum(s["rows"] for s in sources),
      accepted_rows=sum(s["accepted"] for s in reconciliation), quarantined_rows=sum(s["quarantined"] for s in reconciliation),
      files=len(sources),quality_dimensions=len({q["dimension"] for q in dimensions if q["eligible"]}),
      defined_kpis=len(DEFINITIONS),kpis=analyses["kpis"],reconciliation=checks,
      seconds={"ingest":round(t1-t0,3),"quality_and_warehouse":round(t2-t1,3),
                 "aggregate_export_verify":round(t3-t2,3),"total":round(t3-t0,3)},
      peak_process_rss_mib=round(ram,2) if ram is not None else None,
      warehouse_bytes=dbpath.stat().st_size,python=platform.python_version(),sqlite=sqlite3.sqlite_version,
      environment=platform.platform())
    (out/"metrics.json").write_text(json.dumps(metrics,indent=2)+"\n")
    return metrics
