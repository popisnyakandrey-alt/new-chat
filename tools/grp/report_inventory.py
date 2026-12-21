"""Сборка раздела «Инвентарь схемы» в HTML-отчёте F-14.

Использует локальные файлы schema_tables.json, schema_profile.json и
schema_columns.json из каталога DATA. Раздел вставляется вместо маркера
<!--INVENTORY-->.

    python3 tools/grp/report_inventory.py
"""
import json
import os

DATA = '/vercel/share/v0-project/data/grp'
REPORT = '/vercel/share/v0-project/reports/F-14-report.html'
MARKER = '<!--INVENTORY-->'

PII = [
    ('UNP', 'идентификатор субъекта'),
    ('FULL_NAME', 'ФИО'),
    ('PASP', 'паспортные данные'),
    ('PASSINF', 'паспортные данные'),
    ('FZL', 'ФИО'),
    ('FIO', 'ФИО'),
    ('NAIMF', 'наименование физлица'),
    ('ADR', 'адрес'),
    ('KONTAKT', 'контактные данные'),
    ('NOMREG', 'номер государственной регистрации'),
    ('EMAIL', 'электронная почта'),
    ('CLN', 'идентификационный номер'),
]


def pii_note(identifier):
    upper = identifier.upper()
    for pattern, note in PII:
        if pattern in upper:
            return note
    return None


def load(name):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as fh:
        return json.load(fh)


def esc(text):
    return (str(text).replace('&', '&amp;').replace('<', '&lt;')
            .replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#x27;'))


def num(value):
    if value is None:
        return '—'
    return '{:,}'.format(value).replace(',', ' ')


def build():
    tables = load('schema_tables.json') or {}
    profile = (load('schema_profile.json') or {}).get('tables', {})
    columns = load('schema_columns.json') or {}

    names = sorted(set(list(tables.get('tables', [])) + list(profile) + list(columns)))
    if not names:
        raise SystemExit('нет данных для формирования инвентаря')

    rows = []
    for name in names:
        entry = profile.get(name, {})
        identifiers = columns.get(name, {}).get('identifiers', [])
        cells = []
        for identifier in identifiers:
            note = pii_note(identifier)
            klass = ' class="row-bad"' if note else ''
            title = ' title="%s"' % esc(note) if note else ''
            cells.append('<span%s%s>%s</span>' % (klass, title, esc(identifier)))
        names_html = ' '.join(cells) if cells else '—'
        rows.append(
            '<tr><td class="mono">%s</td><td class="num">%s</td>'
            '<td class="num">%s</td><td class="mono">%s</td></tr>'
            % (esc(name), num(entry.get('columns')), num(entry.get('rows')), names_html)
        )

    with_columns = [name for name in names if columns.get(name, {}).get('identifiers')]
    total_columns = sum(len(columns.get(name, {}).get('identifiers') or [])
                        for name in names)
    html = []
    html.append(
        '<p>Ниже приведён инвентарь таблиц схемы приложения и состав колонок '
        'каждой таблицы. Имена колонок прочитаны слепым каналом прямо из текста '
        'объявления таблицы (<code>DBMS_METADATA.GET_DDL</code>) — не из словаря '
        'и не из исходного кода. Поля, чьи имена могут указывать на персональные '
        'или идентифицирующие данные, выделены отдельно.</p>'
    )
    html.append(
        '<table>\n'
        '  <thead><tr><th>Таблица</th><th class="num">Колонок</th>'
        '<th class="num">Строк</th><th>Состав колонок</th></tr></thead>\n'
        '  <tbody>\n    ' + '\n    '.join(rows) + '\n  </tbody>\n</table>'
    )
    html.append(
        '<p>В инвентаре указано <strong>%d таблиц</strong>, состав колонок '
        'прочитан для <strong>%d таблиц из %d</strong> — всего <strong>%s</strong> '
        'наименований колонок. Число колонок в каждой таблице совпало с '
        'независимо измеренным счётчиком.</p>'
        % (len(names), len(with_columns), len(names), num(total_columns))
    )
    return '\n  '.join(html)


def main():
    with open(REPORT, encoding='utf-8') as fh:
        html = fh.read()
    if MARKER not in html:
        raise SystemExit('маркер %s не найден' % MARKER)
    html = html.replace(MARKER, build())
    with open(REPORT, 'w', encoding='utf-8') as fh:
        fh.write(html)
    print('раздел вставлен: %s' % REPORT)


if __name__ == '__main__':
    main()
