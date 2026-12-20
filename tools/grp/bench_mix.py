"""Пропускная способность по реальной смеси проб выгрузки.

Раньше замер шёл на простых предикатах вида UNP='...' — для выгрузки это
не тот запрос: чтение ФИО бьёт по ASCII(SUBSTR(...)) и стоит дороже.
Скрипт меряет обе разновидности на разном числе параллельных соединений.

    python3 bench_mix.py 12,26,40,56 40
"""
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rows  # noqa: E402

KIND = {
    # предикат чтения ФИО: та же нагрузка, что и в выгрузке
    'char': "UNP='100682474' AND ASCII(SUBSTR(FULL_NAME,{pos},1)) BETWEEN 224 AND 255",
    # простой адресный предикат: как в предыдущем замере
    'addr': "UNP='100682474'",
}


def probe(kind, pos):
    cond = KIND[kind].format(pos=pos)
    t0 = time.perf_counter()
    try:
        rows.oracle(cond)
        return time.perf_counter() - t0, None
    except Exception as e:  # noqa: BLE001
        return time.perf_counter() - t0, type(e).__name__


def run(workers, count, kind):
    lat, errs = [], []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for elapsed, err in pool.map(lambda i: probe(kind, i % 25 + 1), range(count)):
            lat.append(elapsed)
            if err:
                errs.append(err)
    wall = time.time() - t0
    lat.sort()
    return {
        'rps': count / wall if wall else 0,
        'p50': statistics.median(lat),
        'p95': lat[min(len(lat) - 1, int(len(lat) * 0.95))],
        'errors': len(errs),
    }


def main():
    workers_list = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else [12, 26, 40]
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    print('%-8s %-6s %8s %8s %8s %6s' % (
        'потоков', 'тип', 'req/s', 'p50', 'p95', 'ошибок'))
    for workers in workers_list:
        for kind in ('char', 'addr'):
            res = run(workers, count, kind)
            print('%-8d %-6s %8.1f %8.2f %8.2f %6d' % (
                workers, kind, res['rps'], res['p50'], res['p95'], res['errors']))
            sys.stdout.flush()
            time.sleep(2)


if __name__ == '__main__':
    main()
