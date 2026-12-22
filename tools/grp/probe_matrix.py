"""Пакетная матрица проб слепого канала F-14 (Oracle, ЕГРЗ).

Каждая проба — один запрос к приложению; истина определяется по телу ответа
(107 B = условие выполнено, 153 B = ложь).  Пробы идут параллельно, результаты
печатаются компактной таблицей и сохраняются в JSON для отчёта.

    python3 tools/grp/probe_matrix.py <файл-проб.json> [--encoding cp1251]
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agg import raw_condition  # noqa: E402

# Обёртка канала: x'OR (<условие>)--  — 11 байт служебных, поле УНП ≤ 99 байт.
OVERHEAD = len(b"x'OR ()--")


def probe_one(item, encoding):
    label, cond = item['label'], item['cond']
    size = len(cond.encode(encoding))
    if size + OVERHEAD > 99:
        return {'label': label, 'cond': cond, 'error': 'условие %d байт' % size,
                'bytes': 0, 'ok': None, 'elapsed': 0.0}
    try:
        ok, n, elapsed = raw_condition(cond, encoding=encoding)
    except Exception as exc:  # noqa: BLE001 — сеть/таймаут не должны ронять пакет
        return {'label': label, 'cond': cond, 'error': str(exc)[:120],
                'bytes': 0, 'ok': None, 'elapsed': 0.0}
    return {'label': label, 'cond': cond, 'ok': ok, 'bytes': n,
            'elapsed': round(elapsed, 2)}


def run(probes, encoding='utf-8', workers=8):
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(lambda p: probe_one(p, encoding), probes))
    for res in results:
        if res.get('error'):
            verdict = 'ОШИБКА: %s' % res['error']
        else:
            verdict = 'ИСТИНА' if res['ok'] else 'ложь'
        print('%-46s %-8s %5d B %6.2fs  %s'
              % (res['label'][:46], verdict, res['bytes'], res['elapsed'],
                 res['cond'][:70]))
    print('итого: %d проб, %.1f с' % (len(results), time.time() - t0))
    return results


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    with open(sys.argv[1]) as fh:
        payload = json.load(fh)
    encoding = 'utf-8'
    if '--encoding' in sys.argv:
        encoding = sys.argv[sys.argv.index('--encoding') + 1]
    probes = payload['probes'] if isinstance(payload, dict) else payload
    results = run(probes, encoding)
    out = payload.get('out') if isinstance(payload, dict) else None
    if out:
        with open(out, 'w') as fh:
            json.dump({'encoding': encoding, 'results': results}, fh,
                      ensure_ascii=False, indent=1)
        print('сохранено: %s' % out)


if __name__ == '__main__':
    main()
