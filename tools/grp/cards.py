"""Сбор карточек приложения по уже выгруженным людям (F-14, канал A).

Поиск по точной паре (УНП + ФИО) возвращает карточку: тело ответа длиннее
107 байт содержит поля карточки — идентификатор записи, числовой статус,
ФИО и УНП. Один запрос на человека вместо 191 слепых.

Дополнительно считается, сколько людей реестра приложение отдаёт публично:
остальные отсеиваются его собственными условиями.

    python3 cards.py [сколько]
"""
import json
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cporacle import post_raw  # noqa: E402

PEOPLE = '/vercel/share/v0-project/data/grp/people.jsonl'
OUT = '/vercel/share/v0-project/data/grp/cards.json'
EMPTY_OK = 107
FIELD_RE = re.compile(r'"([^"]{0,60})"')


def card(unp, fio):
    status, data = post_raw(unp.encode('cp1251'), fio=fio.encode('utf-8'))
    text = data.decode('utf-8', 'replace')
    if '//OK[' not in text or len(data) == EMPTY_OK:
        return None
    body = text[text.find('['):text.rfind(']') + 1]
    fields = FIELD_RE.findall(body)
    # хвост карточки: ['', '<статус>', '<ФИО>', '<УНП>']
    tail = fields[-4:] if len(fields) >= 4 else fields
    return {'bytes': len(data), 'fields': tail}


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    people = []
    with open(PEOPLE) as fh:
        for line in fh:
            line = line.strip()
            if line:
                people.append(json.loads(line))
    if limit:
        people = people[:limit]
    cards = []
    missing = 0
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda p: card(p['unp'], p['full_name']), people))
    for person, res in zip(people, results):
        if res is None:
            missing += 1
            continue
        cards.append({'unp': person['unp'], 'full_name': person['full_name'],
                      'bytes': res['bytes'], 'fields': res['fields']})
    print('проверено: %d, карточек: %d, без карточки: %d'
          % (len(people), len(cards), missing))
    statuses = {}
    for item in cards:
        key = item['fields'][1] if len(item['fields']) > 2 else '?'
        statuses[key] = statuses.get(key, 0) + 1
    print('статусы в карточках:', json.dumps(statuses, ensure_ascii=False))
    print('примеры карточек:')
    for item in cards[:5]:
        print('   ', json.dumps(item['fields'], ensure_ascii=False))
    with open(OUT, 'w') as fh:
        json.dump({'checked': len(people), 'cards': len(cards), 'no_card': missing,
                   'statuses': statuses, 'items': cards}, fh, ensure_ascii=False, indent=1)
    print('сохранено: %s' % OUT)


if __name__ == '__main__':
    main()
