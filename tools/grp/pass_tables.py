"""Операторы и ключи МНС: значения VUSER, NKEY, VPUSRLIST.

Режим 'anchor' — условие склеивается с фильтром приложения по УНП, запрос
идёт по индексу (секунды). Режим 'or' даёт полный просмотр реестра и на
чтение значений не годится.

    python3 pass_tables.py
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_all as pa  # noqa: E402

ROOT = pa.ROOT
OUT = os.path.join(ROOT, 'data', 'grp', 'pass_tables.json')
LOG = os.path.join(ROOT, 'data', 'grp', 'pass_tables.log')


def log(msg):
    with open(LOG, 'a', encoding='utf-8') as fh:
        fh.write('%s  %s\n' % (time.strftime('%H:%M:%S'), msg))
    print(msg, flush=True)


READS = [
    ('mns04005_vuser', "(SELECT MIN(VUSER) FROM MNS04005)", 40),
    ('mns04001_vuser', "(SELECT MIN(VUSER) FROM MNS04001)", 40),
    ('tpu11010_nkey', "(SELECT MIN(NKEY) FROM TPU11010)", 40),
    ('t00003_vpusrlist', "(SELECT MIN(VPUSRLIST) FROM T__00003)", 80),
    ('export000087_id', "(SELECT MIN(ROWID) FROM EXPORT000087)", 40),
]


def main():
    budget = 600.0
    args = sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == '--budget' and i + 1 < len(args):
            budget = float(args[i + 1])
    pa.DEADLINE[0] = time.time() + budget
    doc = {}
    if os.path.exists(OUT):
        with open(OUT, encoding='utf-8') as fh:
            doc = json.load(fh)
    doc.setdefault('values', {})
    started = time.time()

    def one(item):
        key, expr, maxlen = item
        mode, form = pa.pick_mode(expr)
        if mode is None:
            return key, 'не помещается'
        try:
            with ThreadPoolExecutor(max_workers=6) as pool:
                return key, pa.read_value(expr, pool, mode, maxlen=maxlen)
        except Exception as exc:  # noqa: BLE001
            return key, 'ошибка: %s' % str(exc)[:70]

    with ThreadPoolExecutor(max_workers=2) as pool:
        for key, value in pool.map(one, READS):
            doc['values'][key] = value
            log('  %-20s → %r' % (key, value))
            with open(OUT, 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)

    doc['requests'] = pa.STATS['requests']
    doc['seconds'] = round(time.time() - started, 1)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    log('итого: запросов %d, %.1f s' % (doc['requests'], doc['seconds']))


if __name__ == '__main__':
    main()
