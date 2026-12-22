"""Поиск короткого маркера, встречающегося ровно в одной строке ALL_SOURCE.

Короткий уникальный маркер укорачивает адрес строки настолько, что в лимит
поля помещается диапазонная проба «BETWEEN» (9 запросов на позицию вместо
до 95 при равенстве).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pass_pipeline as pp       # noqa: E402
from jdbc_src import read_number, log  # noqa: E402

CANDIDATES = ['jdb', 'thin', 'orac', 'serv', 'snam', 'tns', 'ojdb', 'host',
               'HOST', 'SERVICE', 'url', 'URL', 'dsn', 'DSN', 'logi', 'LOGIN',
               'wall', 'WALLET', 'conn', 'CONN', 'driv', 'pass', 'PASS',
               'port', 'PORT', '1521', 'api_', 'jdbc', 'Data', 'data']


def main():
    pp.patch_timeout()
    for tok in CANDIDATES:
        expr = "(SELECT COUNT(*) FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % tok
        count = read_number(expr, 4)
        log('маркер %-9s строк: %s' % (repr(tok), count))


if __name__ == '__main__':
    main()
