"""Разведка: есть ли в схеме адресные и иные колонки (словарь + область видимости)."""
import sys, time
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import truth

CANDIDATES = [
    'ADDRESS', 'ADDR', 'ADRESS', 'ADRES', 'ADRESSS', 'ADDRES',
    'CITY', 'GOROD', 'NAS_PUNKT', 'NASELENNY_PUNKT', 'SETTLEMENT',
    'INDEX', 'INDEX_POST', 'POSTCODE', 'POST_CODE', 'ZIP',
    'REGION', 'OBLAST', 'OBL', 'DISTRICT', 'RAYON', 'DIST',
    'STREET', 'ULITSA', 'UL', 'DOM', 'HOUSE', 'KVARTIRA', 'FLAT', 'KV',
    'BIRTH', 'BIRTHDATE', 'BIRTH_DATE', 'DATE_OF_BIRTH', 'DOB',
    'SEX', 'POL', 'GENDER', 'PHONE', 'TEL', 'EMAIL', 'MAIL',
    'PASSPORT', 'PAS', 'ID', 'COUNTRY', 'STRANA', 'PLACE',
    'ADR_CITY', 'ADR_INDEX', 'ADR_STREET', 'ADR_HOUSE', 'ADR_FLAT',
    'ADR_REGION', 'ADR_DIST', 'ADDR_CITY', 'ADDR_INDEX', 'ADDR_STREET',
    'ADDR_HOUSE', 'ADDR_FLAT', 'ADDR_REGION', 'ADDR_DIST', 'ADDR_TYPE',
    'LIVING_ADDRESS', 'RESIDENCE', 'LOCATION', 'ADDR_FULL', 'FULL_ADDRESS',
]

print('=== словарь: есть ли такая колонка в схеме ===')
for name in CANDIDATES:
    cond = "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s') BETWEEN 1 AND 99" % name
    try:
        ok = truth(cond)
    except Exception as exc:
        ok = 'ОШИБКА %s' % exc
    if ok is True:
        print('  ЕСТЬ  %s' % name)

print('=== область видимости внешнего запроса ===')
for name in ['UNP', 'FULL_NAME', 'STATE'] + CANDIDATES:
    cond = "%s IS NOT NULL" % name
    try:
        ok = truth(cond)
    except Exception as exc:
        ok = 'ОШИБКА %s' % exc
    if ok is True:
        print('  ВИДНА  %s' % name)
