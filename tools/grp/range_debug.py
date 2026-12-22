"""Отладка условия «имя И УНП в диапазоне»: длина поля и форма ответа.

Двоичный поиск УНП по фамилии отвечал ложью за 0,2 с — это время индексного
поиска, а не полного скана. Проверяем, где ломается условие: длина поля,
разбор литерала или сам диапазон.

    python3 tools/grp/range_debug.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agg import raw_condition  # noqa: E402

CASES = [
    ('только фамилия (16 hex)', "INSTR(RAWTOHEX(FULL_NAME),'CCE8F1F2E5F7EAEE')!=0"),
    ('фамилия + полный диапазон', "INSTR(RAWTOHEX(FULL_NAME),'CCE8F1F2E5F7EAEE') AND UNP BETWEEN '000000000' AND '999999999'"),
    ('только диапазон', "UNP BETWEEN '000000000' AND '999999999'"),
    ('диапазон с реальным префиксом', "UNP BETWEEN '100000000' AND '199999999'"),
    ('фамилия + узкий диапазон', "INSTR(RAWTOHEX(FULL_NAME),'CCE8F1F2E5F7EAEE') AND UNP BETWEEN '100000000' AND '199999999'"),
    ('фамилия 8 hex + диапазон', "INSTR(RAWTOHEX(FULL_NAME),'CCE8F1F2') AND UNP BETWEEN '100000000' AND '199999999'"),
    ('фамилия 16 hex + диапазон 7-7', "INSTR(RAWTOHEX(FULL_NAME),'CCE8F1F2E5F7EAEE') AND UNP BETWEEN '700000000' AND '799999999'"),
]


def main():
    for label, cond in CASES:
        payload = "x'OR (%s)--" % cond
        size = len(payload.encode('utf-8'))
        if size > 99:
            print('%-32s ПРОПУЩЕНО (%d Б)' % (label, size))
            continue
        try:
            ok, n, elapsed = raw_condition(cond, timeout=180)
            print('%-32s %-7s %4d B %6.2fs  (поле %d Б)'
                  % (label, 'ИСТИНА' if ok else 'ложь', n, elapsed, size))
        except Exception as exc:  # noqa: BLE001
            print('%-32s ОШИБКА %s' % (label, exc))


if __name__ == '__main__':
    main()
