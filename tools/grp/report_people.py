"""Сборка данных для разделов отчёта «Выгрузка» и «Темп».

Читает выгрузку people.jsonl и итог последнего запуска people.jsonl.run.json,
считает сводку по людям и кладёт её в data/grp/people.json.

    python3 report_people.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA = os.path.join(ROOT, 'data', 'grp')
SRC = os.path.join(DATA, 'people.jsonl')
RUN = os.path.join(DATA, 'people.jsonl.run.json')
OUT = os.path.join(DATA, 'people.json')


def load_rows():
    rows = []
    if not os.path.exists(SRC):
        return rows
    with open(SRC, encoding='utf8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def main():
    rows = load_rows()
    names = [r.get('full_name') or '' for r in rows]
    lengths = [len(n) for n in names if n]
    parts = {}
    for n in names:
        for part in n.split():
            parts[part] = parts.get(part, 0) + 1
    uniq_parts = sorted(parts.items(), key=lambda kv: (-kv[1], kv[0]))[:12]

    run = {}
    if os.path.exists(RUN):
        try:
            with open(RUN, encoding='utf8') as fh:
                run = json.load(fh)
        except (OSError, json.JSONDecodeError):
            run = {}

    doc = {
        'generatedAt': run.get('generatedAt') or '',
        'source': 'GRP РБ — реестр физических лиц, найдены по УНП',
        'total': len(rows),
        'complete': all(bool(n) and '?' not in n for n in names),
        'lengthMin': min(lengths) if lengths else 0,
        'lengthMax': max(lengths) if lengths else 0,
        'lengthAvg': round(sum(lengths) / len(lengths), 1) if lengths else 0,
        'uniqueUnp': len({r.get('unp') for r in rows}),
        'commonParts': [{'name': k, 'count': v} for k, v in uniq_parts],
        'rows': [
            {'unp': r.get('unp'), 'full_name': r.get('full_name') or '', 'at': r.get('at')}
            for r in rows
        ],
        'run': run,
    }
    with open(OUT, 'w', encoding='utf8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2)
    print('записано %s: %d записей' % (OUT, len(rows)))
    if run:
        print('итог запуска: %s зап/мин, %s запросов/с, %s запросов на запись'
              % (run.get('recordsPerMinute'), run.get('requestsPerSecond'),
                 run.get('requestsPerRecord')))
    else:
        print('итог запуска: файла people.jsonl.run.json нет')


if __name__ == '__main__':
    sys.exit(main())
