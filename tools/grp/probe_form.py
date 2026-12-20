"""Диагностика формы условия: EXISTS против COUNT, TABLE_ID против TABLE_NAME."""
import sys
sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import truth, fits

CASES = [
    ("COUNT без фильтра", "(SELECT COUNT(*) FROM USER_TAB_COLUMNS) BETWEEN 1 AND 99999"),
    ("COUNT по имени колонки", "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='UNP') BETWEEN 1 AND 99"),
    ("COUNT по TABLE_ID", "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_ID=95870) BETWEEN 1 AND 99"),
    ("COUNT по TABLE_NAME", "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='REESTRFL_RN') BETWEEN 1 AND 99"),
    ("EXISTS по TABLE_ID+колонка", "EXISTS(SELECT 1 FROM USER_TAB_COLUMNS WHERE TABLE_ID=95870 AND COLUMN_NAME='UNP')"),
    ("EXISTS по TABLE_NAME+колонка", "EXISTS(SELECT 1 FROM USER_TAB_COLUMNS WHERE TABLE_NAME='REESTRFL_RN' AND COLUMN_NAME='UNP')"),
    ("EXISTS без COUNT", "EXISTS(SELECT 1 FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='UNP')"),
    ("COUNT по TABLE_ID+колонка", "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_ID=95870 AND COLUMN_NAME='UNP') BETWEEN 1 AND 99"),
    ("OBJECT_ID таблицы", "(SELECT OBJECT_ID FROM USER_OBJECTS WHERE OBJECT_NAME='REESTRFL_RN') BETWEEN 95870 AND 95870"),
    ("TABLE_ID из USER_TABLES", "(SELECT TABLE_ID FROM USER_TABLES WHERE TABLE_NAME='REESTRFL_RN') BETWEEN 95870 AND 95870"),
    ("колонки реестра по TABLE_ID", "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_ID=95870) BETWEEN 7 AND 7"),
]

for label, cond in CASES:
    ok = fits(cond)
    if not ok:
        print('%-32s НЕ ПОМЕЩАЕТСЯ (%d B)' % (label, len("x'OR " + cond + "--")))
        continue
    try:
        res = truth(cond)
    except Exception as exc:
        res = 'ошибка: %s' % exc
    print('%-32s %s' % (label, res))
