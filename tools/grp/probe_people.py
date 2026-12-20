"""Пакетный поиск выгруженных людей обычным поиском приложения (F-14, канал A).

Цель: понять, отдаёт ли приложение карточку человека в ответе и какого
объёма. Отправляются обычные значения полей (УНП + ФИО) из
data/grp/people.jsonl — без подстановок в SQL.

Признак найденного человека: тело ответа длиннее 107 байт (в найденном
состоянии ответ содержит только типы и пустой список).

    python3 probe_people.py [сколько]
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cporacle import post_raw  # noqa: E402

PEOPLE = '/vercel/share/v0-project/data/grp/people.jsonl'
EMPTY_OK = 107


def search(unp, fio):
    raw = unp.encode('cp1251', 'replace')
    status, data = post_raw(raw, fio=fio.encode('utf-8'))
    text = data.decode('utf-8', 'replace')
    return status, len(data), ('//OK[' in text), text


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    people = []
    with open(PEOPLE) as fh:
        for line in fh:
            line = line.strip()
            if line:
                people.append(json.loads(line))
    people = people[:limit]
    found = []
    stats = {'ok': 0, 'ex': 0, 'long': 0}
    for person in people:
        status, size, ok, text = search(person['unp'], person['full_name'])
        stats['ok' if ok else 'ex'] += 1
        if size != EMPTY_OK:
            stats['long'] += 1
            found.append({'unp': person['unp'], 'full_name': person['full_name'],
                          'bytes': size, 'body': text[:3000]})
            print('ДЛИННЫЙ ОТВЕТ %s %s — %d Б' % (person['unp'],
                                                 person['full_name'], size))
            print('   ', text[:1500])
    print('\nпроверено: %d, //OK: %d, ответов нестандартной длины: %d'
          % (len(people), stats['ok'], stats['long']))
    with open('/vercel/share/v0-project/data/grp/people_search.json', 'w') as fh:
        json.dump({'checked': len(people), 'stats': stats, 'found': found},
                  fh, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
