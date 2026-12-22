"""Transactional versioned corrections for the local CMS claim fact table."""
import sqlite3


DDL = """CREATE TABLE IF NOT EXISTS claim_corrections(
 source_key TEXT PRIMARY KEY, event_version INTEGER NOT NULL,
 operation TEXT NOT NULL CHECK(operation IN ('insert','update','delete')),
 claim_type TEXT, claim_id TEXT, segment TEXT, beneficiary_id TEXT,
 coverage_year INTEGER, start_date TEXT, end_date TEXT, payment_cents INTEGER,
 applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"""


def apply(db: sqlite3.Connection, events):
    db.execute(DDL)
    try:
        db.execute('BEGIN IMMEDIATE')
        for event in events:
            key, version = event['source_key'], int(event['event_version'])
            if db.execute('SELECT 1 FROM claim_corrections WHERE source_key=?', (key,)).fetchone():
                continue
            prior = db.execute('SELECT MAX(event_version) FROM claim_corrections WHERE claim_type=? AND claim_id=? AND segment=?',
                               (event['claim_type'], event['claim_id'], event['segment'])).fetchone()[0]
            if prior is not None and version <= prior:
                raise ValueError(f'stale event version for {key}')
            values = tuple(event.get(field) for field in ('claim_type','claim_id','segment','beneficiary_id','coverage_year','start_date','end_date','payment_cents'))
            if event['operation'] == 'delete':
                db.execute('DELETE FROM claims WHERE claim_type=? AND claim_id=? AND segment=?', values[:3])
            elif event['operation'] == 'insert':
                db.execute('INSERT INTO claims VALUES(?,?,?,?,?,?,?,?)', values)
            else:
                db.execute('UPDATE claims SET beneficiary_id=?,coverage_year=?,start_date=?,end_date=?,payment_cents=? WHERE claim_type=? AND claim_id=? AND segment=?', values[3:] + values[:3])
            db.execute('INSERT INTO claim_corrections(source_key,event_version,operation,claim_type,claim_id,segment,beneficiary_id,coverage_year,start_date,end_date,payment_cents) VALUES(?,?,?,?,?,?,?,?,?,?,?)', (key,version,event['operation'],*values))
        db.commit()
    except Exception:
        db.rollback()
        raise
