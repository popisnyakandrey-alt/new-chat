"""Инвентарь имён колонок схемы: дерево префиксов по USER_TAB_COLUMNS.

Два требования к условию, из-за которых прежние пробы молчали:
  * скалярный счётчик без BETWEEN не является предикатом — Oracle трактует
    его как ошибку, и ошибка неотличима от пустой выборки;
  * подзапрос в SUBSTR обязан быть в скобках.

Форма: (SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE SUBSTR(COLUMN_NAME,1,n)='префикс')
BETWEEN 1 AND 9999 — длина условия помещается в лимит поля до n=8.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import GATE, fits, truth  # noqa: E402

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   '..', '..', 'data', 'grp', 'columns_tree.json'))
ALPHA = [chr(c) for c in range(ord('A'), ord('Z') + 1)]
ALPHA += [chr(c) for c in range(ord('a'), ord('z') + 1)]
ALPHA += [str(d) for d in range(10)] + ['_']
WORKERS = 20
RATE = 45.0


def count_prefix(prefix):
    """Число колонок схемы с именем, начинающимся на префикс."""
    cond = ("(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE SUBSTR(COLUMN_NAME,1,%d)='%s')"
            " BETWEEN 1 AND 99999" % (len(prefix), prefix))
    if not fits(cond):
        return None
    GATE.wait()
    try:
        return 1 if truth(cond) else 0
    except Exception:
        return None


def count_prefixes(prefixes):
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(count_prefix, prefixes))


def full_name(prefix, limit=40):
    """Полное имя: префикс расширяется, пока он уникален."""
    name = prefix
    for _ in range(limit):
        if count_prefix(name) != 1:
            break
        nxt = count_prefixes([name + ch for ch in ALPHA])
        extended = [name + ch for ch, cnt in zip(ALPHA, nxt) if cnt]
        if not extended:
            break
        if len(extended) == 1:
            name = extended[0]
            continue
        # ветвление: берём каждую ветку отдельно
        return name, extended
    return name, None


def main():
    names = []
    frontier = list(ALPHA)
    level = 1
    while frontier and level <= 12:
        counts = count_prefixes(frontier)
        next_frontier = []
        for prefix, cnt in zip(frontier, counts):
            if not cnt:
                continue
            name, branches = full_name(prefix)
            if branches is None:
                names.append(name)
            else:
                next_frontier.extend(branches)
        print('уровень %d: префиксов %d, найдено имён %d' % (level, len(frontier), len(names)), flush=True)
        frontier = next_frontier
        level += 1

    names = sorted(set(names))
    print('уникальных имён колонок: %d' % len(names))
    doc = {'generatedAt': __import__('time').strftime('%Y-%m-%dT%H:%M:%SZ', __import__('time').gmtime()),
           'count': len(names),
           'names': names}
    with open(OUT, 'w', encoding='utf8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('сохранено: %s' % OUT)


if __name__ == '__main__':
    main()
