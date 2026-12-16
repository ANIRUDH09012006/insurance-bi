from __future__ import annotations
import argparse,json,time
from pathlib import Path
import pandas as pd
from .quality import profile
def run_fixture(out:Path):
    out.mkdir(parents=True,exist_ok=True); df=pd.DataFrame({'beneficiary_id':['b1','b2',None],'coverage_year':[2008,2009,2010],'payment_cents':[100,200,300]})
    metrics={'rows':len(df),'missing_required':int(df.beneficiary_id.isna().sum()),'payment_cents':int(df.payment_cents.sum())}
    profile(df,['beneficiary_id','coverage_year']).to_csv(out/'quality_profile.csv',index=False); (out/'metrics.json').write_text(json.dumps(metrics,indent=2)); return metrics
def main():
    from .cms_sources import download
    from .cms_pipeline import run
    p=argparse.ArgumentParser(description="Local insurance BI warehouse and dashboard data")
    p.add_argument("command",choices=["fixture","download","build"])
    p.add_argument("--data",type=Path,default=None)
    p.add_argument("--out",type=Path)
    p.add_argument("--sample",type=int,default=2)
    a=p.parse_args()
    if a.command=="download":
        download(a.data or Path(f"data/cms-sample-{a.sample}"),a.sample)
    elif a.command=="build":
        print(json.dumps(run(a.data or Path(f"data/cms-sample-{a.sample}"),a.out or Path(f"outputs/runs/cms-sample-{a.sample}"),a.sample),indent=2))
    else:
        print(run_fixture(a.out or Path("outputs/runs/fixture")))
if __name__=="__main__":
    main()
