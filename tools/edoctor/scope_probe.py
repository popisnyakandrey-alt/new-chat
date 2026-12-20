"""Parallel scope / freshness / drift probe for F-13 (edoctor.by).

Answers three questions with cheap queries, all run through the worker pool:

  scope     - which schemas and tables can the app user see, and is there any
              table anywhere near a million rows (i.e. patient data at all)?
  freshness - the newest timestamps the live tables carry
  drift     - live row counts of every table captured in the dump

    python3 scope_probe.py [scope|fresh|drift|all]
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from oracle import Client  # noqa: E402
from par import run_jobs  # noqa: E402

DATA = os.path.join(os.path.dirname(HERE), '..', 'data', 'edoctor')
SYS_SCHEMAS = "('information_schema','mysql','performance_schema','sys')"


def count_job(expr, hi_max=1 << 24):
    return lambda c: c.count(expr, hi_max)


def extract_job(expr, maxlen=300):
    return lambda c: c.extract(expr, maxlen=maxlen)


def scope_jobs():
    j = [
        ('schemas.count', count_job('(SELECT COUNT(*) FROM information_schema.schemata)', 64)),
        ('schemas.names', extract_job(
            '(SELECT GROUP_CONCAT(schema_name ORDER BY schema_name SEPARATOR 0x2C) '
            'FROM information_schema.schemata)', 300)),
        ('tables.visible', count_job(
            '(SELECT COUNT(*) FROM information_schema.tables WHERE table_schema NOT IN ' + SYS_SCHEMAS + ')')),
        ('tables.current_db', count_job(
            '(SELECT COUNT(*) FROM information_schema.tables WHERE table_schema=DATABASE())', 4096)),
        ('tables.other_schemas', extract_job(
            '(SELECT GROUP_CONCAT(CONCAT(table_schema,0x2E,table_name) ORDER BY table_schema,table_name '
            'SEPARATOR 0x2C) FROM information_schema.tables WHERE table_schema NOT IN '
            + SYS_SCHEMAS + " AND table_schema<>DATABASE())", 1200)),
        ('tables.est_rows_over_1k', extract_job(
            '(SELECT GROUP_CONCAT(CONCAT(table_schema,0x2E,table_name,0x3D,table_rows) SEPARATOR 0x2C) '
            'FROM information_schema.tables WHERE table_rows>1000 AND table_schema NOT IN ' + SYS_SCHEMAS + ')', 800)),
        ('tables.max_est_rows', count_job(
            '(SELECT IFNULL(MAX(table_rows),0) FROM information_schema.tables)', 1 << 30)),
        ('tables.total_est_rows', count_job(
            '(SELECT IFNULL(SUM(table_rows),0) FROM information_schema.tables)', 1 << 30)),
        ('tables.patient_like', extract_job(
            '(SELECT GROUP_CONCAT(CONCAT(table_schema,0x2E,table_name) SEPARATOR 0x2C) '
            'FROM information_schema.tables WHERE CONCAT(table_schema,table_name) REGEXP '
            "'patient|zapis|priem|appointment|medic|bolnik|klinika|uslug|doctor|vrach|anket|medcard|istori|"
            "rezerv|visit|zakaz|card|story|otzyv|review')", 600)),
        ('tables.other_engines', extract_job(
            '(SELECT GROUP_CONCAT(DISTINCT engine SEPARATOR 0x2C) FROM information_schema.tables)', 60)),
        ('privs.grants', extract_job(
            '(SELECT GROUP_CONCAT(privilege_type,0x3A,table_schema,0x2E,table_name SEPARATOR 0x2C) '
            'FROM information_schema.table_privileges WHERE grantee LIKE 0x25bslby 0x25)', 600)),
        ('privs.schemas_with_select', extract_job(
            '(SELECT GROUP_CONCAT(DISTINCT table_schema SEPARATOR 0x2C) FROM information_schema.table_privileges '
            "WHERE privilege_type='SELECT')", 200)),
    ]
    return j


def fresh_jobs():
    probes = [
        ('last.admin_login_ts', '(SELECT MAX(login_time) FROM ks_be_sessions)', 20),
        ('last.fe_user_visit', '(SELECT MAX(last_visit) FROM ks_fe_users)', 30),
        ('last.fe_user_added', '(SELECT MAX(add_data) FROM ks_fe_users)', 30),
        ('last.news_date', '(SELECT MAX(`data`) FROM ks_news)', 30),
        ('last.spam_id', '(SELECT MAX(id) FROM ks_spam)', 12),
        ('last.client_id', '(SELECT MAX(id) FROM ks_client)', 12),
        ('last.be_user_id', '(SELECT MAX(id) FROM ks_be_users)', 12),
        ('last.fe_user_id', '(SELECT MAX(id) FROM ks_fe_users)', 12),
        ('last.session_id', '(SELECT MAX(id) FROM ks_be_sessions)', 12),
        ('counter.search_max', '(SELECT MAX(`count`) FROM ks_counter_search)', 20),
        ('counter.pages_max', '(SELECT MAX(`count`) FROM ks_counter_pages)', 20),
    ]
    return [(k, extract_job(e, m)) for k, e, m in probes]


def drift_jobs():
    with open(os.path.join(DATA, 'schema.json')) as fh:
        schema = json.load(fh)
    out = []
    for table, meta in schema.items():
        out.append((table, count_job('(SELECT COUNT(*) FROM `%s`)' % table, 1 << 24)))
    return out


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    result = {}
    t0 = time.time()

    if which in ('scope', 'all'):
        print('=== scope ===', flush=True)
        res = run_jobs(scope_jobs(), workers=workers, label='scope', resume=False)
        result['scope'] = res
        with open('/tmp/scope.json', 'w') as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)

    if which in ('fresh', 'all'):
        print('=== fresh ===', flush=True)
        res = run_jobs(fresh_jobs(), workers=workers, label='fresh', resume=False)
        result['fresh'] = res
        with open('/tmp/fresh.json', 'w') as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)

    if which in ('drift', 'all'):
        print('=== drift ===', flush=True)
        res = run_jobs(drift_jobs(), workers=workers, label='drift', resume=False)
        with open(os.path.join(DATA, 'drift_live.json'), 'w') as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        with open(os.path.join(DATA, 'schema.json')) as fh:
            schema = json.load(fh)
        drift = []
        for table, meta in schema.items():
            live = res.get(table)
            dumped = meta.get('rows', 0)
            if isinstance(live, int) and live != dumped:
                drift.append((table, dumped, live))
        result['drift'] = {'changed': drift, 'checked': len(res)}

    print(json.dumps(result, ensure_ascii=False, indent=2))
    print('elapsed %.0fs' % (time.time() - t0))


if __name__ == '__main__':
    main()
