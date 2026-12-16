"""Bound-filter SQL KPI and dashboard aggregates; no row-level outputs."""
from dataclasses import dataclass
from datetime import date

@dataclass(frozen=True)
class Filters:
    years: tuple[int,...] = ()
    claim_type: str | None = None
    state: str | None = None
    start: str | None = None
    end_exclusive: str | None = None
    age_band: str | None = None

AGE = """CASE WHEN age IS NULL OR age<0 OR age>120 THEN 'Unknown'
WHEN age<18 THEN '<18' WHEN age<45 THEN '18–44' WHEN age<65 THEN '45–64'
WHEN age<75 THEN '65–74' WHEN age<85 THEN '75–84' ELSE '85+' END"""

DEFINITIONS = {
    "enrolled_people": "Distinct persons in accepted beneficiary-year dimension.",
    "enrolled_beneficiary_years": "Rows in accepted beneficiary-year dimension.",
    "claim_segments": "Rows in fact at (claim type, claim ID, segment) grain.",
    "unique_claims": "Distinct (claim type, claim ID) combinations.",
    "claiming_people": "Distinct accepted beneficiary IDs in filtered facts.",
    "claiming_beneficiary_years": "Distinct (beneficiary ID, coverage year) in filtered facts.",
    "record_payment_cents": "Exact sum of the source CLM_PMT_AMT field in cents; not total Medicare spending.",
    "mean_segment_cents": "Arithmetic mean record payment cents per accepted claim segment.",
    "median_segment_cents": "Median of accepted record payment cents, average of middle two if even.",
    "zero_payment_segments": "Count of accepted segments with zero record payment.",
    "negative_adjustment_segments": "Count of accepted segments with negative record payment.",
    "identified_providers": "Distinct nonblank source provider codes.",
    "mean_span_days": "Mean calendar-day difference between claim end and start; not clinical length of stay.",
    "segments_per_beneficiary_year": "Claim segments / beneficiary-years; displayed only for aligned filters.",
    "claims_per_beneficiary_year": "Distinct claim IDs by type / beneficiary-years; only aligned filters.",
    "claiming_beneficiary_year_share_pct": "Claiming beneficiary-years / all eligible beneficiary-years × 100.",
    "negative_adjustment_cents": "Sum of accepted negative record payments in signed cents.",
}

