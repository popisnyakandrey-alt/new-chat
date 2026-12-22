"""Матрица режимов поиска: где в кадре работает инъекция и что отсекает фильтр.

Кадр GWT-RPC несёт три значения: идентификационный номер (слот 1), ФИО
(слот 2) и УНП или № документа (слот 3); режим и тип реквизита задаются
двумя числами в хвосте. Слот УНП (режим 10) — известная точка входа
(значение уходит в SQL без экранирования). Слот идентификационного номера
(режим 12) — вторая точка входа, и у неё другая цель фильтра: строки
отсекаются по идентификационному номеру, а не по УНП.

Если в режиме 12 условие по ФИО стоит в SQL после слота идентификационного
номера, то комментарий `--` снимает требование точного ФИО: запрос
возвращает все строки, а фильтр приложения оставляет ту, чей УНП совпал с
третьим слотом. Карточка тогда содержит ФИО этой строки открытым текстом —
это канал чтения имён без посимвольного разбора.

    python3 mode_matrix.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame_v  # noqa: E402
import rows  # noqa: E402

UNP = 'CE6189161'
CLN = '7082073A002PB7'
FIO = 'Мистечко Владислав Павлович'
GARBAGE = 'Тест Тест Тест'
INJ = "x'OR(1=1)--"
INJ2 = "x'OR(1=1)AND'1'='1--"


def probe(label, ident, fio, unp, mode, doctype):
    frame = build_frame_v(ident=ident, fio=fio, unp=unp, doc='', mode=mode,
                          doctype=doctype)
    st, data, elapsed = rows.post(frame, timeout=60)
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
    card = ''
    if kind == 'ok' and len(data) > 200:
        card = text[-120:]
    print('%-46s %-9s %4d B  %.2fs  %s'
          % (label, kind, len(data), elapsed, card), flush=True)
    return kind, len(data)


def main():
    print('--- режим 10 (УНП + ФИО): контроль ---')
    probe('10/12 эталон: верный УНП + верное ФИО', '', FIO, UNP, 10, 12)
    probe('10/12 верный УНП + чужое ФИО', '', GARBAGE, UNP, 10, 12)
    probe('10/12 инъекция в УНП, верное ФИО', '', FIO, INJ, 10, 12)

    print('--- режим 12 (идентификационный номер + ФИО) ---')
    probe('12/12 эталон: верный CLN + верное ФИО', CLN, FIO, UNP, 12, 12)
    probe('12/12 верный CLN + чужое ФИО', CLN, GARBAGE, UNP, 12, 12)
    probe('12/12 верный CLN + ФИО, УНП чужой', CLN, FIO, 'CE6189162', 12, 12)
    probe('12/12 инъекция в идентификатор, ФИО верное', INJ, FIO, UNP, 12, 12)
    probe('12/12 инъекция в идентификатор, ФИО чужое', INJ, GARBAGE, UNP, 12, 12)
    probe('12/12 инъекция в идентификатор, ФИО пустое', INJ, '', UNP, 12, 12)

    print('--- режим 12, тип 10 (№ документа) ---')
    probe('12/10 эталон: верный УНП + верное ФИО', '', FIO, UNP, 12, 10)
    probe('12/10 инъекция в № документа, ФИО верное', '', FIO, INJ, 12, 10)
    probe('12/10 инъекция в № документа, ФИО чужое', '', GARBAGE, INJ, 12, 10)


if __name__ == '__main__':
    main()
