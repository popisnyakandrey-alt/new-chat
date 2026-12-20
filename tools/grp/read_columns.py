"""Имена колонок таблицы по словарю Oracle — для произвольной таблицы.

Индекс первой колонки таблицы в USER_TAB_COLUMNS считается суммой колонок
таблиц, стоящих раньше по алфавиту (счётчик снимается тем же слепым каналом).
Дальше имена читаются по одной строке словаря.

    python3 read_columns.py REESTRFL_RN
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventory import count_of, extract_strings, extract_text  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'grp', 'columns')


def column_count(table):
    """Число колонок таблицы."""
    expr = "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='%s')" % table
    return count_of(expr, 0, 1 << 13)


def first_row(table):
    """Индекс первой строки словаря, относящейся к таблице."""
    expr = "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME<'%s')" % table
    return count_of(expr, 0, 1 << 16) + 1


def read_columns(table, force=False):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, '%s.json' % table)
    if os.path.exists(path) and not force:
        data = json.load(open(path))
        print('%s: %s' % (table, ', '.join(data['columns'])))
        return data['columns']

    total = column_count(table)
    index = first_row(table)
    check = extract_text('(SELECT TABLE_NAME FROM USER_TAB_COLUMNS WHERE ROWNUM=%d)' % index,
                         maxlen=30)
    if check != table:
        raise SystemExit('! порядок словаря не подтверждён: на строке %d ожидалось %s, получено %s'
                         % (index, table, check or '∅'))

    def inner(n):
        return '(SELECT COLUMN_NAME FROM USER_TAB_COLUMNS WHERE ROWNUM=%d)' % (index + n - 1)

    names = extract_strings(inner, total, maxlen=30)
    data = {'table': table, 'index': index, 'columns': names}
    with open(path, 'w') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print('%s: строки словаря %d..%d' % (table, index, index + total - 1))
    print('%s: %s' % (table, ', '.join(names)))
    return names


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    read_columns(sys.argv[1].upper(), force='--force' in sys.argv)
