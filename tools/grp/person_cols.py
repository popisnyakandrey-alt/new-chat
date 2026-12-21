"""Сначала выясняем, какие поля у субъекта вообще заполнены, — потом читаем их.

Чтение значения стоит дорого (подзапрос к TNS04001 идёт без индекса, 4–8 с на
пробу), поэтому сначала одна проба на колонку: `IS NOT NULL`. Потом читаются
только непустые поля.

    python3 person_cols.py --budget 600
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_all as pa  # noqa: E402

ROOT = pa.ROOT
LOGPATH = os.path.join(ROOT, 'data', 'grp', 'person_cols.log')
OUTPATH = os.path.join(ROOT, 'data', 'grp', 'person_cols.json')
SCHEMA = os.path.join(ROOT, 'data', 'grp', 'schema_columns.json')
CLN = pa.CLN

# (таблица, ключ) — источники, где ищем субъекта
SOURCES = [
    ('TNS04001', "CLN='%s'" % CLN),
    ('REESTRFL_REM', "INSTR(UNF,'Лесковская')!=0"),
]


def nonnull_probe(table, key, column):
    cond = 'EXISTS(SELECT 1 FROM %s WHERE %s AND %s IS NOT NULL)' % (table, key, column)
    if not pa.fits(cond, 'anchor'):
        return None
    try:
        return pa.oracle(cond, 'anchor')
    except Exception:
        return None


def main():
    budget = 600.0
    for i, arg in enumerate(sys.argv):
        if arg == '--budget' and i + 1 < len(sys.argv):
            budget = float(sys.argv[i + 1])
    started = time.time()
    pa.DEADLINE[0] = started + budget
    open(LOGPATH, 'w').close()
    schema = json.load(open(SCHEMA, encoding='utf-8'))
    pool = ThreadPoolExecutor(max_workers=16)
    result = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'sources': []}

    for table, key in SOURCES:
        if pa.out_of_time():
            break
        cols = schema.get(table, {}).get('identifiers', [])
        pa.log('проба заполненности: %s (%d колонок)' % (table, len(cols)))
        # 1) есть ли строка
        exists = pa.oracle('EXISTS(SELECT 1 FROM %s WHERE %s)' % (table, key), 'anchor')
        pa.log('  строка по ключу %s: %s' % (key, 'ЕСТЬ' if exists else 'нет'))
        if not exists:
            continue
        # 2) какие поля заполнены
        t0 = time.time()
        flags = list(pool.map(lambda c: nonnull_probe(table, key, c), cols))
        filled = [c for c, f in zip(cols, flags) if f]
        pa.log('  заполнено полей: %d из %d (%.0f s)' % (len(filled), len(cols), time.time() - t0))
        # 3) читаем заполненные
        entry = {'table': table, 'key': key, 'fields': {}}
        for col in filled:
            if pa.out_of_time():
                entry['fields'][col] = '<время вышло>'
                continue
            expr = "(SELECT %s FROM %s WHERE %s)" % (col, table, key)
            mode, form = pa.pick_mode(expr)
            if not mode:
                entry['fields'][col] = '<не помещается в поле>'
                continue
            value = pa.read_value(expr, pool, mode)
            entry['fields'][col] = value
            pa.log('  %-14s %r  [%s/%s]' % (col, value, mode, form))
        result['sources'].append(entry)

    result['requests'] = pa.STATS['requests']
    result['seconds'] = round(time.time() - started, 1)
    with open(OUTPATH, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    pa.log('запросов: %d  время: %.1f s  записано: %s'
        % (pa.STATS['requests'], result['seconds'], OUTPATH))
    pool.shutdown(wait=False, cancel_futures=True)


if __name__ == '__main__':
    main()
