"""Привилегии учётной записи приложения.

Отвечает на вопрос раздела 07 отчёта: есть ли у учётной записи путь выхода
из базы (UTL_FILE, UTL_HTTP, CREATE LIBRARY, CREATE JOB, CREATE DIRECTORY).

Всё читается тем же слепым каналом: EXISTS по представлениям SESSION_PRIVS
и USER_ROLE_PRIVS, плюс счётчики по USER_SYS_PRIVS.

    python3 privs_probe.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from src_row import truth  # noqa: E402

inventory.GATE.rate = 400.0

# Привилегии, каждая из которых расширяет полномочия за пределы SELECT.
INTERESTING = [
    'CREATE SESSION', 'CREATE TABLE', 'CREATE ANY TABLE', 'CREATE PROCEDURE',
    'CREATE ANY PROCEDURE', 'CREATE LIBRARY', 'CREATE ANY LIBRARY',
    'CREATE JOB', 'CREATE ANY JOB', 'CREATE DIRECTORY', 'CREATE ANY DIRECTORY',
    'CREATE DATABASE LINK', 'CREATE ANY DATABASE LINK', 'CREATE VIEW',
    'CREATE ANY VIEW', 'CREATE TRIGGER', 'CREATE ANY TRIGGER', 'CREATE TYPE',
    'CREATE SEQUENCE', 'ALTER USER', 'ALTER ANY USER', 'ALTER SESSION',
    'GRANT ANY ROLE', 'GRANT ANY OBJECT PRIVILEGE', 'AUDIT ANY',
    'CREATE PUBLIC SYNONYM', 'DROP PUBLIC SYNONYM', 'CREATE POLICY',
    'MANAGE SCHEMA GRANT', 'CREATE OID TYPE', 'CREATE ROLE', 'DROP ANY TABLE',
    'READ ANY DIRECTORY', 'WRITE ANY DIRECTORY', 'EXECUTE ANY PROCEDURE',
    'EXECUTE ANY FUNCTION', 'SELECT ANY TABLE', 'SELECT ANY DICTIONARY',
    'FLASHBACK ANY TABLE', 'EXEMPT ACCESS POLICY', 'CREATE PUBLIC DATABASE LINK',
]

# Объекты, через которые обычно и выходят наружу.
OBJECTS = [
    'SYS.UTL_FILE', 'SYS.UTL_HTTP', 'SYS.UTL_SMTP', 'SYS.UTL_TCP',
    'SYS.UTL_MAIL', 'SYS.DBMS_SCHEDULER', 'SYS.DBMS_SQL', 'SYS.DBMS_LOB',
    'SYS.DBMS_XMLGEN', 'SYS.DBMS_OUTPUT', 'SYS.DBMS_SYSTEM',
]

# Роли, выданные учётной записи.
ROLES = [
    'DBA', 'SELECT ANY DICTIONARY', 'RESOURCE', 'CONNECT', 'SCHEDULER_ADMIN',
    'EXECUTE ANY PROCEDURE', 'DATABASE ADMINISTRATOR', 'DBA_ROLE',
]


def exists_priv(priv):
    cond = ("EXISTS(SELECT 1 FROM SESSION_PRIVS WHERE PRIVILEGE='%s')" % priv)
    try:
        inventory.GATE.wait()
        return priv, bool(truth(cond, attempts=1, timeout=20))
    except Exception as exc:  # noqa: BLE001
        return priv, 'ошибка: %s' % str(exc)[:40]


def exists_role(role):
    cond = ("EXISTS(SELECT 1 FROM USER_ROLE_PRIVS WHERE GRANTED_ROLE='%s')" % role)
    try:
        inventory.GATE.wait()
        return role, bool(truth(cond, attempts=1, timeout=20))
    except Exception as exc:  # noqa: BLE001
        return role, 'ошибка: %s' % str(exc)[:40]


def exists_object(name):
    cond = ("EXISTS(SELECT 1 FROM ALL_OBJECTS WHERE OBJECT_NAME='%s' AND "
            "OWNER='SYS')" % name.split('.')[1])
    try:
        inventory.GATE.wait()
        return name, bool(truth(cond, attempts=1, timeout=20))
    except Exception as exc:  # noqa: BLE001
        return name, 'ошибка: %s' % str(exc)[:40]


def counter(cond):
    try:
        inventory.GATE.wait()
        return bool(truth(cond, attempts=1, timeout=20))
    except Exception as exc:  # noqa: BLE001
        return 'ошибка: %s' % str(exc)[:40]


def main():
    out = {'privileges': {}, 'roles': {}, 'objects': {}, 'counts': {}}

    with ThreadPoolExecutor(max_workers=16) as pool:
        for priv, ok in pool.map(exists_priv, INTERESTING):
            out['privileges'][priv] = ok
    with ThreadPoolExecutor(max_workers=12) as pool:
        for role, ok in pool.map(exists_role, ROLES):
            out['roles'][role] = ok
    with ThreadPoolExecutor(max_workers=12) as pool:
        for name, ok in pool.map(exists_object, OBJECTS):
            out['objects'][name] = ok

    checks = {
        'есть сессионные привилегии': "LENGTH((SELECT COUNT(*) FROM SESSION_PRIVS)) > 0",
        'есть системные привилегии': "LENGTH((SELECT COUNT(*) FROM USER_SYS_PRIVS)) > 0",
        'есть роли': "LENGTH((SELECT COUNT(*) FROM USER_ROLE_PRIVS)) > 0",
        'доступен UTL_FILE': "EXISTS(SELECT 1 FROM ALL_PROCEDURES WHERE "
                             "OBJECT_NAME='UTL_FILE' AND OWNER='SYS')",
        'доступен DBMS_SCHEDULER': "EXISTS(SELECT 1 FROM ALL_PROCEDURES WHERE "
                                   "OBJECT_NAME='DBMS_SCHEDULER' AND OWNER='SYS')",
        'доступна таблица с заданиями': "EXISTS(SELECT 1 FROM ALL_TABLES WHERE "
                                         "TABLE_NAME='SCHEDULER$_JOB_DETAILS')",
    }
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(counter, checks.values()))
    out['counts'] = dict(zip(checks.keys(), results))

    out['granted'] = sorted(k for k, v in out['privileges'].items() if v is True)
    out['rolesGranted'] = sorted(k for k, v in out['roles'].items() if v is True)
    out['objectsVisible'] = sorted(k for k, v in out['objects'].items() if v is True)

    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                        'data', 'grp', 'privileges.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('выдано привилегий:', len(out['granted']))
    print(json.dumps(out['granted'], ensure_ascii=False))
    print('роли:', json.dumps(out['rolesGranted'], ensure_ascii=False))
    print('объекты:', json.dumps(out['objectsVisible'], ensure_ascii=False))
    print('счётчики:', json.dumps(out['counts'], ensure_ascii=False))
    print('записано:', path)


if __name__ == '__main__':
    main()
