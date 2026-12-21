"""Сборка данных раздела «Схема» из результата чтения DDL.

    python3 report_columns.py

Читает data/grp/ddl_scan.json (имена колонок, прочитанные из DDL) и
собирает data/grp/schema_columns.json — тот формат, который уже читает
отчёт: для каждой таблицы список идентификаторов и известные типы.
"""
import json
import os

DATA = '/vercel/share/v0-project/data/grp'


def main():
    scan = json.load(open(os.path.join(DATA, 'ddl_scan.json'), encoding='utf-8'))['tables']
    out_path = os.path.join(DATA, 'schema_columns.json')
    current = {}
    if os.path.exists(out_path):
        current = json.load(open(out_path, encoding='utf-8'))

    merged = {}
    stats = {'tables': 0, 'columns': 0, 'complete': 0, 'partial': 0}
    for name, entry in scan.items():
        names = entry.get('names') or []
        types = (current.get(name) or {}).get('types') or {}
        merged[name] = {
            'quotes': entry.get('quotes'),
            'identifiers': names,
            'types': {n: types[n] for n in names if n in types},
        }
        stats['tables'] += 1
        stats['columns'] += len(names)
        if entry.get('complete'):
            stats['complete'] += 1
        else:
            stats['partial'] += 1
    with open(out_path, 'w', encoding='utf-8') as fh:
        json.dump(merged, fh, ensure_ascii=False, indent=1)
    print('таблиц %d, колонок %d, полностью %d, частично %d'
          % (stats['tables'], stats['columns'], stats['complete'], stats['partial']))


if __name__ == '__main__':
    main()
