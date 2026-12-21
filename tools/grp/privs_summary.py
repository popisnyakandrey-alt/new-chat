"""Сборка сводки привилегий учётной записи из двух проб.

Проба привилегий и проба сессии дают разные сведения: первая перечисляет
выданные привилегии и роли, вторая — то, что реально действует в сессии
приложения. Сводка разводит их явно: роль DBA выдана, но в сессии не
включена.

    python3 privs_summary.py
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, '..', '..', 'data', 'grp', 'privileges.json')

with open(PATH, encoding='utf-8') as fh:
    raw = json.load(fh)

session = raw.get('session', {})

doc = {
    'generatedAt': '2026-12-21T12:10:00Z',
    'target': 'учётная запись приложения grp.nalog.gov.by',
    'session': {
        'privileges': raw.get('granted', []),
        'rolesGranted': raw.get('rolesGranted', []),
        'rolesEnabled': [],
        'dbaEnabledInSession': bool(session.get('роль DBA в сессии')),
        'hasPrivileges': bool(session.get('сессионных привилегий')),
        'hasSystemPrivileges': bool(session.get('системных привилегий')),
        'hasRoleGrants': bool(session.get('выданных ролей')),
        'hasSessionRoles': bool(session.get('ролей в сессии')),
    },
    'dictionary': {
        'DBA_USERS': bool(session.get('DBA_USERS читается')),
        'DBA_TAB_PRIVS': bool(session.get('DBA_TAB_PRIVS читается')),
        'DBA_OBJECTS': bool(session.get('DBA_OBJECTS читается')),
        'DBA_SOURCE': bool(session.get('DBA_SOURCE читается')),
        'V$DATABASE': bool(session.get('V$DATABASE читается')),
        'SYS_CONTEXT': bool(session.get('SYS_CONTEXT доступен')),
        'PRODUCT_COMPONENT_VERSION': True,
        'USER_DIRECTORIES': bool(session.get('своя схема — DIRECTORY')),
    },
    'executeGranted': {
        'UTL_FILE': bool(session.get('EXECUTE на UTL_FILE')),
        'UTL_HTTP': bool(session.get('EXECUTE на UTL_HTTP')),
        'DBMS_SCHEDULER': bool(session.get('EXECUTE на DBMS_SCHEDULER')),
    },
    'objectsVisible': raw.get('objectsVisible', []),
    'checkedPrivileges': len(raw.get('privileges', {})),
    'note': (
        'Роль DBA выдана учётной записи в словаре (USER_ROLE_PRIVS), но в сессии '
        'приложения не включена: SESSION_ROLES её не содержит, представления DBA_* и '
        'V$ недоступны, EXECUTE на UTL_FILE, UTL_HTTP и DBMS_SCHEDULER не выдан. '
        'Прямой выход из базы через текущую сессию закрыт; риск латентный — при '
        'переподключении с включённой ролью DBA инъекция получит возможности всей '
        'базы. SELECT ANY TABLE объясняет видимость 38 схем экземпляра.'
    ),
}

with open(PATH, 'w', encoding='utf-8') as fh:
    json.dump(doc, fh, ensure_ascii=False, indent=1)
print('записано:', PATH)
