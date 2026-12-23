"""Проверка отзывчивости канала: реестровые пробы против тяжёлых подзапросов TNS04001."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agg  # noqa: E402

CASES = [
    ('канал (1=1)', '(1=1)'),
    ('реестр: длина ФИО', 'LENGTH(FULL_NAME)BETWEEN 1 AND 60'),
    ('TNS04001: MIN(VNAIMP)',
     'LENGTH((SELECT MIN(VNAIMP) FROM TNS04001 WHERE CUNPF=UNP))BETWEEN 1 AND 999'),
]


def main():
    timeout = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    for label, cond in CASES:
        started = time.time()
        try:
            ok = agg.probe(cond, timeout=timeout)
        except Exception as exc:
            ok = 'таймаут/ошибка: %s' % type(exc).__name__
        print('%-24s %s (%.0f с)' % (label, ok, time.time() - started), flush=True)


if __name__ == '__main__':
    main()
