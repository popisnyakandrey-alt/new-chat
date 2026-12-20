"""Третья партия кандидатов по колонкам REESTRFL_RN (F-14).

Имена колонок в этом канале читаются только подбором: словарь не отдаёт
позицию (ROWNUM отдаёт лишь первую строку), а условие с TABLE_NAME и
COLUMN_ID не помещается в лимит поля. Проба существования — один запрос на
кандидата: условие истинно для любой колонки таблицы.

    python3 probe_columns3.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventory import GATE, truth  # noqa: E402

TABLE = 'REESTRFL_RN'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                   'data', 'grp', 'search_columns3.json')

CANDIDATES = [
    'ADDRESS', 'TYPE', 'CATEGORY', 'GROUP', 'BIRTH_DATE', 'DATE_OF_BIRTH',
    'PASSPORT', 'PASSPORT_ID', 'ID', 'TAX_ID', 'REGION', 'DISTRICT', 'CITY',
    'PLACE', 'STREET', 'HOUSE', 'FLAT', 'INDEX_NUMBER', 'PHONE', 'EMAIL',
    'DATE_REG', 'REG_DATE', 'REGISTRATION_DATE', 'DATE_CREATE', 'CREATE_DATE',
    'INS_DATE', 'CREATION_DATE', 'ARCHIVE', 'IS_ARCHIVE', 'ORDER_ID',
    'NUM_ORDER', 'SOURCE', 'SOURCE_ID', 'STATUS', 'STATUS_NAME', 'PERSON_TYPE',
    'FIO', 'FIO_FULL', 'FULLNAME', 'FULL_NAME_F', 'UNP_FIZ', 'UNP_YUR', 'OKVED',
    'OKVED_CODE', 'OKVED_NAME', 'INCOME', 'INCOME_YEAR', 'PROFIT', 'PROFIT_YEAR',
    'SUM', 'SUMMA', 'TOTAL', 'YEAR', 'YEAR_TAX', 'TAX_YEAR', 'ED', 'ED_NAME',
    'GROUP_ED_NAME', 'TIP_DOHOD', 'DOHOD_TYPE', 'TIP_GROUP', 'SUBGROUP',
    'PARENT_ID', 'PARENT', 'LEVEL', 'IS_ACTIVE', 'ACTIVE_FLAG', 'MODIFIED_BY',
    'MODIFIED', 'CREATED_BY', 'COMMENT', 'COMMENTS', 'NOTE', 'REMARK',
    'VERSION', 'VER', 'GUID', 'UUID', 'KEY_', 'SEQ', 'NUMBER_', 'NO_', 'NUM_DOC',
    'DOC', 'DOCUMENT', 'DOC_ID', 'ORDER_NO', 'EDITION', 'REVISION', 'ACT_TYPE',
    'ACT_ID', 'PERIOD', 'PERIOD_FROM', 'PERIOD_TO', 'START_DATE', 'END_DATE',
    'PRIORITY', 'RANK', 'PARENT_CODE', 'SUBTYPE', 'KIND', 'VISIBLE', 'IS_VISIBLE',
    'PUBLISHED', 'IS_PUBLISHED', 'TEMP', 'IS_TEMP', 'RESIDENT', 'IS_RESIDENT',
    'CITIZENSHIP', 'CITIZEN', 'GENDER', 'SEX', 'BIRTH_YEAR', 'BIRTH_PLACE',
    'PLACE_BIRTH', 'DATE_DEATH', 'DEATH_DATE', 'REGION_CODE', 'CITY_CODE',
    'ADDR_LIVE', 'ADDR_REG', 'ADDR_FACT', 'ADDRESS_LIVE', 'ADDRESS_REG',
    'ADDRESS_FACT', 'HOUSE_NUMBER', 'ROOM', 'KORPUS', 'KAMPUS',
]


def exists(column):
    cond = ('%s.%s IS NULL OR %s.%s IS NOT NULL'
            % (TABLE, column, TABLE, column))
    try:
        GATE.wait()
        return truth(cond)
    except ValueError:
        return None


def main():
    with ThreadPoolExecutor(max_workers=24) as pool:
        results = list(pool.map(exists, CANDIDATES))
    hits = [col for col, ok in zip(CANDIDATES, results) if ok]
    print('найдено колонок: %d из %d' % (len(hits), len(CANDIDATES)))
    print(json.dumps(hits, ensure_ascii=False))
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump({'table': TABLE, 'found': hits, 'probed': len(CANDIDATES)},
                  fh, ensure_ascii=False, indent=1)
    print('записан %s' % OUT)


if __name__ == '__main__':
    main()
