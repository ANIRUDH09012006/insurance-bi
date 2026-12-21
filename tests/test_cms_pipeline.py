import csv
import io
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

import pandas as pd
import pytest

from src.cms_bi import Filters, prepare
from src.cms_pipeline import BEN_FIELDS, CLAIM_FIELDS, cents, iso, run
from src.cms_sources import inputs, member

A,B,Z = "A"*16,"B"*16,"F"*16

def write_zip(root, stem, filename, fields, rows):
    buf=io.StringIO(newline="")
    w=csv.writer(buf)
    w.writerow(fields)
    w.writerows(rows)
    with zipfile.ZipFile(root/filename,"w",compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr(stem+".csv",buf.getvalue())

def fixture(root):
    rows_b=[
        [A,"19420203","1","20","12","12"],
        [B,"19530104","2","10","0","2"],
    ]
    row=[A,"1","1","20080103","20080104","12.34","111","123"]
    rows_ip=[row,row, # exact duplicate -> retain first
        [A,"1","2","20080103","20080104","-2.34","111","123"], # real second segment
        [A,"2","1","2008BAD","20080104","10","111","123"], # invalid
        [A,"3","1","20080203","20080104","10","111","123"], # inconsistent date
        [A,"4","1","20080103","20080104","","111","123"], # missing required amount
        [A,"5","1","20080103","20080104","10","111","123"],
        [A,"5","1","20080103","20080104","11","111","123"], # conflicting duplicates -> both rejected
        [Z,"6","1","20080103","20080104","5","111","123"], # orphan
    ]
    rows_op=[
        [A,"1","1","20090103","20090103","10.01","222","456"], # same claim ID, different type
        [B,"2","1","20090105","20090105","0.00","222","456"],
    ]
    for kind,year,filename,stem in inputs(2):
        if kind=="beneficiary":
            data=list(rows_b)
            if year==2010:
                data.append([Z,"NOTADATE","1","20","13","12"]) # optional values kept null
            write_zip(root,stem,filename,BEN_FIELDS,data)
        else:
            write_zip(root,stem,filename,CLAIM_FIELDS,rows_ip if kind=="inpatient" else rows_op)

@pytest.fixture
def built(tmp_path):
    fixture(tmp_path)
    out=tmp_path/"run"
    return out, run(tmp_path,out)

def test_cli_outputs_and_reconciliation(built):
    out,m=built
    assert m["files"]==5
    assert m["source_rows"]==18
    assert m["accepted_rows"]==11
    assert m["quarantined_rows"]==7
    assert m["quality_dimensions"]==5 # fixture too small for IQR
    assert m["defined_kpis"]==17
    assert m["kpis"]["claim_segments"]==4
    assert m["kpis"]["unique_claims"]==3
    assert m["kpis"]["record_payment_cents"]==2001
    assert m["kpis"]["median_segment_cents"]==500.5
    assert m["kpis"]["claiming_beneficiary_years"]==3
    assert m["kpis"]["enrolled_beneficiary_years"]==7
    assert m["reconciliation"]["foreign_key_violations"]==0
    q=pd.read_csv(out/"dq_metrics.csv").set_index(["dimension","kind"])
    assert q.loc[("uniqueness","claim"),"affected"] == 3
    assert q.loc[("uniqueness","claim"),"surplus_rows"] == 2
    assert q.loc[("outlier_monitoring","claim"),"eligible"] == 0
    assert pd.isna(q.loc[("outlier_monitoring","claim"),"rate_pct"])
    assert q.loc[("referential_integrity","claim"),"affected"] == 1
    assert (out/"provenance.csv").is_file()
    with pytest.raises(FileExistsError):
        run(out.parent,out)

def test_bound_filters_and_zero_counts(built):
    out,_=built
    with closing(sqlite3.connect((out/"warehouse.sqlite").as_uri()+"?mode=ro",uri=True)) as db:
        r=prepare(db,Filters((2008,),"inpatient","20"),min_group=1)
        assert r["kpis"]["claim_segments"]==2
        assert r["kpis"]["unique_claims"]==1
        assert r["kpis"]["record_payment_cents"]==1000
        assert r["kpis"]["enrolled_beneficiary_years"]==1
        date_filtered=prepare(db,Filters(start="2009-01-01",end_exclusive="2009-01-04"))
        assert date_filtered["kpis"]["claim_segments"]==1
        assert date_filtered["kpis"]["segments_per_beneficiary_year"] is None
        empty=prepare(db,Filters(state="' OR 1=1 --"))
        assert empty["kpis"]["claim_segments"]==0
        assert empty["kpis"]["median_segment_cents"] is None
        assert empty["kpis"]["mean_segment_cents"] is None
        assert empty["kpis"]["record_payment_cents"]==0
        with pytest.raises(ValueError):
            prepare(db,Filters(claim_type="bad type"))

def test_strict_file_dates_and_payments(tmp_path):
    stem="de1_0_2010_beneficiary_summary_file_sample_2"
    write_zip(tmp_path,stem.replace("_2","_20"),"x.zip",["a"],[["b"]])
    with zipfile.ZipFile(tmp_path/"x.zip") as bad:
        with pytest.raises(ValueError,match="expected CMS sample"):
            member(bad,stem)
    assert iso("20080229") == "2008-02-29"
    assert iso("20090229") is None
    assert cents("-0.01")==-1
    assert all(cents(i) is None for i in ("NaN","Infinity","12.345","1e9999"))

def test_outlier_uses_eligible_retained_claims(tmp_path):
    fixture(tmp_path)
    for kind,_,filename,stem in inputs(2):
        if kind=="outpatient":
            rows=[[A,str(100+i),"1","20090103","20090103",str(i%9+1),"222","456"] for i in range(30)]
            rows.append([A,"999","1","20090103","20090103","1000","222","456"])
            write_zip(tmp_path,stem,filename,CLAIM_FIELDS,rows)
    out=tmp_path/"run"
    m=run(tmp_path,out)
    q=pd.read_csv(out/"dq_metrics.csv")
    q=q[q.dimension=="outlier_monitoring"].iloc[0]
    assert m["quality_dimensions"]==6
    assert q.eligible==31 and q.affected==1
    assert m["kpis"]["claim_segments"]==33 # IQR flagged, not excluded

def test_dashboard_apptest(built, monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest
    out,_=built
    # Exercise the fixture even when a full historical run exists in the checkout.
    monkeypatch.chdir(tmp_path)
    at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"), default_timeout=30).run()
    at.sidebar.text_input[0].set_value(str(out)).run()
    assert not at.exception
    assert [t.label for t in at.tabs]==[
        "Executive Overview","Claims Analysis","Beneficiary Segmentation","Expenditure","Data Quality & Governance"]
    assert at.tabs[0].metric[0].value=="4"
    at.sidebar.selectbox[0].select("inpatient").run()
    assert not at.exception and at.tabs[0].metric[0].value=="2"
