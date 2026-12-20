"""Поиск колонки идентификационного номера: каталог + область видимости.

Проверки (по одной на запрос, условие укладывается в лимит поля — 93 знака):
  1) каталог  — есть ли колонка с таким именем в таблицах приложения
                (USER_TAB_COLUMNS; ALL_TAB_COLUMNS недоступен — нет прав);
  2) scope12  — разрешается ли имя в области видимости варианта
                «идентификационный номер + ФИО» (mode 12);
  3) scope10  — то же в варианте «УНП + ФИО» (mode 10).

Плюс скан по фрагментам имени: «!=0» вместо «>=1», потому что знак «>»
сервер отклоняет целиком.

    python3 probe_ident3.py            → data/grp/ident_probe3.json
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame_v, request, decode  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'grp', 'ident_probe3.json')

CANDIDATES = """
IDENTNO IDENT_NO IDENTNUM IDENT_NUM IDENTNUMBER IDENT_NUMBER IDN
IDENT IDENTF IDENTIF IDENTIFNO IDENTIF_NO IDENTIFICATION IDENTIFIER
IDENTCODE IDENT_CODE IDCODE ID_CODE PASPID PASP_ID PASNO PAS_NO
PASP PASSPORT PAS_ID PASNUM PAS_NUM DOCNO DOC_NO DOCNUM DOC_NUM DOC_ID
DOC DOCUMENT NUMBER NUM NUMMER NOMER N_DOC SNILS LICHIDENT
LICH_IDENT IDLIC ID_LIC IDENTLIC IDENT_LIC GLICH G_LICH USL USLNO UID
UIDNO TIN INN IDENTITY IDENTPASP IDPASP IDENTNO_PAS PASP_IDENT
UNP FULL_NAME STATE
""".split()

FRAGMENTS = """
IDENT IDENTIF IDNO ID PAS DOC LICH SNILS NUM NOM ADR ADRES ADDRESS
DATE BORN BIRTH POL SEX TEL PHONE MAIL EMAIL NOTE TYPE KIND REG VID
CODE SER NAME FIO STATE UNP PASS BIO LIC GRAD GRAJ TIP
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


def in_catalog(name):
    cond = ("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s')!=0" % name)
    return truth_in_unp(cond)


def fragment_present(frag):
    cond = ("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE INSTR(COLUMN_NAME,'%s')!=0)!=0" % frag)
    return truth_in_unp(cond)


def main():
    rows = {}

    def one(name):
        return name, {
            'catalog': in_catalog(name),
            'scope12': truth_in_ident('NVL(LENGTH(%s),0) BETWEEN 0 AND 99' % name),
            'scope10': truth_in_unp('NVL(LENGTH(%s),0) BETWEEN 0 AND 99' % name),
        }

    with ThreadPoolExecutor(max_workers=6) as pool:
        for name, rec in pool.map(one, CANDIDATES):
            rows[name] = rec
            hits = [k for k, v in rec.items() if v]
            print('%-18s %s' % (name, ', '.join(hits) if hits else '—'), flush=True)

    frags = {}
    for frag in FRAGMENTS:
        frags[frag] = fragment_present(frag)
        print('фрагмент %-10s %s' % (frag, 'есть' if frags[frag] else '—'), flush=True)

    data = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'candidates': rows,
        'fragments': frags,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    print('\nсохранено: %s' % OUT)


if __name__ == '__main__':
    main()
