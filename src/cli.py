from __future__ import annotations
import argparse,json,time
from pathlib import Path
import pandas as pd
from .quality import profile
def run_fixture(out:Path):
    out.mkdir(parents=True,exist_ok=True); df=pd.DataFrame({'beneficiary_id':['b1','b2',None],'coverage_year':[2008,2009,2010],'payment_cents':[100,200,300]})
    metrics={'rows':len(df),'missing_required':int(df.beneficiary_id.isna().sum()),'payment_cents':int(df.payment_cents.sum())}
    profile(df,['beneficiary_id','coverage_year']).to_csv(out/'quality_profile.csv',index=False); (out/'metrics.json').write_text(json.dumps(metrics,indent=2)); return metrics
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('command',choices=['fixture']); p.add_argument('--out',type=Path,default=Path('outputs/runs/fixture')); a=p.parse_args(); print(run_fixture(a.out))
