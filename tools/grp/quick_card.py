"""Карточка субъекта по УНП: строка реестра и (по желанию) поля декларации.

Поля реестра читаются прямо из области видимости запроса приложения
(индекс по UNP) — это быстро. Поля декларации берутся скалярной подвыборкой
с корреляцией CUNPF=UNP и требуют полного просмотра таблицы в каждой пробе,
поэтому читаются медленно.

    python3 tools/grp/quick_card.py 600858270 "Логойко Антон Юрьевич"
    python3 tools/grp/quick_card.py 600858270 "Логойко Антон Юрьевич" --decl
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dossier_full as df  # noqa: E402
import person_all as pa  # noqa: E402

ROOT = pa.ROOT
REGISTRY = ['FULL_NAME', 'PASP', 'CLN', 'STATE', 'IMNS', 'UPDATE_DATE']
DECL = ['DROZHD', 'VPADRES', 'VNAIMP', 'VPASSINF', 'VKONTAKT', 'DREG', 'DOP']


def main():
    unp = sys.argv[1]
    fio = sys.argv[2]
    want_decl = '--decl' in sys.argv
    t0 = time.time()
    out = {'unp': unp, 'requested_name': fio, 'registry': {}, 'declaration': {}}

    with ThreadPoolExecutor(max_workers=6) as pool:
        values = list(pool.map(lambda col: df.read_expr(unp, fio, col), REGISTRY))
    for col, value in zip(REGISTRY, values):
        out['registry'][col] = value
        print('реестр %-11s %s' % (col, value), flush=True)

    if want_decl:
        with ThreadPoolExecutor(max_workers=4) as pool:
            values = list(pool.map(
                lambda col: df.read_expr(unp, fio, df.sub_expr('TNS04001', col)),
                DECL))
        for col, value in zip(DECL, values):
            out['declaration'][col] = value
            print('TNS04001 %-9s %s' % (col, value), flush=True)

    out['requests'] = pa.STATS['requests']
    out['seconds'] = round(time.time() - t0, 1)
    path = os.path.join(ROOT, 'data', 'grp', 'quick_%s.json' % unp)
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('записано: %s  [%.0f с, %d запросов]' % (path, time.time() - t0,
                                                  pa.STATS['requests']))


if __name__ == '__main__':
    main()
