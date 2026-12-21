"""Дешёвые способы адресовать одну строку декларации субъекта.

Скалярный подзапрос по CLN падает: строк много (ORA-01427), а агрегаты по
всем строкам не укладываются в таймаут приложения. Значит нужен ключ,
который адресует ровно одну строку и помещается в 100 B:

  * корреляция с внешней строкой без литерала: `VPASSINF=PASP` — PASP есть
    только во внешней таблице, поэтому имя разрешается однозначно;
  * год декларации: `NOP=YYYY` в дополнение к CLN.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_full as pf  # noqa: E402

KEY = "CLN='4270138B022PB8'"


def main():
    started = time.time()
    pf.DEADLINE[0] = started + 170
    open(pf.LOGPATH, 'w').close()

    def run(label, cond):
        try:
            ok = pf.oracle(cond)
        except Exception as exc:
            ok = 'ошибка %s' % str(exc)[:40]
        pf.log('%-46s %s' % (label, ok))
        return ok

    run('внешняя строка: PASP', 'PASP IS NOT NULL')
    run('внешняя строка: длина PASP', 'LENGTH(PASP)BETWEEN 1 AND 20')
    run('корреляция VPASSINF=PASP (TNS04001)',
        'EXISTS(SELECT 1 FROM TNS04001 WHERE VPASSINF=PASP)')
    run('корреляция VPASP=PASP (TNS04004)',
        'EXISTS(SELECT 1 FROM TNS04004 WHERE VPASP=PASP)')
    run('паспорт литералом (TNS04001)',
        "EXISTS(SELECT 1 FROM TNS04001 WHERE VPASSINF='MC0902552')")
    run('паспорт литералом (TNS04004)',
        "EXISTS(SELECT 1 FROM TNS04004 WHERE VPASP='MC0902552')")
    for year in range(2010, 2022):
        run('NOP=%d' % year, 'EXISTS(SELECT 1 FROM TNS04001 WHERE NOP=%d)' % year)
    for year in range(2010, 2022):
        run('CLN + NOP=%d' % year,
            'EXISTS(SELECT 1 FROM TNS04001 WHERE %s AND NOP=%d)' % (KEY, year))
    pf.log('запросов: %d  время: %.1f s' % (pf.STATS['requests'], time.time() - started))


if __name__ == '__main__':
    main()
