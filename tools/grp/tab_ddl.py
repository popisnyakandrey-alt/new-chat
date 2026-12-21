"""Чтение DDL таблицы через DBMS_METADATA.

Имена колонок лежат в словаре, но адрес «имя таблицы + номер колонки» не
помещается в лимит поля вместе с ASCII(SUBSTR(...)). Короткий адрес — сам
DDL: он возвращает весь текст CREATE TABLE с именами колонок и типами.

    python3 tab_ddl.py REESTRFL_RN 220
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from src_row import read_positions  # noqa: E402

inventory.GATE.rate = 400.0

LIMIT = 100


def ddl_inner(table):
    return ("(SELECT DBMS_METADATA.GET_DDL('TABLE','%s') FROM DUAL)" % table)


def main():
    table = sys.argv[1]
    maxpos = int(sys.argv[2]) if len(sys.argv) > 2 else 220
    inner = ddl_inner(table)

    probe = 'ASCII(SUBSTR(%s,1)) = 67' % inner
    if len("x'OR " + probe + "--") > LIMIT:
        raise SystemExit('адрес не помещается в лимит поля')

    text, stats = read_positions(inner, maxpos=maxpos, workers=48)
    print(repr(text))

    names = re.findall(r'"([A-Z0-9_$#]+)"\s+(NUMBER|VARCHAR2|CHAR|DATE|TIMESTAMP|CLOB)', text)
    out = {
        'table': table,
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'text': text,
        'columns': [{'name': name, 'type': kind} for name, kind in names],
        'stats': stats,
    }
    print('колонки: %s' % [item['name'] for item in out['columns']], flush=True)

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                        'data', 'grp', 'tab_ddl.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    store = {}
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as fh:
                store = json.load(fh)
        except ValueError:
            store = {}
    store[table] = out
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(store, fh, ensure_ascii=False, indent=1)
    print('записано: %s' % path)


if __name__ == '__main__':
    main()
