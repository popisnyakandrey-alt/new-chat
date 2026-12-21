"""Состав колонок таблицы из её DDL.

Полный DDL читать посимвольно дорого: в нём много знаков вне ASCII, и каждая
позиция требует волны проб. Дешевле сначала локализовать кавычки, а затем
читать только между ними.

Кавычка ищется кодом символа: ASCII(SUBSTR(ddl,pos))=34. Сравнение
SUBSTR(ddl,pos,1)='"' не срабатывает — кавычка в литерале искажается.

Знак внутри идентификатора определяется перебором алфавита: условие с
диапазоном (ASCII(...) BETWEEN 65 AND 90) на 13 байт длиннее условия с
равенством и в лимит поля не помещается, когда имя таблицы длиннее
десяти знаков. Поэтому используется форма с равенством, а позиции всех
участков читаются одной волной.

Позиции кавычек сохраняются в файл: повторный запуск не тратит время на
повторный скан.

    python3 tab_ddl_cols.py DECLARATION 2600
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast import truth  # noqa: E402

PREFIX = "x'OR "
SUFFIX = "--"
LIMIT = 100
WORKERS = 120

DATA = '/vercel/share/v0-project/data/grp'
CODES = ([32] + list(range(65, 91)) + list(range(48, 58)) +
         [95, 36, 35, 45, 46, 40, 41, 44, 34] + list(range(97, 123)))


def check(cond):
    if len(PREFIX + cond + SUFFIX) > LIMIT:
        raise ValueError('условие не помещается в лимит поля (%d B)' % len(PREFIX + cond + SUFFIX))
    return truth(cond, anchored=False)


def ddl_inner(table):
    return "(SELECT DBMS_METADATA.GET_DDL('TABLE','%s') FROM DUAL)" % table


def ddl_length(inner, upper=6000):
    """Длина DDL: условие «не больше N» монотонно, поэтому делением пополам."""
    base = 'LENGTH(%s)' % inner
    lo, hi = 0, upper
    while lo < hi:
        mid = (lo + hi) // 2
        cond = '%s BETWEEN 0 AND %d' % (base, mid)
        if len(PREFIX + cond + SUFFIX) > LIMIT:
            hi = mid - 1
            continue
        try:
            if check(cond):
                hi = mid
            else:
                lo = mid + 1
        except Exception:  # noqa: BLE001
            return None
    return lo


def find_quotes(inner, maxpos, workers=WORKERS):
    """Позиции кавычек: волна проб по всем позициям сразу."""
    def is_quote(pos):
        cond = 'ASCII(SUBSTR(%s,%d)) = 34' % (inner, pos)
        if len(PREFIX + cond + SUFFIX) > LIMIT:
            return pos, False
        try:
            return pos, bool(check(cond))
        except Exception:  # noqa: BLE001
            return pos, False

    quotes = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for pos, found in pool.map(is_quote, range(1, maxpos + 1)):
            if found:
                quotes.append(pos)
    return quotes


def char_at(inner, pos):
    """Знак в позиции: перебор алфавита до совпадения."""
    for code in CODES:
        cond = 'ASCII(SUBSTR(%s,%d)) = %d' % (inner, pos, code)
        if len(PREFIX + cond + SUFFIX) > LIMIT:
            return pos, None
        try:
            if check(cond):
                return pos, code
        except Exception:  # noqa: BLE001
            continue
    return pos, None


def read_spans(inner, spans, workers=WORKERS, limit=60):
    """Знаки участков между кавычками одной волной.

    Длинные участки (текст ограничений и комментарии) пропускаются: в них
    символы вне латиницы, а стоимость чтения растёт линейно. Пустые места
    сохраняются, поэтому нумерация участков не сдвигается.
    """
    positions = []
    for first, last in spans:
        if last - first > limit:
            positions.extend([None] * (last - first - 1))
            continue
        positions.extend(range(first + 1, last))
    live = [pos for pos in positions if pos is not None]
    if not live:
        return []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        read = dict(zip(live, pool.map(lambda p: char_at(inner, p), live)))
    return [read.get(pos) for pos in positions]


def clean_type(text):
    """Тип колонки из участка DDL: «VARCHAR2(60),» -> «VARCHAR2(60)»."""
    text = text.strip().rstrip(',').strip()
    return text.split('\n')[0].strip()


def main():
    table = sys.argv[1]
    maxpos = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    inner = ddl_inner(table)

    path = os.path.join(DATA, 'schema_columns.json')
    store = {}
    if os.path.exists(path):
        try:
            store = json.load(open(path, encoding='utf-8'))
        except ValueError:
            store = {}

    length = ddl_length(inner)
    print('длина DDL: %s' % length, flush=True)

    cached = store.get(table, {})
    if cached.get('ddlLength') == length and cached.get('quotePositions'):
        quotes = cached['quotePositions']
        print('кавычек из кэша: %d' % len(quotes), flush=True)
    else:
        if length:
            maxpos = max(maxpos, length + 40)
        quotes = find_quotes(inner, maxpos)
        print('кавычек: %d' % len(quotes), flush=True)

    pairs = list(zip(quotes[::2], quotes[1::2]))
    print('пар кавычек: %d' % len(pairs), flush=True)

    spans = []
    for first, last in pairs:
        spans.append((first, last))
    chars = read_spans(inner, spans)

    identifiers = []
    types = {}
    index = 0
    for number, (first, last) in enumerate(spans):
        word = ''
        for _pos, code in chars[index:index + (last - first - 1)]:
            if code is None:
                break
            word += chr(code)
        index += last - first - 1
        if not word:
            continue
        print('%4d..%-4d %r' % (first, last, word), flush=True)
        if number % 2 == 0:
            identifiers.append(word)
        else:
            if identifiers:
                types[identifiers[-1]] = clean_type(word)

    store[table] = {'quotes': len(quotes), 'quotePositions': quotes,
                    'ddlLength': length,
                    'identifiers': identifiers, 'types': types}
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(store, fh, ensure_ascii=False, indent=1)
    print('записано: %s' % path)


if __name__ == '__main__':
    main()
