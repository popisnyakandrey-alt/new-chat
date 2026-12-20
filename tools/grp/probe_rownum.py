"""Проверка: снимает ли внешний блок подзапроса перекрытие ROWNUM.

ROWNUM в области видимости внешнего запроса приложения всегда равен 1,
поэтому ROWNUM=n внутри нашего подзапроса адресует строку не словаря,
а внешнюю строку. Внешний блок над отфильтрованным набором (ROWNUM
во внешнем блоке) от перекрытия свободен — это проверяется здесь.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventory import truth  # noqa: E402


def like_probe(cond, pattern):
    """Истина ли условие LIKE по шаблону."""
    return truth("%s LIKE '%s'" % (cond, pattern))


def main():
    direct1 = '(SELECT TABLE_NAME FROM USER_TABLES WHERE ROWNUM=1)'
    direct2 = '(SELECT TABLE_NAME FROM USER_TABLES WHERE ROWNUM=2)'
    outer1 = '(SELECT TABLE_NAME FROM (SELECT TABLE_NAME FROM USER_TABLES) WHERE ROWNUM=1)'
    outer2 = '(SELECT TABLE_NAME FROM (SELECT TABLE_NAME FROM USER_TABLES) WHERE ROWNUM=2)'

    print('прямой  ROWNUM=1  LIKE "WNS04001%":', like_probe(direct1, 'WNS04001%'))
    print('прямой  ROWNUM=2  LIKE "WNS04001%":', like_probe(direct2, 'WNS04001%'))
    print('внешний ROWNUM=1  LIKE "WNS04001%":', like_probe(outer1, 'WNS04001%'))
    print('внешний ROWNUM=2  LIKE "WNS04001%":', like_probe(outer2, 'WNS04001%'))
    print('внешний ROWNUM=3  LIKE "WNS04001%":', like_probe(
        '(SELECT TABLE_NAME FROM (SELECT TABLE_NAME FROM USER_TABLES) WHERE ROWNUM=3)',
        'WNS04001%'))


if __name__ == '__main__':
    main()