def prepare(db, f=Filters(), min_group=10):
    if f.claim_type is not None and f.claim_type not in ("inpatient","outpatient"):
        raise ValueError("Unknown claims category")
    for boundary in (f.start, f.end_exclusive):
        if boundary:
            date.fromisoformat(boundary)
    if f.start and f.end_exclusive and f.start >= f.end_exclusive:
        raise ValueError("Start must be before the exclusive end")
    db.execute("DROP TABLE IF EXISTS temp.selection")
    db.execute("DROP TABLE IF EXISTS temp.enrollment")
    where, params, dw, dp = [], [], [], []
    def add(out, p, cond, value):
        out.append(cond); p.append(value)
    if f.years:
        question = "year IN ("+",".join("?" for _ in f.years)+")"
        where.append(question); params.extend(f.years)
        dw.append(question); dp.extend(f.years)
    if f.claim_type:
        add(where,params,"type=?",f.claim_type)
    if f.state:
        add(where,params,"state=?",f.state)
        add(dw,dp,"state=?",f.state)
    if f.start:
        add(where,params,"start>=?",f.start)
    if f.end_exclusive:
        add(where,params,"start<?",f.end_exclusive)
    if f.age_band:
        add(where,params,AGE+"=?",f.age_band)
    valid = lambda q: (" WHERE " + " AND ".join(q)) if q else ""
    db.execute("CREATE TEMP TABLE selection AS SELECT *, "+AGE+" AS age_band FROM enriched"+valid(where), params)
    db.execute("CREATE TEMP TABLE enrollment AS SELECT * FROM dim"+valid(dw), dp)
    def query(sql, bindings=()):
        cur = db.execute(sql, bindings)
        keys = [x[0] for x in cur.description]
        return [dict(zip(keys,row)) for row in cur.fetchall()]
    k = query("""SELECT COUNT(*) claim_segments,COUNT(DISTINCT ben) claiming_people,
      COALESCE(SUM(cents),0) record_payment_cents,AVG(cents) mean_segment_cents,
      COUNT(CASE WHEN cents=0 THEN 1 END) zero_payment_segments,
      COUNT(CASE WHEN cents<0 THEN 1 END) negative_adjustment_segments,
      COUNT(DISTINCT NULLIF(provider,'')) identified_providers,AVG(duration_days) mean_span_days,
      COALESCE(SUM(CASE WHEN cents<0 THEN cents END),0) negative_adjustment_cents,
      (SELECT COUNT(*) FROM (SELECT DISTINCT type,claim FROM selection)) unique_claims,
      (SELECT COUNT(*) FROM (SELECT DISTINCT ben,year FROM selection)) claiming_beneficiary_years
      FROM selection""")[0]
    n=k["claim_segments"]
    k["median_segment_cents"] = query("""SELECT AVG(cents) m FROM
      (SELECT cents FROM selection ORDER BY cents LIMIT ? OFFSET ?)""",
      (1 if n%2 else 2,max(0,(n-1)//2)))[0]["m"]
    aligned = not (f.start or f.end_exclusive or f.age_band)
    b = query("SELECT COUNT(*) enrolled_beneficiary_years,COUNT(DISTINCT ben) enrolled_people FROM enrollment")[0]
    k.update(b if aligned else {key:None for key in b})
    denominator = k["enrolled_beneficiary_years"]
    k["segments_per_beneficiary_year"] = n/denominator if denominator else None
    k["claims_per_beneficiary_year"] = k["unique_claims"]/denominator if denominator else None
    k["claiming_beneficiary_year_share_pct"] = 100*k["claiming_beneficiary_years"]/denominator if denominator else None
    monthly = query("""SELECT substr(start,1,7) month,COUNT(*) segments,SUM(cents) payment_cents
      FROM selection GROUP BY month ORDER BY month""")
    by_year = query("SELECT year,COUNT(*) segments,SUM(cents) payment_cents FROM selection GROUP BY year ORDER BY year")
    for i,row in enumerate(by_year):
        prior = by_year[i-1] if i else None
        comparable = aligned and prior and prior["year"]+1==row["year"]
        for field in ("segments","payment_cents"):
            row[field+"_yoy_pct"] = 100*(row[field]/prior[field]-1) if comparable and prior[field]>0 else None
    service = query("""SELECT type,COUNT(*) segments,SUM(cents) payment_cents,
      AVG(duration_days) mean_span_days,COUNT(CASE WHEN cents=0 THEN 1 END) zero_segments,
      COUNT(CASE WHEN cents<0 THEN 1 END) negative_segments FROM selection GROUP BY type ORDER BY type""")
    for row in service:
        row["segment_share_pct"] = 100*row["segments"]/n if n else None
        row["payment_share_pct"] = 100*row["payment_cents"]/k["record_payment_cents"] if k["record_payment_cents"]>0 else None
    histogram = query("""SELECT CASE WHEN cents<0 THEN 0 WHEN cents=0 THEN 1 WHEN cents<10000 THEN 2
      WHEN cents<50000 THEN 3 WHEN cents<100000 THEN 4 WHEN cents<500000 THEN 5 ELSE 6 END band,
      COUNT(*) segments FROM selection GROUP BY band ORDER BY band""")
    labels = ["Negative","Zero","$0–<100","$100–<500","$500–<1k","$1k–<5k","$5k+"]
    for row in histogram:
        row["payment_band"]=labels[row.pop("band")]
    def grouped(column, order="payment_cents"):
        return query(f"""SELECT COALESCE(NULLIF({column},''),'Unknown') AS group_label,COUNT(*) segments,
            COUNT(DISTINCT ben) people,SUM(cents) payment_cents
            FROM selection GROUP BY group_label HAVING COUNT(*)>=? ORDER BY {order} DESC, group_label LIMIT 100""", (min_group,))
    enrollment = query("""SELECT COALESCE(NULLIF(sex,''),'Unknown') sex_code,COUNT(*) beneficiary_years
      FROM enrollment GROUP BY sex_code HAVING COUNT(*)>=? ORDER BY beneficiary_years DESC""",(min_group,)) if aligned else []
    return dict(kpis=k,monthly=monthly,yearly=by_year,service=service,histogram=histogram,
        providers=grouped("provider")[:20],diagnoses=grouped("dx")[:20],age=grouped("age_band"),
        geography=grouped("state","segments"), enrollment_by_sex=enrollment)
