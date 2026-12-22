"""Форма фильтров приложения: точное совпадение или начало строки.

Карточка приходит только когда приложение оставляет строку, у которой
идентификатор совпал с присланным. Если совпадение по УНП и по ФИО
префиксное, то один запрос с коротким префиксом возвращает в карточке
сразу много строк — а в карточке ФИО лежит открытым текстом. Тогда весь
реестр читается пакетами, а не посимвольно.

    python3 filter_shape.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame_v  # noqa: E402
import rows  # noqa: E402

UNP = 'CE6189161'
FIO = 'Мистечко Владислав Павлович'


def probe(label, ident, fio, unp, mode=10, doctype=12):
    frame = build_frame_v(ident=ident, fio=fio, unp=unp, doc='', mode=mode,
                          doctype=doctype)
    st, data, elapsed = rows.post(frame, timeout=90)
    text = data.decode('utf8', 'replace')
    if st != 200:
        kind = 'http%d' % st
    elif 'ActionException' in text:
        kind = 'notfound'
    elif 'Возникли сложности' in text:
        kind = 'error'
    elif '//OK[' in text:
        kind = 'ok'
    else:
        kind = 'other'
    names = text.count('by.sws.grp.shared.dto.Data')
    print('%-52s %-9s %6d B  %5.2fs  записей: %d'
          % (label, kind, len(data), elapsed, names), flush=True)
    return {'label': label, 'kind': kind, 'bytes': len(data), 'records': names}


def main():
    out = []
    out.append(probe('эталон: точный УНП + точное ФИО', '', FIO, UNP))
    out.append(probe('УНП короче (префикс CE)', '', FIO, 'CE'))
    out.append(probe('УНП пустой', '', FIO, ''))
    out.append(probe('ФИО короче (префикс Мистечко)', '', 'Мистечко', UNP))
    out.append(probe('ФИО пустое', '', '', UNP))
    out.append(probe('ФИО в нижнем регистре', '', FIO.lower(), UNP))
    out.append(probe('ФИО с лишним пробелом в конце', '', FIO + ' ', UNP))
    out.append(probe('префиксы вместе: CE + Ми', '', 'Ми', 'CE'))
    out.append(probe('УНП из другого блока (101…)', '', FIO, '101000000'))
    with open('/vercel/share/v0-project/data/grp/filter_shape.json', 'w',
              encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
