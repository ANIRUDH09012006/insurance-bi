import streamlit as st
from pathlib import Path
import json
st.set_page_config(page_title='Insurance BI',layout='wide')
st.title('Insurance Business Intelligence')
run=st.sidebar.text_input('Run directory','outputs/runs/fixture')
metrics=Path(run)/'metrics.json'
if metrics.exists(): st.json(json.loads(metrics.read_text()))
else: st.info('Run the fixture or ingestion CLI to populate this dashboard.')
