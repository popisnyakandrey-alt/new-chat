"""Эксперимент: работает ли маска в поле ФИО и что именно фильтрует приложение.

Карточка (DTO `Data` с ФИО и УНП) приходит открытым текстом — если её можно
получить, не зная ФИО, то имя субъекта читается одним запросом вместо 163
посимвольных проб.  Проверяем:

  * какие символы приложение пропускает в поле ФИО (остальные дают 154 B);
  * трактуется ли `_` как маска LIKE (одиночный символ) — если да, поле ФИО
    позволяет выбрать строку по шаблону и имя читается одним запросом;
  * сравнение ФИО точное или по подстроке.

Запуск:
    python3 tools/grp/exp_card.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rpc import build_frame, session_request  # noqa: E402

UNP = '100870774'
NAME = 'Готовко Ева Алексеевна'
UNP2 = '300541797'
NAME2 = 'Гукова Татьяна Эдуардовна'


def call(fio, unp=UNP, timeout=40):
    st, data, elapsed = session_request(build_frame(fio, unp), timeout=timeout)
    text = data.decode('utf-8', 'replace')
    kind = 'исключение' if 'ActionException' in text else ('OK' if '//OK[' in text else '?')
    msg = ''
    if 'ActionException' in text:
        import re
        m = re.search(r'message="([^"]*)"', text)
        msg = m.group(1) if m else text[:120]
    has_data = '"' + NAME + '"' in text or '"' + NAME2 + '"' in text
    return kind, len(data), elapsed, has_data, msg, text


def show(label, fio, unp=UNP):
    kind, n, elapsed, has_data, msg, text = call(fio, unp)
    print('  %-46s %-10s %4d B  %.2fs  ФИО=%s %s'
          % (label, kind, n, elapsed, 'ДА' if has_data else 'нет', msg))
    return text


def main():
    print('== 1. карточка: контроль и маски в поле ФИО ==')
    show('ФИО точно, УНП точно', NAME)
    show('ФИО точно, УНП чужой', NAME, UNP2)
    show('ФИО = префикс "Готовко"', 'Готовко')
    show('ФИО = суффикс "Алексеевна"', 'Алексеевна')
    show('ФИО = "_" вместо всех букв', '_' * len(NAME))
    show('ФИО = "Г__овко Ева Алексеевна"', 'Г__овко Ева Алексеевна')
    show('ФИО = "Готовко Ева Алексеевн_"', 'Готовко Ева Алексеевн_')
    show('ФИО = "_отовко Ева Алексеевна"', '_отовко Ева Алексеевна')

    print()
    print('== 2. какие символы пропускает приложение в поле ФИО ==')
    allowed = []
    blocked = []
    for ch in ["%_", "*?#@$&!~^()[]{}<>=+-,.:;|\\'\"`", "А"]:
        kind, n, elapsed, has_data, msg, _ = call('Готовко' + ch)
        if 'исключение' in kind and 'спецсимвол' in msg:
            blocked.append(ch)
        else:
            allowed.append(ch)
    print('  заблокированы фильтром:', ''.join(blocked))
    print('  пропущены (иначе отказ): ', ''.join(allowed))

    print()
    print('== 3. полный ответ карточки (эталон) ==')
    text = show('ФИО точно', NAME)
    print('  ' + text[:600])
    print()

    print('== 4. сколько карточек в ответе при точном ФИО ==')
    kind, n, elapsed, has_data, msg, text = call(NAME)
    print('  байт=%d, вхождений ФИО=%d' % (n, text.count(NAME)))


if __name__ == '__main__':
    main()
