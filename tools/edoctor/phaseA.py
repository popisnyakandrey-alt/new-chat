"""Phase A — list every table in the schema via the blind boolean oracle."""
import sys, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from par import run_jobs

DUMP = os.environ.get('ED_DUMP', os.path.join(HERE, 'data'))
os.makedirs(DUMP, exist_ok=True)
WORKERS = int(os.environ.get('ED_WORKERS', '10'))
N = int(os.environ.get('ED_TABLES', '58'))

EXPR = ("SELECT table_name FROM information_schema.tables WHERE table_schema=database() "
        "ORDER BY table_name LIMIT 1 OFFSET %d")


def main():
    jobs = [(i, (lambda i: lambda c: c.extract(EXPR % i, maxlen=80))(i)) for i in range(N)]
    res = run_jobs(jobs, workers=WORKERS,
                   outfile=os.path.join(DUMP, 'tables_raw.json'), label='tbl')
    names = [res.get(str(i), '') for i in range(N)]
    names = [n for n in names if n and not n.startswith('ERR')]
    with open(os.path.join(DUMP, 'tables.json'), 'w') as fh:
        json.dump(names, fh, ensure_ascii=False, indent=1)
    print('DONE phaseA: %d tables' % len(names), flush=True)


if __name__ == '__main__':
    main()
