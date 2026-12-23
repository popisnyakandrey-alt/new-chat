"""Поиск подстроки имени в любой позиции ФИО (F-14).

Условие `SUBSTR(RAWTOHEX(FULL_NAME),p,n)='<hex>'` проверяет подстроку на
позиции p в hex-представлении (p нечётное — граница символа). Позволяет
искать «Антон Юрьевич» независимо от фамилии.

    python3 tools/grp/name_any.py "Антон Юрьевич"
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agg import raw_condition  # noqa: E402

LIMIT = 99
MAX_BYTES = 60


def hex_cp1251(text):
    return text.encode('cp1251', 'replace').hex().upper()


def probe(cond, timeout=120):
    ok, n, elapsed = raw_condition(cond, timeout=timeout)
    return ok, elapsed


def main():
    needle = sys.argv[1]
    hx = hex_cp1251(needle)
    t0 = time.time()
    hits = []
    for pos in range(1, MAX_BYTES * 2, 2):
        cond = "SUBSTR(RAWTOHEX(FULL_NAME),%d,%d)='%s'" % (pos, len(hx), hx)
        if len("x'OR (%s)--" % cond) > LIMIT:
            print('условие не влезает на позиции %d' % pos)
            break
        ok, elapsed = probe(cond)
        if ok:
            hits.append(pos)
            print('совпадение на позиции %d (%.1f с)' % (pos, elapsed), flush=True)
    print('итого позиций: %d, совпадений: %d, %.0f с'
          % ((MAX_BYTES * 2 + 1) // 2, len(hits), time.time() - t0))
    if hits:
        print('позиции:', hits)


if __name__ == '__main__':
    main()
