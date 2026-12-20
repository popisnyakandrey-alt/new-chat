"""Периметр F-13: полный список учёток портала и карта внешних доменов.

Два шага, оба читают данные, которые вендор отдаёт самому анонимному
посетителю:

  users  — все учётные записи портала через канал админки
           (fe_Users/GetListUser, до 300 строк за GET) + форма
           edit-N.html на каждую запись: логин, e-mail, ФИО (часто
           это название медучреждения), телефон, активность.

  scan   — по доменам из e-mail: отпечаток наличия той же CMS
           (GET /ru/admin/login.html, GET /index.php).  Только
           чтение, никаких инъекций на чужих хостах: это оценка
           периметра продукта, а не проверка на проникновение.

    python3 perimeter.py users
    python3 perimeter.py scan
"""
import json
import os
import re
import sys
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from login_probe import raw  # noqa: E402
from oracle import Client  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
DATA = os.path.join(ROOT, 'data', 'edoctor')
DUMP = os.path.join(DATA, 'phaseD_ks_be_users.jsonl')
USERS_OUT = os.path.join(DATA, 'perimeter_users.json')
SCAN_OUT = os.path.join(DATA, 'perimeter_scan.json')
BASE = 'https://edoctor.by'
PAGE_MAX = 300


def admin_credential():
    """Логин и пароль администратора из дампа ks_be_users."""
    with open(DUMP, encoding='utf8') as fh:
        for line in fh:
            for row in json.loads(line).get('rows', []):
                if row.get('login') == 'root':
                    return row['login'], row['password']
    raise SystemExit('в дампе нет учётной записи root')


def admin_login():
    login_name, password = admin_credential()
    client = Client()
    raw(client, 'GET', '/ru/admin/login.html')
    body = urllib.parse.urlencode({
        'login': login_name, 'pass': password, 'submit_auth': 'Вход', 'b': '',
    }).encode()
    st, _hdrs, _data = raw(client, 'POST', '/ru/admin/index.html', body)
    return client, st, login_name


def clone_client(src):
    """Новое соединение с теми же cookies: админ-сессия общая на все потоки."""
    c = Client()
    c.cookies = dict(src.cookies)
    return c


def list_users(client):
    """Все строки списка пользователей.

    Страница пагинации капризная: при element_on_page=300 вторая страница
    приходит пустой, при 100 отдаёт 4 страницы из 5, поэтому размер
    страницы и количество страниц перебираются, а результат
    складывается по id.
    """
    by_id = {}
    for ep in (100, 50, 300):
        pages = 0
        empty_streak = 0
        for page in range(1, 13):
            st, _h, data = raw(client, 'GET',
                                '/ru/admin/fe_users/?load_data=1&module=fe_Users'
                                '&action=GetListUser&element_on_page=%d&curent_page=%d'
                                '&sort=&sort_way=' % (ep, page))
            text = data.decode('utf8', 'replace')
            found = 0
            for m in re.finditer(r"\{([^{}]*)\}", text):
                item = {}
                for kv in re.finditer(r"(\w+):'((?:[^'\\]|\\.)*)'", m.group(1)):
                    item[kv.group(1)] = kv.group(2).replace("\\'", "'")
                if 'login' not in item:
                    continue
                uid = None
                cb = re.search(r"id=\\?'(\d+)\\?'", item.get('checkbox', ''))
                if cb:
                    uid = int(cb.group(1))
                link = re.search(r'edit-(\d+)\.html', item.get('operation', ''))
                if link:
                    uid = int(link.group(1))
                if uid is None:
                    continue
                by_id[uid] = {'id': uid,
                              'login': re.sub(r'<[^>]+>', '', item['login']).strip(),
                              'email': re.sub(r'<[^>]+>', '', item.get('mail', '')).strip()}
                found += 1
            pages = max(pages, page)
            if not found:
                empty_streak += 1
                if empty_streak >= 2:
                    break
            else:
                empty_streak = 0
        if pages:
            print('  element_on_page=%d → %d страниц, всего уникальных id: %d'
                  % (ep, pages, len(by_id)), flush=True)
    return [by_id[k] for k in sorted(by_id)]


def form_values(html):
    """Значения полей формы edit-N.html."""
    out = {}
    for m in re.finditer(r'<input[^>]*name="([^"]+)"[^>]*value="([^"]*)"[^>]*>', html, re.I):
        out[m.group(1)] = m.group(2)
    for m in re.finditer(r'<input[^>]*type="checkbox"[^>]*name="([^"]+)"([^>]*)>', html, re.I):
        if 'checked' in m.group(2):
            out[m.group(1)] = '1'
    return out


