"""Чтение текста исходников приложения из USER_SOURCE через булев канал.

Прежний считыватель отбрасывал всё, кроме букв, цифр и подчёркивания, а в
исходниках PL/SQL почти нет таких символов: там пробелы, скобки, кавычки и
точки. Здесь читается код символа (двоичный поиск по ASCII, затем расширенный
поиск по Unicode) и текст восстанавливается на стороне клиента.

Лимит поля УНП — 100 байт, поэтому скалярное выражение выбирается коротким:
строка исходника адресуется номером LINE, а не поиском по токену.

    python3 source_text.py scan PASP        # номера строк, где встречается токен
    python3 source_text.py line 999         # текст строки с номером 999
    python3 source_text.py token PASP       # строки с токеном и их текст

Каждая строка USER_SOURCE — отдельная строка PL/SQL: TEXT содержит её текст,
LINE — номер строки внутри объекта, NAME — имя объекта.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from inventory import count_of, fits, truth  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'grp', 'source_text.json')

RATE = 250.0
WORKERS = 32

inventory.GATE.rate = RATE


def safe_truth(cond, attempts=3):
    """Истина/ложь с повтором: сервис изредка обрывает соединение по таймауту."""
    last = None
    for _ in range(attempts):
        try:
            return truth(cond)
        except Exception as exc:  # noqa: BLE001 — сеть отвечает по-разному
            last = exc
            time.sleep(1.0)
    raise RuntimeError('условие не проверено: %s (%s)' % (cond, last))


def code_at(inner, pos):
    """Код символа в позиции pos (None — конец строки или NULL)."""
    probe = 'ASCII(SUBSTR(%s,%d)) BETWEEN %%d AND %%d' % (inner, pos)
    if not fits(probe % (32, 126)):
        return None

    lo, hi = 32, 126
    while lo < hi:
        mid = (lo + hi) // 2
        inventory.GATE.wait()
        if safe_truth(probe % (lo, mid)):
            hi = mid
        else:
            lo = mid + 1
    if lo in (32, 126):
        inventory.GATE.wait()
        if not safe_truth('ASCII(SUBSTR(%s,%d)) = %d' % (inner, pos, lo)):
            return None
        return lo

    # Символ вне ASCII: ищем в расширенном диапазоне.
    lo, hi = 127, 65535
    while lo < hi:
        mid = (lo + hi) // 2
        inventory.GATE.wait()
        if safe_truth(probe % (lo, mid)):
            hi = mid
        else:
            lo = mid + 1
    inventory.GATE.wait()
    if not safe_truth('ASCII(SUBSTR(%s,%d)) = %d' % (inner, pos, lo)):
        return None
    return lo


def read_text(inner, maxlen=200, workers=WORKERS):
    """Текст скалярного выражения: сначала длина, затем символы параллельно.

    Длина меряется двоичным поиском по LENGTH(...) — это несколько запросов
    вместо сотни, потому что за концом строки символов нет и читать их
    бессмысленно.
    """
    if not fits('ASCII(SUBSTR(%s,1)) BETWEEN 32 AND 126' % inner):
        raise SystemExit('выражение не помещается в лимит поля: %s' % inner)

    length = maxlen
    if fits('LENGTH(%s) BETWEEN 0 AND %d' % (inner, maxlen)):
        try:
            length = count_of('LENGTH(%s)' % inner, 0, maxlen)
        except RuntimeError:
            length = maxlen
    if length == 0:
        return ''

    def one(pos):
        return pos, code_at(inner, pos)

    chars = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(one, p) for p in range(1, length + 1)]
        for fut in as_completed(futures):
            pos, code = fut.result()
            if code is not None:
                chars[pos] = chr(code)
    return ''.join(chars.get(p, '') for p in range(1, length + 1))


def line_inner(row):
    """Текст строки исходника по её порядковому номеру.

    Адрес короткий: ROWNUM выбирает ровно одну строку, а MIN(TEXT) непригоден —
    TEXT в USER_SOURCE имеет тип LONG, и агрегат по нему даёт ORA-00997.
    """
    return "(SELECT TEXT FROM USER_SOURCE WHERE ROWNUM=%d)" % row


def scan_rows(token, maxrow=2500, workers=24):
    """Порядковые номера строк USER_SOURCE, где встречается токен.

    ROWNUM берётся внутри скалярного подзапроса: в EXISTS оптимизатор
    переписывает предикат, и номер строки перестаёт означать номер строки.
    """
    def one(row):
        cond = ("INSTR(SUBSTR((SELECT TEXT FROM USER_SOURCE WHERE ROWNUM=%d),1,120),'%s')!=0"
                % (row, token))
        if not fits(cond):
            return None
        inventory.GATE.wait()
        return row if safe_truth(cond) else None

    hits = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(one, range(1, maxrow + 1)):
            if res:
                hits.append(res)
    return sorted(hits)


def scan(token, maxrow=2500, workers=24):
    """Порядковые номера строк исходника, где встречается токен (скан параллельный)."""
    def one(row):
        cond = ("EXISTS(SELECT 1 FROM USER_SOURCE WHERE ROWNUM=%d AND INSTR(TEXT,'%s')!=0)"
                % (row, token))
        if not fits(cond):
            return None
        inventory.GATE.wait()
        return row if safe_truth(cond) else None

    hits = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(one, range(1, maxrow + 1)):
            if res:
                hits.append(res)
    return sorted(hits)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'scan'
    arg = sys.argv[2] if len(sys.argv) > 2 else 'PASP'
    result = {'mode': mode, 'arg': arg, 'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}

    if mode == 'cond':
        cond = arg
        print('условие: %s' % cond)
        print('влезает: %s' % fits(cond))
        try:
            print('истина: %s' % safe_truth(cond))
        except Exception as exc:  # noqa: BLE001
            print('ошибка: %s' % exc)
        return
    if mode == 'line':
        line = int(arg)
        text = read_text(line_inner(line), maxlen=220)
        result['line'] = line
        result['text'] = text
        print(repr(text))
    elif mode == 'lines':
        lines = [int(x) for x in arg.replace(' ', '').split(',') if x]
        texts = []
        for line in lines:
            text = read_text(line_inner(line), maxlen=220)
            texts.append({'line': line, 'text': text})
            print('строка %d: %r' % (line, text), flush=True)
        result['texts'] = texts
    elif mode == 'rows':
        hits = scan_rows(arg)
        result['rows'] = hits
        print('строк с токеном %r: %s' % (arg, hits or 'нет'), flush=True)
    elif mode in ('scan', 'token'):
        hits = scan(arg)
        result['lines'] = hits
        print('строк с токеном %r: %s' % (arg, hits or 'нет'), flush=True)
        if mode == 'token':
            texts = []
            for line in hits[:10]:
                text = read_text(line_inner(line), maxlen=200)
                texts.append({'line': line, 'text': text})
                print('  строка %d: %r' % (line, text), flush=True)
            result['texts'] = texts
    else:
        print('неизвестный режим: %s' % mode)
        return

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print('\nсохранено: %s' % OUT)


if __name__ == '__main__':
    main()
