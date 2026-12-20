"""Наличие колонок в известных таблицах: EXISTS по TABLE_NAME.

Условие вида EXISTS(...) короче, чем подсчёт со счётчиком, и помещается
в лимит поля вместе с TABLE_NAME — в отличие от варианта с TABLE_ID:
в USER_TAB_COLUMNS идентификатор таблицы не совпадает с OBJECT_ID.
"""
import sys, json
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import truth, fits, GATE

TABLES = ['REESTRFL_RN', 'DECLARATION', 'WNS04001']

CANDS = """
UNP FULL_NAME STATE ADDRESS ADRES ADRESS ADDR CITY OBLAST DISTRICT DOM
KVARTIRA INDEX PHONE TEL EMAIL ID TYPE DATE_REG BIRTH SEX PASSPORT DOC
DOCUMENT NUMBER NOTE TEXT COMMENT STATUS ACTIVE KIND VID CODE CODNAME
ADRES_ID ADDRESS_ID ID_ADRES ID_ADDRESS ADR_ID PLACE LIVE_ADDRESS
LIVING_PLACE RESIDENCE DOMA KV FLOOR ROOM STRANA COUNTRY BIRTHDATE
DATE_BIRTH DATE_OF_BIRTH IDENTIFIER IDENT PAS NUM DAT POL OBL RAYON
GRAD MESTO NAS PUNKT UL ULICA STREET DOM_ KV_ TEL_ MAIL_ ADR_
""".split()

seen = set()
cands = [c for c in CANDS if not (c in seen or seen.add(c))]

def probe(args):
    table, column = args
    cond = ("EXISTS(SELECT 1 FROM USER_TAB_COLUMNS WHERE TABLE_NAME='%s' AND COLUMN_NAME='%s')"
            % (table, column))
    if not fits(cond):
        return table, column, 'не помещается'
    try:
        return table, column, truth(cond)
    except Exception as exc:
        return table, column, 'ошибка: %s' % exc

jobs = [(t, c) for t in TABLES for c in cands]
print('проб: %d' % len(jobs), flush=True)
hits = {}
for table, column, ok in ThreadPoolExecutor(max_workers=20).map(probe, jobs):
    if ok is True:
        hits.setdefault(table, []).append(column)
        print('  %-12s ЕСТЬ %s' % (table, column), flush=True)
    elif ok != True and ok != 'не помещается':
        print('  %-12s %-16s %s' % (table, column, ok), flush=True)

print('итог: %s' % json.dumps(hits, ensure_ascii=False))
with open('/tmp/cols_tn.json', 'w') as fh:
    json.dump(hits, fh, ensure_ascii=False, indent=1)
