"""Поиск строк исходника по нескольким токенам за один проход.

Условие EXISTS с INSTR над USER_SOURCE короче скалярного адреса и не
требует имени объекта: проверяется «есть ли токен в строке с номером n».
Список строк на входе — результат src_scan.py.

    python3 src_find.py src_scan_SELECT.json REESTRFL EXECUTE IMMEDIATE
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import truth  # noqa: E402

PREFIX = "x'OR "
SUFFIX = "--"
LIMIT = 100
DATA = '/vercel/share/v0-project/data/grp'


def payload_len(cond):
    return len(PREFIX + cond + SUFFIX)


def has_token(line, token):
    cond = "EXISTS(SELECT 1 FROM USER_SOURCE WHERE LINE=%d AND INSTR(TEXT,'%s')!=0)" % (line, token)
    if payload_len(cond) > LIMIT:
        return None
    try:
        return truth(cond, anchored=False)
    except Exception:  # noqa: BLE001
        return None


def main():
    scan_file = sys.argv[1]
    tokens = sys.argv[2:]
    hits = json.load(open(os.path.join(DATA, scan_file), encoding='utf-8'))['hits']

    def one(line):
        found = []
        for token in tokens:
            if has_token(line, token):
                found.append(token)
        return line, found

    with ThreadPoolExecutor(max_workers=24) as pool:
        for line, found in pool.map(one, hits):
            if found:
                print('строка %-5d %s' % (line, ', '.join(found)), flush=True)


if __name__ == '__main__':
    main()
