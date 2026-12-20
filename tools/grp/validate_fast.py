"""Проверка быстрого чтения ФИО: совпадает ли с уже собранными записями.

Быстрый путь (блок по регистру + поиск внутри блока) должен давать ровно те
же строки, что и полный поиск по байтам, но дешевле. Скрипт перечитывает
несколько уже собранных записей и сверяет результат с файлом выгрузки.

    python3 validate_fast.py 5
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rows  # noqa: E402
from rows import fast_extract_bytes  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PEOPLE = os.path.join(ROOT, 'data', 'grp', 'people.jsonl')


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    with open(PEOPLE, encoding='utf8') as fh:
        saved = [json.loads(line) for line in fh if line.strip()]
    sample = saved[:limit]

    ok = 0
    for item in sample:
        unp = item['unp']
        before = rows.STATS['requests']
        started = time.time()
        with ThreadPoolExecutor(max_workers=26) as pool:
            name = fast_extract_bytes('FULL_NAME', prefix="UNP='%s'" % unp, pool=pool)
        spent = rows.STATS['requests'] - before
        same = name == item['full_name']
        ok += 1 if same else 0
        print('%-10s запросов %3d  %.1fs  совпало=%-5s  %r' % (
            unp, spent, time.time() - started, same, name))
        if not same:
            print('    ожидалось: %r' % item['full_name'])
        sys.stdout.flush()

    print('совпало %d из %d' % (ok, len(sample)))


if __name__ == '__main__':
    main()
