import pandas as pd
from src.quality import profile,quality_dimensions
from src.io import parse_date,parse_cents
def test_quality_profile():
    r=profile(pd.DataFrame({'beneficiary_id':['a',None],'coverage_year':[2008,2009]}),['beneficiary_id','coverage_year'])
    assert int(r.loc[r.column=='beneficiary_id','missing_count'].iloc[0])==1
    assert parse_date('20080131')[0]=='2008-01-31' and parse_date('bad')[2]
    assert parse_cents('12.34')[0]==1234
    b=pd.DataFrame({'beneficiary_id':['b1','b1'],'coverage_year':[2008,2008]}); c=pd.DataFrame({'beneficiary_id':['b2'],'coverage_year':[2008],'start_date':['2020-02-01'],'end_date':['2020-01-01']})
    assert set(quality_dimensions(b,c).dimension)=={'completeness','uniqueness','validity','consistency','referential_integrity'}

