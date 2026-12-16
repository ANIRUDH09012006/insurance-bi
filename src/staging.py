from __future__ import annotations
from .io import parse_date,parse_cents
def normalize_beneficiary(row: dict, year: int) -> dict:
    return {'beneficiary_id':(row.get('DESYNPUF_ID') or '').strip(),'coverage_year':year,'birth_date':parse_date(row.get('BENE_BIRTH_DT'))[0],'sex_code':row.get('BENE_SEX_IDENT_CD'),'state_code':row.get('SP_STATE_CODE')}
def normalize_claim(row: dict, claim_type: str, year: int) -> tuple[dict, list[str]]:
    start,sm,se=parse_date(row.get('CLM_FROM_DT')); end,em,ee=parse_date(row.get('CLM_THRU_DT')); pay,pm,pe=parse_cents(row.get('CLM_PMT_AMT')); issues=[]
    if se or ee: issues.append('invalid_date')
    if pe: issues.append('invalid_amount')
    if start and end and end<start: issues.append('end_before_start')
    return {'claim_type':claim_type,'claim_id':(row.get('CLM_ID') or '').strip(),'segment':(row.get('SEGMENT') or '').strip(),'beneficiary_id':(row.get('DESYNPUF_ID') or '').strip(),'coverage_year':year,'start_date':start,'end_date':end,'payment_cents':pay},issues
