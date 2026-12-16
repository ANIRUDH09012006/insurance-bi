"""Local Streamlit dashboard for an auditable synthetic insurance warehouse."""
import json
import sqlite3
from contextlib import closing
from datetime import timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.cms_bi import DEFINITIONS, Filters, prepare

st.set_page_config(page_title="Insurance BI",layout="wide")
st.title("Insurance Business Intelligence")
st.warning("CMS synthetic data for demonstration only. No real patient, insurer or Medicare spending inference.")
run_dir = Path(st.sidebar.text_input("Run directory", "outputs/runs/cms-sample-2")).expanduser().resolve()
dbpath = run_dir/"warehouse.sqlite"
if not dbpath.exists() or not (run_dir/"metrics.json").exists():
    st.info("Build a completed run first: python -m src.cli download && python -m src.cli build")
    st.stop()

def open_db():
    return sqlite3.connect(dbpath.as_uri()+"?mode=ro",uri=True)

with closing(open_db()) as db:
    years=[x[0] for x in db.execute("SELECT DISTINCT year FROM dim ORDER BY year")]
    states=[x[0] for x in db.execute("SELECT DISTINCT state FROM dim WHERE state<>'' ORDER BY state")]
year_filter=tuple(st.sidebar.multiselect("Coverage years",years,default=years,help="Clear to show all years."))
type_filter=st.sidebar.selectbox("Claim type",["All","inpatient","outpatient"])
state_filter=st.sidebar.selectbox("State code",["All",*states])
age_filter=st.sidebar.selectbox("Age at claim",["All","<18","18–44","45–64","65–74","75–84","85+","Unknown"])
start=end=None
if st.sidebar.checkbox("Filter by claim start date"):
    period=st.sidebar.date_input("Inclusive dates",value=())
    if not isinstance(period,tuple) or len(period)!=2:
        st.info("Select both start and end dates.")
        st.stop()
    start,end=period[0].isoformat(),(period[1]+timedelta(days=1)).isoformat()
filters=Filters(year_filter,None if type_filter=="All" else type_filter,None if state_filter=="All" else state_filter,
                start,end,None if age_filter=="All" else age_filter)

@st.cache_data(max_entries=12,show_spinner="Calculating SQL aggregates")
def load_aggregates(path, timestamp, selected):
    with closing(sqlite3.connect(Path(path).as_uri()+"?mode=ro",uri=True)) as conn:
        return prepare(conn,selected)

def frame(key):
    table=pd.DataFrame(result[key])
    if "payment_cents" in table:
        table["record_payment_usd"]=table.payment_cents/100
    return table

def plot(table, title, x, y, kind="bar", **kwargs):
    ys = y if isinstance(y,list) else [y]
    if table.empty or x not in table or not all(col in table for col in ys) or not table[ys].notna().to_numpy().any():
        st.caption(f"{title}: no comparable data.")
        return
    fig=getattr(px,kind)(table,x=x,y=y,title=title,**kwargs)
    st.plotly_chart(fig,use_container_width=True)

def export(table,key):
    st.dataframe(table,use_container_width=True,hide_index=True)
    st.download_button("Download aggregate CSV",table.to_csv(index=False),f"{key}.csv",key=key)

def count(value):
    return "N/A" if value is None else f"{value:,}"

def currency(cents):
    return "N/A" if cents is None else f"${cents/100:,.2f}"

result=load_aggregates(str(dbpath),dbpath.stat().st_mtime_ns,filters)
k=result["kpis"]
overview,claims,segments,spend,quality=st.tabs([
    "Executive Overview","Claims Analysis","Beneficiary Segmentation","Expenditure","Data Quality & Governance"])
with overview:
    for col,(label,value) in zip(st.columns(4),[
        ("Claims segments",count(k["claim_segments"])),("Unique claims",count(k["unique_claims"])),
        ("Beneficiary-years",count(k["enrolled_beneficiary_years"])),("Record payments",currency(k["record_payment_cents"]))]):
        col.metric(label,value)
    st.caption("Enrollment denominators are hidden for claim-date or claim-age filters. Claim type does not filter eligibility.")
    plot(frame("monthly"),"Monthly claim segments","month","segments","line")
    plot(frame("service"),"Service mix by segments","type","segments")
    export(frame("yearly"),"yearly")
