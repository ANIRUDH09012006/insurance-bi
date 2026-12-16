from src.warehouse import connect,insert_claims
from src.kpis import overview
def test_kpi_money_is_integer_cents(tmp_path):
    db=connect(tmp_path/'x.sqlite'); insert_claims(db,[('inpatient','c1','1','b1',2008,'2008-01-01','2008-01-01',1250)])
    assert overview(db)=={'claim_segments':1,'payment_cents':1250,'beneficiaries':1}
