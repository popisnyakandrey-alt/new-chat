"""Вторая партия кандидатов по колонкам REESTRFL_RN + проверка области
видимости таблицы деклараций для внешнего запроса.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventory import GATE, truth  # noqa: E402

TABLE = 'REESTRFL_RN'

CANDIDATES = [
    'ADRESS', 'ADRES', 'UL', 'ULITSA', 'DOM', 'KVART', 'INDEX_ADR',
    'DATE_R', 'DATE_REG', 'R_DATE', 'DATE_B', 'DATE_BIRTH', 'BIRTH_DAY',
    'GROUP_ED', 'R_TYPE', 'R_ED', 'POD_GROUP', 'P_TYPE', 'F_TYPE', 'P_NAME',
    'TIP', 'TIP_P', 'KAT', 'KATEGORIYA', 'POL', 'GRAJD', 'NAS_P',
    'SUM_PREDOS', 'SUM_FACTOS', 'SUM_NALOG', 'SUM_AKT', 'SUM_ACT', 'SUM_PROFIT',
    'SUM_DOHOД', 'AKT', 'PDO', 'PF', 'NALOG', 'DOHOD', 'PRIBYL',
    'REC_ID', 'ROWID', 'GUID', 'UUID', 'VER', 'VERSION', 'DATE_INS',
    'DATE_UPD', 'INS_DATE', 'UPD_DATE', 'IS_DEL', 'DEL_FLAG', 'ORDER_NUM',
    'NUM', 'NR', 'N', 'CODE', 'KOD', 'NAME', 'FIO_F', 'FIO_L', 'FIO_M',
    'STATE_NAME', 'TYPE_NAME', 'GROUP_NAME', 'CATEGORY_NAME', 'R_ED_NAME',
    'POD_GROUP_NAME', 'P_GROUP', 'ED', 'ED_NAME', 'TIP_NAME',
    'ACT_TYPE', 'ACT_NUM', 'ACT_DATE', 'ACT_SUM', 'PERIOD_FROM', 'PERIOD_TO',
    'SUM_TAX_YEAR', 'INCOME_YEAR', 'PROFIT_YEAR', 'SUM_YEAR', 'SUM_YEARS',
    'REVENUE_YEAR', 'NAROD', 'RESIDENT', 'IS_RESIDENT', 'CITIZEN',
    'PLACE_BIRTH', 'PLACE_LIVE', 'ADDR_LIVE', 'ADDR_REG', 'PHONE_MOBILE',
    'PHONE_HOME', 'OKVED_CODE', 'OKVED_NAME', 'INN', 'SNILS', 'PENSION',
    'BENEFIT', 'ACTIVE', 'ARCHIVE', 'DATE_CREATE', 'CREATED', 'MODIFIED',
    'DATE_UPDATE', 'ORG_INN', 'ORG_NAME', 'POSITION', 'DOLZHNOST',
    'CATEGORY_PERSON', 'PERSON_TYPE', 'LIFE_STATUS', 'STATE_ACT', 'ACT_STATE',
    'STATUS_ACT', 'SUM_INTEREST', 'SUM_FINE', 'SUM_PENALTY', 'COUNT_ACT',
    'LAST_ACT', 'YEAR_ACT', 'N_YEAR', 'SUM_YEAR_ACT', 'FACT_SUM', 'PRED_SUM',
    'SUM_FACT_', 'SUM_PRED_', 'NP",', 'NP', 'NPP', 'NM',
]


def exists(column):
    cond = ('REESTRFL_RN.%s IS NULL OR REESTRFL_RN.%s IS NOT NULL'
            % (column, column))
    try:
        GATE.wait()
        return truth(cond)
    except ValueError:
        return None


def main():
    with ThreadPoolExecutor(max_workers=24) as pool:
        found = {col: ok for col, ok in
                 zip(CANDIDATES, pool.map(exists, CANDIDATES))}
    hits = [col for col, ok in found.items() if ok]
    print('найдено колонок: %d из %d' % (len(hits), len(CANDIDATES)))
    print(json.dumps(hits, ensure_ascii=False))

    print('область видимости деклараций:')
    for label, cond in [
        ('всего строк в DECLARATION 12147',
         '(SELECT COUNT(*) FROM DECLARATION) BETWEEN 12147 AND 12147'),
        ('строк по этому УНП = 0',
         "(SELECT COUNT(*) FROM DECLARATION WHERE UNP='100682474') BETWEEN 0 AND 0"),
        ('строк по этому УНП > 0',
         "(SELECT COUNT(*) FROM DECLARATION WHERE UNP='100682474') BETWEEN 1 AND 999999"),
        ('максимальный УНП в DECLARATION',
         "(SELECT MAX(UNP) FROM DECLARATION) IS NOT NULL"),
    ]:
        print('  %-38s %s' % (label, truth(cond)), flush=True)

    out = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                       '..', '..', 'data', 'grp',
                                       'search_columns2.json'))
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump({'table': TABLE, 'found': hits,
                   'probed': len(CANDIDATES)}, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
