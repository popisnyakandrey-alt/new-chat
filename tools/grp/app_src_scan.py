"""Инвентаризация исходников текущей учётной записи (F-14, фаза «исходники»).

Раньше маркеры искались по ALL_SOURCE целиком, поэтому в «найдено» попадали
слова из системных пакетов Oracle: «jdbc» — из SYS.PRIVATE_JDBC и
MDSYS.SDO_NET, «thin» — из DBMS_TRANSACTION, «dsn» — из SDO_GEOR_LIZARDTECH.
Ни один из них не имеет отношения к коду приложения.

Этот инструмент работает по USER_SOURCE — исходникам текущей учётной записи.
Что он измеряет:

  * владелец кода (OWNER в USER_SOURCE) — чтобы корректно назвать схему в
    отчёте и не приписать приложению чужие пакеты;
  * сколько строк кода содержит каждый маркер;
  * имя объекта (MIN(NAME)), которому принадлежит строка с маркером;
  * какой символ стоит сразу за маркером — так узнаётся контекст
    («ALTER SESSION SET NLS…», «EXECUTE IMMEDIATE v…») без чтения всей строки.

Канал — слепой оракул, условие подставляется в значение поля УНП. Приложение
вырезает «>» и «<», поэтому направление задаёт только BETWEEN, а точность
даёт EXISTS. Длина условия ограничена 92 знаками (лимит поля 100 B минус
обёртка `x'OR(...)--`).

Каждая проба стоит 3–5 с, поэтому всё меряется экономно: один EXISTS на
маркер, счётчик цифрами, имя объекта — посимвольно только для главных
маркеров. Параллелизм ограничен сервисом (2–4 потока), по умолчанию
GRP_WORKERS=4.

Запуск: python3 tools/grp/app_src_scan.py [раздел ...]
Разделы: owner counts names context (по умолчанию — все).
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pass_pipeline as pp       # noqa: E402
import person_all as pa          # noqa: E402
from jdbc_src import (CODE_ORDER, LIMIT, log, read_expr,  # noqa: E402
                      read_number)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'grp', 'app_src_scan.json')

# Маркеры, которые различают код приложения и код Oracle. Короткие формы
# подобраны так, чтобы адрес помещался в лимит поля.
MARKERS = [
    'EXECUTE IMM',
    'ALTER SESSION',
    'UTL_FILE',
    'UTL_HTTP',
    'GRANT',
    'CREATE OR REPLACE',
    'CONNECT BY',
    'HOST_NAME',
    'DBMS_XMLGEN',
    'SOAP',
    'jdbc',
    'PASSWORD',
]

# Контекст: что стоит сразу за маркером. Проверяются символы, которые
# открывают смысл конструкции.
CONTEXTS = [
    ('EXECUTE IMMEDIATE ', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
    ('ALTER SESSION SET ', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
    ('UTL_HTTP.', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
    ('UTL_FILE.', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),
]

# Объекты, которым принадлежат строки с маркерами. MIN(NAME) даёт
# алфавитно первый: перебор «больше предыдущего» невозможен — приложение
# вырезает «>».
NAMES = [
    ('EXECUTE IMM', 'EXECUTE IMMEDIATE'),
    ('UTL_HTTP', 'UTL_HTTP'),
]

# Кто владеет кодом: OWNER в USER_SOURCE. Проверяется вхождение подстроки —
# одна проба на подстроку вместо посимвольного чтения.
OWNER_HINTS = ['API_MNS_PORTAL', 'MNS', 'API', 'SYS', 'SYSTEM', 'MNS_PORTAL']


def marker_expr(marker):
    return ("(SELECT COUNT(*) FROM USER_SOURCE WHERE INSTR(TEXT,'%s')!=0)"
            % marker)


def name_expr(marker):
    return ("(SELECT MIN(NAME) FROM USER_SOURCE WHERE INSTR(TEXT,'%s')!=0)"
            % marker)


def save(state):
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1)
    log('записано: %s' % OUT)


def read_owner(state):
    """Владелец кода в USER_SOURCE: какая подстрока встречается в OWNER."""
    out = {}

    def one(hint):
        cond = ("EXISTS(SELECT 1 FROM USER_SOURCE WHERE INSTR(OWNER,'%s')!=0)"
                % hint)
        if len(cond) > LIMIT:
            return hint, None
        try:
            return hint, bool(pa.oracle(cond, mode='or'))
        except Exception:  # noqa: BLE001 — сеть отвечает по-разному
            return hint, None

    with ThreadPoolExecutor(max_workers=4) as pool:
        for hint, value in pool.map(one, OWNER_HINTS):
            out[hint] = value
            log('OWNER содержит %-16r %s' % (hint, value))
    state['ownerHints'] = out
    return out


def read_counts(state):
    """Сколько строк кода содержит каждый маркер."""
    out = state.get('markerCounts') or {}

    def one(marker):
        expr = marker_expr(marker)
        if len(expr) > LIMIT - 40:
            log('маркер %r: адрес не помещается — пропускаю' % marker)
            return marker, None
        return marker, read_number(expr, 6)

    with ThreadPoolExecutor(max_workers=3) as pool:
        for marker, value in pool.map(one, MARKERS):
            out[marker] = value
            log('%-20s строк %s' % (repr(marker), value))
    state['markerCounts'] = out
    return out


def read_names(state):
    """Первый объект, чей код содержит маркер."""
    out = state.get('objectNames') or {}

    def one(item):
        marker, label = item
        expr = name_expr(marker)
        if len(expr) > LIMIT - 40:
            log('маркер %r: адрес имени не помещается — пропускаю' % marker)
            return label, None
        text, _chars = read_expr(expr, 32, CODE_ORDER, 'объект %s' % label)
        return label, text.strip()

    with ThreadPoolExecutor(max_workers=2) as pool:
        for label, value in pool.map(one, NAMES):
            out[label] = value
            log('%-20s объект %r' % (label, value))
    state['objectNames'] = out
    return out


def read_contexts(state):
    """Символ сразу за маркером: так виден контекст конструкции."""
    out = state.get('contexts') or {}

    def one(item):
        marker, alphabet = item
        found = []
        for ch in alphabet:
            cond = ("EXISTS(SELECT 1 FROM USER_SOURCE WHERE "
                    "INSTR(TEXT,'%s%s')!=0)" % (marker, ch))
            if len(cond) > LIMIT:
                continue
            try:
                if pa.oracle(cond, mode='or'):
                    found.append(ch)
            except Exception:  # noqa: BLE001 — сеть отвечает по-разному
                continue
        return marker, ''.join(found)

    with ThreadPoolExecutor(max_workers=3) as pool:
        for marker, chars in pool.map(one, CONTEXTS):
            out[marker] = chars
            log('%-22r дальше: %r' % (marker, chars))
    state['contexts'] = out
    return out


def main():
    pp.patch_timeout()
    sections = sys.argv[1:] or ['owner', 'counts', 'names', 'context']
    state = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding='utf-8') as fh:
                state.update(json.load(fh))
        except ValueError:
            pass
    state['sections'] = sections

    for section in sections:
        if section == 'owner':
            read_owner(state)
        elif section == 'counts':
            read_counts(state)
        elif section == 'names':
            read_names(state)
        elif section == 'context':
            read_contexts(state)
        save(state)


if __name__ == '__main__':
    main()
