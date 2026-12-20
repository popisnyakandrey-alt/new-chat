"""Phase D - full-row extraction of the people tables.

Phase C only sampled 3 rows per table.  Phase D pulls *every* row of the
tables that carry personal data, which is what the report actually needs.

Technique
---------
The oracle is boolean: one request = one bit.  Reading a value byte by byte
costs 8 requests per byte, so the cost of a table is proportional to the
number of bytes that have to cross the channel.  To keep that number down the
rows are packed into one string server side:

    SELECT GROUP_CONCAT(CONCAT_WS(0x1f, c1, c2, ...) ORDER BY id SEPARATOR 0x1e)
    FROM (SELECT ... FROM tbl ORDER BY id LIMIT w OFFSET o) x

The blob is then read with the usual terminator-driven byte scan.  The server
caps GROUP_CONCAT at group_concat_max_len (1024 bytes by default), so the row
window is sized to fit and verified after the fact: a blob that does not end
with the row separator was truncated and the window is halved and retried.

NULLs are mapped to a single 0x1d byte, because CONCAT_WS *skips* NULL
arguments and would silently shift every following column.

Every window is checkpointed to JSONL, so the run resumes where it stopped.
"""
import json, os, sys, time, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from oracle import Client
from par import run_jobs

DATA = os.environ.get('ED_DUMP', os.path.join(HERE, 'data'))
SCHEMA = os.path.join(DATA, 'schema.json')

SEP_ROW = 0x1e
SEP_COL = 0x1f
NULL_MARK = 0x1d

# people tables, in the order we want them extracted.
# The small tables go first: together they take ~30 minutes and give complete
# coverage of admins, clinics, sessions, spam and user parameters, so the
# report has its supporting evidence early.  ks_fe_users - 436 human accounts
# and by far the most expensive table - runs last and fills in over hours.
ORDER = [
    'ks_be_users',
    'ks_client',
    'ks_be_sessions',
    'ks_fe_user_param_vals',
    'ks_fe_user_param_vars',
    'ks_spam',
    'ks_poll_answer',
    'ks_poll_ip',
    'ks_poll',
    'ks_fe_groups',
    'ks_fe_permissions',
    'ks_fe_groups2permissions',
    'ks_be_groups',
    'ks_be_permissions',
    'ks_fe_users',
]

# tables whose rows are not people but belong in the same report
EXTRA = ['ks_news', 'ks_meta', 'ks_define', 'ks_forms', 'ks_form_fields',
         'ks_form_params', 'ks_form_field_params', 'ks_forms_fields_types',
         'ks_list_vals', 'ks_struc', 'ks_text_page', 'ks_file', 'ks_partners',
         'ks_project', 'ks_content', 'ks_version_text', 'ks_words',
         'ks_word_group', 'ks_resize_img', 'ks_map', 'ks_modules',
         'ks_rotator_banner', 'ks_rotator_counter', 'ks_rotator_place',
         'ks_rotator_zone', 'ks_ajax_mod', 'ks_be_available']


def load_schema():
    with open(SCHEMA) as fh:
        return json.load(fh)


def order_cols(cols):
    """Columns to sort a window by.

    Most tables carry an `id`, but a few link tables (ks_fe_groups2permissions,
    ks_be_permissions) have none.  Sorting by `id` there is a SQL error, and
    the failed query looks exactly like an empty table, so those tables fall
    back to sorting by every column they have.
    """
    return ['id'] if 'id' in cols else list(cols)


def pack_expr(table, cols, window, offset, where=None):
    """SQL expression producing the packed blob for one row window.

    A trailing 0x1e is appended so that a complete blob always ends with the
    row separator, even when the window holds a single row (GROUP_CONCAT emits
    no separator for one element).
    """
    sel = ','.join('`%s`' % c for c in cols)
    parts = ','.join('IFNULL(`%s`,CONCAT(0x1d))' % c for c in cols)
    cond = ('WHERE ' + where) if where else ''
    order = ','.join('`%s`' % c for c in order_cols(cols))
    return (
        "SELECT CONCAT(GROUP_CONCAT(CONCAT_WS(0x1f,{parts}) ORDER BY {order} SEPARATOR 0x1e),0x1e) "
        "FROM (SELECT {sel} FROM `{table}` {cond} ORDER BY {order} LIMIT {w} OFFSET {o}) x"
    ).format(parts=parts, sel=sel, table=table, cond=cond, order=order, w=window, o=offset)


def pack_len_expr(table, cols, window, offset):
    """LENGTH of the untruncated concatenation, used to detect the
    group_concat_max_len cut-off."""
    sel = ','.join('`%s`' % c for c in cols)
    parts = ','.join('IFNULL(`%s`,CONCAT(0x1d))' % c for c in cols)
    order = ','.join('`%s`' % c for c in order_cols(cols))
    return (
        "SELECT LENGTH(GROUP_CONCAT(CONCAT_WS(0x1f,{parts}) ORDER BY {order} SEPARATOR 0x1e)) "
        "FROM (SELECT {sel} FROM `{table}` ORDER BY {order} LIMIT {w} OFFSET {o}) x"
    ).format(parts=parts, sel=sel, table=table, order=order, w=window, o=offset)


def split_rows(blob):
    """Split a packed blob back into rows of raw field values."""
    if not blob:
        return []
    if blob[-1] == SEP_ROW:
        blob = blob[:-1]
    rows = []
    for chunk in blob.split(bytes([SEP_ROW])):
        fields = chunk.split(bytes([SEP_COL]))
        rows.append(fields)
    return rows


def field_text(raw):
    if raw is None:
        return ''
    b = bytes(raw)
    if b == bytes([NULL_MARK]):
        return None
    return b.decode('windows-1251', 'replace')