def cmd_users(workers=8):
    client, st, admin = admin_login()
    print('вход %s → %s' % (admin, st), flush=True)
    rows = list_users(client)
    print('список: %d записей' % len(rows), flush=True)

    lock = threading.Lock()
    done = [0]

    def fetch(row):
        if row['id'] is None:
            return row
        c = clone_client(client)
        try:
            _s, _h, data = raw(c, 'GET', '/ru/admin/fe_users/edit-%d.html' % row['id'])
            html = data.decode('windows-1251', 'replace')
            vals = form_values(html)
            row['fio'] = vals.get('FORM[fio]', '')
            row['phone'] = vals.get('FORM[phone]', '')
            row['active'] = '1' if vals.get('FORM[active]') else '0'
            row['formLogin'] = vals.get('FORM[login]', '')
            row['formEmail'] = vals.get('FORM[email]', '')
        except Exception as exc:  # noqa: BLE001
            row['err'] = str(exc)[:100]
        with lock:
            done[0] += 1
            if done[0] % 50 == 0:
                print('  форм: %d/%d' % (done[0], len(rows)), flush=True)
        return row

    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(fetch, rows))

    for r in rows:
        r.setdefault('fio', '')
        r.setdefault('phone', '')
        r.setdefault('active', '')
    out = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'source': 'edoctor.by /ru/admin/fe_users/ (вход root из дампа ks_be_users)',
           'count': len(rows), 'users': rows}
    with open(USERS_OUT, 'w', encoding='utf8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('записан', USERS_OUT, flush=True)


def domains_from_users(users):
    doms = {}
    for u in users:
        mail = (u.get('formEmail') or u.get('email') or '').strip().lower()
        if '@' not in mail:
            continue
        dom = mail.rsplit('@', 1)[1]
        if dom in ('mail.ru', 'gmail.com', 'yandex.ru', 'yandex.by', 'bk.ru', 'inbox.ru',
                   'list.ru', 'rambler.ru', 'ya.ru', 'ukr.net', 'yahoo.com', 'tut.by',
                   'open.by', 'i.ua', 'icloud.com', 'outlook.com', 'hotmail.com'):
            continue
        doms.setdefault(dom, []).append({'login': u.get('login'), 'fio': u.get('fio'),
                                         'email': mail, 'phone': u.get('phone')})
    return doms


def probe(host):
    """Отпечаток хоста: только GET, без инъекций."""
    import http.client
    import ssl
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    res = {'host': host}
    for scheme, port in (('https', 443), ('http', 80)):
        try:
            conn = http.client.HTTPSConnection(host, timeout=12, context=ctx) if scheme == 'https' \
                else http.client.HTTPConnection(host, timeout=12)
            conn.request('GET', '/ru/admin/login.html', headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0'})
            r = conn.getresponse()
            body = r.read()
            res['adminStatus'] = r.status
            res['adminBytes'] = len(body)
            res['adminTitle'] = (re.search(rb'<title>(.*?)</title>', body, re.S | re.I) or [b'', b''])[1]
            res['adminTitle'] = res['adminTitle'].decode('windows-1251', 'replace').strip()[:120]
            res['server'] = r.getheader('server') or ''
            res['scheme'] = scheme
            conn.close()
            break
        except Exception as exc:  # noqa: BLE001
            res.setdefault('errors', []).append('%s: %s' % (scheme, str(exc)[:80]))
    try:
        conn = http.client.HTTPSConnection(host, timeout=12, context=ctx)
        conn.request('GET', '/index.php', headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0'})
        r = conn.getresponse()
        body = r.read()
        res['indexStatus'] = r.status
        res['indexBytes'] = len(body)
        res['indexTitle'] = (re.search(rb'<title>(.*?)</title>', body, re.S | re.I) or [b'', b''])[1]
        res['indexTitle'] = res['indexTitle'].decode('windows-1251', 'replace').strip()[:120]
        conn.close()
    except Exception as exc:  # noqa: BLE001
        res.setdefault('errors', []).append('index: %s' % str(exc)[:80])
    return res


def cmd_scan(workers=10):
    with open(USERS_OUT, encoding='utf8') as fh:
        users = json.load(fh)['users']
    doms = domains_from_users(users)
    print('доменов-кандидатов: %d' % len(doms), flush=True)
    hosts = sorted(doms)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(probe, hosts))
    out = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
           'method': 'GET /ru/admin/login.html и GET /index.php по доменам из e-mail учёток портала',
           'domains': doms, 'results': results}
    with open(SCAN_OUT, 'w', encoding='utf8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    for r in results:
        print('%-28s admin=%s/%s index=%s/%s %s' % (
            r['host'], r.get('adminStatus'), r.get('adminBytes'),
            r.get('indexStatus'), r.get('indexBytes'), r.get('adminTitle', '')[:50]))
    print('записан', SCAN_OUT, flush=True)


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'users'
    if cmd == 'users':
        cmd_users()
    elif cmd == 'scan':
        cmd_scan()
    else:
        print(__doc__)
