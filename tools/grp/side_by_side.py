"""Где лежит ФИО: в столбце REESTRFL_RN.FULL_NAME или в другом источнике карточки.

Читаем одни и те же позиции в двух формах и сравниваем байты:
  scope — видимые столбцы запроса приложения (как их видит сам запрос);
  table — прямой столбец REESTRFL_RN.FULL_NAME для той же строки по УНП.

Запуск:
    python3 tools/grp/side_by_side.py
"""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agg import raw_condition  # noqa: E402

UNP = '100870774'
POSITIONS = 10

SCOPE = ("UNP='%s' AND ASCII(SUBSTR(FULL_NAME,{pos},1)) BETWEEN {lo} AND {hi}" % UNP)
# Прямая ссылка на таблицу: условие в 99 байт не помещается с EXISTS и
# 9-значным УНП, поэтому строка выбирается по ROWNUM=1 — это первая строка
# таблицы, а не конкретный субъект.
TABLE = ("ASCII(SUBSTR((SELECT FULL_NAME FROM REESTRFL_RN WHERE ROWNUM=1),{pos},1)) "
         "BETWEEN {lo} AND {hi}")


def decode(codes):
    out = ''
    for c in codes:
        if c == 32:
            out += ' '
        elif 192 <= c <= 223:
            out += chr(c - 32 + 1040)
        elif 224 <= c <= 255:
            out += chr(c - 32 + 1072)
        elif c == 168:
            out += 'Ё'
        elif c == 184:
            out += 'ё'
        else:
            out += '?'
    return out


def read_position(template, pos):
    lo, hi = 1, 255
    if not raw_condition(template.format(pos=pos, lo=1, hi=255))[0]:
        return None
    while lo < hi:
        mid = (lo + hi + 1) // 2
        ok, n, elapsed = raw_condition(template.format(pos=pos, lo=mid, hi=255))
        if ok:
            lo = mid
        else:
            hi = mid - 1
    return lo


def read_all(template, positions=POSITIONS, workers=8):
    with ThreadPoolExecutor(max_workers=workers) as pool:
        codes = list(pool.map(lambda p: read_position(template, p), range(1, positions + 1)))
    return codes


def main():
    print('== область видимости запроса (УНП %s) ==' % UNP)
    codes = read_all(SCOPE)
    print('  коды:', codes)
    print('  текст:', decode(codes))

    print()
    print('== столбец REESTRFL_RN.FULL_NAME (та же строка по УНП) ==')
    codes = read_all(TABLE)
    print('  коды:', codes)
    print('  текст:', decode(codes))

    print()
    print('== длина значения ==')
    for label, tpl in (('scope', "LENGTH(FULL_NAME) BETWEEN {lo} AND {hi}"),
                       ('table', "EXISTS(SELECT 1 FROM REESTRFL_RN WHERE UNP='%s' AND "
                                 "LENGTH(FULL_NAME) BETWEEN {lo} AND {hi})" % UNP)):
        lo, hi = 1, 64
        while lo < hi:
            mid = (lo + hi + 1) // 2
            ok, n, elapsed = raw_condition(tpl.format(lo=lo, hi=mid))
            if ok:
                lo = mid
            else:
                hi = mid - 1
        print('  %s: %d' % (label, lo))


if __name__ == '__main__':
    main()
