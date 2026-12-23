"""Сколько стоит каждая форма пробы по USER_SOURCE (F-14).

Чтение имени функции прикладной схемы упирается в стоимость выражения: если
MIN(NAME) по строкам с INSTR(TEXT,...) стоит секунды, то посимвольное чтение
(десятки проб на позицию) растягивается на часы. Замеряем разные формы
условия и выбираем дешёвую.

Параллелизм держим маленьким (2–3 потока): при десятках одновременных
обращений сервис начинает отдавать таймауты вместо ответов.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pass_pipeline as pp       # noqa: E402
import person_all as pa          # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, 'data', 'grp', 'probe_cost.json')

MARK = 'UTL_FILE'
COND_BASE = ("(SELECT MIN(NAME) FROM USER_SOURCE WHERE TYPE='FUNCTION'"
             " AND INSTR(TEXT,'%s')!=0)" % MARK)

SHAPES = [
    ('EXISTS + INSTR + TYPE',
     "EXISTS(SELECT 1 FROM USER_SOURCE WHERE TYPE='FUNCTION'"
     " AND INSTR(TEXT,'%s')!=0)" % MARK),
    ('EXISTS + INSTR без TYPE',
     "EXISTS(SELECT 1 FROM USER_SOURCE WHERE INSTR(TEXT,'%s')!=0)" % MARK),
    ('MIN(NAME) — агрегат',
     '%s IS NOT NULL' % COND_BASE),
    ('MIN(NAME) — первый символ равенством',
     'ASCII(SUBSTR(%s,1))=65' % COND_BASE),
    ('MIN(NAME) — первый символ диапазоном',
     'ASCII(SUBSTR(%s,1))BETWEEN 65 AND 90' % COND_BASE),
    ('MIN(LINE) — агрегат',
     "(SELECT MIN(LINE) FROM USER_SOURCE WHERE TYPE='FUNCTION'"
     " AND INSTR(TEXT,'%s')!=0) IS NOT NULL" % MARK),
    ('счётчик объектов схемы',
     "EXISTS(SELECT 1 FROM USER_OBJECTS WHERE OBJECT_TYPE='FUNCTION')"),
    ('счётчик функций по словарю',
     "EXISTS(SELECT 1 FROM USER_ARGUMENTS WHERE POSITION=0)"),
]


def main():
    pp.patch_timeout()
    results = []
    for title, cond in SHAPES:
        size = len(cond.encode('utf-8')) + pp.OVERHEAD['or']
        row = {'probe': title, 'bytes': size, 'seconds': [], 'result': None}
        for _ in range(3):
            t0 = time.time()
            try:
                value = pa.oracle(cond, mode='or')
            except Exception as exc:  # noqa: BLE001
                value = 'ошибка: %s' % type(exc).__name__
            row['seconds'].append(round(time.time() - t0, 2))
            row['result'] = value
        row['median'] = sorted(row['seconds'])[1]
        results.append(row)
        print('%-42s %3d B  %s  %s' % (title, size, row['seconds'], row['result']),
              flush=True)

    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump({'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                   'note': ('Стоимость формы пробы по USER_SOURCE: LONG-колонка '
                            'делает агрегат дорогим, EXISTS — дешёвым.'),
                   'probes': results}, fh, ensure_ascii=False, indent=1)
    print('записано: %s' % OUT)


if __name__ == '__main__':
    main()
