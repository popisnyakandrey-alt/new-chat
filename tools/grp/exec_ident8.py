"""Функции прикладной схемы, в которых лежит привилегированный код (F-14).

Установлено: маркеры UTL_FILE и EXECUTE IMMEDIATE встречаются в коде
типа FUNCTION схемы API_MNS_PORTAL. Функция вызывается прямо из выражения
SELECT — то есть из точки инъекции, — если её сигнатура известна.

Что измеряется:
  * имя функции и номер строки, где лежит маркер (MIN(NAME), MIN(LINE));
  * сигнатура функции из USER_ARGUMENTS: имена и типы аргументов;
  * текст строки с маркером — чтобы понять, попадает ли аргумент в вызов
    UTL_FILE или в текст динамического SQL.

Если аргумент функции управляет путём файла или текстом EXECUTE
IMEDIATE, вызов из инъекции даёт чтение файлов сервера или выполнение
произвольного SQL в сессии приложения.

Канал — слепой: условие подставляется в значение поля УНП.
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pass_pipeline as pp       # noqa: E402
import person_all as pa          # noqa: E402
from jdbc_src import CODE_ORDER, log, read_expr, read_number  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'grp', 'exec_ident8.json')

MARKERS = ['UTL_FILE', 'EXECUTE IMM', 'UTL_HTTP']


def truth(cond):
    if len(cond.encode('utf-8')) > pa.MAX_PAYLOAD - pp.OVERHEAD['or']:
        return None
    try:
        return bool(pa.oracle(cond, mode='or'))
    except Exception as exc:  # noqa: BLE001
        log('  исключение %s: %s' % (type(exc).__name__, str(exc)[:60]))
        return None


def read_string(expr, maxlen):
    text, _chars = read_expr(expr, maxlen, CODE_ORDER, 'значение')
    return text.strip()


def function_name(marker):
    """Имя функции прикладной схемы, в коде которой есть маркер."""
    expr = ("(SELECT MIN(NAME) FROM USER_SOURCE WHERE TYPE='FUNCTION'"
            " AND INSTR(TEXT,'%s')!=0)" % marker)
    return read_string(expr, 40)


def function_line(marker):
    """Номер строки в коде функции с маркером."""
    expr = ("(SELECT MIN(LINE) FROM USER_SOURCE WHERE TYPE='FUNCTION'"
            " AND INSTR(TEXT,'%s')!=0)" % marker)
    return read_number(expr, 6)


def arguments(name):
    """Аргументы функции: имена и типы из USER_ARGUMENTS."""
    rows = []
    for position in range(1, 8):
        expr = ("(SELECT MIN(ARGUMENT_NAME) FROM USER_ARGUMENTS"
                " WHERE OBJECT_NAME='%s' AND POSITION=%d)" % (name, position))
        arg = read_string(expr, 30)
        if not arg:
            break
        type_expr = ("(SELECT MIN(DATA_TYPE) FROM USER_ARGUMENTS"
                     " WHERE OBJECT_NAME='%s' AND POSITION=%d)" % (name, position))
        rows.append({'position': position, 'name': arg,
                     'type': read_string(type_expr, 30)})
        log('  аргумент %d: %s %s' % (position, rows[-1]['type'], arg))
    return rows


def main():
    pp.patch_timeout()
    state = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'note': ('Функции прикладной схемы вызываются из выражения SELECT, '
                 'то есть из точки инъекции. Имена и аргументы читаются из '
                 'USER_SOURCE и USER_ARGUMENTS.'),
        'functions': {},
    }

    def save():
        with open(OUT, 'w', encoding='utf-8') as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)

    for marker in MARKERS:
        entry = {}
        name = function_name(marker)
        entry['name'] = name
        log('%-12s функция: %r' % (marker, name))
        if name:
            entry['line'] = function_line(marker)
            entry['arguments'] = arguments(name)
        state['functions'][marker] = entry
        save()

    save()
    log('записано: %s' % OUT)


if __name__ == '__main__':
    main()
