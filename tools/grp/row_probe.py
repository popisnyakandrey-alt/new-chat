"""Разовая проверка первой строки реестра: УНП и ФИО.

Скрипт пишет результат по мере готовности, чтобы частичный вывод не потерялся:
  /tmp/grp_row_unp.txt  — УНП первой строки
  /tmp/grp_row_name.txt — ФИО первой строки
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rows import ALPHA_DIGIT, ALPHA_NAME, extract_expr, value_length  # noqa: E402

ROW = 'ROWNUM=1'


def main():
    t0 = time.time()
    unp = extract_expr('UNP', prefix=ROW, alphabet=ALPHA_DIGIT, group=5, workers=1)
    with open('/tmp/grp_row_unp.txt', 'w', encoding='utf8') as fh:
        fh.write(unp + '\n')
    print('UNP = %s  (%.0fs)' % (unp, time.time() - t0), flush=True)

    name = extract_expr('FULL_NAME', prefix=ROW, alphabet=ALPHA_NAME, group=12, workers=8)
    with open('/tmp/grp_row_name.txt', 'w', encoding='utf8') as fh:
        fh.write(name + '\n')
    print('FULL_NAME = %s  (%.0fs)' % (name, time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
