"""Офлайн-проверка поисковых примитивов слепого канала (F-14).

Логика ответа оракула подменяется симулятором: строка известна заранее, поэтому
можно проверить, что двоичный поиск длины и посимвольный поиск сходятся к
правильному значению и что циклы завершаются. Обращений к сервису тест
не делает.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harvest  # noqa: E402
import rows  # noqa: E402

ROW = {
    'UNP': '190123456',
    'FULL_NAME': 'ИВАНОВ ИВАН ИВАНОВИЧ',
}

ROW_PREFIX = re.compile(r"^(?P<prefix>(?:[A-Z_]+='[^']*'|ROWNUM=1)) AND ")
IN_LIST = re.compile(r"^SUBSTR\((?P<col>\w+),(?P<pos>\d+),1\) IN \((?P<list>[^)]*)\)$")
LENGTH_BETWEEN = re.compile(r"^LENGTH\((?P<col>\w+)\) BETWEEN (?P<a>\d+) AND (?P<b>\d+)$")
BETWEEN = re.compile(r"^(?P<col>\w+) BETWEEN '(?P<a>[^']*)' AND '(?P<b>[^']*)'$")
EQUALS = re.compile(r"^(?P<col>\w+)='(?P<value>[^']*)'$")


def simulate(cond):
    """Оценка условий используемых форм по заранее известной строке."""
    cond = cond.strip()
    prefix = None
    m = ROW_PREFIX.match(cond)
    if m:
        prefix = m.group('prefix')
        cond = cond[m.end():]
    else:
        m = EQUALS.match(cond)
        if m:
            return ROW.get(m.group('col')) == m.group('value')

    m = LENGTH_BETWEEN.match(cond)
    if m:
        length = len(ROW[m.group('col')])
        return int(m.group('a')) <= length <= int(m.group('b'))

    m = IN_LIST.match(cond)
    if m:
        char = ROW[m.group('col')][int(m.group('pos')) - 1]
        values = [v.strip().strip("'") for v in m.group('list').split(',')]
        return char in values

    m = BETWEEN.match(cond)
    if m:
        value = ROW[m.group('col')]
        return m.group('a') <= value <= m.group('b')

    raise AssertionError('форма условия не разобрана: %s' % cond)


def check(label, got, expected):
    status = 'OK ' if got == expected else 'СБОЙ'
    print('%s %-28s получено %r ожидалось %r' % (status, label, got, expected))
    return got == expected


def main():
    rows.oracle = simulate
    harvest.oracle = simulate
    ok = True
    ok &= check('длина FULL_NAME', rows.value_length('FULL_NAME'), len(ROW['FULL_NAME']))
    ok &= check('длина UNP', rows.value_length('UNP'), len(ROW['UNP']))
    ok &= check('символ 1', rows.find_char('FULL_NAME', 1, rows.ALPHA_NAME), ROW['FULL_NAME'][0])
    ok &= check('символ 7', rows.find_char('FULL_NAME', 7, rows.ALPHA_NAME), ROW['FULL_NAME'][6])
    ok &= check('символ по UNP', rows.find_char('FULL_NAME', 1, rows.ALPHA_NAME,
                                               prefix="UNP='%s'" % ROW['UNP']), ROW['FULL_NAME'][0])
    ok &= check('строка целиком', rows.extract_expr('FULL_NAME'), ROW['FULL_NAME'])
    ok &= check('строка по UNP', rows.extract_expr('FULL_NAME', prefix="UNP='%s'" % ROW['UNP']),
                ROW['FULL_NAME'])
    ok &= check('цифра UNP', rows.find_char('UNP', 3, rows.ALPHA_DIGIT, group=5), ROW['UNP'][2])

    # Курсор выгрузки: единственный УНП в выборке.
    ok &= check('следующий УНП', harvest.next_unp(None), ROW['UNP'])
    print('итог: %s' % ('все проверки пройдены' if ok else 'есть расхождения'))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
