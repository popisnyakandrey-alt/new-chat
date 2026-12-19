"""Phase B — schema extraction for every table via the blind boolean oracle.

Strategy
--------
A boolean oracle costs ~8 requests per extracted byte, so the cost of a phase is
driven by how many bytes have to cross the wire.  Extracting the raw
GROUP_CONCAT of column names costs ~15 bytes per column.  Instead:

  1. bootstrap  — fully extract the ordered column list of a set of diverse
                  tables to build a column-name vocabulary;
  2. fast pass  — for every remaining table extract the ordered column list
                  encoded as "nameIdx" using MySQL FIELD() against that
                  vocabulary (~2 bytes per column);
  3. fallback   — a table whose encoding contains a 0 (a column missing from
                  the vocabulary) is extracted in full and its new names are
                  added to the vocabulary;
  4. types      — data types are encoded the same way against a fixed list of
                  MySQL types, for every table;
  5. counts     — exact COUNT(*) per table via binary search.

Every stage is resumable: results are written to data/*.json as they land.
"""
import sys, os, json, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from par import run_jobs

DUMP = os.environ.get('ED_DUMP', os.path.join(HERE, 'data'))
os.makedirs(DUMP, exist_ok=True)
TABLES_PATH = os.path.join(DUMP, 'tables.json')
SCHEMA_PATH = os.path.join(DUMP, 'schema.json')
VOCAB_PATH = os.path.join(DUMP, 'vocab.json')
WORKERS = int(os.environ.get('ED_WORKERS', '10'))

TYPES = ['char', 'varchar', 'tinytext', 'text', 'mediumtext', 'longtext',
         'tinyint', 'smallint', 'mediumint', 'int', 'integer', 'bigint',
         'float', 'double', 'decimal', 'numeric', 'date', 'datetime',
         'timestamp', 'time', 'year', 'enum', 'set', 'blob', 'tinyblob',
         'mediumblob', 'longblob', 'binary', 'varbinary', 'bit', 'json',
         'geometry', 'point', 'polygon', 'linestring', 'multipolygon']

# Tables whose column sets are most likely to cover the vocabulary.
BOOTSTRAP = ['ks_news', 'ks_be_users', 'ks_fe_users', 'ks_client', 'ks_content',
             'ks_file', 'ks_forms', 'ks_text_page', 'ks_project',
             'ks_catalog_content', 'ks_meta', 'ks_define']


def q(s):
    return s.replace("'", "''")


def names_expr(table):
    return ("SELECT GROUP_CONCAT(column_name ORDER BY ordinal_position SEPARATOR ',') "
            "FROM information_schema.columns WHERE table_schema=database() "
            "AND table_name='%s'" % q(table))


def names_indexed_expr(table, vocab):
    names = ','.join("'%s'" % q(n) for n in vocab)
    return ("SELECT GROUP_CONCAT(FIELD(column_name,%s) ORDER BY ordinal_position SEPARATOR ',') "
            "FROM information_schema.columns WHERE table_schema=database() "
            "AND table_name='%s'" % (names, q(table)))


def types_expr(table):
    types = ','.join("'%s'" % t for t in TYPES)
    return ("SELECT GROUP_CONCAT(FIELD(data_type,%s) ORDER BY ordinal_position SEPARATOR ',') "
            "FROM information_schema.columns WHERE table_schema=database() "
            "AND table_name='%s'" % (types, q(table)))


def count_expr(table):
    return "SELECT COUNT(*) FROM `%s`" % q(table)


def load(path, default):
    if os.path.exists(path):
        try:
            return json.load(open(path))
        except Exception:
            return default
    return default


