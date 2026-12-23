"""Точечные уточнения по коду приложения (F-14).

Инвентаризация маркеров показала:

  * `utl_http` есть, но не `utl_http.request`, не `utl_http.open` и не
    `utl_http.set` — значит после точки идёт что-то другое;
  * `utl_file.fclose` есть, а `utl_file.fopen` — нет;
  * `://` есть, но `http://` и `https://` — нет: схема URL другая;
  * `SID` и `URL` встречаются как подстроки, а не как отдельные слова.

Этот инструмент уточняет эти места дешёвыми пробами EXISTS: по одному
запросу на кандидата. Канал — слепой оракул через значение поля УНП.

Запуск: python3 tools/grp/app_src_context.py [вопрос ...]
Вопросы: scheme member sid url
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
OUT = os.path.join(ROOT, 'data', 'grp', 'app_src_context.json')

# Схема URL перед «://».
SCHEMES = ['http', 'https', 'xml', 'ftp', 'ldap', 'file', 'soap', 'jms', 'tcp',
           'mailto', 'data', 'urn', 'ws', 'wss', 'jdbc', 'oracle', 'svn', 'gopher']

# Что стоит после точки в вызове пакета.
MEMBERS = ['utl_http', 'UTL_HTTP', 'utl_file', 'UTL_FILE']

# Слова, где SID и URL встречаются как часть другого идентификатора.
SID_WORDS = ['SID', 'CONSID', 'PRESID', 'RESID', 'INSID', 'SUBSID', 'SID=',
             '=SID', 'SID ', ' SID', 'SID)', 'SID,', 'SID;', 'SID.']
URL_WORDS = ['URL', 'CURL', 'URL=', '=URL', 'URL ', ' URL', 'URL)', 'URL.',
             'URL,', 'URL_', 'MYURL', 'DBURL', 'BASEURL']


def probe_exists(token):
    cond = "EXISTS(SELECT 1 FROM USER_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % token
    if len(cond) > LIMIT:
        return None
    try:
        return bool(pa.oracle(cond, mode='or'))
    except Exception:  # noqa: BLE001 — сеть отвечает по-разному
        return None


def probe_any(prefix, alphabet):
    """Есть ли префикс, за которым идёт символ из алфавита."""
    found = []
    for ch in alphabet:
        if probe_exists(prefix + ch):
            found.append(ch)
    return found


def read_scheme():
    """Какая схема стоит перед «://»."""
    out = {}
    for scheme in SCHEMES:
        out[scheme] = probe_exists('%s://' % scheme)
    return out


def read_members():
    """Какой метод вызывается у UTL_HTTP и UTL_FILE."""
    out = {}
    for pkg in MEMBERS:
        out[pkg] = probe_any(pkg + '.', 'ABCDEFGHIJKLMNOPQRSTUVWXYZ')
    return out


def read_words(words):
    """В каких окружениях встречается слово."""
    out = {}
    for word in words:
        out[word] = probe_exists(word)
    return out


def main():
    pp.patch_timeout()
    questions = sys.argv[1:] or ['scheme', 'member', 'sid', 'url']
    state = {}
    if os.path.exists(OUT):
        try:
            with open(OUT, encoding='utf-8') as fh:
                state = json.load(fh)
        except ValueError:
            state = {}
    state.setdefault('generatedAt', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))

    def save():
        with open(OUT, 'w', encoding='utf-8') as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)

    if 'scheme' in questions:
        state['urlSchemes'] = read_scheme()
        log('схемы URL: %s' % json.dumps(
            {k: v for k, v in state['urlSchemes'].items() if v}, ensure_ascii=False))
        save()
    if 'member' in questions:
        state['packageMembers'] = read_members()
        log('методы пакетов: %s' % json.dumps(
            state['packageMembers'], ensure_ascii=False))
        save()
    if 'sid' in questions:
        state['sidWords'] = read_words(SID_WORDS)
        log('SID: %s' % json.dumps(
            {k: v for k, v in state['sidWords'].items() if v}, ensure_ascii=False))
        save()
    if 'url' in questions:
        state['urlWords'] = read_words(URL_WORDS)
        log('URL: %s' % json.dumps(
            {k: v for k, v in state['urlWords'].items() if v}, ensure_ascii=False))
        save()
    log('записано: %s' % OUT)


if __name__ == '__main__':
    main()
