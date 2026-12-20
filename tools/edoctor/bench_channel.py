"""Compares two ways of asking the same question.

The searched CASE form repeats the whole packed-blob expression once per
threshold, so a request body carries the expression eight times over.  The
ELT form computes the bucket index arithmetically and needs it exactly once.

Both are asked through the same length channel, so the answers must match.
This measures whether the shorter body is actually faster.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from oracle import Client  # noqa: E402
from phaseD import pack_expr  # noqa: E402

COLS = [
    'id', 'name', 'login', 'email', 'password', 'add_data',
    'last_visit', 'active', 'fio', 'phone', 'ras_version', 'ras_news',
]
N = 8


def main():
    c = Client()
    chan = c.discover_channel()
    k = len(chan)
    expr = pack_expr('ks_fe_users', COLS, 10, 0)
    pos = 5
    sub = 'ASCII(SUBSTRING((%s),%d,1))' % (expr, pos)

    lo, hi = 1, 255
    step = (hi - lo + 1 + k - 1) // k
    conds = ['WHEN %s=0 THEN NULL' % sub]
    for i in range(k):
        a = lo + i * step
        if a > hi:
            break
        b = min(hi, a + step - 1)
        if b == hi:
            conds.append('ELSE %d' % chan[i][0])
        else:
            conds.append('WHEN %s<%d THEN %d' % (sub, b + 1, chan[i][0]))
    case_long = '(CASE ' + ' '.join(conds) + ' END)'

    ids = ','.join(str(nid) for nid, _ in chan)
    case_short = 'ELT(1+FLOOR((%s-%d)/%d),%s)' % (sub, lo, step, ids)

    print('длина тела: CASE=%d  ELT=%d символов' % (len(case_long), len(case_short)))

    t0 = time.time()
    lens_long = [c.news_len(case_long) for _ in range(N)]
    t1 = time.time()
    lens_short = [c.news_len(case_short) for _ in range(N)]
    t2 = time.time()

    print('CASE: %.2f с на запрос (%.1f симв/с)' % ((t1 - t0) / N, len(case_long) * N / (t1 - t0)))
    print('ELT : %.2f с на запрос (%.1f симв/с)' % ((t2 - t1) / N, len(case_short) * N / (t2 - t1)))
    print('одинаковые ответы:', lens_long == lens_short)
    print('CASE:', lens_long)
    print('ELT :', lens_short)


if __name__ == '__main__':
    main()
