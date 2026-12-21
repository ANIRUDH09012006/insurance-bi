"""Temporal evaluation, utilization segmentation, and local BI export."""
import argparse
from collections import defaultdict
from contextlib import closing
import csv
import json
from pathlib import Path
from statistics import mean, median
import sqlite3
from time import perf_counter

SEGMENT_SQL = """
WITH per_year AS (
 SELECT d.year,d.ben,COUNT(f.claim) n,COALESCE(SUM(f.cents),0) cents
 FROM dim d LEFT JOIN fact f USING(ben,year) GROUP BY d.year,d.ben
), bucketed AS (
 SELECT *,CASE WHEN n=0 THEN 'No facility claims' WHEN n<=2 THEN '1-2 segments'
  WHEN n<=9 THEN '3-9 segments' ELSE '10+ segments' END segment FROM per_year
)
SELECT year,segment,COUNT(*) beneficiary_years,SUM(n) claim_segments,SUM(cents) payment_cents
FROM bucketed GROUP BY year,segment ORDER BY year,segment
"""

def one_step_at_a_time(values):
    """Fixed 24-month warm-up; use only observations preceding each prediction."""
    if len(values)<25:
        raise ValueError("Need at least 25 consecutive monthly observations")
    history=list(values[:24])
    result=[]
    for i,actual in enumerate(values[24:],24):
        seasonal=history[-12]
        level=mean(history[-3:])
        prior_yoy=[history[-j]/history[-j-12] for j in (1,2,3) if history[-j-12]>0]
        adjusted=seasonal*median(prior_yoy) if prior_yoy else seasonal
        past=[history[j]-history[j-12] for j in range(12,i)]
        center=median(past)
        spread=median([abs(r-center) for r in past])
        score=0.67448975*(actual-seasonal-center)/spread if spread>0 else None
        result.append(dict(actual=actual, seasonal_naive=seasonal, trailing_mean=level, seasonal_level=adjusted,
                           anomaly_robust_z=score, anomaly_flag=abs(score)>=3.5 if score is not None else None))
        history.append(actual)
    return result

def write_query(db,path,sql):
    cur=db.execute(sql)
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f)
        w.writerow([c[0] for c in cur.description])
        w.writerows(cur)

def export_power_bi(db, out):
    # Actual source IDs remain synthetic. This optional export stays local.
    write_query(db,out/"BI_BeneficiaryYear.csv","""SELECT year||':'||ben beneficiary_year_key,
        year,sex,state,ben beneficiary_id FROM dim""")
    write_query(db,out/"BI_Claims.csv","""SELECT year||':'||ben beneficiary_year_key,
        start service_date,type claim_type,type||':'||claim claim_key,segment,cents payment_cents,
        ben beneficiary_id,year coverage_year,provider provider_code,
        CAST(julianday(end)-julianday(start) AS INTEGER) span_days
        FROM fact""")
    write_query(db,out/"BI_Date.csv","""WITH RECURSIVE date_span(day, last_day) AS
        (SELECT MIN(start), MAX(start) FROM fact UNION ALL
         SELECT DATE(day,'+1 day'), last_day FROM date_span WHERE day<last_day)
        SELECT day service_date, CAST(substr(day,1,4) AS INTEGER) year FROM date_span WHERE day IS NOT NULL""")


def monthly_data(db):
    runs=defaultdict(list)
    for kind,month,n in db.execute(
      "SELECT type,substr(start,1,7),COUNT(*) FROM fact GROUP BY 1,2 ORDER BY 1,2"):
        runs[kind].append((month,n))
    if not runs:
        raise ValueError("Warehouse has no eligible claims")
    return runs

def advanced(source,out,export_star=False):
    out.mkdir(parents=True,exist_ok=True)
    t=perf_counter()
    with closing(sqlite3.connect((source/"warehouse.sqlite").resolve().as_uri()+"?mode=ro",uri=True)) as db:
        seg=list(db.execute(SEGMENT_SQL))
        expected=db.execute("SELECT COUNT(*) FROM dim").fetchone()[0]
        claims,cents=db.execute("SELECT COUNT(*),COALESCE(SUM(cents),0) FROM fact").fetchone()
        if (sum(r[2] for r in seg),sum(r[3] for r in seg),sum(r[4] for r in seg)) != (expected,claims,cents):
            raise RuntimeError("Segmentation did not reconcile")
        write_query(db,out/"utilization_segments.csv",SEGMENT_SQL)
        runs=monthly_data(db)
        results=[]
        scores={}
        for kind, series in runs.items():
            months, values = zip(*series)
            indices = [int(s[:4])*12+int(s[5:]) for s in months]
            if any(b!=a+1 for a,b in zip(indices,indices[1:])):
                raise ValueError("Missing calendar months; this benchmark does not impute")
            records=one_step_at_a_time(values)
            scores[kind]={}
            for key in ("seasonal_naive","trailing_mean","seasonal_level"):
                errors=[abs(r["actual"]-r[key]) for r in records]
                scores[kind][key]={"mae_segments":round(mean(errors),3),
                    "wape_pct":round(100*sum(errors)/sum(r["actual"] for r in records),3)}
            results.extend(dict(claim_type=kind,month=month,**r) for month,r in zip(months[24:],records))
        with (out/"holdout_months.csv").open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)
        analytic_time=perf_counter()-t
        if export_star:
            export_power_bi(db, out)
    m={"beneficiary_years":expected,"segments":claims,"utilization_buckets":len({r[1] for r in seg}),
       "segment_year_cells":len(seg),"segmentation_reconciles":True,
       "holdout_periods":len(results),"holdout_start":min(r["month"] for r in results),
       "holdout_end":max(r["month"] for r in results),"forecast":scores,
       "anomaly_flags":sum(r["anomaly_flag"] is True for r in results),
       "anomaly_eligible_periods":sum(r["anomaly_flag"] is not None for r in results),
       "anomaly_labels_available":False,"local_bi_csv_exports":3 if export_star else 0,
       "analytics_seconds":round(analytic_time,3)}
    (out/"metrics.json").write_text(json.dumps(m,indent=2)+"\n")
    return m

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("out",type=Path)
    parser.add_argument("--export-star",action="store_true")
    a=parser.parse_args()
    print(json.dumps(advanced(a.source,a.out,a.export_star),indent=2))

if __name__=="__main__":
    main()
