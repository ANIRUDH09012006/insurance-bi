from __future__ import annotations
import sqlite3
def connect(path):
    db=sqlite3.connect(path); db.execute('PRAGMA foreign_keys=ON'); db.execute('PRAGMA journal_mode=WAL'); db.execute('CREATE TABLE IF NOT EXISTS beneficiaries(beneficiary_id TEXT,coverage_year INTEGER,sex_code TEXT,state_code TEXT,PRIMARY KEY(beneficiary_id,coverage_year))'); db.execute('CREATE TABLE IF NOT EXISTS claims(claim_type TEXT,claim_id TEXT,segment TEXT,beneficiary_id TEXT,coverage_year INTEGER,start_date TEXT,end_date TEXT,payment_cents INTEGER,PRIMARY KEY(claim_type,claim_id,segment))'); return db
def insert_claims(db, rows):
    db.executemany('INSERT OR IGNORE INTO claims VALUES(?,?,?,?,?,?,?,?)',rows); db.commit()