with claims:
    st.metric("Average payment per segment",currency(k["mean_segment_cents"]))
    st.caption(f"Zero payment segments: {k['zero_payment_segments']:,}; negative adjustments: {k['negative_adjustment_segments']:,}.")
    plot(frame("histogram"),"Payment amount distribution","payment_band","segments")
    plot(frame("providers"),"Top provider codes by record payment","group_label","record_payment_usd")
    export(frame("service"),"claims_service")
with segments:
    st.metric("Distinct beneficiaries with claims",count(k["claiming_people"]))
    st.caption("Age is measured at claim start; groups with fewer than 10 segments are omitted. Enrollment by sex code is unfiltered by claim type.")
    plot(frame("age"),"Claim segments by age at service","group_label","segments")
    plot(frame("geography"),"Claim segments by state code","group_label","segments")
    if not frame("enrollment_by_sex").empty:
        st.dataframe(frame("enrollment_by_sex"),hide_index=True)
    export(frame("age"),"claims_age")
with spend:
    st.metric("Median payment per claim segment",currency(k["median_segment_cents"]))
    st.caption("Payment is the source CLM_PMT_AMT field, not total payer or healthcare expenditure.")
    plot(frame("monthly"),"Monthly record payments","month","record_payment_usd","line")
    plot(frame("diagnoses"),"Leading diagnosis codes by record payments","group_label","record_payment_usd")
    export(frame("diagnoses"),"spend_diagnosis")
with quality:
    st.caption("Audits staged input irrespective of claim filters. IQR outliers are signals, not errors or fraud.")
    q=pd.read_csv(run_dir/"dq_metrics.csv")
    rec=pd.read_csv(run_dir/"row_reconciliation.csv")
    failure=pd.read_csv(run_dir/"dq_issues_summary.csv")
    source_filter=st.selectbox("Quality source table",["All","beneficiary","claim"])
    if source_filter!="All":
        q=q[q.kind==source_filter]
        failure=failure[failure.kind==source_filter]
        rec=rec[(rec.type=="beneficiary") if source_filter=="beneficiary" else (rec.type!="beneficiary")]
    plot(q,"Affected share by dimension","dimension","rate_pct",color="kind",barmode="group")
    if not rec.empty:
        chart=rec.melt(id_vars=["member"],value_vars=["accepted","quarantined"],var_name="status",value_name="rows")
        plot(chart,"Accepted and quarantined rows","member","rows",color="status")
    export(q,"quality_metrics")
    st.dataframe(failure,hide_index=True)
    st.dataframe(pd.read_csv(run_dir/"provenance.csv"),hide_index=True)

with st.expander("KPI definitions and benchmark scope"):
    st.json(DEFINITIONS,expanded=False)
    meta=json.loads((run_dir/"metrics.json").read_text())
    st.write(f"Official public synthetic CMS DE-SynPUF: sample {meta['sample']}; source rows {meta['source_rows']:,}.")

with st.expander("Advanced executive analysis: utilization and temporal evaluation"):
    analytics = Path(st.text_input("Advanced run directory", "outputs/runs/cms-advanced")).expanduser().resolve()
    if not (analytics/"metrics.json").exists() or not (analytics/"holdout_months.csv").exists():
        st.caption("Build the optional analysis with python -m src.advanced_analytics RUN_DIR OUTPUT_DIR.")
    else:
        st.caption("Synthetic sample only. This is an independent unfiltered analysis. Anomaly flags are not fraud labels.")
        adv=json.loads((analytics/"metrics.json").read_text())
        st.metric("Rolling holdout predictions",adv["holdout_periods"])
        holdout=pd.read_csv(analytics/"holdout_months.csv")
        choice=st.selectbox("Evaluation claim type",sorted(holdout.claim_type.unique()))
        selection=holdout[holdout.claim_type==choice]
        plot(selection,"Observed and prior-only seasonal forecast","month",["actual","seasonal_naive","seasonal_level"],"line")
        st.dataframe(pd.DataFrame(adv["forecast"][choice]).T)
        st.dataframe(selection[selection["anomaly_flag"].eq(True)],hide_index=True)
        utilization=pd.read_csv(analytics/"utilization_segments.csv")
        plot(utilization,"Beneficiary-years by facility utilization","year","beneficiary_years",color="segment",barmode="group")
        export(utilization,"advanced_utilization")
