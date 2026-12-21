"""Диагностика подзапросов: что именно ломается в форме «100682474'AND(…)--».

Контрольные пробы на REESTRFL_RN (одна строка) показывают, работает ли форма
вообще; параллельно проверяется, понимает ли база кириллицу в литералах
(приложение декодирует полезную нагрузку как UTF-8 и переводит её в кодировку
базы) — от этого зависит поиск по ФИО и по паспорту.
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

    probes = [
        ('кириллица в литерале (внешняя строка)', "INSTR(FULL_NAME,'Лесковская')!=0"),
        ('контроль: одна строка REESTRFL_RN',
         "LENGTH((SELECT UNP FROM REESTRFL_RN WHERE UNP='100682474'))BETWEEN 1 AND 20"),
        ('контроль: PASP из REESTRFL_RN',
         "LENGTH((SELECT PASP FROM REESTRFL_RN WHERE UNP='100682474'))BETWEEN 1 AND 20"),
        ('контроль: COUNT по REESTRFL_RN',
         "(SELECT COUNT(*) FROM REESTRFL_RN WHERE UNP='100682474')BETWEEN 1 AND 9"),
        ('TNS04001: COUNT по CLN',
         "(SELECT COUNT(*) FROM TNS04001 WHERE %s)BETWEEN 1 AND 4096" % KEY),
        ('TNS04001: EXISTS по CLN', "EXISTS(SELECT 1 FROM TNS04001 WHERE %s)" % KEY),
        ('DECLARATION: по ФИО', "EXISTS(SELECT 1 FROM DECLARATION WHERE INSTR(FIO,'Лесковская')!=0)"),
        ('DECLARATION: UNP числом', "EXISTS(SELECT 1 FROM DECLARATION WHERE UNP=100682474)"),
        ('DECLARATION: сколько строк всего',
         "(SELECT COUNT(*) FROM DECLARATION)BETWEEN 1 AND 99999"),
        ('TNS04001: паспорт в VPASSINF',
         "EXISTS(SELECT 1 FROM TNS04001 WHERE INSTR(VPASSINF,'MC0902552')!=0)"),
        ('TNS04004: паспорт в VPASP',
         "EXISTS(SELECT 1 FROM TNS04004 WHERE INSTR(VPASP,'MC0902552')!=0)"),
        ('TNS04001: CLN+паспорт',
         "EXISTS(SELECT 1 FROM TNS04001 WHERE %s AND INSTR(VPASSINF,'MC0902552')!=0)" % KEY),
    ]
    for label, cond in probes:
        try:
            ok = pf.oracle(cond)
        except Exception as exc:
            ok = 'ошибка %s' % str(exc)[:50]
        pf.log('%-40s %s' % (label, ok))
    pf.log('запросов: %d  время: %.1f s' % (pf.STATS['requests'], time.time() - started))


if __name__ == '__main__':
    main()
