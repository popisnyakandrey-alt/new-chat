"""Строки объекта USER_SOURCE, где встречается токен.

Номер LINE в USER_SOURCE повторяется между объектами, поэтому условие должно
содержать и имя объекта. EXISTS-форма с двумя предикатами не помещается в
лимит поля, а адрес строки помещается:

    INSTR((SELECT TEXT FROM USER_SOURCE WHERE NAME='ANS02001' AND LINE=520),'SEL')!=0
— 82 знака, вместе с обёрткой 90 байт, токен влезает до 13 знаков.

Проба на строку — один запрос, поэтому строки опрашиваются параллельно.

    python3 src_scan_object.py ANS02001 1 700 SELECT FROM REESTRFL
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from rpc import build_frame, session_request  # noqa: E402

inventory.GATE.rate = 400.0

PREFIX = "x'OR "
SUFFIX = "--"
LIMIT = 100


def payload_len(cond):
    return len(PREFIX + cond + SUFFIX)


def truth(cond, attempts=2):
    value = PREFIX + cond + SUFFIX
    if len(value) > LIMIT:
        raise ValueError('условие не помещается в лимит поля (%d B)' % len(value))
    last = None
    for _ in range(attempts):
        try:
            frame = build_frame('Тест Тест Тест', value)
            st, data, _ = session_request(frame, timeout=20)
            if st != 200:
                last = 'статус %s' % st
                continue
            return b'//OK[' in data
        except Exception as exc:  # noqa: BLE001 — сеть отвечает по-разному
            last = exc
    raise RuntimeError('условие не проверено (%s)' % last)


def line_cond(name, line, token):
    """Адрес строки объекта с проверкой токена."""
    return ("INSTR((SELECT TEXT FROM USER_SOURCE WHERE NAME='%s' AND LINE=%d),'%s')!=0"
            % (name, line, token))


def scan(name, token, first, last, workers=48):
    """Номера строк объекта, где встречается токен."""
    def one(line):
        cond = line_cond(name, line, token)
        if payload_len(cond) > LIMIT:
            return line, None
        inventory.GATE.wait()
        try:
            return line, truth(cond)
        except Exception:  # noqa: BLE001
            return line, None

    hits = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for line, ok in pool.map(one, range(first, last + 1)):
            if ok:
                hits.append(line)
    return hits


def main():
    name = sys.argv[1]
    first = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    last = int(sys.argv[3]) if len(sys.argv) > 3 else 700
    tokens = sys.argv[4:]

    out = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'object': name,
        'range': [first, last],
        'tokens': {},
    }
    for token in tokens:
        hits = scan(name, token, first, last)
        out['tokens'][token] = hits
        print('%s: %s' % (token, hits or 'нет'), flush=True)

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                        'data', 'grp', 'src_scan.json')
    path = os.path.normpath(path)
    existing = {}
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict):
                existing = loaded
        except (OSError, ValueError):
            existing = {}
    existing['%s:%d-%d' % (name, first, last)] = out
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(existing, fh, ensure_ascii=False, indent=1)
    print('записано: %s' % path)


if __name__ == '__main__':
    main()
