"""Быстрое чтение полей карточки субъекта слепым каналом (F-14).

Каждое поле читается так: длина — бинарным поиском по LENGTH(...), символы —
бинарным поиском по ASCII(SUBSTR(...)) с подсказкой диапазона (для дат через
TO_CHAR это узкий диапазон ASCII, в 3-4 раза меньше проб). Позиции читаются
параллельно.

    python3 tools/grp/card_read.py MNS04001 "CLN='4270138B022PB8'" DROZHD,VMROZHD,CPOL
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_full3 as pf3  # noqa: E402

DATE_FIELDS = {'DROZHD', 'DREG', 'DREGR', 'VD', 'DATAZ', 'DOP', 'DTO', 'DFROM',
               'DDOGN', 'DDOGK'}
WORKERS = 14


NOCLOB = {'XMLADR', 'XMLPASP', 'XMLFZL', 'XMLWRK', 'VXML'}


def expr_for(table, key, col):
    """MIN() снимает ORA-01427, если у субъекта несколько строк карточки."""
    if col in NOCLOB:
        base = '(SELECT %s FROM %s WHERE %s)' % (col, table, key)
    else:
        base = '(SELECT MIN(%s) FROM %s WHERE %s)' % (col, table, key)
    if col in DATE_FIELDS:
        return "TO_CHAR(%s,'YYYY-MM-DD')" % base, 45, 57
    return base, 32, 126


def read_field(table, key, col, maxlen=80, outer=None):
    expr, lo_ch, hi_ch = expr_for(table, key, col)

    def probe(cond):
        if outer:
            return outer[0](cond)
        return pf3.oracle(cond)

    def at_least(v):
        cond = 'LENGTH(%s)BETWEEN %d AND 999' % (expr, v)
        if not pf3.fits(cond):
            return False
        return probe(cond)

    if not at_least(1):
        return ''
    lo, hi = 1, maxlen
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if at_least(mid):
            lo = mid
        else:
            hi = mid - 1
    length = lo

    def byte_at(p):
        def rng(a, b):
            cond = 'ASCII(SUBSTR(%s,%d))BETWEEN %d AND %d' % (expr, p, a, b)
            if not pf3.fits(cond):
                return False
            return probe(cond)
        if not rng(lo_ch, hi_ch):
            return None
        a, b = lo_ch, hi_ch
        while a < b:
            mid = (a + b + 1) // 2
            if rng(mid, hi_ch):
                a = mid
            else:
                b = mid - 1
        return a

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        raw = list(pool.map(byte_at, range(1, length + 1)))
    out = bytearray()
    for value in raw:
        out.append(value if value else 0x3f)
    return bytes(out).decode('cp1251', 'replace')


def main():
    table = sys.argv[1]
    key = sys.argv[2]
    cols = sys.argv[3].split(',')
    outer = None
    if len(sys.argv) > 5:
        import dossier as ds
        unp, fio = sys.argv[4], sys.argv[5]
        outer = (lambda cond: ds.probe(unp, fio, cond),)
    out = {}
    for col in cols:
        try:
            out[col] = read_field(table, key, col, outer=outer)
        except Exception as exc:  # noqa: BLE001
            out[col] = 'ошибка: %s' % exc
        print('%-12s %s' % (col, out[col]), flush=True)
    path = os.path.join(pf3.ROOT, 'data', 'grp', 'card_%s.json' % table)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump({'table': table, 'key': key, 'fields': out,
                   'requests': pf3.pa.STATS['requests']}, fh, ensure_ascii=False, indent=1)
    print('записано:', path)


if __name__ == '__main__':
    main()
