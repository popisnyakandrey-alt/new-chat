"""Разведка F-14: что приложение видит и что стоит в его исходниках.

Три вопроса:
  1. видна ли таблица деклараций внешнему запросу;
  2. какой текст лежит в USER_SOURCE (первая строка пакета);
  3. есть ли в исходниках упоминание таблиц поиска.
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventory import GATE, ascii_char_at, count_of, truth  # noqa: E402


def read(inner, maxlen=120, workers=16):
    """Строка из скалярного выражения: длина, затем символы параллельно."""
    length = count_of('LENGTH(%s)' % inner, 0, maxlen)
    if length >= maxlen:
        length = maxlen
    if length == 0:
        return ''

    def at(p):
        GATE.wait()
        return p, ascii_char_at(inner, p)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        chars = dict(pool.map(at, range(1, length + 1)))
    out = ''
    for p in range(1, length + 1):
        ch = chars.get(p)
        if ch is None:
            break
        out += ch
    return out


def visible(table):
    """Видна ли таблица внешнему запросу."""
    cond = '(SELECT 1 FROM %s WHERE ROWNUM=1) IS NOT NULL' % table
    try:
        return truth(cond)
    except ValueError as exc:
        print('  %-14s полезная нагрузка не влезает: %s' % (table, exc))
        return None


def mentions(text):
    """Есть ли текст в исходниках пакета."""
    cond = 'INSTR((SELECT TEXT FROM USER_SOURCE WHERE ROWNUM=1),%s) BETWEEN 1 AND 99999' % text
    try:
        return truth(cond)
    except ValueError as exc:
        print('  %-14s полезная нагрузка не влезает: %s' % (text, exc))
        return None


def main():
    print('== видимость таблиц ==')
    for table in ('DECLARATION', 'REESTRFL_RN', 'REESTRFL_RP', 'WNS04001'):
        print('  %-14s %s' % (table, visible(table)), flush=True)

    print('== первая строка исходника ==')
    inner = '(SELECT TEXT FROM USER_SOURCE WHERE ROWNUM=1)'
    head = read(inner, maxlen=160)
    print('  %r' % head[:160], flush=True)

    print('== упоминания в исходнике ==')
    for word in ("'REESTRFL_RN'", "'DECLARATION'", "'FULL_NAME'", "'UNP'"):
        print('  %-14s %s' % (word, mentions(word)), flush=True)


if __name__ == '__main__':
    main()
