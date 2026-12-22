"""Полная выгрузка данных из Oracle через прямое подключение (1521).

Инструмент рассчитан на оценку blast radius: перечисляет все таблицы,
видимые учётной записи, читает их параллельно и складывает в gzip-CSV
с заголовком колонок. Пишет инвентарь: сколько строк и байт в каждой
таблице, какие таблицы не удалось прочитать и почему.

Пароль передаётся переменной окружения DUMP_PASSWORD — в файлы он не
попадает. Строка подключения: DUMP_USER, DUMP_DSN (host:port/sid).

    DUMP_USER=... DUMP_PASSWORD=... DUMP_DSN=host:1521/sid \
        python3 dump_db.py --out /vercel/share/dump --workers 6
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import oracledb

STATE = {'tables': {}, 'rows': 0, 'bytes': 0, 'done': 0, 'failed': 0}
LOCK = threading.Lock()


def log(msg):
    print('[dump] %s' % msg, flush=True)


def connect(user, password, dsn, timeout=30):
    return oracledb.connect(user=user, password=password, dsn=dsn,
                             tcp_connect_timeout=timeout)


def list_tables(conn, schemas=None, include_empty=True):
    """Все таблицы, видимые учётной записи."""
    sql = ("SELECT OWNER, TABLE_NAME, NUM_ROWS FROM ALL_TABLES "
           "WHERE OWNER NOT IN ('SYS','SYSTEM','OUTLN','XDB','MDSYS','CTXSYS',"
           "'ORDSYS','ORDDATA','OLAPSYS','WMSYS','LBACSYS','DVSYS','AUDSYS',"
           "'GSMADMIN_INTERNAL','APPQOSSYS','DBSNMP','OJVMSYS','ORDPLUGINS',"
           "'SI_INFORMTN_SCHEMA','DVF','REMOTE_SCHEDULER_AGENT')")
    params = []
    if schemas:
        sql += ' AND OWNER IN (%s)' % ','.join(':s%d' % i for i in range(len(schemas)))
        params = [s for s in schemas]
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    out = []
    for owner, table, num_rows in rows:
        out.append((owner, table, num_rows))
    return out


def dump_table(user, password, dsn, owner, table, out_dir, chunk=2000):
    """Читает таблицу и пишет gzip-CSV. Возвращает статистику."""
    safe_owner = owner.replace('/', '_')
    safe_table = table.replace('/', '_')
    rel = os.path.join(safe_owner, safe_table + '.csv.gz')
    path = os.path.join(out_dir, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    started = time.time()
    conn = connect(user, password, dsn)
    try:
        cur = conn.cursor()
        cur.arraysize = chunk
        cur.execute('SELECT * FROM "%s"."%s"' % (owner, table))
        cols = [d[0] for d in cur.description]
        rows = 0
        raw = 0
        digest = hashlib.sha256()
        with open(path, 'wb') as fh:
            gz = gzip.GzipFile(fileobj=fh, mode='wb', compresslevel=6, mtime=0)
            wrapper = _HashingWriter(gz, digest)
            text = io.TextIOWrapper(wrapper, encoding='utf-8', newline='')
            writer = csv.writer(text, lineterminator='\n')
            writer.writerow(cols)
            while True:
                batch = cur.fetchmany(chunk)
                if not batch:
                    break
                for row in batch:
                    writer.writerow([_cell(v) for v in row])
                rows += len(batch)
            text.flush()
            text.detach()
            gz.close()
        raw = os.path.getsize(path)
        with open(path + '.sha256', 'w', encoding='ascii') as fh:
            fh.write(digest.hexdigest() + '  ' + rel + '\n')
        return {'owner': owner, 'table': table, 'rows': rows, 'bytes': raw,
                'seconds': round(time.time() - started, 1), 'file': rel,
                'sha256': digest.hexdigest(), 'ok': True}
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass


class _HashingWriter:
    """Прокси над потоком: считает sha256 байтов, которые ушли в gzip."""

    def __init__(self, stream, digest):
        self._stream = stream
        self._digest = digest

    def write(self, data):
        self._digest.update(data)
        return self._stream.write(data)

    def flush(self):
        return self._stream.flush()

    def __getattr__(self, name):
        return getattr(self._stream, name)


def _cell(value):
    if value is None:
        return ''
    if isinstance(value, (bytes, bytearray, memoryview)):
        return '0x' + bytes(value).hex()
    if isinstance(value, (int, float, str)):
        return value
    return str(value)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--user', default=os.environ.get('DUMP_USER'))
    ap.add_argument('--dsn', default=os.environ.get('DUMP_DSN'))
    ap.add_argument('--out', default='/vercel/share/dump')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--schemas', default='')
    ap.add_argument('--list-only', action='store_true')
    args = ap.parse_args()

    password = os.environ.get('DUMP_PASSWORD')
    if not args.user or not args.dsn or not password:
        sys.exit('нужны DUMP_USER, DUMP_DSN и DUMP_PASSWORD')

    os.makedirs(args.out, exist_ok=True)
    conn = connect(args.user, password, args.dsn)
    log('соединение установлено: %s' % args.dsn)
    cur = conn.cursor()
    cur.execute("SELECT SYS_CONTEXT('USERENV','SESSION_USER'), "
                "SYS_CONTEXT('USERENV','DB_NAME'), SYS_CONTEXT('USERENV','SERVICE_NAME')")
    who = cur.fetchone()
    log('сессия: %s | БД: %s | сервис: %s' % who)
    cur.execute('SELECT * FROM SESSION_ROLES')
    log('активные роли: %s' % (cur.fetchall() or 'нет'))
    cur.execute("SELECT GRANTED_ROLE, PRIVILEGE FROM USER_SYS_PRIVS")
    log('системные привилегии: %s' % (cur.fetchall() or 'нет'))
    cur.close()
    conn.close()

    schemas = [s for s in args.schemas.split(',') if s]
    conn = connect(args.user, password, args.dsn)
    tables = list_tables(conn, schemas or None)
    conn.close()
    log('таблиц к выгрузке: %d' % len(tables))
    if args.list_only:
        for owner, table, num_rows in tables:
            print('%s.%s\t%s' % (owner, table, num_rows))
        return

    done_at = time.time()
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {}
        for owner, table, _ in tables:
            futures[pool.submit(dump_table, args.user, password, args.dsn,
                                owner, table, args.out)] = (owner, table)
        for fut in as_completed(futures):
            owner, table = futures[fut]
            try:
                res = fut.result()
                results.append(res)
                with LOCK:
                    STATE['tables']['%s.%s' % (owner, table)] = res
                    STATE['rows'] += res['rows']
                    STATE['bytes'] += res['bytes']
                    STATE['done'] += 1
                log('готово %s.%s — строк %d, %d Б, %s с (всего таблиц %d)'
                    % (owner, table, res['rows'], res['bytes'], res['seconds'],
                       STATE['done']))
            except Exception as exc:  # noqa: BLE001
                err = '%s: %s' % (type(exc).__name__, str(exc)[:160])
                with LOCK:
                    STATE['failed'] += 1
                results.append({'owner': owner, 'table': table, 'ok': False,
                                'error': err})
                log('ОШИБКА %s.%s — %s' % (owner, table, err))
            _write_state(args.out, results, started=done_at)

    _write_state(args.out, results, started=done_at, finished=True)
    log('итог: таблиц %d, строк %d, байт %d, ошибок %d'
        % (STATE['done'], STATE['rows'], STATE['bytes'], STATE['failed']))


def _write_state(out_dir, results, started=None, finished=False):
    path = os.path.join(out_dir, '_inventory.json')
    payload = {'finished': finished, 'generatedAt': time.strftime(
        '%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'tables': results,
        'totals': {'rows': STATE['rows'], 'bytes': STATE['bytes'],
                   'done': STATE['done'], 'failed': STATE['failed']}}
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


if __name__ == '__main__':
    main()
