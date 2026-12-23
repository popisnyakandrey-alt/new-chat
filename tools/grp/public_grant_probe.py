"""Реально ли закрыт выход на хост: гранты EXECUTE и функциональная проба (F-14).

Зачем. В отчёте стоит вывод «EXECUTE на UTL_FILE / UTL_HTTP не выдан, выход
на хост закрыт». Эта привилегия снималась пробой

    EXISTS(SELECT 1 FROM USER_TAB_PRIVS WHERE TABLE_NAME='UTL_FILE')

а `USER_TAB_PRIVS` показывает только прямые гранты текущему пользователю и
**не показывает гранты роли PUBLIC**. В Oracle `EXECUTE` на `UTL_FILE`,
`UTL_HTTP` и `DBMS_SCHEDULER` по умолчанию выдан `PUBLIC`, и код приложения
действительно вызывает `utl_file` и `utl_http` — то есть вывод «не выдан»
может быть ложным.

Две независимые проверки:

  1. Словарная — `ALL_TAB_PRIVS` (видит и `GRANTEE='PUBLIC'`) против
     `USER_TAB_PRIVS` (только прямые гранты) как контроль.
  2. Функциональная — вызов пакета из SQL. `UTL_HTTP.REQUEST` — функция,
     поэтому её можно вызвать прямо в условии. Бьём по `127.0.0.1:1`:
     соединение отклоняется мгновенно, наружу не уходит ни одного пакета.
     Если `EXECUTE` нет — ORA-00904 и канал даёт ложь; если есть — вызов
     возвращает код и условие истинно.

Проба логическая (EXISTS), один запрос на проверку. Полезная нагрузка
укладывается в лимит поля 100 B.

Запуск: python3 tools/grp/public_grant_probe.py
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pass_pipeline as pp       # noqa: E402
import person_all as pa          # noqa: E402
from jdbc_src import LIMIT, log  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'grp', 'public_grants.json')

# Условия словарной пробы. Длина каждого — под лимит поля.
DICT_PROBES = [
    ('UTL_FILE: грант PUBLIC',
     "EXISTS(SELECT 1 FROM ALL_TAB_PRIVS WHERE GRANTEE='PUBLIC' AND TABLE_NAME='UTL_FILE')"),
    ('UTL_HTTP: грант PUBLIC',
     "EXISTS(SELECT 1 FROM ALL_TAB_PRIVS WHERE GRANTEE='PUBLIC' AND TABLE_NAME='UTL_HTTP')"),
    ('DBMS_SCHEDULER: грант PUBLIC',
     "EXISTS(SELECT 1 FROM ALL_TAB_PRIVS WHERE GRANTEE='PUBLIC' AND TABLE_NAME='DBMS_SCHEDULER')"),
    ('DBMS_XMLGEN: грант PUBLIC',
     "EXISTS(SELECT 1 FROM ALL_TAB_PRIVS WHERE GRANTEE='PUBLIC' AND TABLE_NAME='DBMS_XMLGEN')"),
    ('контроль: прямой грант UTL_FILE',
     "EXISTS(SELECT 1 FROM USER_TAB_PRIVS WHERE TABLE_NAME='UTL_FILE')"),
    ('контроль: есть гранты PUBLIC на пакеты SYS',
     "EXISTS(SELECT 1 FROM ALL_TAB_PRIVS WHERE GRANTEE='PUBLIC' AND OWNER='SYS')"),
]

# Функциональная проба: вызов функции-пакета внутри условия.
# UTL_HTTP.REQUEST вернёт -1 (отказ соединения) или 0; условие истинно,
# если вызов вообще состоялся.
FUNC_PROBES = [
    ('UTL_HTTP.REQUEST вызывается',
     "UTL_HTTP.REQUEST('http://127.0.0.1:1/') IS NOT NULL"),
    ('UTL_FILE доступен как пакет',
     "EXISTS(SELECT 1 FROM ALL_TAB_PRIVS WHERE INSTR(TABLE_NAME,'UTL_FILE')!=0)"),
]


def probe(cond):
    size = len(cond.encode('utf-8'))
    if size > LIMIT:
        log('  условие не помещается (%d б): %s' % (size, cond[:60]))
        return None
    try:
        return bool(pa.oracle(cond, mode='or'))
    except Exception as exc:  # noqa: BLE001 — сеть отвечает по-разному
        log('  ошибка: %s' % str(exc)[:60])
        return None


def main():
    pp.patch_timeout()
    state = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'note': ('USER_TAB_PRIVS не показывает гранты роли PUBLIC — их видно '
                 'только в ALL_TAB_PRIVS. Функциональная проба бьёт по '
                 '127.0.0.1:1, наружу не уходит ни одного пакета.'),
        'dictionary': [],
        'functional': [],
    }

    def save():
        with open(OUT, 'w', encoding='utf-8') as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)

    def run_dict(item):
        title, cond = item
        return title, probe(cond)

    def run_func(item):
        title, cond = item
        return title, probe(cond)

    with ThreadPoolExecutor(max_workers=2) as pool:
        for title, value in pool.map(run_dict, DICT_PROBES):
            state['dictionary'].append({'probe': title, 'result': value})
            log('%-46s %s' % (title, {True: 'да', False: 'нет', None: '?'}[value]))
            save()
    with ThreadPoolExecutor(max_workers=1) as pool:
        for title, value in pool.map(run_func, FUNC_PROBES):
            state['functional'].append({'probe': title, 'result': value})
            log('%-46s %s' % (title, {True: 'да', False: 'нет', None: '?'}[value]))
            save()
    log('записано: %s' % OUT)


if __name__ == '__main__':
    main()
