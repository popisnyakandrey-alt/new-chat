"""Где лежит полная карточка субъекта (F-14).

Проверяем по одному УНП (якорная форма, индекс по UNP) наличие строки в
карточных таблицах MNS04001 / TNS04011 / NRZ04001 / WNS04001 (там есть
DROZHD — дата рождения и VMROZHD — место рождения) и в REESTRFL_REM
(расширенный реестр: FAM/IMIA/OTCH, PASDATEV/PASDATER, TEL, DAGRO_*).

    python3 tools/grp/locate.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_full3 as pf3  # noqa: E402

CLN = '4270138B022PB8'
UNP = pf3.UNP
FIO = pf3.FIO

CHECKS = [
    ('MNS04001 по CLN', "EXISTS(SELECT 1 FROM MNS04001 WHERE CLN='%s')" % CLN),
    ('MNS04001 по CUNPF', "EXISTS(SELECT 1 FROM MNS04001 WHERE CUNPF='%s')" % UNP),
    ('TNS04011 по CLN', "EXISTS(SELECT 1 FROM TNS04011 WHERE CLN='%s')" % CLN),
    ('NRZ04001 по CLN', "EXISTS(SELECT 1 FROM NRZ04001 WHERE CLN='%s')" % CLN),
    ('WNS04001 по CLN', "EXISTS(SELECT 1 FROM WNS04001 WHERE CLN='%s')" % CLN),
    ('REESTRFL_REM по фамилии', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE FAM='Лесковская')"),
    ('REESTRFL_REM по паспорту', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE PASNUM='%s')" % 'MC0902552'),
    ('TNS11001 по CUNP', "EXISTS(SELECT 1 FROM TNS11001 WHERE CUNP='%s')" % UNP),
    ('контроль: TNS04001 по CLN', "EXISTS(SELECT 1 FROM TNS04001 WHERE CLN='%s')" % CLN),
]


def main():
    out = {}
    with ThreadPoolExecutor(max_workers=9) as pool:
        futs = {pool.submit(pf3.oracle, cond): name for name, cond in CHECKS}
        for fut, name in futs.items():
            try:
                out[name] = fut.result()
            except Exception as exc:  # noqa: BLE001
                out[name] = 'ошибка: %s' % exc
    for name, _ in CHECKS:
        print('%-34s %s' % (name, out.get(name)))
    path = os.path.join(pf3.ROOT, 'data', 'grp', 'locate.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('записано:', path)


if __name__ == '__main__':
    main()
