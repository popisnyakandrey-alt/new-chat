"""Массовая выгрузка записей реестра физлиц через слепой канал F-14.

Канал: 14-е значение DTO Search (УНП) → `unp = 'x' OR (<условие>) --`.
Оракул: //OK (истина) против //EX ActionException (ложь).

Устройство выгрузки (v3 — конвейер с обратным давлением):
  * потоки-поискщики находят следующие УНП, пул зондов параллельно читает
    ФИО по позициям: поиск адреса и чтение строки идут одновременно, а не
    по очереди;
  * поиск УНП идёт окном от последнего найденного значения: ширина окна
    держится по расстоянию между соседними УНП (запас ×2), окно расширяется
    вчетверо, если не подошло — 15–20 обращений вместо 28;
  * очередь поиска ограничена: пока читатели не забрали найденное, поиск
    ждёт — иначе темп тратится на записи, которые всё равно не прочитают;
  * буква читается по блоку (строчные → прописные → пробел) и двоичным
    поиском внутри блока: 6–8 обращений вместо 9, значение всегда точное;
  * длину ФИО уточняем диапазоном-подсказкой: 5 обращений вместо 7;
  * темп запросов ограничивается, у поиска и чтения раздельные бюджеты:
    поиск идёт лестницей последовательных запросов и без приоритета
    голодает, а чтение упирается в суммарную частоту;
  * выгрузка возобновляема: строки дописываются в JSONL, состояние цепочек
    сохраняется рядом, при повторном запуске собранное не переспрашивается;
  * итог запуска пишется в people.jsonl.run.json — из него строится
    раздел отчёта «Темп».

Примеры:
    python3 harvest.py --target 20 --out /tmp/people.jsonl
    python3 harvest.py --target 1000 --rate 54 --workers 44 --readers 8 --chains 6
"""
import argparse
import json
import os
import queue
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rows  # noqa: E402
from rows import fast_extract_bytes, oracle  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT_DEFAULT = os.path.join(ROOT, 'data', 'grp', 'people.jsonl')

UNP_MAX = 999999999
MIN_WINDOW = 64


class Rate:
    """Ограничитель темпа: не больше limit запросов в секунду.

    Кредитный бакет с запасом на всплеск: прежний вариант выдавал каждому
    запросу персональный слот и требовал sleep перед каждым обращением —
    при сотнях потоков granularity планировщика съедала темп (фактически
    оставалось ~70 запросов/с вместо заданных 900). Теперь всплеск
    допускается целиком, а средняя частота держится по токенам.
    """

    def __init__(self, limit, name='', burst=0.05):
        self.limit = float(limit)
        self.name = name
        self.burst = max(1.0, self.limit * burst)
        self.count = 0
        self._lock = threading.Lock()
        self._tokens = self.burst
        self._last = time.time()

    def __call__(self):
        with self._lock:
            self.count += 1
            if not self.limit:
                return
            now = time.time()
            self._tokens = min(self.burst, self._tokens + (now - self._last) * self.limit)
            self._last = now
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return
            wait = (1.0 - self._tokens) / self.limit
            self._tokens = 0.0
        time.sleep(wait)


class Gate:
    """Раздельные бюджеты темпа: поиск УНП и чтение ФИО."""

    def __init__(self, finder_limit, reader_limit):
        self.finder = Rate(finder_limit, 'finder')
        self.reader = Rate(reader_limit, 'reader')

    def __call__(self):
        if threading.current_thread().name.startswith('finder'):
            self.finder()
        else:
            self.reader()


def find_min_unp(lo, hi, width=9):
    """Минимальный существующий УНП в диапазоне — двоичный поиск.

    Вызывается только для диапазона, где наличие строки уже доказано,
    поэтому результат — существующий УНП, а не граница диапазона.
    """
    fmt = lambda v: str(v).zfill(width)
    while lo < hi:
        mid = (lo + hi) // 2
        if oracle("UNP BETWEEN '%s' AND '%s'" % (fmt(lo), fmt(mid))):
            hi = mid
        else:
            lo = mid + 1
    return fmt(lo)


