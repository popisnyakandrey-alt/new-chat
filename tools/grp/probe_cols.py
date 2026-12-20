"""Поиск колонок с адресными/персональными данными: в каких таблицах они лежат."""
import sys, time, json
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import truth, count_of

TABLES = ['REESTRFL_RN', 'DECLARATION', 'WNS04001']

CANDS = [
    'ADDRESS','ADDR','ADRES','ADRESS','ADRESSS','ADDRES','ADDRESSES',
    'CITY','GOROD','GORODOK','NAS_PUNKT','NASEL_PUNKT','SETTLEMENT','NAS_P',
    'INDEX','INDEX_POST','POSTINDEX','POST_INDEX','POSTCODE','POST_CODE','ZIP',
    'REGION','OBLAST','OBL','DISTRICT','RAYON','DIST','RGN',
    'STREET','ULITSA','UL','DOM','HOUSE','KVARTIRA','FLAT','KV','KORPUS',
    'PLACE','LOC','LOCATION','TOWN','VILLAGE','AREA','STRANA','COUNTRY',
    'PHONE','TEL','TELEFON','EMAIL','MAIL',
    'BIRTH','BIRTHDATE','BIRTH_DATE','DATE_BIRTH','DOB','BIRTHDAY',
    'SEX','POL','GENDER','TYPE','TYP','STATUS','COMMENT','NOTE','TEXT','DESC',
    'ID','UNP','FULL_NAME','STATE','NAME','FIO','PASSPORT','PAS','IDNM',
    'DATE_REG','REG_DATE','DATE_INS','DATE_UPD','DATE_CREATE','CREATE_DATE',
]

def tid(name):
    return count_of("(SELECT TABLE_ID FROM USER_TABLES WHERE TABLE_NAME='%s')" % name, 0, 1 << 30)

print('=== TABLE_ID ===', flush=True)
ids = {}
for t in TABLES:
    ids[t] = tid(t)
    print('  %-14s %s' % (t, ids[t]), flush=True)

print('=== колонки по таблицам ===', flush=True)
found = {}
for t in TABLES:
    have = []
    for c in CANDS:
        cond = ("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_ID=%d AND COLUMN_NAME='%s')"
                " BETWEEN 1 AND 9" % (ids[t], c))
        try:
            if truth(cond):
                have.append(c)
        except Exception as exc:
            print('  ошибка %s %s: %s' % (t, c, exc), flush=True)
    found[t] = have
    print('  %-14s %s' % (t, ', '.join(have) if have else '—'), flush=True)

print('=== сколько таблиц в схеме имеют такую колонку ===', flush=True)
for c in CANDS:
    cond = ("(SELECT COUNT(DISTINCT TABLE_NAME) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s')"
            " BETWEEN 1 AND 60" % c)
    try:
        if truth(cond):
            n = count_of("(SELECT COUNT(DISTINCT TABLE_NAME) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s')" % c, 0, 60)
            print('  %-14s таблиц: %d' % (c, n), flush=True)
    except Exception as exc:
        print('  ошибка %s: %s' % (c, exc), flush=True)

with open('/tmp/probe_cols.json', 'w') as fh:
    json.dump({'ids': ids, 'found': found}, fh, ensure_ascii=False, indent=1)
print('готово')
