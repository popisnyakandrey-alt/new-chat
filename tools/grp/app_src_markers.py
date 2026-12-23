"""Маркеры в коде приложения: уточнённые пробы EXISTS (F-14).

Что выяснилось при первой инвентаризации:

  * `COUNT(*)` по `USER_SOURCE` не читается — счётчик требует агрегата над
    строкой с LONG, а такая конструкция на этом экземпляре не считается.
    Работает только `EXISTS` — один запрос на маркер;
  * `OWNER` в `USER_SOURCE` не читается: и равенство, и `IS NULL` дают ложь.
    Значит проверять владельца строки надо через `ALL_SOURCE`, а в
    `USER_SOURCE` мерить только содержимое кода;
  * регистр важен: в коде встречается `utl_http`, а не только `UTL_HTTP`,
    поэтому маркеры проверяются в обоих написаниях;
  * настоящие API Oracle называются `UTL_FILE.FOPEN` и `UTL_HTTP.open`,
    а не `FILE_OPEN` и `UTL_HTTP.REQUEST` — ранние пробы искали не те имена
    и получали ложный «нет».

Каждая проба — один запрос. Канал: слепой оракул, условие подставляется в
значение поля УНП.

Запуск: python3 tools/grp/app_src_markers.py [маркер ...]
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pass_pipeline as pp       # noqa: E402
import person_all as pa          # noqa: E402
from jdbc_src import LIMIT, log  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'grp', 'app_src_markers.json')

# Маркер → что он означает в коде приложения.
MARKERS = {
    # строка подключения и учётные данные
    'jdbc': 'маркер JDBC — строки подключения',
    'jdbc:': 'префикс строки подключения',
    'thin:': 'тонкий драйвер Oracle',
    'oracle:thin': 'тонкий драйвер Oracle',
    '1521': 'порт прослушивателя Oracle',
    '@grpp': 'имя узла базы',
    'getConnection': 'открытие соединения из кода',
    'setPassword': 'передача пароля',
    'DataSource': 'источник данных',
    'PASSWORD': 'литерал пароля',
    'IDENTIFIED BY': 'создание учётной записи',
    'SERVICE_NAME': 'имя службы в строке подключения',
    'DSN': 'имя источника данных',
    'LOGIN': 'логин в строке подключения',
    'WALLET': 'кошелёк Oracle',
    # привилегированные конструкции
    'EXECUTE IMMEDIATE': 'динамический SQL',
    'EXECUTE IMMEDIATE ': 'динамический SQL с пробелом',
    'ALTER SESSION SET': 'смена параметров сессии',
    'UTL_FILE': 'работа с файлами сервера',
    'FOPEN': 'открытие файла (UTL_FILE.FOPEN)',
    'FILE_WRITE': 'запись в файл',
    'utl_file': 'работа с файлами сервера в нижнем регистре',
    'UTL_HTTP': 'исходящие HTTP-запросы',
    'utl_http': 'исходящие HTTP-запросы в нижнем регистре',
    'UTL_HTTP.open': 'открытие HTTP-соединения',
    'UTL_HTTP.REQUEST': 'HTTP-запрос',
    'DBMS_XMLGEN': 'генерация XML',
    'SOAP': 'вызов SOAP-сервиса',
    'http://': 'URL в коде',
    'https://': 'URL в коде',
    '://': 'схема URL',
    # ложные срабатывания
    'CONNECT BY': 'оператор иерархического запроса, а не подключение',
    'CONNECT(': 'вызов CONNECT',
    'HOST_NAME': 'имя узла в коде',
    'DBMS_UTILITY.NAME': 'разбор параметров',
    'GRANT ': 'выдача прав в коде',
    'CREATE OR REPLACE': 'создание объектов в коде',
}


def probe_exists(token):
    """Есть ли маркер в коде приложения: один запрос, ответ — истина/ложь."""
    cond = "EXISTS(SELECT 1 FROM USER_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % token
    if len(cond) > LIMIT:
        log('маркер %r: условие не помещается — пропускаю' % token)
        return None
    try:
        return bool(pa.oracle(cond, mode='or'))
    except Exception as exc:  # noqa: BLE001 — сеть отвечает по-разному
        log('маркер %r: %s' % (token, str(exc)[:60]))
        return None


def main():
    pp.patch_timeout()
    tokens = sys.argv[1:] or list(MARKERS)
    state = {}
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding='utf-8') as fh:
                state = json.load(fh)
        except ValueError:
            state = {}
    state.setdefault('generatedAt', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    state.setdefault('markers', {})

    def one(token):
        return token, probe_exists(token)

    with ThreadPoolExecutor(max_workers=3) as pool:
        for token, value in pool.map(one, tokens):
            state['markers'][token] = {
                'found': value,
                'meaning': MARKERS.get(token, ''),
            }
            log('%-22r %s' % (token, 'есть' if value else 'нет'))
            with open(OUT, 'w', encoding='utf-8') as fh:
                json.dump(state, fh, ensure_ascii=False, indent=1)
    log('записано: %s' % OUT)


if __name__ == '__main__':
    main()
