"""Пропускная способность канала F-14: сколько запросов в секунду держит сервис.

Замер идёт по двум видам предиката — «ложный» (строка не найдена, приложение
отвечает быстро) и «истинный» (одна строка найдена, приложение её мапит) —
потому что у выгрузки смешанный трафик, и реальная пропускная способность
определяется самой медленной частью.

    python3 bench.py 12,24,48,72 60
"""
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rows  # noqa: E402
from rpc import build_frame  # noqa: E402

FALSE_COND = "UNP='999999999'"
TRUE_COND = "UNP='100682474'"


def probe(kind):
    cond = TRUE_COND if kind == 'true' else FALSE_COND
    payload = "x'OR (%s)--" % cond
    t0 = time.perf_counter()
    try:
        st, data, el = rows.post(build_frame(rows.FIO, payload), timeout=60)
        text = data.decode('utf8', 'replace')
        ok = '//OK[' in text
        return time.perf_counter() - t0, ok, None
    except Exception as e:  # noqa: BLE001
        return time.perf_counter() - t0, None, type(e).__name__


def run(workers, count, kind):
    lat, ok, errs = [], 0, []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for elapsed, is_ok, err in pool.map(probe, [kind] * count):
            lat.append(elapsed)
            if err:
                errs.append(err)
            elif is_ok:
                ok += 1
    wall = time.time() - t0
    lat.sort()
    return {
        'rps': count / wall if wall else 0,
        'p50': statistics.median(lat),
        'p95': lat[min(len(lat) - 1, int(len(lat) * 0.95))],
        'ok': ok,
        'errors': len(errs),
        'err_kinds': sorted(set(errs)),
    }


def main():
    workers_list = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else [12, 24, 48]
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    print('%-8s %-6s %8s %8s %8s %6s %6s' % (
        'потоков', 'тип', 'req/s', 'p50', 'p95', 'ok', 'ошибок'))
    for workers in workers_list:
        for kind in ('false', 'true'):
            res = run(workers, count, kind)
            print('%-8d %-6s %8.1f %8.2f %8.2f %6d %6d %s' % (
                workers, kind, res['rps'], res['p50'], res['p95'], res['ok'],
                res['errors'], ','.join(res['err_kinds'])))
            sys.stdout.flush()
            time.sleep(2)


if __name__ == '__main__':
    main()
