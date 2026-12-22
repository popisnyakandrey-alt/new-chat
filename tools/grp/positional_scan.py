"""Чтение строк исходника по позиции маркера (F-14).

Маркер встречается в двух строках ALL_SOURCE, и отбор по ROWNUM требует
длинного адреса, при котором диапазонная проба не помещается в лимит поля.
Позиция маркера — короткий и точный ключ: условие «INSTR(TEXT,'jdbc')=17»
выбирает ровно одну строку, а адрес с ним занимает 54 знака и влезает в лимит.

Шаги: перебор позиций маркера со счётчиком строк на каждой, затем чтение
строки, чей счётчик равен единице.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import person_all as pa          # noqa: E402
import pass_pipeline as pp       # noqa: E402
from jdbc_src import read_number, read_expr, log, CODE_ORDER  # noqa: E402

MARKER = 'jdbc'


def addr(field, pos):
    return "(SELECT %s FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')=%d)" % (field, MARKER, pos)


def main():
    pp.patch_timeout()
    maxpos = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    maxlen = int(sys.argv[2]) if len(sys.argv) > 2 else 120
    first = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    digits = int(sys.argv[4]) if len(sys.argv) > 4 else 2

    hits = []
    for pos in range(first, maxpos + 1):
        count = read_number("(SELECT COUNT(*) FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')=%d)"
                            % (MARKER, pos), digits)
        if count:
            log('позиция %d: строк %s' % (pos, count))
        if count == 1:
            hits.append(pos)
    log('однозначные позиции: %s' % hits)

    path = os.path.join(pa.ROOT, 'data', 'grp', 'lines_pos_%s.json' % MARKER)
    rows = []
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fh:
            rows = json.load(fh).get('lines') or []

    def store():
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump({'marker': MARKER, 'positions': hits, 'lines': rows},
                      fh, ensure_ascii=False, indent=1)
        log('записано: %s' % path)

    for pos in hits:
        row = next((r for r in rows if r.get('pos') == pos), None)
        if row is None:
            row = {'pos': pos, 'line': None, 'name': '', 'owner': '', 'text': '', 'length': 0}
            rows.append(row)
            store()
        if not row.get('line'):
            row['line'] = read_number(addr('LINE', pos), 6)
            store()
        if not row.get('name'):
            row['name'], _ = read_expr(addr('NAME', pos), 30, CODE_ORDER, 'имя')
            store()
        if not row.get('owner'):
            row['owner'], _ = read_expr(addr('OWNER', pos), 30, CODE_ORDER, 'владелец')
            store()
        log('  %s.%s, строка %s' % (row['owner'], row['name'], row['line']))
        if not row.get('text'):
            text, chars = read_expr(addr('TEXT', pos), maxlen, CODE_ORDER, 'текст')
            log('  текст (%d символов): %r' % (len(chars), text))
            row['text'] = text
            row['length'] = len(chars)
            store()
    store()


if __name__ == '__main__':
    main()
