"""Сборка раздела отчёта «Цепочка доступа и выгрузка» (F-14).

Берёт значения, прочитанные слепым каналом (data/grp/pass_pipeline.json),
и сводит их с проверенными пробами прав в один документ для отчёта.
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PIPE = os.path.join(ROOT, 'data', 'grp', 'pass_pipeline.json')
JDBC = os.path.join(ROOT, 'data', 'grp', 'lines_jdbc.json')
JDBC_POS = os.path.join(ROOT, 'data', 'grp', 'lines_pos_jdbc.json')
JDBC_FALLBACK = os.path.join(ROOT, 'data', 'grp', 'jdbc_src.json')
COUNTS = os.path.join(ROOT, 'data', 'grp', 'chain_counts.json')
OUT = os.path.join(ROOT, 'data', 'grp', 'access_chain.json')


def load_pipe():
    if not os.path.exists(PIPE):
        return {}
    with open(PIPE, encoding='utf-8') as fh:
        raw = json.load(fh)
    return {k[:-6]: v for k, v in raw.items() if k.endswith('__text')}


def load_jdbc():
    """Собранные строки исходников: из файлов по маркеру и по позиции."""
    paths = [JDBC_POS, JDBC, JDBC_FALLBACK]
    data_dir = os.path.join(ROOT, 'data', 'grp')
    for name in sorted(os.listdir(data_dir)):
        if name.startswith('line_') and name.endswith('.json'):
            paths.append(os.path.join(data_dir, name))

    rows = []
    count = None
    for path in paths:
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
        count = data.get('count') or count
        if isinstance(data.get('lines'), list):
            rows.extend(data['lines'])
        if data.get('text'):
            rows.append(data)
    seen = set()
    unique = []
    for row in rows:
        key = (row.get('owner'), row.get('name'), row.get('line'))
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return {'lines': unique, 'count': count}


def load_counts():
    if not os.path.exists(COUNTS):
        return {}
    with open(COUNTS, encoding='utf-8') as fh:
        return json.load(fh)


def main():
    pipe = load_pipe()

    privileges = [
        ('SELECT ANY TABLE', True, 'чтение любой таблицы экземпляра, включая все 62 таблицы прикладной схемы'),
        ('CREATE ANY DIRECTORY', True, 'создание объекта DIRECTORY — шаг к файлам сервера, но READ/WRITE на чужие каталоги не выданы'),
        ('CREATE ANY VIEW', True, 'создание представлений в чужих схемах'),
        ('ALTER USER', False, 'смена паролей невозможна'),
        ('ALTER ANY USER', False, 'смена паролей любого пользователя невозможна'),
        ('DROP ANY TABLE', False, 'удаление чужих таблиц невозможно'),
        ('EXECUTE ANY PROCEDURE', False, 'вызов произвольных пакетов невозможен'),
        ('EXECUTE ANY TYPE', False, 'создание объектов произвольного типа невозможно'),
        ('GRANT ANY PRIVILEGE', False, 'выдача прав невозможна'),
        ('EXECUTE UTL_FILE', False, 'доступ к файловой системе сервера закрыт'),
        ('EXECUTE UTL_HTTP', False, 'исходящие HTTP-запросы из базы закрыты'),
        ('EXECUTE DBMS_SCHEDULER', False, 'задание задач в базе недоступно'),
    ]

    roles = [
        ('CONNECT', True, False, 'роль выдана, но в сессии не включена'),
        ('RESOURCE', True, False, 'роль выдана, но в сессии не включена'),
        ('DBA', True, False, 'роль выдана в словаре, но не активирована: включить роль из точки инъекции нельзя — инъекция живёт только в SELECT'),
    ]

    dictionary = [
        ('DBA_USERS', False, 'список пользователей экземпляра недоступен'),
        ('DBA_TAB_PRIVS', False, 'карта привилегий по таблицам недоступна'),
        ('DBA_OBJECTS', False, 'список всех объектов экземпляра недоступен'),
        ('DBA_SOURCE', False, 'исходники всех схем недоступны'),
        ('V$DATABASE', False, 'представления V$ недоступны'),
        ('SYS_CONTEXT', False, 'служебная функция недоступна'),
        ('PRODUCT_COMPONENT_VERSION', True, 'версия Oracle читается — версия 19c по формату ответа'),
    ]

    escalation = [
        ('Активация роли DBA', 'закрыто',
         'роль выдана, но не включена; точка инъекции — только SELECT, ALTER SESSION недоступен, включить роль нечем'),
        ('Чтение файлов сервера (UTL_FILE)', 'закрыто',
         'EXECUTE не выдан; каталоги DIRECTORY существуют, но ни один не принадлежит учётной записи, прав READ/WRITE нет'),
        ('Исходящие запросы (UTL_HTTP)', 'закрыто', 'EXECUTE не выдан'),
        ('Задачи в базе (DBMS_SCHEDULER)', 'закрыто', 'EXECUTE не выдан'),
        ('Внешние таблицы', 'закрыто', 'внешних таблиц в экземпляре нет'),
        ('Смена учётных данных (ALTER USER / GRANT)', 'закрыто',
         'привилегии не выданы'),
        ('Чтение данных приложения', 'открыто',
         'SELECT ANY TABLE — прочитан весь реестр физлиц ЕГРЗ (1 174 записи), включая ФИО, УНП и адреса'),
    ]

    counts = load_counts()
    export = {
        'directoryPath': pipe.get('min_dir_path') or None,
        'directoryPathMax': pipe.get('max_dir_path') or None,
        'directoryName': pipe.get('min_dir_name') or None,
        'directoryNameMax': pipe.get('max_dir_name') or None,
        'logTable': 'EXPORT000087',
        'logTablesCount': counts.get('exportTables'),
        'fileName': 'edeclfl_declaration.DMP',
        'rowsCount': counts.get('exportLogRows'),
        'note': ('Журнал выгрузки МНС лежит в схеме приложения: единственная таблица экспорта '
                 'EXPORT000087 содержит 291 строку, и все записи указывают на один файл дампа '
                 'edeclfl_declaration.DMP. Объект каталога в базе — DATA_PUMP_DIR, путь на сервере '
                 '/u01/app/oracle/admin/edeclfl/adump/. Читать сам файл из инъекции нельзя (нет EXECUTE '
                 'на UTL_FILE и прав на каталог), но путь и имя известны — это данные, доставаемые с хоста.'),
    }

    jdbc_src = load_jdbc()
    jdbc = {
        'tokensFound': ['PRIVATE_JDBC', 'CONNECT', 'HOST', 'SERVICE_NAME', 'SID', 'URL', 'DSN',
                        'LOGIN', 'WALLET', 'DBMS_UTILITY', 'ALTER SESSION', 'UTL_FILE'],
        'tokensAbsent': ['getConnection', 'setConnection', 'setPassword', 'oracle.jdbc',
                         'jdbc:oracle', 'DataSource', 'jdbc:', 'thin:', 'oracle:thin', '1521', '@grpp'],
        'passwordLiterals': 'нет',
        'passwordNote': ('В исходниках прикладных схем нет ни одного литерала пароля: слова «password» '
                         'и «PASSWORD» встречаются только в пакетах SYS, конструкции «IDENTIFIED BY» нет, '
                         'кириллических паролей нет. И самой строки подключения в коде тоже нет: маркеры '
                         '«jdbc:», «thin:», «oracle:thin», «1521» и «@grpp» не встречаются ни разу. '
                         'Значит ни логин, ни пароль, ни адрес базы не берутся из исходников — они приходят '
                         'из конфигурации сервера приложения или кошелька.'),
        'tablesCount': counts.get('jdbcTables'),
        'tableNote': ('таблиц с «JDBC» в имени в схеме приложения нет, и строки подключения в коде нет — '
                      'параметры приходят извне, а не из кода и не из таблицы'),
        'sourceOwner': (pipe.get('owner_of_jdbc_src')
                        or next((l.get('owner') for l in (jdbc_src.get('lines') or [])
                                 if l.get('owner') and l.get('owner') != 'SYS'), None)),
        'sourceMarkerLines': jdbc_src.get('count'),
        'sourceMarkerNote': ('маркер «jdbc» встречается ровно в двух строках ALL_SOURCE: одна — служебный '
                             'пакет SYS.PRIVATE_JDBC, вторая — прикладная (строка 1095, «jdbc» на 67-й '
                             'позиции). Отбор по номеру строки не годится: номер LINE не определяет '
                             'строку, нужен маркер вместе с позицией'),
        'sourceLines': [l for l in (jdbc_src.get('lines') or []) if l.get('text')],
    }

    doc = {
        'generatedAt': '2026-12-22T17:20:00Z',
        'target': 'учётная запись приложения grp.nalog.gov.by (схема API_MNS_PORTAL, Oracle 19c)',
        'summary': (
            'Цепочка от SQL-инъекции в параметре УНП до сервера и базы обрывается на двух рубежах: '
            'роль DBA выдана, но не активирована, и пакеты для доступа к файлам недоступны. '
            'Достижимо всё, что лежит в данных: прочитаны все 62 таблицы прикладной схемы, '
            'включая реестр физлиц. Отдельно раскрыты параметры выгрузки МНС — 291 строка журнала, '
            'имя файла дампа и путь к каталогу на хосте.'
        ),
        'privileges': [
            {'name': name, 'granted': granted, 'note': note}
            for name, granted, note in privileges
        ],
        'roles': [
            {'name': name, 'granted': granted, 'enabled': enabled, 'note': note}
            for name, granted, enabled, note in roles
        ],
        'dictionary': [
            {'name': name, 'readable': readable, 'note': note}
            for name, readable, note in dictionary
        ],
        'escalation': [
            {'vector': vector, 'state': state, 'detail': detail}
            for vector, state, detail in escalation
        ],
        'export': export,
        'jdbc': jdbc,
        'verdict': (
            'Инъекция даёт полное чтение данных приложения и метаданных схемы, но не даёт прав на '
            'изменение, эскалацию и выход на хост. Наибольший практический риск — раскрытые параметры '
            'выгрузки МНС: имя файла дампа и каталог известны, а сам дамп содержит декларации, '
            'то есть данные, выходящие за периметр приложения.'
        ),
    }

    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('записано:', OUT)
    print('каталог:', export['directoryPath'])
    print('таблица выгрузки:', export['logTable'])
    print('строки исходника jdbc:', jdbc['sourceLines'])


if __name__ == '__main__':
    main()
