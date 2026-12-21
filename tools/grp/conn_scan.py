"""Поиск строки подключения приложения в USER_SOURCE.

Сканируем номера строк на вхождение токенов, характерных для строки
подключения: порт 1521, JDBC-URL, вызов getConnection, слово Password.
Проба на строку — один запрос, строки опрашиваются параллельно.

    python3 conn_scan.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import src_pos  # noqa: E402

TOKENS = ['1521', 'jdbc', 'getConnection', 'Password', 'DSN', 'oracle']
LAST = 1400


def main():
    result = {}
    for token in TOKENS:
        hits = src_pos.scan(token, 1, LAST)
        result[token] = hits
        print('%-14s -> %s' % (token, hits or 'нет'), flush=True)
    with open('/vercel/share/v0-project/data/grp/conn_scan.json', 'w',
              encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
