"""Массовый подбор имён колонок в области видимости внешнего запроса.

Проба на существование не зависит от значения строки: NVL(LENGTH(X),0)>=0
истинно для любого существующего колони и даёт ошибку SQL для несуществующей.
"""
import sys, json
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import truth, GATE

CANDS = """
ADRESS ADDRESS ADDR ADRES ADRESSS ADDRES ADDR1 ADDR_1 ADDR_TYPE ADDR_KIND
CITY CITY_NAME TOWN VILLAGE LOCALITY MESTO NAS_PUNKT NASPUNKT PUNKT
INDEX POSTINDEX POST_INDEX POSTCODE POST_CODE ZIP ZIPCODE
REGION REGION_NAME OBLAST OBL OBLAST_NAME DISTRICT RAYON DIST RGN AREA
STREET ULITSA UL Ulica DOM DOMA HOUSE KVARTIRA KV FLAT KORPUS
TYPE TYP KIND VID STATUS STATE_GROUP ACTIVE
DATE_REG REG_DATE DATE_REGISTRATION DATE_INS DATE_INSERTION DATE_CREATE
CREATEDATE DATE_UPD UPDATEDATE DATE_EDIT DATE_DEL DELETEDATE
COMMENT NOTE TEXT DESC DESCR DESCRIPTION REMARK
ID IDNM IDENTIFIER CODE COD KEY NUM NUMBER
PHONE TEL TELEPHONE PHONE_NUMBER MOBIL EMAIL MAIL E_MAIL
SEX POL GENDER BIRTH BIRTHDATE BIRTH_DATE DATE_BIRTH DOB
PASSPORT PAS DOC DOC_NUMBER SERIES NUMBER_PAS
NAME FIO FULL_NAME SHORT_NAME ALIAS
COUNTRY STRANA CTRY
LIVING_PLACE RESIDENCE RESIDENTIAL PLACE_RESIDENCE ADDRESS_TYPE
PLACE_LIVING PLACE_RES PLACE_LIVING LOCATION LOC
ADR_CITY ADR_INDEX ADR_STREET ADR_HOUSE ADR_FLAT ADR_REGION ADR_DIST
ADDRESS_ID ADDR_ID ADDRESSID ADDRID
STREET_NAME HOUSE_NO FLAT_NO DOM_NO KV_NO
NAS_PUNKT_NAME RAYON_NAME OBLAST_NAME
INDEX_ADR INDEX_POSTAL POSTAL_CODE
FULL_ADR FULL_ADDRESS ADDR_FULL ADDRES_FULL
PLACE_LIVE LIVE_PLACE LIVING ADRESS_LIVE
""".split()

seen = set()
cands = [c for c in CANDS if not (c in seen or seen.add(c))]
print('кандидатов: %d' % len(cands), flush=True)

def probe(name):
    cond = 'NVL(LENGTH(%s),0)>=0' % name
    try:
        return name, truth(cond)
    except Exception as exc:
        return name, 'ошибка: %s' % exc

hits = []
with ThreadPoolExecutor(max_workers=24) as pool:
    for name, ok in pool.map(probe, cands):
        if ok is True:
            hits.append(name)
            print('  ВИДНА  %s' % name, flush=True)
        elif isinstance(ok, str):
            print('  %-16s %s' % (name, ok), flush=True)

print('итого видны: %s' % ', '.join(hits))
with open('/tmp/scope_names.json', 'w') as fh:
    json.dump(hits, fh, ensure_ascii=False)
