"""Проверка маркеров в исходниках прикладной схемы (F-14).

Раньше поиск маркеров шёл по ALL_SOURCE целиком, поэтому в списке «найдено»
смешались слова из системных пакетов Oracle: «thin» попал в DBMS_TRANSACTION,
«dsn» — в SDO_GEOR_LIZARDTECH, «jdbc» — в SYS.PRIVATE_JDBC и MDSYS.SDO_NET.
Ни один из них не имеет отношения к коду приложения.

Этот инструмент проверяет те же маркеры по USER_SOURCE — исходникам текущей
учётной записи, то есть по схеме API_MNS_PORTAL. Проба логическая (EXISTS),
поэтому один маркер стоит один запрос, а не чтение счётчика по цифрам.

Запуск: python3 tools/grp/app_src_probe.py [маркер ...]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pass_pipeline as pp       # noqa: E402
from jdbc_src import log        # noqa: E402
import person_all as pa          # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'grp', 'app_src_probe.json')

MARKERS = [
    'jdbc', 'PRIVATE_JDBC', 'thin:', 'oracle:thin', '1521', '@grpp',
    'getConnection', 'setConnection', 'setPassword', 'DataSource',
    'CONNECT', 'CONNECT BY', 'HOST', 'SID', 'URL', 'SERVICE_NAME', 'DSN',
    'LOGIN', 'WALLET', 'PASSWORD', 'IDENTIFIED BY',
    'DBMS_UTILITY', 'EXECUTE IMMEDIATE', 'ALTER SESSION', 'UTL_FILE',
    'FILE_OPEN', 'FILE_READ', 'UTL_HTTP', 'DBMS_SCHEDULER', 'GRANT', 'CREATE ',
]


def probe_exists(token):
    """Есть ли маркер в коде приложения: один запрос, ответ — истина/ложь."""
    cond = "EXISTS(SELECT 1 FROM USER_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % token
    return pa.oracle(cond, mode='or')


def main():
    pp.patch_timeout()
    markers = sys.argv[1:] or MARKERS
    result = {}
    for token in markers:
        try:
            found = bool(probe_exists(token))
        except Exception as exc:  # noqa: BLE001
            log('%r: %s' % (token, str(exc)[:60]))
            continue
        result[token] = found
        log('%-16s %s' % (repr(token), 'есть' if found else 'нет'))
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    log('записано: %s' % OUT)


if __name__ == '__main__':
    main()