def save(path, obj):
    with open(path, 'w') as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def main():
    tables = json.load(open(TABLES_PATH))
    vocab = load(VOCAB_PATH, [])
    schema = load(SCHEMA_PATH, {})
    print('tables=%d vocab=%d schema=%d' % (len(tables), len(vocab), len(schema)), flush=True)

    # ---- stage 1: bootstrap the column-name vocabulary --------------------
    boot = [t for t in BOOTSTRAP if t in tables and t not in schema]
    if boot:
        jobs = [(t, (lambda t: lambda c: c.extract(names_expr(t), maxlen=900))(t)) for t in boot]
        res = run_jobs(jobs, workers=WORKERS,
                       outfile=os.path.join(DUMP, 'stage_bootstrap.json'), label='boot')
        for t, v in res.items():
            if v and not v.startswith('ERR'):
                schema[t] = {'columns': v, 'rows': None, 'types': None}
                for n in v.split(','):
                    if n and n not in vocab:
                        vocab.append(n)
        save(VOCAB_PATH, vocab)
        save(SCHEMA_PATH, schema)
        print('vocab now %d names' % len(vocab), flush=True)

    # ---- stage 2: indexed column names for the remaining tables -----------
    todo = [t for t in tables if t not in schema]
    if todo:
        jobs = [(t, (lambda t: lambda c: c.extract(names_indexed_expr(t, vocab), maxlen=400))(t))
                for t in todo]
        res = run_jobs(jobs, workers=WORKERS,
                       outfile=os.path.join(DUMP, 'stage_names.json'), label='name')
        unknown = []
        for t, v in res.items():
            if not v or v.startswith('ERR'):
                unknown.append(t)
                continue
            idxs = [x for x in v.split(',') if x != '']
            if any(x == '0' for x in idxs):
                unknown.append(t)
                continue
            schema[t] = {'columns': ','.join(vocab[int(x) - 1] for x in idxs),
                          'rows': None, 'types': None}
        save(SCHEMA_PATH, schema)
        print('stage2 done, %d tables need full extraction' % len(unknown), flush=True)

        # ---- stage 3: full extraction for tables with unknown columns -----
        if unknown:
            jobs = [(t, (lambda t: lambda c: c.extract(names_expr(t), maxlen=900))(t))
                    for t in unknown]
            res = run_jobs(jobs, workers=WORKERS,
                           outfile=os.path.join(DUMP, 'stage_fallback.json'), label='full')
            for t, v in res.items():
                if v and not v.startswith('ERR'):
                    schema[t] = {'columns': v, 'rows': None, 'types': None}
                    for n in v.split(','):
                        if n and n not in vocab:
                            vocab.append(n)
            save(VOCAB_PATH, vocab)
            save(SCHEMA_PATH, schema)
            print('vocab now %d names' % len(vocab), flush=True)

    # ---- stage 4: data types ---------------------------------------------
    todo = [t for t in tables if t in schema and not schema[t].get('types')]
    if todo:
        jobs = [(t, (lambda t: lambda c: c.extract(types_expr(t), maxlen=400))(t)) for t in todo]
        res = run_jobs(jobs, workers=WORKERS,
                       outfile=os.path.join(DUMP, 'stage_types.json'), label='type')
        for t, v in res.items():
            if v and not v.startswith('ERR'):
                idxs = [x for x in v.split(',') if x != '']
                schema[t]['types'] = ','.join(TYPES[int(x) - 1] if x != '0' else '?' for x in idxs)
        save(SCHEMA_PATH, schema)

    # ---- stage 5: exact row counts --------------------------------------
    todo = [t for t in tables if t in schema and schema[t].get('rows') is None]
    if todo:
        def mk(t):
            def fn(c):
                return c.count(count_expr(t), hi_max=1 << 22)
            return fn
        jobs = [(t, mk(t)) for t in todo]
        res = run_jobs(jobs, workers=WORKERS,
                       outfile=os.path.join(DUMP, 'stage_counts.json'), label='count')
        for t, v in res.items():
            if v and not v.startswith('ERR'):
                schema[t]['rows'] = v
        save(SCHEMA_PATH, schema)

    done = sum(1 for t in tables if t in schema and schema[t].get('rows') is not None)
    print('DONE phaseB: %d/%d tables complete' % (done, len(tables)), flush=True)


if __name__ == '__main__':
    main()