def next_unp(state, chain, width=9):
    """Следующий УНП цепочки либо None, если цепочка исчерпана.

    Первый поиск идёт по всему диапазону цепочки, дальше — окном от
    последнего найденного значения: ширина окна держится по наблюдённому
    расстоянию между соседними УНП (запас ×2) и расширяется, если не
    подошло.
    """
    fmt = lambda v: str(v).zfill(width)
    lo_bound, hi_bound = chain
    last = state.get('lo')
    if last is None:
        if not oracle("UNP BETWEEN '%s' AND '%s'" % (fmt(lo_bound), fmt(hi_bound))):
            return None
        value = find_min_unp(lo_bound, hi_bound, width=width)
        state['lo'] = value
        state['gap'] = 0
        return value

    prev = int(last)
    start = prev + 1
    if start > hi_bound:
        return None
    window = max(MIN_WINDOW, int(state.get('gap') or 0) * 2)
    while True:
        end = min(start + window - 1, hi_bound)
        if oracle("UNP BETWEEN '%s' AND '%s'" % (fmt(start), fmt(end))):
            value = find_min_unp(start, end, width=width)
            state['lo'] = value
            # Расстояние между соседними УНП — им меряется следующее окно.
            state['gap'] = int(value) - prev
            return value
        if end >= hi_bound:
            return None
        window *= 4


def chain_ranges(chains=4, total=UNP_MAX):
    """Разбиение диапазона УНП на независимые цепочки."""
    step = total // chains
    return [(i * step, (i + 1) * step - 1) for i in range(chains)]


def load_done(path):
    """Уже собранные строки (возобновление после прерывания)."""
    done = []
    if not os.path.exists(path):
        return done
    with open(path, encoding='utf8') as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                done.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return done


def load_states(path, ranges):
    """Состояние цепочек из файла — с проверкой попадания в диапазон."""
    states = []
    if os.path.exists(path):
        try:
            with open(path, encoding='utf8') as fh:
                saved = json.load(fh)
            states = saved.get('chains') or []
        except (OSError, json.JSONDecodeError):
            states = []
    if len(states) != len(ranges):
        return [{'lo': None, 'gap': 0} for _ in ranges]
    for state, (lo_bound, hi_bound) in zip(states, ranges):
        if state.get('lo') is not None and not (lo_bound <= int(state['lo']) <= hi_bound):
            state.update({'lo': None, 'gap': 0})
    return states


def save_states(path, states):
    with open(path, 'w', encoding='utf8') as fh:
        json.dump({'chains': states, 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())},
                  fh, ensure_ascii=False)


