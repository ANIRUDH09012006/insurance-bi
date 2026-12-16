from __future__ import annotations
import pandas as pd
def profile(df: pd.DataFrame, required: list[str]) -> pd.DataFrame:
    rows=[]
    for c in required:
        missing=int(df[c].isna().sum()) if c in df else len(df); rows.append({'column':c,'missing_count':missing,'missing_pct':100*missing/len(df) if len(df) else None})
    return pd.DataFrame(rows)
