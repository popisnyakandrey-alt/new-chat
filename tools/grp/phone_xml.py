"""Последний заход по телефону: остаточные пути после прогона по колонкам.

Что осталось непроверенным после tools/grp/phone_probe.py:
  * TNS11001 — по цифровой части УНП (CUNP числовой, а УНП CE6189161 буквенный);
  * XML-блобы (XMLADR, XMLPASP, VXML) — телефон может лежать не в отдельной
    колонке, а внутри XML-документа; ищем по подстроке '+375' через INSTR.

Пример:
    python3 phone_xml.py --unp CE6189161 --cln 7082073A002PB7 --budget 240
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import person_all as pa  # noqa: E402
import phone_probe as pp  # noqa: E402

ROOT = pa.ROOT
LOGPATH = os.path.join(ROOT, 'data', 'grp', 'phone_xml.log')
OUTPATH = os.path.join(ROOT, 'data', 'grp', 'phone_xml.json')

UNP = pa.UNP
FIO = pa.FIO
CLN = pa.CLN
DIGITS = ''


def targets(digits, cln):
    """(таблица, колонка, ключ, подстрока) — None означает «есть значение»."""
    return [
        ('TNS11001', 'CNOSITEL', "CUNP='%s'" % digits, None),
        ('TNS11001', 'CNOSITEL', 'CUNP=%s' % digits, None),
        ('TNS04001', 'XMLADR', 'CUNPF=UNP', '+375'),
        ('TNS04001', 'XMLPASP', 'CUNPF=UNP', '+375'),
        ('TNS04001', 'XMLADR', 'CUNPF=UNP', 'phone'),
        ('TNS04011', 'XMLADR', 'CUNPF=UNP', '+375'),
        ('TNS04011', 'XMLPASP', 'CUNPF=UNP', '+375'),
        ('TNS04004', 'XMLADR', "CLN='%s'" % cln, '+375'),
        ('TNS11001', 'VXML', "CUNP='%s'" % digits, '+375'),
        ('TNS11001', 'VXML', "CUNP='%s'" % digits, None),
    ]


def log(msg):
    with open(LOGPATH, 'a', encoding='utf-8') as fh:
        fh.write('%s  %s\n' % (time.strftime('%H:%M:%S'), msg))
        fh.flush()
    print(msg, flush=True)


def main():
    global UNP, FIO, CLN, OUTPATH
    budget = 240.0
    args = sys.argv[1:]
    for i, arg in enumerate(args):
        if arg == '--unp' and i + 1 < len(args):
            UNP = args[i + 1]
        elif arg == '--fio' and i + 1 < len(args):
            FIO = args[i + 1]
        elif arg == '--cln' and i + 1 < len(args):
            CLN = args[i + 1]
        elif arg == '--budget' and i + 1 < len(args):
            budget = float(args[i + 1])
        elif arg == '--out' and i + 1 < len(args):
            OUTPATH = args[i + 1]
    pa.UNP, pa.FIO, pa.CLN = UNP, FIO, CLN
    pp.UNP, pp.FIO, pp.CLN = UNP, FIO, CLN
    pa.DEADLINE[0] = time.time() + budget
    started = time.time()
    digits = ''.join(ch for ch in UNP if ch.isdigit())

    log('субъект %s / %s, цифровая часть УНП: %s' % (UNP, FIO, digits))
    hits = []
    for table, column, key, needle in targets(digits, CLN):
        if pa.out_of_time():
            log('  время вышло')
            break
        expr = '(SELECT MIN(%s) FROM %s WHERE %s)' % (column, table, key)
        if needle:
            cond = "INSTR(%s,'%s')BETWEEN 1 AND 999" % (expr, needle)
        else:
            cond = 'LENGTH(%s)BETWEEN 1 AND 999' % expr
        if not pp.fits(cond):
            log('  %-12s %-8s %-20s → не помещается' % (table, column, key))
            continue
        try:
            ok = pp.oracle(cond)
        except Exception as exc:
            log('  %-12s %-8s %-20s → ошибка: %s' % (table, column, key, str(exc)[:60]))
            continue
        log('  %-12s %-8s %-20s %s → %s'
            % (table, column, key, ('[%s]' % needle) if needle else '', 'ЕСТЬ' if ok else 'нет'))
        if ok:
            hits.append({'table': table, 'column': column, 'key': key, 'needle': needle})

    doc = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'subject': {'unp': UNP, 'fio': FIO, 'cln': CLN, 'digits': digits},
        'hits': hits,
        'requests': pa.STATS['requests'],
        'seconds': round(time.time() - started, 1),
    }
    with open(OUTPATH, 'w', encoding='utf-8') as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    log('итого: попаданий %d, запросов %d, время %.1f s'
        % (len(hits), pa.STATS['requests'], doc['seconds']))


if __name__ == '__main__':
    main()
