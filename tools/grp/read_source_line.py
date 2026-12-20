"""Чтение строки PL/SQL-исходника из USER_SOURCE через булев канал.

Если токен встречается ровно в одной строке, она читается скалярным
подзапросом (быстрый путь: сравнение диапазонами). Если строк несколько,
берётся лексикографически первая (MIN(TEXT)) — этот путь медленнее, потому
что условие не помещается в лимит payload и символы проверяются через CHR().

    python3 read_source_line.py --token IDENTITY
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_string import extract, truth  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), 'data', 'grp', 'source_line.json')


def single_row(where):
    """Есть ли ровно одна строка (скалярный подзапрос без ошибки ORA-01427)."""
    probe = ("(SELECT SUBSTR(TEXT,1,1) FROM USER_SOURCE WHERE %s) IS NOT NULL" % where)
    return truth(probe)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--token', default='IDENTITY')
    ap.add_argument('--line', type=int, default=0,
                    help='номер строки в USER_SOURCE (берётся лексикографически первая)')
    ap.add_argument('--max-chars', type=int, default=220)
    ap.add_argument('--workers', type=int, default=8)
    args = ap.parse_args()

    if args.line:
        where = "LINE=%d" % args.line
        expr = "(SELECT SUBSTR(MIN(TEXT),{pos},1) FROM USER_SOURCE WHERE %s)" % where
        mode = 'line%d' % args.line
    else:
        where = "INSTR(TEXT,'%s')!=0" % args.token
        if single_row(where):
            expr = "(SELECT SUBSTR(TEXT,{pos},1) FROM USER_SOURCE WHERE %s)" % where
            mode = 'single'
        else:
            expr = "(SELECT SUBSTR(MIN(TEXT),{pos},1) FROM USER_SOURCE WHERE %s)" % where
            mode = 'min'
    print('режим чтения: %s' % mode, flush=True)

    text = extract(expr, args.max_chars, workers=args.workers)
    data = {'token': args.token, 'mode': mode, 'text': text}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    print(text)


if __name__ == '__main__':
    main()