def row_to_dict(cols, fields):
    out = {}
    for i, c in enumerate(cols):
        out[c] = field_text(fields[i]) if i < len(fields) else None
    return out


def extract_window(args, c):
    table, cols, window, offset = args
    expr = pack_expr(table, cols, window, offset)
    blob = c.extract_bytes('(%s)' % expr, maxlen=1200,
                           label='%s o%d' % (table, offset), progress_every=100)
    if not blob:
        return {'table': table, 'offset': offset, 'window': window,
                'rows': [], 'empty': True, 'truncated': False}
    # the server truncates GROUP_CONCAT at group_concat_max_len; detect that
    # directly instead of guessing from the blob tail
    hit_cap = c.truthy('LENGTH((%s))>=1024' % pack_len_expr(table, cols, window, offset))
    truncated = hit_cap or blob[-1] != SEP_ROW
    rows = [row_to_dict(cols, f) for f in split_rows(blob)]
    if rows and len(rows[-1]) < len(cols):
        truncated = True
    return {'table': table, 'offset': offset, 'window': window,
            'rows': rows, 'empty': False, 'truncated': truncated,
            'bytes': len(blob)}


def plan_windows(table, cols, nrows, schema, sample):
    """Pick a row window: small enough to fit group_concat_max_len, and small
    enough that the table splits into enough windows to fill the worker pool.

    A single window is extracted sequentially byte by byte, so one window can
    only ever use one connection.  Splitting a small table into several
    windows is what lets it run at the server's throughput instead of one
    connection's."""
    avg = 0
    if sample:
        sizes = [len(str(v or '')) for v in sample.values()]
        avg = sum(sizes) / max(1, len(sizes))
    avg = max(avg, 20)
    w = int(900 / avg)
    w = max(1, min(20, w))
    # aim for ~3x the worker count in windows so the pool stays busy
    target = 36
    if nrows // w < target:
        w = max(1, nrows // target)
    return w


def run_table(table, cols, nrows, sample, outdir, workers):
    outpath = os.path.join(outdir, 'phaseD_%s.jsonl' % table)
    window = plan_windows(table, cols, nrows, None, sample)
    memo = {}

    # resume: which (offset, window) pairs are already on disk
    covered = set()
    if os.path.exists(outpath):
        for line in open(outpath):
            try:
                rec = json.loads(line)
                covered.add((rec['offset'], rec['window']))
            except Exception:
                pass

    def job(w, off, c):
        key = '%s|%d|%d' % (table, w, off)
        if key in memo:
            return memo[key]
        try:
            r = extract_window((table, cols, w, off), c)
        except Exception as e:
            r = {'table': table, 'offset': off, 'window': w, 'rows': [],
                 'empty': False, 'truncated': False, 'err': '%s: %s' % (type(e).__name__, e)[:120]}
        memo[key] = r
        return r

    def persist(rec):
        with open(outpath, 'a') as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + '\n')

    def on_window(key, rec):
        """Store a finished window right away, so a long table shows up in the
        app while it is still running and survives a restart."""
        if not isinstance(rec, dict) or rec.get('err') or rec.get('truncated'):
            return
        if rec.get('empty'):
            return
        persist(rec)
        covered.add((rec['offset'], rec['window']))

    def sweep(w, offsets):
        """Extract windows of size w; recurse into halves on truncation."""
        if not offsets:
            return
        todo = [off for off in offsets
                if not any(o == off and ww <= w for o, ww in covered)]
        if not todo:
            return
        jobs = []
        for off in todo:
            def fn(c, w=w, off=off):
                return job(w, off, c)
            jobs.append(('%s|%d|%d' % (table, w, off), fn))
        res = run_jobs(jobs, workers=workers, outfile=None, label='%s w%d' % (table, w),
                       resume=False, on_done=on_window)
        retry = []
        for off in todo:
            rec = res.get('%s|%d|%d' % (table, w, off))
            if not rec or rec.get('err'):
                retry.append(off)
                continue
            if rec.get('truncated'):
                half = max(1, w // 2)
                retry.extend([off, off + half])
        if w > 1 and retry:
            sweep(max(1, w // 2), sorted(set(retry)))

    sweep(window, list(range(0, nrows, window)))
    return outpath


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tables', nargs='*', default=None)
    ap.add_argument('--workers', type=int, default=12)
    ap.add_argument('--out', default=DATA)
    args = ap.parse_args()

    schema = load_schema()
    samples = {}
    rpath = os.path.join(args.out, 'rows.json')
    if os.path.exists(rpath):
        with open(rpath) as fh:
            samples = json.load(fh)

    tables = args.tables or (ORDER + EXTRA)
    os.makedirs(args.out, exist_ok=True)

    for t in tables:
        meta = schema.get(t)
        if not meta:
            print('SKIP %s (нет в схеме)' % t, flush=True)
            continue
        if not meta.get('rows'):
            print('SKIP %s (пусто)' % t, flush=True)
            continue
        cols = meta['columns']
        t0 = time.time()
        print('=== %s  rows=%d cols=%d ===' % (t, meta['rows'], len(cols)), flush=True)
        try:
            path = run_table(t, cols, meta['rows'], samples.get(t), args.out, args.workers)
        except Exception as e:
            print('  FAIL %s: %s' % (t, e), flush=True)
            continue
        got = sum(1 for _ in open(path)) if os.path.exists(path) else 0
        print('  %s -> %s  окон=%d  %.0fs' % (t, os.path.basename(path), got, time.time() - t0), flush=True)
        if got == 0 and meta['rows']:
            print('  ВНИМАНИЕ %s: в схеме %d строк, извлечено 0 — проверьте запрос'
                  % (t, meta['rows']), flush=True)


if __name__ == '__main__':
    main()
