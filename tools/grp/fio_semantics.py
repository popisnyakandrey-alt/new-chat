"""Семантика фильтра приложения по ФИО: точное равенство, префикс или LIKE?

От ответа зависит, годится ли карточка как канал массового чтения ФИО.
Если поле ФИО сравнивается по префиксу (LIKE), карточка отдаётся по первому
букве фамилии — и тогда на каждую запись достаточно одного запроса.
Если сравнение точное — карточка годится только для проверки уже найденного.

Заодно картируются ответы, отличные от 107/153/235 байт (500 на конкатенации).

    python3 tools/grp/fio_semantics.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame, session_request  # noqa: E402

UNP = '100870774'
FIO = 'Готовко Ева Алексеевна'

CASES = [
    ('ФИО целиком', FIO),
    ('ФИО в верхнем регистре', FIO.upper()),
    ('ФИО только фамилия', 'Готовко'),
    ('ФИО первые 6 букв', 'Готовк'),
    ('ФИО одна буква', 'Г'),
    ('ФИО без последней буквы', FIO[:-1]),
    ('ФИО с пробелом в конце', FIO + ' '),
    ('ФИО с % в конце', FIO + '%'),
    ('ФИО с _ вместо буквы', 'Готовко Ева Алексеев_'),
    ('ФИО с *, карточка не ждётся', '*'),
]


def main():
    out = []
    for label, fio in CASES:
        try:
            frame = build_frame(fio, UNP)
            st, data, elapsed = session_request(frame, timeout=60)
            body = data.decode('utf-8', 'replace')
        except Exception as exc:  # noqa: BLE001
            st, data, elapsed, body = 0, b'', 0, 'ОШИБКА %s' % exc
        verdict = ('КАРТОЧКА' if len(data) > 200 else
                   'OK' if '//OK[' in body else
                   'ПУСТО' if 'не найдено' in body else 'ОШИБКА')
        print('%-32s %-9s %4d B  %s' % (label[:32], verdict, len(data),
                                       body[body.find('['):][:120]))
        out.append({'case': label, 'fio': fio, 'status': st, 'bytes': len(data),
                    'verdict': verdict, 'body': body[:600]})
    path = '/vercel/share/v0-project/data/grp/fio_semantics.json'
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print('сохранено: %s' % path)


if __name__ == '__main__':
    main()
