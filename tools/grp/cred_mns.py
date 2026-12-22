"""Есть ли в базе ЕГРЗ учётные данные и следы связи с МНС.

Пакет прицельных проб по слепому каналу: словари Oracle (ALL_TAB_COLUMNS,
ALL_SOURCE) и несколько таблиц прикладной схемы, которые могут хранить
операторов, списки пользователей и журналы выгрузки.

    python3 cred_mns.py --budget 300
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_all as pa  # noqa: E402

ROOT = pa.ROOT
LOGPATH = os.path.join(ROOT, 'data', 'grp', 'cred_mns.log')
OUTPATH = os.path.join(ROOT, 'data', 'grp', 'cred_mns.json')


def log(msg):
    with open(LOGPATH, 'a', encoding='utf-8') as fh:
        fh.write('%s  %s\n' % (time.strftime('%H:%M:%S'), msg))
        fh.flush()
    print(msg, flush=True)


def count_cond(table, column, needle):
    inner = "(SELECT COUNT(*) FROM %s WHERE INSTR(%s,'%s')!=0)" % (table, column, needle)
    return '%s BETWEEN 1 AND 999' % inner


def nonempty(table, column):
    return "LENGTH((SELECT MIN(%s) FROM %s))BETWEEN 1 AND 999" % (column, table)


# (подпись, условие)
PROBES = [
    # 1. Пароли и учётные данные в именах колонок — по всем схемам экземпляра
    ('колонка PASSWORD (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'ASSWORD')),
    ('колонка PWD (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'PWD')),
    ('колонка HASH (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'HASH')),
    ('колонка LOGIN (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'LOGIN')),
    ('колонка SECRET (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'SECRET')),
    ('колонка CRED (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'CRED')),
    ('колонка TOKEN (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'TOKEN')),
    ('колонка AUTH (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'AUTH')),
    ('колонка DB_LINK (все схемы)', count_cond('ALL_TAB_COLUMNS', 'COLUMN_NAME', 'DB_LINK')),
    # 2. Пароли в исходном коде — все схемы экземпляра и схема приложения
    ("исходники: 'assword'", count_cond('ALL_SOURCE', 'TEXT', 'assword')),
    ("исходники: 'IDENTIFIED'", count_cond('ALL_SOURCE', 'TEXT', 'IDENTIFIED')),
    ("исходники: 'jdb'", count_cond('ALL_SOURCE', 'TEXT', 'jdb')),
    ("исходники схемы: 'assword'", count_cond('USER_SOURCE', 'TEXT', 'assword')),
    ("исходники схемы: 'PRIVATE_JDBC'", count_cond('USER_SOURCE', 'TEXT', 'PRIVATE_JDBC')),
    # 3. Операторы, списки пользователей, журналы выгрузки
    ('T__00003.VPUSRLIST — список пользователей', nonempty('T__00003', 'VPUSRLIST')),
    ('EXPORT000087.USER_NAME', nonempty('EXPORT000087', 'USER_NAME')),
    ('EXPORT000087.USER_DIRECTORY', nonempty('EXPORT000087', 'USER_DIRECTORY')),
    ('EXPORT000087.USER_FILE_NAME', nonempty('EXPORT000087', 'USER_FILE_NAME')),
    ('MNS04005.VUSER — оператор записи', nonempty('MNS04005', 'VUSER')),
    ('TPU11010.NKEY — ключ', nonempty('TPU11010', 'NKEY')),
    ('DECLARATION.SIGN_TAX — подпись', nonempty('DECLARATION', 'SIGN_TAX')),
    # 4. Масштаб экземпляра
    ('схем в экземпляре', "(SELECT COUNT(*) FROM ALL_USERS) BETWEEN 1 AND 999"),
]


def main():
    budget = 300.0
    args = sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == '--budget' and i + 1 < len(args):
            budget = float(args[i + 1])
    pa.DEADLINE[0] = time.time() + budget
    started = time.time()

    log('пробы: %d, бюджет %.0f с' % (len(PROBES), budget))
    results = {}

    def one(item):
        label, cond = item
        if not pa.fits(cond, 'or'):
            return label, None, 'не помещается'
        try:
            return label, bool(pa.oracle(cond, mode='or')), ''
        except Exception as exc:  # noqa: BLE001
            return label, None, str(exc)[:70]

    with ThreadPoolExecutor(max_workers=6) as pool:
        for label, value, err in pool.map(one, PROBES):
            results[label] = value
            log('  %-46s → %s' % (label, 'ЕСТЬ' if value else ('нет' if value is False else err)))

    doc = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'results': results,
        'requests': pa.STATS['requests'],
        'seconds': round(time.time() - started, 1),
    }
    with open(OUTPATH, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    log('итого: запросов %d, время %.1f s → %s'
        % (pa.STATS['requests'], doc['seconds'], OUTPATH))


if __name__ == '__main__':
    main()
