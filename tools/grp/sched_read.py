"""Чтение задания планировщика: имя, тип, действие, класс.

Задание одно, и его поля читаются посимвольно через скалярный адрес.
Значения сохраняются по мере чтения, поэтому прерывание не теряет
собранное.

    python3 sched_read.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dict_read import length, read  # noqa: E402

DATA = '/vercel/share/v0-project/data/grp'

FIELDS = [
    ('JOB_NAME', "(SELECT MIN(JOB_NAME) FROM USER_SCHEDULER_JOBS)"),
    ('JOB_TYPE', "(SELECT MIN(JOB_TYPE) FROM USER_SCHEDULER_JOBS)"),
    ('JOB_CLASS', "(SELECT MIN(JOB_CLASS) FROM USER_SCHEDULER_JOBS)"),
    ('JOB_ACTION', "(SELECT MIN(JOB_ACTION) FROM USER_SCHEDULER_JOBS)"),
]


def main():
    path = os.path.join(DATA, 'scheduler.json')
    out = {}
    if os.path.exists(path):
        try:
            out = json.load(open(path, encoding='utf-8'))
        except ValueError:
            out = {}
    for name, addr in FIELDS:
        if out.get(name):
            continue
        try:
            size = length(addr)
            value = read(addr, maxlen=min(size, 200))
            out[name] = value
            print('%-11s len=%-4s %s' % (name, size, value), flush=True)
        except Exception as exc:  # noqa: BLE001
            print('%-11s ошибка: %s' % (name, str(exc)[:70]), flush=True)
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
    print('записано: %s' % path)


if __name__ == '__main__':
    main()
