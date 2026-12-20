"""Перебор наличия колонок в известных таблицах: TABLE_ID держит условие в лимите."""
import sys, json
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import truth, GATE

TABLES = {'REESTRFL_RN': 95870, 'DECLARATION': 87668, 'WNS04001': None}

CANDS = """
UNP FULL_NAME STATE ADDRESS ADRES ADRESS ADDR ADDRES ADDRESSES
CITY CITY_NAME GOROD NAS_PUNKT NASEL_PUNKT SETTLEMENT VILLAGE TOWN
INDEX POSTINDEX POST_INDEX POSTCODE POST_CODE ZIP ZIPCODE
REGION REGION_NAME OBLAST OBL OBLAST_NAME DISTRICT RAYON DIST RGN AREA
STREET ULITSA UL DOM DOMA HOUSE KVARTIRA KV FLAT KORPUS
TYPE TYP KIND VID STATUS ACTIVE
DATE_REG REG_DATE DATE_REGISTRATION DATE_INS DATE_INSERTION DATE_CREATE
CREATEDATE DATE_UPD UPDATEDATE DATE_EDIT DATE_DEL DELETEDATE
COMMENT NOTE TEXT DESC DESCR DESCRIPTION REMARK
ID IDNM IDENTIFIER CODE COD KEY NUM NUMBER
PHONE TEL TELEPHONE PHONE_NUMBER MOBIL EMAIL MAIL E_MAIL
SEX POL GENDER BIRTH BIRTHDATE BIRTH_DATE DATE_BIRTH DOB BIRTHDAY
PASSPORT PAS DOC DOC_NUMBER SERIES
NAME FIO SHORT_NAME ALIAS COUNTRY STRANA CTRY
LIVING_PLACE RESIDENCE RESIDENTIAL PLACE_RESIDENCE PLACE_LIVING LIVE_PLACE
LOCATION LOC PLACE ADR_CITY ADR_INDEX ADR_STREET ADR_HOUSE ADR_FLAT
ADR_REGION ADR_DIST ADDRESS_ID ADDR_ID ADDRESSID ADDRID
STREET_NAME HOUSE_NO FLAT_NO DOM_NO KV_NO FULL_ADR FULL_ADDRESS ADDR_FULL
""".split()

seen = set()
cands = [c for c in CANDS if not (c in seen or seen.add(c))]

def probe(args):
    table, tid, column = args
    cond = ("EXISTS(SELECT 1 FROM USER_TAB_COLUMNS WHERE TABLE_ID=%d AND COLUMN_NAME='%s')"
            % (tid, column))
    try:
        return table, column, truth(cond)
    except Exception as exc:
        return table, column, 'ошибка: %s' % exc

jobs = []
for table, tid in TABLES.items():
    if tid is None:
        continue
    for c in cands:
        jobs.append((table, tid, c))

print('проб: %d' % len(jobs), flush=True)
hits = {}
with ThreadPoolExecutor(max_workers=20) as pool:
    for table, column, ok in pool.map(probe, jobs):
        if ok is True:
            hits.setdefault(table, []).append(column)
            print('  %-12s %s' % (table, column), flush=True)

print('итог: %s' % json.dumps(hits, ensure_ascii=False))
with open('/tmp/field_hits.json', 'w') as fh:
    json.dump(hits, fh, ensure_ascii=False, indent=1)
