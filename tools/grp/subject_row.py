"""Чтение строки субъекта из таблицы поиска — целиком, через слепой канал.

Адресация строки — по УНП (уникален в реестре): условие вида
`UNP='100682474' AND ASCII(SUBSTR(<поле>,1,1)) BETWEEN lo AND hi`.
Значения читаются по одному байту, кириллица — в однобайтовой кодировке
базы, поэтому байт снимается точно, без угадывания алфавита.

Плюс — агрегаты по схеме: размеры таблиц и счётчики. Они показывают
масштаб данных за приложением и границы области видимости.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rows  # noqa: E402
from inventory import count_of  # noqa: E402

UNP = '100682474'
TABLE = 'REESTRFL_RN'
FIELDS = ['UNP', 'FULL_NAME', 'STATE']
AGGREGATES = [
    ('строк в реестре физлиц', 'SELECT COUNT(*) FROM REESTRFL_RN'),
    ('строк в таблице деклараций', 'SELECT COUNT(*) FROM DECLARATION'),
    ('таблиц в схеме приложения', 'SELECT COUNT(*) FROM USER_TABLES'),
    ('колонок в схеме приложения', 'SELECT COUNT(*) FROM USER_TAB_COLUMNS'),
    ('колонок в реестре физлиц',
     "SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='REESTRFL_RN'"),
    ('колонок в таблице деклараций',
     "SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='DECLARATION'"),
]
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   '..', '..', 'data', 'grp', 'subject.json'))


def save(doc):
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)


def main():
    started = time.time()
    fields = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {field: pool.submit(rows.extract_bytes, field,
                                       prefix="UNP='%s'" % UNP, maxlen=64,
                                       pool=pool)
                   for field in FIELDS}
        for field, future in futures.items():
            fields[field] = future.result()
    print('поля субъекта:')
    for field, value in fields.items():
        print('  %-12s %r' % (field, value))

    doc = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'table': TABLE,
        'unp': UNP,
        'name': fields.get('FULL_NAME', ''),
        'fields': fields,
        'aggregates': {},
        'requests': rows.STATS['requests'],
        'seconds': round(rows.STATS['seconds'], 1),
        'elapsed': round(time.time() - started, 1),
    }
    save(doc)

    print('агрегаты по схеме:')
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {label: pool.submit(count_of, expr, 0, 1 << 27)
                   for label, expr in AGGREGATES}
        for label, future in futures.items():
            try:
                value = future.result()
            except Exception as exc:
                print('  %-30s не измерено: %s' % (label, exc), flush=True)
                continue
            doc['aggregates'][label] = value
            print('  %-30s %d' % (label, value), flush=True)
            save(doc)

    doc['elapsed'] = round(time.time() - started, 1)
    save(doc)
    print('записано: %s' % OUT)


if __name__ == '__main__':
    main()
