"""Verify live Streamlit script execution and local Power BI CSV relationship keys."""
from pathlib import Path
import csv
import json
import sys
from streamlit.testing.v1 import AppTest
from scripts.manifest_csv_tables import validate_star_exports

source,advanced=map(Path,sys.argv[1:3])
baseline=json.loads((source/"metrics.json").read_text())
m=json.loads((advanced/"metrics.json").read_text())
app=AppTest.from_file("app.py",default_timeout=120).run()
app.sidebar.text_input[0].set_value(str(source)).run(timeout=120)
next(widget for widget in app.text_input if widget.label=="Advanced run directory").set_value(str(advanced)).run(timeout=120)
assert not app.exception, app.exception
assert len(app.tabs)==5
assert any(el.label=="Rolling holdout predictions" and el.value==str(m["holdout_periods"]) for el in app.metric)
with (advanced/"BI_Date.csv").open() as f:
    dates={r["service_date"] for r in csv.DictReader(f)}
with (advanced/"BI_BeneficiaryYear.csv").open() as f:
    keys={r["beneficiary_year_key"] for r in csv.DictReader(f)}
n=0; cents=0
with (advanced/"BI_Claims.csv").open() as f:
    for row in csv.DictReader(f):
        assert row["beneficiary_year_key"] in keys and row["service_date"] in dates
        n+=1
        cents+=int(row["payment_cents"])
assert n==baseline["kpis"]["claim_segments"] and cents==baseline["kpis"]["record_payment_cents"]
assert len(keys)==baseline["kpis"]["enrolled_beneficiary_years"]
star = validate_star_exports(advanced)
assert star["valid"], star
print(json.dumps({"base_dashboard_tabs":len(app.tabs),"advanced_executive_panel":True,
    "power_bi_csv_verified_claim_rows":n,"power_bi_csv_verified_beneficiary_years":len(keys),
    "power_bi_csv_date_keys":len(dates),"power_bi_star_integrity":star,
    "power_bi_desktop_verified":False},indent=2))
