from __future__ import annotations
import sqlite3
def overview(conn: sqlite3.Connection) -> dict:
    r=conn.execute('SELECT COUNT(*), COALESCE(SUM(payment_cents),0), COUNT(DISTINCT beneficiary_id) FROM claims').fetchone()
    return {'claim_segments':r[0],'payment_cents':r[1],'beneficiaries':r[2]}
def by_year(conn): return conn.execute('SELECT coverage_year,COUNT(*),SUM(payment_cents) FROM claims GROUP BY coverage_year ORDER BY coverage_year').fetchall()
