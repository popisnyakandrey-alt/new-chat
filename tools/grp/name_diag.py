"""Диагностика поиска по ФИО: почему `INSTR(RAWTOHEX(FULL_NAME),'<hex>')` ложь.

Пробы идут по заведомо известной строке реестра (УНП 100682474,
«Лесковская Тамара Афанасьевна»), поэтому «ложь» означает несовпадение
условия, а не отсутствие данных.

    python3 tools/grp/name_diag.py
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from agg import raw_condition  # noqa: E402

UNP = '100682474'
FIO = 'Лесковская Тамара Афанасьевна'
FIO_UTF8 = FIO.encode('utf-8')
FIO_CP = FIO.encode('cp1251')
LEN = len(FIO)

CASES = [
    ('длина ФИО (символы)', 'LENGTH(FULL_NAME)=%d' % LEN, 'utf-8'),
    ('длина ФИО (символы), cp1251', 'LENGTH(FULL_NAME)=%d' % LEN, 'cp1251'),
    ('RAWTOHEX, 2 байта на символ', 'LENGTH(RAWTOHEX(FULL_NAME))=%d' % (LEN * 2), 'utf-8'),
    ('RAWTOHEX, 1 байт на символ', 'LENGTH(RAWTOHEX(FULL_NAME))=%d' % LEN, 'utf-8'),
    ('RAWTOHEX UTF-8', 'LENGTH(RAWTOHEX(FULL_NAME))=%d' % (LEN * 3), 'utf-8'),
    ('INSTR по ФИО, литерал cp1251', "INSTR(FULL_NAME,'Лесковская')", 'cp1251'),
    ('INSTR по ФИО, литерал UTF-8', "INSTR(FULL_NAME,'Лесковская')", 'utf-8'),
    ('INSTR по hex cp1251', "INSTR(RAWTOHEX(FULL_NAME),'%s')"
     % FIO_CP.hex().upper(), 'utf-8'),
    ('INSTR по hex UTF-8', "INSTR(RAWTOHEX(FULL_NAME),'%s')"
     % FIO_UTF8.hex().upper(), 'utf-8'),
    ('ASCII первого символа', "ASCII(SUBSTR(FULL_NAME,1))=108", 'utf-8'),
    ('ASCII первого символа (cp)', "ASCII(SUBSTR(FULL_NAME,1))=205", 'utf-8'),
]


def main():
    t0 = time.time()
    for label, cond, encoding in CASES:
        body = "%s'AND (%s)--" % (UNP, cond)
        if len(body.encode(encoding)) > 99:
            print('%-34s — условие не влезает (%d B)' % (label, len(body.encode(encoding))))
            continue
        try:
            ok, n, elapsed = raw_condition(cond, fio=FIO, timeout=90, encoding=encoding)
        except Exception as exc:  # noqa: BLE001
            print('%-34s — ошибка %s' % (label, exc))
            continue
        print('%-34s — %s (%d B, %.1f с)'
              % (label, 'ИСТИНА' if ok else 'ложь', n, elapsed), flush=True)
    print('всего %.0f с' % (time.time() - t0))


if __name__ == '__main__':
    main()
