from __future__ import annotations
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime
def parse_date(value: str|None):
    if value in (None,''): return None, True, False
    try: return datetime.strptime(value.strip(),'%Y%m%d').date().isoformat(), False, False
    except ValueError: return None, False, True
def parse_cents(value: str|None):
    if value in (None,''): return None, True, False
    try: return int((Decimal(value.strip())*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP)),False,False
    except (InvalidOperation,ValueError): return None,False,True
