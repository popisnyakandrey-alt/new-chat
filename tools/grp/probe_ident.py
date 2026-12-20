"""Поиск колонки идентификационного номера: кандидаты по трём признакам.

Три независимые проверки на каждое имя:
  1) словарь схемы   — есть ли колонка с таким именем в приложении;
  2) область видимости — ссылается ли внешний запрос на это имя;
  3) таблица реестра  — есть ли такая колонка в REESTRFL_RN.

    python3 probe_ident.py            → data/grp/ident_probe.json
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cporacle import truth  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'grp', 'ident_probe.json')

CANDIDATES = """
IDENTNO IDENT_NO IDENTNUM IDENT_NUM IDENTNUMBER IDENT_NUMBER
IDNO ID_NO IDNUM ID_NUM IDNUMBER ID_NUMBER IDN
IDENT IDENTF IDENTIF IDENTIFNO IDENTIF_NO IDENTIFICATION IDENTIFIER
IDENTCODE IDENT_CODE IDCODE ID_CODE
PASPID PASP_ID PASNO PAS_NO PASP PASSPORT
DOCNO DOC_NO DOCNUM DOC_NUM DOC_ID DOC DOCUMENT
NUMBER NUM NUMMER NOMER
SNILS LICHIDENT LICH_IDENT IDLIC ID_LIC IDENTLIC IDENT_LIC
GLICH G_LICH USL USLNO UID UIDNO TIN INN IDENTITY
IDENTPASP IDPASP IDENTNO_PAS PASP_IDENT
""".split()

TABLES = ['REESTRFL_RN', 'DECLARATION', 'WNS04001']


def in_dictionary(name):
    cond = "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s') BETWEEN 0 AND 1" % name
    return truth(cond)


def in_scope(name):
    return truth('NVL(LENGTH(%s),0)>=0' % name)


def in_table(table, name):
    return truth('%s.%s IS NOT NULL OR %s.%s IS NULL' % (table, name, table, name))


def main():
    rows = {}

    def one(name):
        rec = {'dictionary': in_dictionary(name)}
        rec['scope'] = in_scope(name)
        for table in TABLES:
            rec[table] = in_table(table, name)
        return name, rec

    with ThreadPoolExecutor(max_workers=8) as pool:
        for name, rec in pool.map(one, CANDIDATES):
            rows[name] = rec
            flags = [k for k, v in rec.items() if v]
            print('%-18s %s' % (name, ', '.join(flags) if flags else '—'), flush=True)

    data = {'generatedAt': __import__('time').strftime('%Y-%m-%dT%H:%M:%SZ', __import__('time').gmtime()),
            'candidates': rows}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print('\nсохранено: %s' % OUT)


if __name__ == '__main__':
    main()
