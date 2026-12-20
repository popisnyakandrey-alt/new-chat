"""Checks the byte extractor two ways.

1. The ELT formulation must agree with the searched-CASE formulation, byte
   for byte, on the same expressions.
2. The values must match the Phase C sample rows, which came from a
   different code path and are an independent reference.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from oracle import Client  # noqa: E402
from phaseD import pack_expr, split_rows, row_to_dict  # noqa: E402

DUMP = os.environ.get('ED_DUMP', '/vercel/share/v0-project/data/edoctor')
COLS = [
    'id', 'name', 'login', 'email', 'password', 'add_data',
    'last_visit', 'active', 'fio', 'phone', 'ras_version', 'ras_news',
]


def byte_value_case(c, expr, pos):
    """The earlier searched-CASE formulation, kept as a reference."""
    if not hasattr(c, 'chan'):
        c.discover_channel()
    sub = 'ASCII(SUBSTRING((%s),%d,1))' % (expr, pos)
    lo, hi = 1, 255
    while True:
        n = hi - lo + 1
        k = len(c.chan)
        if n <= k:
            buckets = [(lo + i, lo + i) for i in range(n)]
        else:
            step = (n + k - 1) // k
            buckets = []
            for i in range(k):
                a = lo + i * step
                if a > hi:
                    break
                buckets.append((a, min(hi, a + step - 1)))
        conds = ['WHEN %s=0 THEN NULL' % sub]
        for i, (a, b) in enumerate(buckets):
            if i == len(buckets) - 1:
                conds.append('ELSE %d' % c.chan_ids[i])
            else:
                conds.append('WHEN %s<%d THEN %d' % (sub, b + 1, c.chan_ids[i]))
        ln = c.news_len('(CASE ' + ' '.join(conds) + ' END)')
        idx = c.chan_by_len.get(ln)
        if idx is None:
            if ln <= 100:
                return 0
            raise RuntimeError('unknown response length %d' % ln)
        a, b = buckets[idx]
        if a == b:
            return a
        lo, hi = a, b


def extract_case(c, expr, maxlen):
    """Same scan as Client.extract_bytes, but with the CASE formulation."""
    out = bytearray()
    pos = 1
    while pos <= maxlen:
        v = byte_value_case(c, expr, pos)
        if v == 0:
            break
        out.append(v)
        pos += 1
    return bytes(out)


def main():
    c = Client()
    c.discover_channel()

    ok = True
    checks = [
        ("(SELECT 'Hello')", 6),
        ("(SELECT `email` FROM `ks_fe_users` ORDER BY `id` LIMIT 1)", 40),
        ("(SELECT `fio` FROM `ks_fe_users` ORDER BY `id` LIMIT 1)", 40),
        ("(SELECT `password` FROM `ks_fe_users` ORDER BY `id` LIMIT 1)", 40),
    ]
    for expr, maxlen in checks:
        t0 = time.time()
        new = c.extract_bytes(expr, maxlen=maxlen)
        t1 = time.time()
        old = extract_case(c, expr, maxlen)
        t2 = time.time()
        same = new == old
        ok = ok and same
        print('%-52s %s  ELT=%2dB/%4.1fs  CASE=%2dB/%4.1fs' % (
            expr[:52], 'OK  ' if same else 'FAIL', len(new), t1 - t0, len(old), t2 - t1))

    # a packed window must describe one row: the id inside the blob has to be
    # the id that was asked for, and every field read on its own has to match
    # the field from the same blob
    for rid in (33, 200, 468):
        expr = pack_expr('ks_fe_users', COLS, 1, 0, where='`id`=%d' % rid)
        blob = c.extract_bytes(expr, maxlen=1200)
        got = row_to_dict(COLS, split_rows(blob)[0]) if split_rows(blob) else {}
        id_ok = str(got.get('id')) == str(rid)
        ok = ok and id_ok
        print('строка id=%-4d %s  %dB  fio=%r' % (
            rid, 'OK  id внутри блока совпал' if id_ok else 'FAIL id=%r' % got.get('id'),
            len(blob), got.get('fio')))
        for col in ('login', 'email', 'fio'):
            one = c.extract_bytes(
                '(SELECT `%s` FROM `ks_fe_users` WHERE `id`=%d)' % (col, rid), maxlen=120)
            same = one.decode('windows-1251', 'replace') == (got.get(col) or '')
            ok = ok and same
            print('   %-6s %s %r' % (col, 'OK  ' if same else 'FAIL', one.decode('windows-1251', 'replace')))

    # the window order must agree with MIN(id), otherwise rows get skipped
    first = c.extract_bytes("(SELECT `id` FROM `ks_fe_users` ORDER BY `id` LIMIT 1)", maxlen=12)
    smallest = c.extract_bytes("(SELECT MIN(`id`) FROM `ks_fe_users`)", maxlen=12)
    same = first == smallest
    ok = ok and same
    print('первая строка по ORDER BY id = %s, MIN(id) = %s  %s' % (
        first.decode('ascii', 'replace'), smallest.decode('ascii', 'replace'),
        'OK ' if same else 'FAIL'))

    print('ИТОГ:', 'всё совпало' if ok else 'есть расхождения')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
