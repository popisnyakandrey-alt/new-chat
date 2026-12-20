"""Расширенный перебор имён колонок: каталог, область видимости, таблица реестра.

Для каждого имени три проверки:
  1) catalog — есть ли колонка в таблицах приложения (USER_TAB_COLUMNS);
  2) scope12 — разрешается ли имя в варианте «идентификационный номер + ФИО»;
  3) registry — есть ли такая колонка именно в REESTRFL_RN.

    python3 probe_ident4.py            → data/grp/ident_probe4.json
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame_v, request, decode  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'grp', 'ident_probe4.json')

CANDIDATES = """
LICNO LIC_NO LICN LIC_NUM LICNUMBER LICNNO
UDL UDLNO UDL_NO UDLSER
PASP_IDNO PAS_IDNO PASPIDNO PASNO_ID PASP_ID_NUM PASP_NUMBER PAS_NUMBER
NPASP N_PASP PASP_SER PASP_SERIES PASSER PAS_DATE PASP_DATE PASDATE
DOC_IDNO DOCNUMB DOCNUM_ID DOC_ID_NUM DOCIDENT DOC_IDENT
NUMBER_ID NUMBEROFPASP IDENT_ID IDENTITY_NO IDENTITYNUM IDENTIFNUM
PASPID_N PASP_IDN PASP_IDENTNO PASP_IDENT_NO
GLICHID LICHIDENTNO LICH_ID_NO LICHIDENTNO
PERSON_ID PERSONID SUBJECT_ID SUBJID
IDN_ID IDNNO IDN_NUM IDNO2 IDENTNO2
NUDL N_UDL UDL_IDENT
PERSONAL_ID
""".split()

FIO = 'Тест Тест Тест'


def truth_in_ident(cond):
    frame = build_frame_v(ident="x'OR " + cond + "--", fio=FIO, mode=12, doctype=12)
    st, data, _ = request(frame)
    return '//OK[' in decode(data)


def truth_in_unp(cond):
    frame = build_frame_v(ident='', fio=FIO, unp="x'OR " + cond + "--", mode=10, doctype=12)
    st, data, _ = request(frame)
    return '//OK[' in decode(data)


def main():
    rows = {}

    def one(name):
        return name, {
            'catalog': truth_in_unp("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s')!=0" % name),
            'scope12': truth_in_ident('NVL(LENGTH(%s),0) BETWEEN 0 AND 99' % name),
            'registry': truth_in_ident('%s.%s IS NOT NULL OR %s.%s IS NULL' % ('REESTRFL_RN', name, 'REESTRFL_RN', name)),
        }

    with ThreadPoolExecutor(max_workers=6) as pool:
        for name, rec in pool.map(one, CANDIDATES):
            rows[name] = rec
            hits = [k for k, v in rec.items() if v]
            print('%-16s %s' % (name, ', '.join(hits) if hits else '—'), flush=True)

    data = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'candidates': rows,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print('\nсохранено: %s' % OUT)


if __name__ == '__main__':
    main()
