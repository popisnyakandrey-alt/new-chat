"""Форма схемы: распределение таблиц и колонок по первой букве имени.

Имена таблиц недостижимы (ROWNUM>1 недоступен в контексте внешнего запроса,
а словарь не помещается в лимит поля вместе с фильтром по таблице), но
счётчики помещаются: COUNT(*) WHERE ASCII(SUBSTR(<имя>,1,1)) = <код>.
Операторы сравнения со знаком «>» фильтр поля режет, сравнение по коду —
нет, поэтому распределение снимается по первой букве имени.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventory import count_of  # noqa: E402

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   '..', '..', 'data', 'grp', 'shape.json'))
SYMBOLS = ([chr(c) for c in range(ord('A'), ord('Z') + 1)]
           + [str(d) for d in range(10)] + ['_'])
QUERIES = [
    ('tables', 'SELECT COUNT(*) FROM USER_TABLES WHERE ASCII(TABLE_NAME)=%d', 128),
    ('columns', 'SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE ASCII(COLUMN_NAME)=%d', 8192),
]


def main():
    started = time.time()
    doc = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'symbols': SYMBOLS, 'distribution': {}}
    with ThreadPoolExecutor(max_workers=24) as pool:
        futures = {}
        for key, template, hi in QUERIES:
            for symbol in SYMBOLS:
                futures[(key, symbol)] = pool.submit(
                    count_of, template % ord(symbol), 0, hi)
        for (key, symbol), future in futures.items():
            doc['distribution'].setdefault(key, {})[symbol] = future.result()
    doc['distribution'] = {
        key: [{'symbol': symbol, 'count': doc['distribution'][key][symbol]}
              for symbol in SYMBOLS]
        for key, _, _ in QUERIES
    }
    doc['seconds'] = round(time.time() - started, 1)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    for key, _, _ in QUERIES:
        parts = ['%s=%d' % (row['symbol'], row['count'])
                 for row in doc['distribution'][key] if row['count']]
        print('%s: %s' % (key, ', '.join(parts)))
    print('записано: %s (%.1fs)' % (OUT, doc['seconds']))


if __name__ == '__main__':
    main()
