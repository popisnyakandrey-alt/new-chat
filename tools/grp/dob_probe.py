"""Где лежит дата рождения субъекта (F-14).

Быстрый батарей проб по строке субъекта в TNS04001: личные признаки
(дата рождения), паспортный XML и его теги. Каждая проба — один boolean
запрос, все пробы идут параллельно.

    python3 tools/grp/dob_probe.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_full3 as pf3  # noqa: E402

CLN = '4270138B022PB8'
SUB = "(SELECT %%s FROM TNS04001 WHERE CLN='%s')" % CLN

PROBES = [
    ('DROZHD заполнено', SUB % 'DROZHD' + ' IS NOT NULL'),
    ('DREGR заполнено', SUB % 'DREGR' + ' IS NOT NULL'),
    ('DREG заполнено (контроль)', SUB % 'DREG' + ' IS NOT NULL'),
    ('XMLPASP заполнен (контроль)', SUB % 'XMLPASP' + ' IS NOT NULL'),
    ('XML: тег ROZH', "INSTR(%s,'ROZH')>0" % (SUB % 'XMLPASP')),
    ('XML: тег DATR', "INSTR(%s,'DATR')>0" % (SUB % 'XMLPASP')),
    ('XML: тег DATVYD', "INSTR(%s,'DATVYD')>0" % (SUB % 'XMLPASP')),
    ('XML: тег DROJ', "INSTR(%s,'DROJ')>0" % (SUB % 'XMLPASP')),
    ('XML: тег DOB', "INSTR(%s,'DOB')>0" % (SUB % 'XMLPASP')),
    ('XML: тег BIRTH', "INSTR(%s,'BIRTH')>0" % (SUB % 'XMLPASP')),
    ('XML: длина > 50', "LENGTH(%s)>50" % (SUB % 'XMLPASP')),
    ('XML: длина > 200', "LENGTH(%s)>200" % (SUB % 'XMLPASP')),
]


def main():
    out = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        futs = {pool.submit(pf3.oracle, cond): name for name, cond in PROBES}
        for fut, name in futs.items():
            try:
                out[name] = fut.result()
            except Exception as exc:  # noqa: BLE001
                out[name] = 'ошибка: %s' % exc
    for name, _ in PROBES:
        print('%-34s %s' % (name, out.get(name)))
    path = os.path.join(pf3.ROOT, 'data', 'grp', 'dob_probe.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump({'cln': CLN, 'probes': out}, fh, ensure_ascii=False, indent=1)
    print('записано:', path)


if __name__ == '__main__':
    main()
