"""Пакетные пробы по словарю и исходникам (F-14).

Каждая проба — один бит ответа: условие выполняется в базе, ответ
приложения различает истину и ложь. Условие не длиннее 93 символов
(лимит поля — 100 Б вместе с обёрткой `x'OR … --`).

Символ `%` фильтр приложения режет, поэтому вместо LIKE используется
INSTR: прежние пробы на `LIKE '%…%'` отбрасывались на входе и выглядели
как «совпадений нет».

    python3 probe_batch.py probs.json          — выполнить список проб
    python3 probe_batch.py probs.json out.json — то же, результат в файл
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import truth  # noqa: E402


def run_one(item):
    name, cond = item
    try:
        value = truth(cond, anchored=True)
    except Exception as exc:  # noqa: BLE001
        value = 'ошибка: %s' % str(exc)[:70]
    print('  %-46s -> %s' % (name, value), flush=True)
    return name, value


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    with open(sys.argv[1], encoding='utf-8') as fh:
        probs = json.load(fh)
    out_path = sys.argv[2] if len(sys.argv) > 2 else None
    workers = int(os.environ.get('PROBE_WORKERS', '6'))
    results = {}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for name, value in pool.map(run_one, probs):
            results[name] = value
    if out_path:
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump(results, fh, ensure_ascii=False, indent=1)
        print('записано: %s' % out_path)
    else:
        print(json.dumps(results, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
