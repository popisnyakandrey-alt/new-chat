"""Поиск колонки идентификационного номера по метаданным, а не по имени.

Каталог USER_TAB_COLUMNS отдаёт DATA_TYPE/DATA_LENGTH, поэтому признак
«текстовое поле длиной 14» ищется напрямую:

  * сколько в схеме приложения колонок длиной 14;
  * есть ли такая колонка в REESTRFL_RN (таблица реестра, 7 колонок);
  * какие длины вообще есть у колонок REESTRFL_RN;
  * имя кандидата — по минимальному символу на каждой позиции
    (если колонка длиной 14 в схеме одна, это её имя целиком).

    python3 ident_columns.py         → data/grp/ident_columns.json
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame_v, request, decode  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'grp', 'ident_columns.json')
FIO = 'Тест Тест Тест'


def truth(cond, channel='unp'):
    if channel == 'ident':
        frame = build_frame_v(ident="x'OR " + cond + "--", fio=FIO, mode=12, doctype=12)
    else:
        frame = build_frame_v(ident='', fio=FIO, unp="x'OR " + cond + "--", mode=10, doctype=12)
    st, data, _ = request(frame)
    return '//OK[' in decode(data)


def exact_count(cond_prefix, hi=4000):
    """Точное значение счётчика: условие вида PREFIX BETWEEN lo AND hi."""
    lo = 0
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if truth('%s BETWEEN %d AND %d' % (cond_prefix, mid, mid)):
            lo = mid
        else:
            hi = mid - 1
    return lo


def main():
    result = {}

    def count_job(key, prefix, hi=4000):
        return key, exact_count(prefix, hi)

    jobs = [
        ('columns_len14', '(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE DATA_LENGTH=14)'),
        ('columns_len14_varchar', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE DATA_TYPE='VARCHAR2' AND DATA_LENGTH=14)"),
        ('registry_columns', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='REESTRFL_RN')"),
        ('registry_len14', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='REESTRFL_RN' AND DATA_LENGTH=14)"),
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        for key, value in pool.map(lambda j: count_job(*j), jobs):
            result[key] = value
            print('%-22s %s' % (key, value), flush=True)

    lengths = {}
    for length in range(4, 41):
        cond = ("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='REESTRFL_RN' "
                "AND DATA_LENGTH=%d)!=0" % length)
        lengths[str(length)] = truth(cond)
    result['registry_lengths'] = lengths
    present = [k for k, v in lengths.items() if v]
    print('длины REESTRFL_RN:', present, flush=True)

    # Минимальный символ на каждой позиции среди колонок длиной 14.
    fingerprint = {}
    for pos in range(1, 17):
        cond = ("(SELECT MIN(SUBSTR(COLUMN_NAME,%d,1)) FROM USER_TAB_COLUMNS "
                "WHERE DATA_LENGTH=14)" % pos)
        best = None
        for guess in '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ_':
            if truth("%s='%s'" % (cond, guess)):
                best = guess
                break
        fingerprint[str(pos)] = best
    result['fingerprint_len14'] = fingerprint
    print('отпечаток:', ''.join(v or '?' for v in fingerprint.values()), flush=True)

    data = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'result': result,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print('\nсохранено: %s' % OUT)


if __name__ == '__main__':
    main()
