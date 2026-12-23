"""Поиск субъекта с датой рождения: где она реально лежит (F-14).

Группа 1 — варианты ключа REESTRFL_REM для уже изученного субъекта
(фамилия в верхнем регистре, номер паспорта без серии и с серией).
Группа 2 — по 12 субъектам из выгруженного реестра: есть ли строка
декларации с заполненной датой рождения (TNS04001.DROZHD) и есть ли
карточка МНС (MNS04001) — там DROZHD и VMROZHD.

    python3 tools/grp/dob_hunt.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dossier as ds  # noqa: E402
import person_all as pa  # noqa: E402

ROOT = pa.ROOT
CLN = '4270138B022PB8'
FIO = 'Лесковская Тамара Афанасьевна'
UNP = '100682474'

GROUP1 = [
    ('REESTRFL_REM FAM верхний', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE FAM='ЛЕСКОВСКАЯ')"),
    ('REESTRFL_REM PASNUM без серии', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE PASNUM='0902552')"),
    ('REESTRFL_REM PASNUM с серией', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE PASNUM='MC0902552')"),
    ('REESTRFL_REM FAM+IMIA', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE FAM='Лесковская' AND IMIA='Тамара')"),
    ('REESTRFL_REM есть ли даты', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE PASDATER IS NOT NULL)"),
]


def group2():
    cand = ds.people(73)[:12]
    tasks = []
    for rec in cand:
        cond = "EXISTS(SELECT 1 FROM TNS04001 WHERE CUNPF=UNP AND DROZHD IS NOT NULL)"
        tasks.append((rec, 'TNS04001 DROZHD', cond))
        cond2 = "EXISTS(SELECT 1 FROM MNS04001 WHERE CUNPF=UNP)"
        tasks.append((rec, 'MNS04001 строка', cond2))
    return tasks


def main():
    results = []
    tasks = [(None, name, cond) for name, cond in GROUP1] + group2()

    def one(task):
        rec, name, cond = task
        unp = rec['unp'] if rec else UNP
        fio = rec['full_name'] if rec else FIO
        try:
            res = ds.probe(unp, fio, cond)
        except Exception as exc:  # noqa: BLE001
            res = 'ошибка: %s' % exc
        return {'unp': unp, 'fio': fio, 'check': name, 'result': res}

    with ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(one, tasks))
    for r in results:
        print('%-11s %-28s %-24s %s' % (r['unp'], r['fio'][:28], r['check'], r['result']))
    path = os.path.join(ROOT, 'data', 'grp', 'dob_hunt.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(results, fh, ensure_ascii=False, indent=1)
    print('записано:', path)


if __name__ == '__main__':
    main()
