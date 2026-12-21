"""Чтение исходников приложения по паре «объект + номер строки».

В USER_SOURCE номер строки LINE повторяется у разных объектов, поэтому
одним LINE строка не адресуется: MIN(TEXT) непригоден (TEXT имеет тип LONG,
агрегат по нему даёт ORA-00997), а скалярный подзапрос по LINE падает с
ORA-01427. Путь рабочий такой:

  1. булевом каналом находится множество LINE, где встречается токен;
  2. для такого LINE имя объекта берётся как MIN(NAME) — TEXT тут не
     участвует, так что агрегат по имени законен;
  3. строка читается по паре (NAME, LINE) — на этом наборе строка ровно одна.

Длина имени и текста строки меряются через LENGTH, символы читаются
двоичным поиском по ASCII.

    python3 source_read.py names PASP         # объекты, где встречается токен
    python3 source_read.py src ИМЯ 134        # текст строки объекта
    python3 source_read.py range ИМЯ 120 160  # диапазон строк объекта
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402
from inventory import count_of, fits  # noqa: E402
from source_text import RATE, WORKERS, safe_truth  # noqa: E402
from source_text import read_text  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'data', 'grp', 'source_read.json')

inventory.GATE.rate = RATE


def name_inner(line, token=None):
    """Имя объекта, у которого есть строка LINE.

    Имя берётся без привязки к токену: условие с INSTR(TEXT,...) не помещается
    в лимит поля вместе с чтением символа. Привязка проверяется отдельно —
    условием по паре (NAME, LINE) с подсчётом строк.
    """
    if token:
        return ("(SELECT MIN(NAME) FROM USER_SOURCE WHERE LINE=%d AND INSTR(TEXT,'%s')!=0)"
                % (line, token))
    return "(SELECT MIN(NAME) FROM USER_SOURCE WHERE LINE=%d)" % line


def text_inner(name, line):
    """Текст строки LINE объекта NAME."""
    return ("(SELECT TEXT FROM USER_SOURCE WHERE NAME='%s' AND LINE=%d)" % (name, line))


def token_lines(token, maxline=1200, workers=WORKERS):
    """Номера строк, где встречается токен.

    Обращаться к TEXT напрямую в контексте запроса приложения нельзя:
    такого столбца в его FROM нет, и Oracle отвечает ORA-00904. Поэтому
    условие считает строки подзапросом — он выполняется в своём контексте.
    """
    def one(line):
        cond = ("(SELECT COUNT(*) FROM USER_SOURCE WHERE LINE=%d AND INSTR(TEXT,'%s')!=0)!=0"
                % (line, token))
        if not fits(cond):
            return None
        inventory.GATE.wait()
        try:
            return line if safe_truth(cond) else None
        except RuntimeError:
            return None

    hits = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for res in pool.map(one, range(1, maxline + 1)):
            if res:
                hits.append(res)
    return hits


def read_name(line, token=None, maxlen=40):
    """Имя объекта для строки LINE (пусто — имя не поместилось в лимит поля)."""
    inner = name_inner(line, token)
    if not fits('ASCII(SUBSTR(%s,1)) BETWEEN 32 AND 126' % inner):
        return ''
    try:
        return read_text(inner, maxlen=maxlen)
    except SystemExit:
        return ''


def has_token(name, line, token):
    """Есть ли токен в строке LINE объекта NAME (условие по паре)."""
    cond = ("(SELECT COUNT(*) FROM USER_SOURCE WHERE NAME='%s' AND LINE=%d "
            "AND INSTR(TEXT,'%s')!=0)!=0" % (name, line, token))
    if not fits(cond):
        return None
    inventory.GATE.wait()
    try:
        return safe_truth(cond)
    except RuntimeError:
        return None


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'names'
    arg = sys.argv[2] if len(sys.argv) > 2 else 'PASP'
    result = {'mode': mode, 'arg': arg}

    if mode == 'names':
        token = arg
        lines = token_lines(token)
        names = {}
        for line in lines:
            name = read_name(line)
            hit = has_token(name, line, token) if name else None
            names.setdefault(name, []).append(line)
            print('строка %-5d объект %-28r токен в паре: %s' % (line, name, hit), flush=True)
        result['lines'] = lines
        result['names'] = names
    elif mode == 'name':
        line = int(arg)
        name = read_name(line)
        print('строка %d -> объект %r' % (line, name))
        result['line'] = line
        result['name'] = name
    elif mode == 'check':
        name, line, token = arg, int(sys.argv[3]), sys.argv[4]
        hit = has_token(name, line, token)
        print('%r строка %d: токен %r -> %s' % (name, line, token, hit))
        result['hit'] = hit
    elif mode == 'src':
        name, line = arg, int(sys.argv[3])
        text = read_text(text_inner(name, line), maxlen=400)
        result['name'] = name
        result['line'] = line
        result['text'] = text
        print(repr(text))
    elif mode == 'range':
        name = arg
        first, last = int(sys.argv[3]), int(sys.argv[4])
        lines = []
        for line in range(first, last + 1):
            try:
                text = read_text(text_inner(name, line), maxlen=400)
            except SystemExit as exc:
                print('строка %d: %s' % (line, exc), flush=True)
                continue
            lines.append({'line': line, 'text': text})
            print('%4d: %s' % (line, text), flush=True)
        result['name'] = name
        result['lines'] = lines
    else:
        print('неизвестный режим: %s' % mode)
        return

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=1)
    print('\nсохранено: %s' % OUT)


if __name__ == '__main__':
    main()
