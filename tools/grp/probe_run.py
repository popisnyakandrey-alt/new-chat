"""Прогон пакета проб из JSON-файла через слепой канал.

Формат файла:
    {"probes": [{"label": "...", "cond": "..."}, ...]}

Каждая проба уходит в поле УНП как `x'OR (<cond>)--`; истина — тело с
`//OK[`, ложь — исключение приложения. Кодировка тела выбирается флагом
`--encoding` (для кириллических литералов нужна cp1251).

    python3 tools/grp/probe_run.py data/grp/probe_name9.json --encoding cp1251
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agg import raw_condition  # noqa: E402


def run_one(item, encoding, timeout):
    cond = item['cond']
    payload = "x'OR (%s)--" % cond
    size = len(payload.encode(encoding))
    if size > 99:
        return {'label': item['label'], 'cond': cond, 'skip': 'длина %d Б' % size}
    try:
        ok, n, elapsed = raw_condition(cond, timeout=timeout, encoding=encoding)
    except Exception as exc:  # noqa: BLE001
        return {'label': item['label'], 'cond': cond, 'error': str(exc)[:120]}
    return {'label': item['label'], 'cond': cond, 'ok': ok, 'bytes': n,
            'elapsed': elapsed, 'size': size}


def main():
    path = sys.argv[1]
    encoding = 'utf-8'
    timeout = 180
    args = sys.argv[2:]
    for i, arg in enumerate(args):
        if arg == '--encoding':
            encoding = args[i + 1]
        if arg == '--timeout':
            timeout = int(args[i + 1])
    with open(path, encoding='utf-8') as fh:
        spec = json.load(fh)
    probes = spec['probes']
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(lambda p: run_one(p, encoding, timeout), probes))
    for res in results:
        if res.get('skip'):
            print('%-46s ПРОПУЩЕНО (%s)' % (res['label'][:46], res['skip']))
            continue
        if res.get('error'):
            print('%-46s ОШИБКА %s' % (res['label'][:46], res['error']))
            continue
        print('%-46s %-7s %4d B %6.2fs' % (res['label'][:46],
                                            'ИСТИНА' if res['ok'] else 'ложь',
                                            res['bytes'], res['elapsed']))
    out = spec.get('out')
    if out:
        with open(out, 'w', encoding='utf-8') as fh:
            json.dump({'encoding': encoding, 'results': results}, fh,
                      ensure_ascii=False, indent=1)
        print('сохранено: %s' % out)


if __name__ == '__main__':
    main()
