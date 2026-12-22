import pytest
import sqlite3

from src.corrections import apply
from src.warehouse import connect, insert_claims


def event(key, version, operation='update', amount=250):
    return {'source_key':key,'event_version':version,'operation':operation,
            'claim_type':'outpatient','claim_id':'c1','segment':'1',
            'beneficiary_id':'b1','coverage_year':2008,'start_date':'2008-01-01',
            'end_date':'2008-01-02','payment_cents':amount}


def test_versioned_corrections_insert_update_delete_and_rollback(tmp_path):
    db = connect(tmp_path/'warehouse.sqlite')
    insert_claims(db, [('outpatient','c1','1','b1',2008,'2008-01-01','2008-01-02',100)])
    apply(db, [event('e1',1,amount=250)])
    assert db.execute('SELECT payment_cents FROM claims').fetchone() == (250,)
    apply(db, [event('e1',1,amount=999)])
    assert db.execute('SELECT payment_cents FROM claims').fetchone() == (250,)
    with pytest.raises(ValueError): apply(db, [event('e0',0,amount=1)])
    assert db.execute('SELECT payment_cents FROM claims').fetchone() == (250,)
    apply(db, [event('e2',2,'delete')])
    assert db.execute('SELECT COUNT(*) FROM claims').fetchone() == (0,)
    with pytest.raises(sqlite3.IntegrityError):
        apply(db, [event('e3',3,'insert'), event('e4',4,'insert')])
