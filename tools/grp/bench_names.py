"""Замер стоимости проб для выгрузки имён колонок.

Канал один бит, поэтому важна не только точность, но и цена проб.
Замеряются четыре формы:

  dict-glob   — префиксный поиск по USER_TAB_COLS без имени таблицы
  dict-table  — точная проверка «есть ли колонка Y в таблице X»
  ddl-char    — посимвольное чтение DDL (ASCII(SUBSTR(...)))
  ddl-instr   — проверка вхождения подстроки в DDL (INSTR)

Каждая форма меряется одиночным запросом (задержка) и волной на
N потоках (темп). Якорь по строке реестра подставляется только там, где
условие в него помещается.

    python3 bench_names.py
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import truth  # noqa: E402

DATA = '/vercel/share/v0-project/data/grp'

CASES = [
    ('dict-glob', "EXISTS(SELECT 1 FROM USER_TAB_COLS WHERE INSTR(COLUMN_NAME,'ID')=1)"),
    ('dict-table', "EXISTS(SELECT 1 FROM USER_TAB_COLS WHERE TABLE_NAME='DECLARATION' AND COLUMN_NAME='UNP')"),
    ('ddl-char', "ASCII(SUBSTR((SELECT DBMS_METADATA.GET_DDL('TABLE','DECLARATION') FROM DUAL),120))=65"),
    ('ddl-instr', "INSTR((SELECT DBMS_METADATA.GET_DDL('TABLE','DECLARATION') FROM DUAL),'\"UNP\"')!=0"),
]


def timed(cond, anchored):
    t0 = time.time()
    val = truth(cond, anchored=anchored)
    return val, time.time() - t0


def main():
    report = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'cases': []}
    for name, cond in CASES:
        anchored = len("(%s) AND UNP='100682474'" % cond) + 7 <= 100
        t0 = time.time()
        val, dt = timed(cond, anchored)
        single = dt
        # темп: 16 проб параллельно
        n = 16
        t1 = time.time()
        with ThreadPoolExecutor(max_workers=16) as pool:
            list(pool.map(lambda _: timed(cond, anchored)[0], range(n)))
        span = time.time() - t1
        case = {
            'name': name,
            'cond': cond,
            'condBytes': len(cond),
            'payloadBytes': len(cond) + 7,
            'anchored': anchored,
            'value': val,
            'latencySec': round(single, 3),
            'threads': 16,
            'rps': round(n / span, 2),
            'spanSec': round(span, 3),
        }
        report['cases'].append(case)
        print('%-10s anchored=%-5s bytes=%3d  %-5s  latency=%5.2fs  rps(16)=%6.2f'
              % (name, anchored, len(cond) + 7, val, single, case['rps']), flush=True)
    with open(os.path.join(DATA, 'bench_names.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print('записано data/grp/bench_names.json')


if __name__ == '__main__':
    main()
