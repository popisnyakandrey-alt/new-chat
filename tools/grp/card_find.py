"""Поиск субъекта с полной карточкой (F-14).

Карточки физлиц лежат в MNS04001 / TNS04011 / NRZ04001 / WNS04001 (101 колонка,
включая DROZHD — дату рождения и VMROZHD — место рождения). Проверяем
несколько субъектов из выгруженного реестра: есть ли у них строка карточки.

    python3 tools/grp/card_find.py 12
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dossier as ds  # noqa: E402
import person_all as pa  # noqa: E402

ROOT = pa.ROOT


def parts(fio):
    p = fio.split()
    return (p + ['', '', ''])[:3]


def checks(unp, fio):
    fam, im, otch = parts(fio)
    out = [
        ('MNS04001 CUNPF', "EXISTS(SELECT 1 FROM MNS04001 WHERE CUNPF='%s')" % unp),
        ('MNS04001 VUNP', "EXISTS(SELECT 1 FROM MNS04001 WHERE VUNP='%s')" % unp),
        ('MNS04001 CLN-like', "EXISTS(SELECT 1 FROM MNS04001 WHERE CLN IS NOT NULL AND CUNPF='%s')" % unp),
        ('REESTRFL_REM ФИО', "EXISTS(SELECT 1 FROM REESTRFL_REM WHERE FAM='%s' AND IMIA='%s')" % (fam, im)),
    ]
    return out


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    cand = ds.people(97)[:n]
    rows = []

    def one(rec):
        res = {'unp': rec['unp'], 'full_name': rec['full_name']}
        for name, cond in checks(rec['unp'], rec['full_name']):
            try:
                res[name] = ds.probe(rec['unp'], rec['full_name'], cond)
            except Exception as exc:  # noqa: BLE001
                res[name] = 'ошибка: %s' % exc
        return res

    with ThreadPoolExecutor(max_workers=8) as pool:
        rows = list(pool.map(one, cand))
    for r in rows:
        print('%-11s %-30s %s' % (r['unp'], r['full_name'],
                                  ' '.join('%s=%s' % (k, r[k]) for k, _ in checks(r['unp'], r['full_name']))))
    path = os.path.join(ROOT, 'data', 'grp', 'card_find.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(rows, fh, ensure_ascii=False, indent=1)
    print('записано:', path)


if __name__ == '__main__':
    main()
