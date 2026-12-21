"""Чтение даты обновления записи реестра.

Дата лежит в колонке таблицы, которую запрос приложения читает сам, но
ссылка на колонку внешней таблицы делает условие зависимым от строки:
оптимизатор уходит в полный просмотр 10,6 млн строк, и проба занимает
минуты. Поэтому дата берётся подзапросом — условие получается
независимым от строки, и запрос идёт по индексу за секунды.

Год, месяц и день сравниваются как строки: формат приводится TO_CHAR,
поэтому не нужно угадывать NLS-формат даты.

    python3 read_update_date.py 100682474
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from src_row import truth  # noqa: E402

inventory.GATE.rate = 400.0


def probe(cond):
    try:
        inventory.GATE.wait()
        return bool(truth(cond, attempts=1, timeout=25))
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError('проба не удалась: %s | %s' % (cond, str(exc)[:80]))


def first_match(inner, fmt, candidates):
    for value in candidates:
        cond = "TO_CHAR(%s,'%s') = '%s'" % (inner, fmt, value)
        if probe(cond):
            return value
    return None


def main():
    unp = sys.argv[1] if len(sys.argv) > 1 else '100682474'
    inner = "(SELECT UPDATE_DATE FROM REESTRFL_RN WHERE UNP='%s')" % unp
    print('предмет: UNP = %s' % unp, flush=True)

    year = first_match(inner, 'YYYY', ['2026', '2025', '2024', '2023', '2022'])
    if year is None:
        print('год не определён', flush=True)
        return
    print('год:', year, flush=True)

    month = first_match(inner, 'MM', ['%02d' % m for m in range(1, 13)])
    day = first_match(inner, 'DD', ['%02d' % d for d in range(1, 32)])
    print('UPDATE_DATE = %s-%s-%s' % (day, month, year), flush=True)


if __name__ == '__main__':
    main()
