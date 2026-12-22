"""Кому принадлежат чувствительные имена: колонки 'PWD'/'AUTH' и строки
исходников со словом «password».

Считает по словарям Oracle всеми 38 видимыми схемами. Форма условия
краткая: "(SELECT COUNT(*) FROM …)!=0" — иначе не помещается в 100 B.

    python3 pass_owner2.py
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_all as pa  # noqa: E402

ROOT = pa.ROOT
OUT = os.path.join(ROOT, 'data', 'grp', 'pass_owner2.json')
LOG = os.path.join(ROOT, 'data', 'grp', 'pass_owner2.log')


def log(msg):
    with open(LOG, 'a', encoding='utf-8') as fh:
        fh.write('%s  %s\n' % (time.strftime('%H:%M:%S'), msg))
    print(msg, flush=True)


PROBES = [
    ('колонка PASSWORD: ровно одна',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE INSTR(COLUMN_NAME,'ASSWORD')!=0) BETWEEN 1 AND 1"),
    ('колонка PASSWORD: есть',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE INSTR(COLUMN_NAME,'ASSWORD')!=0)!=0"),
    ('колонка PWD: ровно одна',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE INSTR(COLUMN_NAME,'PWD')!=0) BETWEEN 1 AND 1"),
    ('колонка PWD: две и больше',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE INSTR(COLUMN_NAME,'PWD')!=0) BETWEEN 2 AND 9"),
    ('колонка PWD у SYS',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE OWNER='SYS' AND INSTR(COLUMN_NAME,'PWD')!=0)!=0"),
    ('колонка PWD у схемы MNS',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE INSTR(OWNER,'MNS')!=0 AND INSTR(COLUMN_NAME,'PWD')!=0)!=0"),
    ('колонка AUTH у SYS',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE OWNER='SYS' AND INSTR(COLUMN_NAME,'AUTH')!=0)!=0"),
    ('колонка AUTH у схемы MNS',
     "(SELECT COUNT(*) FROM ALL_TAB_COLUMNS WHERE INSTR(OWNER,'MNS')!=0 AND INSTR(COLUMN_NAME,'AUTH')!=0)!=0"),
    ('исходники «assword»: один владелец',
     "(SELECT COUNT(DISTINCT OWNER) FROM ALL_SOURCE WHERE INSTR(TEXT,'assw')!=0) BETWEEN 1 AND 1"),
    ('исходники «assword»: SYS',
     "(SELECT COUNT(*) FROM ALL_SOURCE WHERE OWNER='SYS' AND INSTR(TEXT,'assw')!=0)!=0"),
    ('исходники «assword»: схема MNS',
     "(SELECT COUNT(*) FROM ALL_SOURCE WHERE INSTR(OWNER,'MNS')!=0 AND INSTR(TEXT,'assw')!=0)!=0"),
    ('исходники «assword»: схема API',
     "(SELECT COUNT(*) FROM ALL_SOURCE WHERE INSTR(OWNER,'API')!=0 AND INSTR(TEXT,'assw')!=0)!=0"),
    ('объект PASSWORD: один владелец',
     "(SELECT COUNT(DISTINCT OWNER) FROM ALL_SOURCE WHERE INSTR(NAME,'PASSWORD')!=0) BETWEEN 1 AND 1"),
    ('объект PASSWORD у SYS',
     "(SELECT COUNT(*) FROM ALL_SOURCE WHERE OWNER='SYS' AND INSTR(NAME,'PASSWORD')!=0)!=0"),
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
    doc.setdefault('probes', {})
    started = time.time()

    def one(item):
        label, cond = item
        if not pa.fits(cond, 'or'):
            return label, 'не помещается'
        try:
            return label, bool(pa.oracle(cond, mode='or'))
        except Exception as exc:  # noqa: BLE001
            return label, 'ошибка: %s' % str(exc)[:60]

    with ThreadPoolExecutor(max_workers=5) as pool:
        for label, value in pool.map(one, PROBES):
            doc['probes'][label] = value
            log('  %-34s → %s' % (label, value))
            with open(OUT, 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)

    doc['requests'] = pa.STATS['requests']
    doc['seconds'] = round(time.time() - started, 1)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    log('итого: запросов %d, %.1f s' % (doc['requests'], doc['seconds']))


if __name__ == '__main__':
    main()
