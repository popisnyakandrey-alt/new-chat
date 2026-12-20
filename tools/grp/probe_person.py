"""Разведка: что читается по конкретному физлицу (Ф-14)."""
import sys, time
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import truth, count_of, GATE

TESTS = [
    ('таблиц в схеме', "(SELECT COUNT(*) FROM USER_TABLES) BETWEEN 60 AND 70"),
    ('минимальное имя таблицы', "(SELECT MIN(TABLE_NAME) FROM USER_TABLES)='DBEXPERT_PLAN1'"),
    ('ROWNUM=1 в подзапросе', "(SELECT COUNT(*) FROM (SELECT 1 FROM USER_TABLES WHERE ROWNUM=1)) BETWEEN 1 AND 1"),
    ('ROWNUM=2 в подзапросе', "(SELECT COUNT(*) FROM (SELECT 1 FROM USER_TABLES WHERE ROWNUM=2)) BETWEEN 1 AND 1"),
    ('колонка ADDRESS в схеме', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='ADDRESS') BETWEEN 0 AND 5"),
    ('колонка ADDR в схеме', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='ADDR') BETWEEN 0 AND 5"),
    ('колонки с ADR', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME LIKE 'ADR%') BETWEEN 0 AND 99"),
    ('колонки с CITY', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME LIKE 'CITY%') BETWEEN 0 AND 99"),
    ('колонки с INDEX', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME LIKE 'INDEX%') BETWEEN 0 AND 99"),
    ('колонки с REGION', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME LIKE 'REGION%') BETWEEN 0 AND 99"),
    ('колонки UNP', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='UNP') BETWEEN 0 AND 30"),
    ('строки реестра физлиц', "(SELECT COUNT(*) FROM REESTRFL_RN) BETWEEN 10000000 AND 11000000"),
]

for label, cond in TESTS:
    try:
        t0 = time.time()
        ok = truth(cond)
        print('%-34s %-6s %5.2fs  %s' % (label, ok, time.time() - t0, cond[:70]))
    except Exception as exc:
        print('%-34s ОШИБКА %s' % (label, exc))
