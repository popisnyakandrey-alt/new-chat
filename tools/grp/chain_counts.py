"""Точные счётчики для раздела «Цепочка доступа» (F-14).

Счётчик определяется двоичным поиском по условию «счётчик BETWEEN 1 и N»:
оно истинно тогда и только тогда, когда счётчик не больше N. Максимумы
подбираются так, чтобы условие помещалось в лимит поля (100 байт).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import person_all as pa          # noqa: E402
import pass_pipeline as pp       # noqa: E402

OUT = os.path.join(pa.ROOT, 'data', 'grp', 'chain_counts.json')

TARGETS = [
    ('exportTables',
     "(SELECT COUNT(*) FROM USER_TABLES WHERE INSTR(TABLE_NAME,'EXPORT')!=0)",
     "EXISTS(SELECT 1 FROM USER_TABLES WHERE INSTR(TABLE_NAME,'EXPORT')!=0)", 64),
    ('jdbcTables',
     "(SELECT COUNT(*) FROM USER_TABLES WHERE INSTR(TABLE_NAME,'JDBC')!=0)",
     "EXISTS(SELECT 1 FROM USER_TABLES WHERE INSTR(TABLE_NAME,'JDBC')!=0)", 64),
    ('exportLogRows',
     "(SELECT COUNT(*) FROM EXPORT000087)",
     "EXISTS(SELECT 1 FROM EXPORT000087)", 2048),
]


def count_of(expr, exists_expr, hi):
    """Точное значение счётчика: ищем наименьшее N, при котором «BETWEEN 1 AND N» истинно.

    Пустой счётчик даёт ложь на всех шагах, и поиск упирается в верхнюю границу —
    поэтому сначала проверяется существование хотя бы одной строки.
    """
    if not pa.oracle(exists_expr, mode='or'):
        return 0
    lo = 0
    while lo < hi:
        mid = (lo + hi) // 2
        cond = '%s BETWEEN 1 AND %d' % (expr, mid)
        if pp.OVERHEAD['or'] + len(cond.encode('utf-8')) > pa.MAX_PAYLOAD:
            hi = mid
            continue
        if pa.oracle(cond, mode='or'):
            hi = mid
        else:
            lo = mid + 1
    return lo


def main():
    pp.patch_timeout()
    result = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as fh:
            result = json.load(fh)

    for key, expr, exists_expr, hi in TARGETS:
        if key in result:
            print('%s: %s (уже посчитано)' % (key, result[key]))
            continue
        value = count_of(expr, exists_expr, hi)
        result[key] = value
        print('%s: %s' % (key, value))
        with open(OUT, 'w', encoding='utf-8') as fh:
            json.dump(result, fh, ensure_ascii=False, indent=1)

    print('записано:', OUT)


if __name__ == '__main__':
    main()
