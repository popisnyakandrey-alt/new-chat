"""Phase C — sample rows from a table via the blind boolean oracle.

Usage: python3 phaseC.py <table> [nrows] [maxlen]

Reads the column list and data types from data/schema.json.  Binary/blob
columns are skipped (they carry no readable evidence and cost the most bytes).
Values are truncated to `maxlen` bytes so a single long text column cannot
dominate the run.
"""
import sys, os, json

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from par import run_jobs

DUMP = os.environ.get('ED_DUMP', os.path.join(HERE, 'data'))
WORKERS = int(os.environ.get('ED_WORKERS', '10'))
SKIP_TYPES = {'blob', 'tinyblob', 'mediumblob', 'longblob', 'binary', 'varbinary',
               'bit', 'geometry', 'point', 'polygon', 'linestring', 'multipolygon'}


def main():
    table = sys.argv[1]
    nrows = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    maxlen = int(sys.argv[3]) if len(sys.argv) > 3 else 120

    schema = json.load(open(os.path.join(DUMP, 'schema.json')))
    if table not in schema:
        print('unknown table %s' % table, flush=True)
        sys.exit(1)
    cols = [c for c in schema[table]['columns'].split(',') if c]
    types = schema[table].get('types') or ''
    tlist = types.split(',') if types else []
    keep = []
    for i, c in enumerate(cols):
        t = tlist[i] if i < len(tlist) else ''
        if t in SKIP_TYPES:
            continue
        keep.append(c)
    print('table=%s rows=%s columns=%s' % (table, schema[table].get('rows'), keep), flush=True)

    jobs = []
    for i in range(nrows):
        for col in keep:
            def mk(i, col):
                def fn(c):
                    expr = "SELECT `%s` FROM `%s` LIMIT 1 OFFSET %d" % (col, table, i)
                    return c.extract(expr, maxlen=maxlen)
                return fn
            jobs.append(('%d.%s' % (i, col), mk(i, col)))

    res = run_jobs(jobs, workers=WORKERS,
                   outfile=os.path.join(DUMP, 'rows_%s.json' % table), label='row')
    out = {}
    for k, v in res.items():
        i, col = k.split('.', 1)
        out.setdefault(i, {})[col] = v
    with open(os.path.join(DUMP, 'rows_%s.json' % table), 'w') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('DONE phaseC %s' % table, flush=True)


if __name__ == '__main__':
    main()
