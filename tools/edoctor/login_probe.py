"""Разведка авторизации на edoctor.by (F-13).

Проверяет, как устроен вход в портал и в админку:
  * какая форма принимает логин/пароль;
  * куда уходит POST и какой редирект возвращается;
  * что становится доступно после успешного входа.

Использование:
    python3 login_probe.py user  dmit dmit
    python3 login_probe.py admin root knoppix
    python3 login_probe.py paths
"""
import http.client
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oracle import Client, HOST  # noqa: E402

ADMIN_PATHS = ['/admin/', '/admin/index.php', '/administrator/', '/manage/',
               '/backend/', '/be/', '/admin.html', '/control/', '/cabinet/']


def visible(html):
    html = re.sub(r'(?is)<(script|style).*?</\1>', ' ', html)
    txt = re.sub(r'(?s)<[^>]+>', ' ', html)
    txt = txt.replace('&nbsp;', ' ').replace('&laquo;', '«').replace('&raquo;', '»')
    return re.sub(r'\s+', ' ', txt).strip()


def raw(client, method, path, body=None):
    """Запрос с возвратом (статус, заголовки, тело)."""
    for _ in range(6):
        try:
            client.conn.request(method, path, body=body, headers=client._hdrs())
            r = client.conn.getresponse()
            data = r.read()
            client._store(r)
            hdrs = {k.lower(): v for k, v in r.getheaders()}
            if b'n5tcm358gv5h' in data:
                client._solve(data)
                continue
            return r.status, hdrs, data
        except Exception as exc:  # noqa: BLE001
            print('  [transport]', exc, flush=True)
            try:
                client.conn.close()
            except Exception:  # noqa: BLE001
                pass
            client._connect()
    raise RuntimeError('transport failed')


def follow(client, path, method='GET', body=None, depth=0):
    """Идёт по редиректам (до 5), возвращает финальный (статус, html)."""
    st, hdrs, data = raw(client, method, path, body)
    loc = hdrs.get('location')
    if loc and st in (301, 302, 303, 307) and depth < 5:
        print('  → %s %s' % (st, loc), flush=True)
        if loc.startswith('http'):
            parts = urllib.parse.urlsplit(loc)
            path = parts.path + ('?' + parts.query if parts.query else '')
        elif not loc.startswith('/'):
            path = '/' + loc
        return follow(client, path, 'GET', None, depth + 1)
    return st, data


def try_login(login, password, action='/'):
    client = Client()
    body = urllib.parse.urlencode({'login': login, 'password': password}).encode()
    print('POST %s  login=%s' % (action, login), flush=True)
    st, hdrs, data = raw(client, 'POST', action, body)
    print('  статус %s, %d байт, cookie: %s' % (st, len(data), client.cookies), flush=True)
    loc = hdrs.get('location')
    if loc:
        print('  редирект → %s' % loc, flush=True)
    html = data.decode('windows-1251', 'replace')
    if not html.strip():
        st2, data2 = follow(client, loc or '/')
        html = data2.decode('windows-1251', 'replace')
        print('  после редиректа: %s, %d байт' % (st2, len(data2)), flush=True)
    return client, html


def show(html, label='страница'):
    links = []
    for m in re.finditer(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html, re.S | re.I):
        text = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        if text:
            links.append((m.group(1), text))
    print('  %s: %d байт' % (label, len(html)))
    for href, text in links[:25]:
        print('    %-28s | %s' % (href[:28], text[:45]))
    for kw in ('выход', 'logout', 'кабинет', 'профиль', 'пациент', 'личн', 'администр', 'настройк'):
        if kw in html.lower():
            print('    [есть] %s' % kw)
    return links


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'paths'
    if mode == 'paths':
        client = Client()
        for p in ADMIN_PATHS:
            try:
                st, hdrs, data = raw(client, 'GET', p)
                html = data.decode('windows-1251', 'replace')
                forms = re.findall(r'<form[^>]*>', html, re.I)
                inputs = re.findall(r'<input[^>]*name="([^"]+)"', html, re.I)
                print('%-18s %s  %6d байт  формы=%d  поля=%s' %
                      (p, st, len(data), len(forms), inputs[:6]))
            except Exception as exc:  # noqa: BLE001
                print('%-18s ошибка %s' % (p, exc))
        return
    login = sys.argv[2] if len(sys.argv) > 2 else ''
    password = sys.argv[3] if len(sys.argv) > 3 else ''
    client, html = try_login(login, password)
    show(html, 'после входа')


if __name__ == '__main__':
    main()
