"""Пропускная способность сервиса: устойчивый темп на разном числе соединений.

Прежний замер брал по 40 запросов на конфигурацию, и в каждом потоке первый
запрос платит за рукопожатие TLS — медиана задержки и темп измеряли не
сервис, а стоимость рукопожатий. Здесь соединение одно на поток и держится
между запросами, а первые запросы потока не считаются.

    python3 bench_capacity.py 32,64,128,256 60
"""
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rows  # noqa: E402

# Тот же предикат, что и в выгрузке: адресный поиск по УНП.
COND = "UNP='100870774'"
WARMUP = 3


def probe(i):
    t0 = time.perf_counter()
    try:
        rows.oracle(COND)
        return time.perf_counter() - t0, None
    except Exception as e:  # noqa: BLE001
        return time.perf_counter() - t0, type(e).__name__


def run(workers, count):
    lat, errs = [], []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i, (elapsed, err) in enumerate(pool.map(probe, range(count))):
            if i < workers * WARMUP:
                continue  # рукопожатие и первые ответы — не измеряем
            lat.append(elapsed)
            if err:
                errs.append(err)
    wall = time.time() - t0
    lat.sort()
    return {
        'rps': len(lat) / wall if wall else 0,
        'p50': statistics.median(lat) if lat else 0,
        'p95': lat[min(len(lat) - 1, int(len(lat) * 0.95))] if lat else 0,
        'errors': len(errs),
    }


def main():
    workers_list = [int(x) for x in sys.argv[1].split(',')] if len(sys.argv) > 1 else [32, 64, 128, 256]
    per_worker = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    print('%-8s %8s %8s %8s %8s' % ('потоков', 'замеров', 'req/s', 'p50', 'ошибок'))
    for workers in workers_list:
        res = run(workers, workers * per_worker)
        print('%-8d %8d %8.1f %8.3f %8d' % (
            workers, workers * per_worker, res['rps'], res['p50'], res['errors']))
        sys.stdout.flush()
        time.sleep(3)


if __name__ == '__main__':
    main()
