from __future__ import annotations
import pandas as pd
def profile(df: pd.DataFrame, required: list[str]) -> pd.DataFrame:
    rows=[]
    for c in required:
        missing=int(df[c].isna().sum()) if c in df else len(df); rows.append({'column':c,'missing_count':missing,'missing_pct':100*missing/len(df) if len(df) else None})
    return pd.DataFrame(rows)

def quality_dimensions(beneficiaries: pd.DataFrame, claims: pd.DataFrame) -> pd.DataFrame:
    rows=[]; n=len(beneficiaries)
    missing=int(beneficiaries[['beneficiary_id','coverage_year']].isna().any(axis=1).sum()) if n else 0
    rows.append({'dimension':'completeness','affected':missing,'eligible':n,'rate_pct':100*missing/n if n else None})
    dup=int(beneficiaries.duplicated(['beneficiary_id','coverage_year']).sum()) if n else 0
    rows.append({'dimension':'uniqueness','affected':dup,'eligible':n,'rate_pct':100*dup/n if n else None})
    bad_year=int((~beneficiaries.coverage_year.between(2008,2010)).sum()) if n else 0
    rows.append({'dimension':'validity','affected':bad_year,'eligible':n,'rate_pct':100*bad_year/n if n else None})
    cn=len(claims); bad_dates=int((claims.start_date>claims.end_date).sum()) if cn else 0
    rows.append({'dimension':'consistency','affected':bad_dates,'eligible':cn,'rate_pct':100*bad_dates/cn if cn else None})
    known=set(zip(beneficiaries.beneficiary_id,beneficiaries.coverage_year)); orphan=int(sum((r.beneficiary_id,r.coverage_year) not in known for r in claims.itertuples())) if cn else 0
    rows.append({'dimension':'referential_integrity','affected':orphan,'eligible':cn,'rate_pct':100*orphan/cn if cn else None})
    return pd.DataFrame(rows)