def harvest(target, out_path, workers=44, chains=6, rate=54.0, finder_share=0.15,
            readers=8, width=9, log=None):
    """Сбор записей до target. Возвращает список собранного."""
    gate = Gate(rate * finder_share, rate * (1 - finder_share))
    rows.HOOK = gate

    done = load_done(out_path)
    have = len(done)
    if have >= target:
        return done

    state_path = out_path + '.state.json'
    ranges = chain_ranges(chains=chains)
    states = load_states(state_path, ranges)

    started = time.time()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    stop = threading.Event()
    known = {item.get('unp') for item in done}
    write_lock = threading.Lock()
    pending = queue.Queue()
    queue_high = max(readers, 4)
    searches = [0]

    def report():
        elapsed = time.time() - started
        got = len(done) - have
        per_min = got / elapsed * 60 if elapsed else 0
        left = target - len(done)
        eta = left / (got / elapsed) if got and elapsed else 0
        if log:
            reqs = rows.STATS['requests']
            lat = rows.STATS['seconds'] / reqs if reqs else 0
            live = (reqs / elapsed * lat) if elapsed else 0
            log('собрано %d/%d  запросов %d (поиск %d на %d поисков, чтение %d)  %.0f запросов/с  '
                'задержка %.2fs  в работе %.0f  темп %.1f зап/мин  осталось ~%.0f мин'
                % (len(done), target, reqs, gate.finder.count, searches[0], gate.reader.count,
                   reqs / elapsed if elapsed else 0, lat, live, per_min, eta / 60))

    def finder(index):
        chain = ranges[index]
        state = states[index]
        while not stop.is_set():
            # Обратное давление: очередь не должна расти бесконечно —
            # иначе поиск тратит бюджет темпа на записи, которые читатели
            # всё равно не успеют взять.
            while not stop.is_set() and pending.qsize() > queue_high:
                time.sleep(0.2)
            unp = next_unp(state, chain, width=width)
            if unp is None:
                return
            searches[0] += 1
            with write_lock:
                if unp in known:
                    continue
            pending.put(unp)

    def reader(pool):
        while not stop.is_set():
            try:
                unp = pending.get(timeout=0.5)
            except queue.Empty:
                continue
            with write_lock:
                if len(done) >= target:
                    stop.set()
                    return
            name = fast_extract_bytes('FULL_NAME', prefix="UNP='%s'" % unp, pool=pool)
            person = {'unp': unp, 'full_name': name,
                      'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
            with write_lock:
                if len(done) >= target:
                    stop.set()
                    return
                with open(out_path, 'a', encoding='utf8') as fh:
                    fh.write(json.dumps(person, ensure_ascii=False) + '\n')
                done.append(person)
                known.add(unp)
                save_states(state_path, states)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        readers_pool = ThreadPoolExecutor(max_workers=readers,
                                         thread_name_prefix='reader')
        finders_pool = ThreadPoolExecutor(max_workers=chains,
                                          thread_name_prefix='finder')
        reader_futures = [readers_pool.submit(reader, pool) for _ in range(readers)]
        finder_futures = [finders_pool.submit(finder, i) for i in range(len(ranges))]
        try:
            while any(not f.done() for f in reader_futures) or any(not f.done() for f in finder_futures):
                time.sleep(2)
                with write_lock:
                    if len(done) >= target:
                        stop.set()
                report()
        except KeyboardInterrupt:
            stop.set()
            log and log('остановлено по сигналу')
        stop.set()
        for f in reader_futures:
            f.result()
        for f in finder_futures:
            f.result()
        readers_pool.shutdown(wait=True)
        finders_pool.shutdown(wait=True)

    save_states(state_path, states)
    cfg = {'workers': workers, 'readers': readers, 'chains': chains,
           'rate': rate, 'finder_share': finder_share}
    save_run_stats(out_path, started, done, have, gate, searches[0], cfg)
    return done


def save_run_stats(out_path, started, done, have, gate, searches, cfg):
    """Итоги запуска рядом с выгрузкой — на них строится раздел «Темп»."""
    elapsed = max(time.time() - started, 0.001)
    got = max(len(done) - have, 0)
    reqs = rows.STATS['requests']
    lat = rows.STATS['seconds'] / reqs if reqs else 0
    stats = {
        'generatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'seconds': round(elapsed, 1),
        'records': got,
        'requests': reqs,
        'searchRequests': gate.finder.count,
        'readRequests': gate.reader.count,
        'searches': searches,
        'requestsPerRecord': round(reqs / got, 1) if got else 0,
        'searchPerRecord': round(gate.finder.count / got, 1) if got else 0,
        'readPerRecord': round(gate.reader.count / got, 1) if got else 0,
        'requestsPerSecond': round(reqs / elapsed, 1),
        'latencySeconds': round(lat, 3),
        'concurrency': round(reqs / elapsed * lat, 1),
        'recordsPerMinute': round(got / elapsed * 60, 1),
        'config': {
            'workers': cfg.get('workers'),
            'readers': cfg.get('readers'),
            'chains': cfg.get('chains'),
            'rate': cfg.get('rate'),
            'finderShare': cfg.get('finder_share'),
        },
    }
    path = out_path + '.run.json'
    with open(path, 'w', encoding='utf8') as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=2)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--target', type=int, default=20, help='сколько записей собрать')
    ap.add_argument('--out', default=OUT_DEFAULT)
    ap.add_argument('--workers', type=int, default=44, help='потоков чтения ФИО')
    ap.add_argument('--readers', type=int, default=8, help='потоков сборки записи')
    ap.add_argument('--chains', type=int, default=6, help='независимых цепочек УНП')
    ap.add_argument('--rate', type=float, default=54.0, help='запросов в секунду (0 — без лимита)')
    ap.add_argument('--finder-share', type=float, default=0.15,
                    help='доля темпа, зарезервированная за поиск УНП')
    ap.add_argument('--width', type=int, default=9, help='разрядность УНП')
    args = ap.parse_args()

    done = harvest(args.target, args.out, workers=args.workers, chains=args.chains,
                   rate=args.rate, finder_share=args.finder_share, readers=args.readers,
                   width=args.width, log=lambda m: print(m, flush=True))
    print('собрано %d записей в %s' % (len(done), args.out))


if __name__ == '__main__':
    main()
