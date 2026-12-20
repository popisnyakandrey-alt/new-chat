"""Разведка: есть ли адресные сведения о физлице и где они лежат (F-14).

Три независимые проверки:

1. Профиль колонок реестра физлиц REESTRFL_RN по типу и длине — короткие
   условия на USER_TAB_COLUMNS, помещаются в лимит поля.
2. Квалифицированные ссылки вида REESTRFL_RN.ADDRESS — проверка наличия
   колонки в конкретной таблице, где имена в любом регистре и длине.
3. Для каждой адресной колонки: сколько таблиц её содержат и как называется
   первая из них (MIN(TABLE_NAME) читается посимвольно).
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, '/vercel/share/v0-project/tools/grp')
from inventory import GATE, fits, truth  # noqa: E402

OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   '..', '..', 'data', 'grp', 'person_fields.json'))
WORKERS = 20
ALPHA = [chr(c) for c in range(ord('A'), ord('Z') + 1)]
ALPHA += [str(d) for d in range(10)] + ['_']


def run(conds):
    """Параллельный прогон условий: [(метка, условие)] -> {метка: bool}."""
    def one(item):
        label, cond = item
        if not fits(cond):
            return label, None
        GATE.wait()
        try:
            return label, truth(cond)
        except Exception as exc:
            return label, 'ошибка: %s' % exc

    out = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        for label, ok in pool.map(one, conds):
            out[label] = ok
    return out


def chunk_cond(inner, pos, chunk):
    if len(chunk) == 1:
        return "SUBSTR(%s,%d,1)='%s'" % (inner, pos, chunk[0])
    return 'SUBSTR(%s,%d,1) IN (%s)' % (inner, pos, ','.join("'%s'" % c for c in chunk))


def read_name(inner, maxlen=30):
    """Имя из скалярного подзапроса: посимвольно, кусочными сравнениями."""
    out = []
    for pos in range(1, maxlen + 1):
        found = None
        for i in range(0, len(ALPHA), 2):
            chunk = ALPHA[i:i + 2]
            cond = chunk_cond(inner, pos, chunk)
            if not fits(cond):
                return ''.join(out)
            GATE.wait()
            if not truth(cond):
                continue
            for ch in chunk:
                cond1 = chunk_cond(inner, pos, [ch])
                if not fits(cond1):
                    return ''.join(out)
                GATE.wait()
                if truth(cond1):
                    found = ch
                    break
            if found:
                break
        if not found:
            break
        out.append(found)
    return ''.join(out)


def profile_table(table):
    """Профиль колонок: типы и длины — короткими условиями."""
    conds = []
    for dtype in ['VARCHAR2', 'NUMBER', 'DATE', 'CHAR', 'TIMESTAMP', 'CLOB']:
        conds.append(('type:%s' % dtype,
                      "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='%s' AND DATA_TYPE='%s')"
                      % (table, dtype)))
    for length in [1, 2, 3, 5, 9, 10, 11, 14, 20, 30, 36, 40, 50, 60, 100, 150, 200, 255, 1000]:
        conds.append(('len:%d' % length,
                      "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='%s' AND DATA_LENGTH=%d)"
                      % (table, length)))
    conds.append(('nullables', "(SELECT COUNT(*) FROM USER_TAB_COLUMNS WHERE TABLE_NAME='%s' AND NULLABLE='Y')" % table))
    return run(conds)


def main():
    doc = {'generatedAt': __import__('time').strftime('%Y-%m-%dT%H:%M:%SZ', __import__('time').gmtime()),
           'tables': {}}

    print('=== 1. профиль REESTRFL_RN ===', flush=True)
    prof = profile_table('REESTRFL_RN')
    for label, ok in prof.items():
        if ok is True:
            print('  %-14s есть' % label, flush=True)
    doc['tables']['REESTRFL_RN'] = {'profile': {k: v for k, v in prof.items() if v is True}}

    print('=== 2. квалифицированные ссылки на колонки ===', flush=True)
    cands = ['ADDRESS', 'ADRES', 'ADRESS', 'ADDR', 'CITY', 'OBLAST', 'DISTRICT', 'DOM',
             'KVARTIRA', 'INDEX', 'PHONE', 'TEL', 'EMAIL', 'ID', 'SEX', 'BIRTH', 'BIRTHDATE',
             'DATE_REG', 'STATE', 'TYPE', 'NOTE', 'COMMENT', 'DOC', 'PASSPORT', 'FULL_NAME',
             'NAME', 'FIO', 'REGION', 'STREET', 'NAS_PUNKT', 'GOROD', 'ULITSA']
    conds = []
    for col in cands:
        for table in ['REESTRFL_RN', 'DECLARATION']:
            conds.append(('%s.%s' % (table, col),
                          "%s.%s IS NOT NULL OR %s.%s IS NULL" % (table, col, table, col)))
    res = run(conds)
    hits = {}
    for label, ok in res.items():
        if ok is True:
            table, col = label.split('.', 1)
            hits.setdefault(table, []).append(col)
            print('  ВИДНА  %s' % label, flush=True)
        elif isinstance(ok, str):
            print('  %-28s %s' % (label, ok), flush=True)
    doc['scopeQualified'] = hits

    print('=== 3. где лежат адресные колонки ===', flush=True)
    address_cols = ['ADDRESS', 'ADRES', 'CITY', 'OBLAST', 'DISTRICT', 'DOM', 'KVARTIRA',
                    'PHONE', 'TEL', 'EMAIL', 'ID']
    conds = []
    for col in address_cols:
        conds.append(('tables:%s' % col,
                      "(SELECT COUNT(DISTINCT TABLE_NAME) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s')" % col))
    res = run(conds)
    owners = {}
    for label, ok in res.items():
        col = label.split(':', 1)[1]
        owners[col] = ok
        print('  %-10s таблиц: %s' % (col, ok), flush=True)
    doc['addressColumns'] = owners

    print('=== 4. имена таблиц-владельцев ===', flush=True)
    named = {}
    for col in address_cols:
        inner = "SELECT MIN(TABLE_NAME) FROM USER_TAB_COLUMNS WHERE COLUMN_NAME='%s'" % col
        name = read_name(inner, maxlen=24)
        named[col] = name
        print('  %-10s -> %s' % (col, name or 'не читается'), flush=True)
    doc['addressOwners'] = named

    print('=== 5. есть ли в этих таблицах UNP ===', flush=True)
    conds = []
    for col, name in named.items():
        if not name:
            continue
        conds.append(('%s.UNP' % name,
                      "EXISTS(SELECT 1 FROM USER_TAB_COLUMNS WHERE TABLE_NAME='%s' AND COLUMN_NAME='UNP')" % name))
        conds.append(('%s.FULL_NAME' % name,
                      "EXISTS(SELECT 1 FROM USER_TAB_COLUMNS WHERE TABLE_NAME='%s' AND COLUMN_NAME='FULL_NAME')" % name))
    res = run(conds)
    links = {}
    for label, ok in res.items():
        if ok is True:
            table, col = label.split('.', 1)
            links.setdefault(table, []).append(col)
            print('  %-28s ЕСТЬ' % label, flush=True)
    doc['addressTablesWithPerson'] = links

    with open(OUT, 'w', encoding='utf8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print('\nсохранено: %s' % OUT)


if __name__ == '__main__':
    main()
