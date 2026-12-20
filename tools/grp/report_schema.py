"""Сборка раздела отчёта «Данные» (F-14) из измеренных артефактов.

Источники:
  data/grp/inventory.json   — счётчики строк и колонок, видимость, порядок имён;
  data/grp/subject.json     — прочитанная строка субъекта и агрегаты схемы;
  data/grp/search_columns*.json — подтверждённые имена колонок реестра физлиц.

Результат: data/grp/schema.json — то, что читает вкладка «Данные».

    python3 report_schema.py
"""
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DATA = os.path.join(ROOT, 'data', 'grp')

TABLES = {
    'REESTRFL_RN': {
        'role': 'search',
        'knownColumns': ['UNP', 'FULL_NAME', 'STATE'],
        'note': 'Таблица поиска. Единственная, к которой обращается запрос приложения; поля подтверждены пробами на существование.',
    },
    'DECLARATION': {
        'role': 'related',
        'knownColumns': [],
        'note': 'Декларации. Запрос приложения её не касается, но учётная запись читает её через скалярные подзапросы: COUNT(*) и MAX(UNP) отвечают.',
    },
    'WNS04001': {
        'role': 'reference',
        'knownColumns': [],
        'note': 'Справочная таблица: 99 колонок, строк нет. Видна и в словаре, и на чтение.',
    },
}

REACH_NOTES = {
    'REESTRFL_RN': 'Поле поиска приложения.',
    'DECLARATION': 'Данные читаются вне контекста запроса — скалярным подзапросом.',
    'WNS04001': 'Пустая, но читается.',
}

LIMITS = [
    'Имена таблиц недостижимы: ROWNUM в контексте внешнего запроса отдаёт только первую строку '
    '(ROWNUM=n при n>1 не возвращает ничего), а подстановка TABLE_NAME вместе с фильтром не '
    'помещается в лимит поля (100 байт).',
    'Поэтому инвентарь имён снят не списком, а распределением по первой букве имени: счётчики '
    'ASCII(TABLE_NAME)=код помещаются в лимит, сумма даёт все 62 таблицы.',
    'Имена колонок читаются только подбором: подтверждены UNP, FULL_NAME и STATE в REESTRFL_RN — '
    '215 проб, 3 совпадения. Остальные четыре колонки реестра не названы.',
    'Чтение имён по позиции в словаре не проходит: условие с TABLE_NAME и COLUMN_ID занимает 84 '
    'байта, а посимвольное извлечение требует ещё 15 — лимит поля в 100 байт исчерпывается.',
    'JSON_OBJECT недоступен в этой сборке Oracle: и JSON_OBJECT(REESTRFL_RN), и JSON_OBJECT(*) '
    'не возвращают значения, поэтому ключи строки не выгружаются целиком.',
    'ROWID в списке совпадений — псевдоколонка, служебное поле Oracle, а не данные.',
]


def load(name, default=None):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def main():
    inventory = load('inventory.json', {})
    subject = load('subject.json', {})
    found = {}
    for name in ('search_columns.json', 'search_columns2.json'):
        doc = load(name, {}) or {}
        target = doc.get('table')
        for column in doc.get('found', []):
            if column == 'ROWID':
                continue
            found.setdefault(target, set()).add(column)

    tables = []
    for name, entry in (inventory.get('tables') or {}).items():
        meta = TABLES.get(name, {})
        known = list(meta.get('knownColumns', []))
        for column in sorted(found.get(name, ())):
            if column not in known:
                known.append(column)
        tables.append({
            'name': name,
            'role': meta.get('role', 'other'),
            'rows': entry.get('rows', 0),
            'cols': entry.get('cols', 0),
            'knownColumns': known,
            'note': meta.get('note', ''),
        })

    scope = inventory.get('scope') or {}
    reach = [
        {
            'target': table['name'],
            'dictionary': bool(scope.get(table['name'], True)),
            'readable': bool(scope.get(table['name'], True)),
            'note': REACH_NOTES.get(table['name'], ''),
        }
        for table in tables
    ]

    aggregates = subject.get('aggregates', {})
    doc = {
        'generatedAt': subject.get('generatedAt'),
        'engine': 'Oracle',
        'schema': {
            'tables': inventory.get('tableTotal') or aggregates.get('таблиц в схеме приложения', 0),
            'columns': aggregates.get('колонок в схеме приложения', 0),
            'note': 'Счётчики USER_TABLES и USER_TAB_COLUMNS, снятые тем же слепым каналом: '
                    'точные COUNT(*), а не оценки оптимизатора.',
        },
        'tables': tables,
        'reach': reach,
        'limits': LIMITS,
        'subject': {
            'unp': subject.get('unp', ''),
            'name': subject.get('name', ''),
            'table': subject.get('table', ''),
            'state': (subject.get('fields') or {}).get('STATE', ''),
            'requests': subject.get('requests', 0),
            'seconds': subject.get('seconds', 0),
            'note': 'Строка прочитана целиком тем же каналом: условие адресует запись по УНП, '
                    'значения снимаются побайтно. 375 запросов на строку из трёх полей.',
        },
    }

    out = os.path.join(DATA, 'schema.json')
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('записан %s: таблиц %d, колонок %d' % (
        out, doc['schema']['tables'], doc['schema']['columns']))


if __name__ == '__main__':
    main()
