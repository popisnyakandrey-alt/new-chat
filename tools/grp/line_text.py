"""Чтение строки исходника по маркеру и позиции (F-14).

Ключ строки: позиция маркера в её тексте. Условие «INSTR(TEXT,'jd')=17»
выбирает ровно одну строку, а адрес с коротким маркером занимает 57 знаков —
диапазонная проба «BETWEEN» помещается в лимит поля, и символ ищется двоичным
поиском (9 запросов на позицию вместо до 95 при равенстве).

Запуск: python3 tools/grp/line_text.py <маркер> <позиция> [макс.длина]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import person_all as pa          # noqa: E402
import pass_pipeline as pp       # noqa: E402
from jdbc_src import read_number, read_expr, log, CODE_ORDER  # noqa: E402


def addr(field, marker, pos):
    return "(SELECT %s FROM ALL_SOURCE WHERE INSTR(TEXT,'%s')=%d)" % (field, marker, pos)


def main():
    pp.patch_timeout()
    marker = sys.argv[1] if len(sys.argv) > 1 else 'jd'
    pos = int(sys.argv[2]) if len(sys.argv) > 2 else 17
    maxlen = int(sys.argv[3]) if len(sys.argv) > 3 else 120

    path = os.path.join(pa.ROOT, 'data', 'grp', 'line_%s_%d.json' % (marker, pos))
    state = {}
    if os.path.exists(path):
        with open(path, encoding='utf-8') as fh:
            state = json.load(fh)

    def store():
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(state, fh, ensure_ascii=False, indent=1)
        log('записано: %s' % path)

    if not state.get('line'):
        state['line'] = read_number(addr('LINE', marker, pos), 6)
        store()
    if not state.get('name'):
        state['name'], _ = read_expr(addr('NAME', marker, pos), 30, CODE_ORDER, 'имя')
        store()
    log('  %s.%s, строка %s' % (state.get('owner'), state.get('name'), state.get('line')))
    if not state.get('text'):
        from_pos = int(os.environ.get('GRP_FROM', '1'))
        text, chars = read_expr(addr('TEXT', marker, pos), maxlen, CODE_ORDER, 'текст',
                                start_from=from_pos)
        log('  текст (%d символов): %r' % (len(chars), text))
        state['text'] = text
        state['length'] = len(chars)
        state['from'] = from_pos
        store()
    if not state.get('owner') and not os.environ.get('GRP_SKIP_OWNER'):
        state['owner'], _ = read_expr(addr('OWNER', marker, pos), 30, CODE_ORDER, 'владелец')
        store()
    print(json.dumps(state, ensure_ascii=False))


if __name__ == '__main__':
    main()
