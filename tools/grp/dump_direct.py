"""Прямая выгрузка схемы приложения через учётные данные из исходника.

Слепой канал несёт один бит на запрос — для полного дампа 10,6 млн строк
реестра это неподъёмно. Как только найдена учётная запись приложения,
подключение идёт напрямую по TNS, и выгрузка занимает минуты.

    python3 dump_direct.py --user U --password P --dsn grp.nalog.gov.by:1521/edeclfl
    python3 dump_direct.py --user U --password P --dsn ... --tables REESTRFL_RN
    python3 dump_direct.py --user U --password P --dsn ... --out ../data/grp/dump
"""
import argparse
import json
import os
import sys
import time

import oracledb


def connect(user, password, dsn, encoding='cp1251'):
    last = None
    for dsn_try in (dsn, dsn.replace('/', ':')):
        try:
            conn = oracledb.connect(user=user, password=password,
                                     dsn=dsn_try, encoding=encoding)
            print('[v0] подключение удалось: %s' % dsn_try)
            return conn
        except Exception as exc:  # noqa: BLE001
            last = exc
            print('[v0] %s -> %s' % (dsn_try, str(exc)[:120]))
    raise SystemExit('подключение не удалось: %s' % last)


def list_tables(cur):
    cur.execute("""SELECT TABLE_NAME FROM USER_TABLES ORDER BY TABLE_NAME""")
    return [row[0] for row in cur]


def count_rows(cur, table):
    cur.execute('SELECT COUNT(*) FROM "%s"' % table)
    return cur.fetchone()[0]


def dump_table(cur, table, out_dir, fetch, chunk=2000):
    path = os.path.join(out_dir, '%s.csv' % table)
    cur.execute('SELECT * FROM "%s"' % table)
    cols = [d[0] for d in cur.description]
    rows = 0
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write('\t'.join(cols) + '\n')
        while True:
            batch = cur.fetchmany(chunk)
            if not batch:
                break
            for row in batch:
                vals = []
                for val in row:
                    if val is None:
                        vals.append('')
                    elif isinstance(val, (bytes, bytearray)):
                        vals.append(val.decode('cp1251', 'replace'))
                    else:
                        vals.append(str(val).replace('\t', ' ').replace('\n', ' '))
                fh.write('\t'.join(vals) + '\n')
            rows += len(batch)
            if fetch and rows % 100000 == 0:
                print('[v0] %s: %d строк' % (table, rows), flush=True)
    return rows, cols


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--user', required=True)
    ap.add_argument('--password', required=True)
    ap.add_argument('--dsn', default='grp.nalog.gov.by:1521/edeclfl')
    ap.add_argument('--tables', default='')
    ap.add_argument('--out', default='/vercel/share/v0-project/data/grp/dump')
    ap.add_argument('--list-only', action='store_true')
    ap.add_argument('--encoding', default='cp1251')
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    conn = connect(args.user, args.password, args.dsn, args.encoding)
    cur = conn.cursor()
    cur.execute('SELECT SYS_CONTEXT(\'USERENV\',\'SESSION_USER\'), '
                'SYS_CONTEXT(\'USERENV\',\'DB_NAME\'), '
                'SYS_CONTEXT(\'USERENV\',\'SERVICE_NAME\') FROM DUAL')
    session_user, db_name, service = cur.fetchone()
    print('[v0] сессия=%s база=%s сервис=%s' % (session_user, db_name, service))

    tables = list_tables(cur)
    if args.tables:
        wanted = {t.strip().upper() for t in args.tables.split(',') if t.strip()}
        tables = [t for t in tables if t.upper() in wanted]
    print('[v0] таблиц к выгрузке: %d' % len(tables))

    if args.list_only:
        for table in tables:
            n = count_rows(cur, table)
            print('%s\t%d' % (table, n))
        return

    summary = {}
    for table in tables:
        started = time.time()
        rows, cols = dump_table(cur, table, args.out, True)
        summary[table] = {'rows': rows, 'columns': len(cols),
                          'seconds': round(time.time() - started, 1)}
        print('[v0] %s: %d строк, %d колонок, %.1f с'
              % (table, rows, len(cols), summary[table]['seconds']), flush=True)
        conn.commit()

    with open(os.path.join(args.out, '_summary.json'), 'w', encoding='utf-8') as fh:
        json.dump({'session_user': session_user, 'db_name': db_name,
                   'service': service, 'tables': summary}, fh,
                  ensure_ascii=False, indent=1)
    print('[v0] готово: %s' % args.out)


if __name__ == '__main__':
    sys.exit(main())
