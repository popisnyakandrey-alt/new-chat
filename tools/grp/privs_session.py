"""Уточнение картины привилегий: роль выдана в словаре или включена в сессии.

Первый замер показал, что роль DBA есть в USER_ROLE_PRIVS, но представления
DBA_* недоступны. Различие объясняется тем, что роли фиксируются на входе:
словарь показывает выданные роли, а SESSION_ROLES — включённые в текущей
сессии. Все проверки идут через EXISTS и BETWEEN: фильтр приложения режет
символы «>» и «<», поэтому направление задаёт только BETWEEN.

    python3 privs_session.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from src_row import truth  # noqa: E402

inventory.GATE.rate = 400.0

CHECKS = [
    ('сессионных привилегий', "LENGTH((SELECT COUNT(*) FROM SESSION_PRIVS)) BETWEEN 1 AND 999"),
    ('системных привилегий', "LENGTH((SELECT COUNT(*) FROM USER_SYS_PRIVS)) BETWEEN 1 AND 999"),
    ('выданных ролей', "LENGTH((SELECT COUNT(*) FROM USER_ROLE_PRIVS)) BETWEEN 1 AND 999"),
    ('ролей в сессии', "LENGTH((SELECT COUNT(*) FROM SESSION_ROLES)) BETWEEN 1 AND 999"),
    ('роль DBA выдана', "LENGTH((SELECT COUNT(*) FROM USER_ROLE_PRIVS "
                        "WHERE GRANTED_ROLE='DBA')) BETWEEN 1 AND 9"),
    ('роль DBA в сессии', "EXISTS(SELECT 1 FROM SESSION_ROLES WHERE ROLE='DBA')"),
    ('DBA включена как роль', "EXISTS(SELECT 1 FROM SESSION_PRIVS "
                              "WHERE PRIVILEGE='DBA')"),
    ('DBA_USERS читается', "EXISTS(SELECT 1 FROM DBA_USERS)"),
    ('DBA_TAB_PRIVS читается', "EXISTS(SELECT 1 FROM DBA_TAB_PRIVS)"),
    ('DBA_OBJECTS читается', "EXISTS(SELECT 1 FROM DBA_OBJECTS)"),
    ('DBA_SOURCE читается', "EXISTS(SELECT 1 FROM DBA_SOURCE)"),
    ('V$DATABASE читается', "EXISTS(SELECT 1 FROM V$DATABASE)"),
    ('EXECUTE на UTL_FILE', "EXISTS(SELECT 1 FROM USER_TAB_PRIVS "
                            "WHERE TABLE_NAME='UTL_FILE')"),
    ('EXECUTE на UTL_HTTP', "EXISTS(SELECT 1 FROM USER_TAB_PRIVS "
                            "WHERE TABLE_NAME='UTL_HTTP')"),
    ('EXECUTE на DBMS_SCHEDULER', "EXISTS(SELECT 1 FROM USER_TAB_PRIVS "
                                  "WHERE TABLE_NAME='DBMS_SCHEDULER')"),
    ('право на свой каталог', "EXISTS(SELECT 1 FROM SESSION_PRIVS "
                              "WHERE PRIVILEGE='CREATE ANY DIRECTORY')"),
    ('своя схема — DIRECTORY', "EXISTS(SELECT 1 FROM USER_DIRECTORIES)"),
    ('доступен снимок V$', "EXISTS(SELECT 1 FROM ALL_TABLES WHERE "
                           "TABLE_NAME='V_$DATABASE')"),
]


def probe(item):
    name, cond = item
    try:
        inventory.GATE.wait()
        return name, bool(truth(cond, attempts=1, timeout=20))
    except Exception as exc:  # noqa: BLE001
        return name, 'ошибка: %s' % str(exc)[:40]


def main():
    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(probe, CHECKS))
    out = {name: ok for name, ok in results}
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                        'data', 'grp', 'privileges.json')
    store = {}
    if os.path.exists(path):
        try:
            with open(path, encoding='utf-8') as fh:
                store = json.load(fh)
        except ValueError:
            store = {}
    store['session'] = out
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(store, fh, ensure_ascii=False, indent=1)
    for name, ok in results:
        print('%-28s %s' % (name, ok))
    print('записано:', path)


if __name__ == '__main__':
    main()
