"""Поиск колонок таблицы поиска REESTRFL_RN через слепой канал.

Имена колонок не читаются из словаря целиком — полезная нагрузка не
влезает в лимит 100 B вместе с фильтром по таблице. Но колонка таблицы,
которую использует запрос приложения, видна в области видимости запроса,
поэтому её существование проверяется одним запросом.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventory import GATE, truth  # noqa: E402

TABLE = 'REESTRFL_RN'

CANDIDATES = [
    'UNP', 'FULL_NAME', 'FIO', 'NAME', 'LAST_NAME', 'FIRST_NAME', 'MIDDLE_NAME',
    'ADDRESS', 'ADDRESS_TEMP', 'RESIDENCE', 'LIVING_ADDRESS', 'POST_ADDRESS',
    'BIRTH_DATE', 'DATE_BIRTH', 'BIRTHDAY', 'BIRTH_YEAR', 'YEAR_BIRTH',
    'CITY', 'REGION', 'DISTRICT', 'AREA', 'SETTLEMENT', 'LOCALITY',
    'INCOME', 'SUM_INCOME', 'TOTAL_INCOME', 'PROFIT', 'REVENUE', 'SALARY',
    'TAX', 'SUM_TAX', 'NDS', 'PDC', 'ARREARS', 'DEBT', 'SUM_DEBT',
    'STATUS', 'STATE', 'TYPE', 'CATEGORY', 'KIND', 'GROUP', 'CLASS',
    'PHONE', 'EMAIL', 'PASSPORT', 'ID', 'PERSON_ID', 'NUMBER',
    'SEX', 'GENDER', 'MARITAL', 'EDUCATION', 'WORK', 'COMPANY', 'OKVED',
    'START_DATE', 'END_DATE', 'YEAR', 'PERIOD', 'QUARTER', 'MONTH',
    'SUM_PRED', 'SUM_FACT', 'SUM_PLAN', 'FACT', 'PRED', 'PLAN',
    'OWNER', 'PARENT', 'CHILD', 'DEPENDENT', 'COUNT_CHILD',
    'IBAN', 'ACCOUNT', 'BANK', 'BANK_ACCOUNT', 'BANK_NAME',
    'CREATE_DATE', 'CREATE_TIME', 'MODIFY_DATE', 'ROW_ID', 'ID_REC',
]


def exists(column):
    """Существует ли колонка в таблице запроса приложения."""
    cond = ('REESTRFL_RN.%s IS NULL OR REESTRFL_RN.%s IS NOT NULL'
            % (column, column))
    try:
        GATE.wait()
        return truth(cond)
    except ValueError:
        return None


def main():
    with ThreadPoolExecutor(max_workers=24) as pool:
        found = {col: ok for col, ok in
                 zip(CANDIDATES, pool.map(exists, CANDIDATES))}
    hits = [col for col, ok in found.items() if ok]
    print('найдено колонок: %d из %d' % (len(hits), len(CANDIDATES)))
    print(json.dumps(hits, ensure_ascii=False))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       '..', '..', 'data', 'grp', 'search_columns.json')
    with open(os.path.abspath(out), 'w', encoding='utf-8') as fh:
        json.dump({'table': TABLE, 'found': hits,
                   'probed': len(CANDIDATES)}, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
