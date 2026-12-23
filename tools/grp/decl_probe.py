"""Проверка наличия значений в декларации (TNS04001) по УНП — строго последовательно.

Одна проба на колонку: `LENGTH((SELECT MIN(<col>) FROM TNS04001 WHERE CUNPF=UNP))
BETWEEN 1 AND 999` — истина означает «строка есть и значение не пустое».
Параллельные тяжёлые сканы TNS04001 душат канал (таймауты 90 с), поэтому
здесь один поток и увеличенный таймаут.

    python3 tools/grp/decl_probe.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agg  # noqa: E402

COLS = ['DROZHD', 'VPADRES', 'VNAIMP', 'VKONTAKT', 'DREG', 'DOP']


def main():
    timeout = int(sys.argv[1]) if len(sys.argv) > 1 else 240
    for col in COLS:
        cond = ("LENGTH((SELECT MIN(%s) FROM TNS04001 WHERE CUNPF=UNP))"
                "BETWEEN 1 AND 999" % col)
        started = time.time()
        try:
            ok = agg.probe(cond, timeout=timeout)
        except Exception as exc:
            ok = 'ошибка: %s' % exc
        print('%-9s %s (%.0f с)' % (col, ok, time.time() - started), flush=True)


if __name__ == '__main__':
    main()
