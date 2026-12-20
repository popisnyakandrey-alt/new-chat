"""Parallel worker pool for the blind SQLi oracle.

Each worker owns its own Client (own cookie jar / TLS session), so the WAF
challenge is solved once per worker instead of once per request.
"""
import json, threading, queue, sys, time, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from oracle import Client

DUMP = os.environ.get('ED_DUMP', os.path.join(HERE, 'data'))


def run_jobs(jobs, workers=6, outfile=None, label='', resume=True, on_done=None):
    """jobs: list of (key, fn(client) -> value). Returns {key: value}.

    on_done(key, value) is called under the pool lock as soon as a job
    finishes, so a long run can write its results out as it goes instead of
    only at the end.
    """
    q = queue.Queue()
    results = {}
    lock = threading.Lock()
    done = [0]
    t0 = time.time()

    if outfile and resume and os.path.exists(outfile):
        try:
            results = json.load(open(outfile))
        except Exception:
            results = {}

    pending = [j for j in jobs if str(j[0]) not in results]
    for j in pending:
        q.put(j)

    def worker(wid):
        c = Client()
        while True:
            try:
                key, fn = q.get_nowait()
            except queue.Empty:
                break
            try:
                v = fn(c)
            except Exception as e:
                v = 'ERR:%s' % e
            with lock:
                results[str(key)] = v
                done[0] += 1
                el = time.time() - t0
                rate = done[0] / el if el else 0
                print('[%s] %d/%d %-30s %s  (%.0fs, %.1f req/s)' % (
                    label, done[0], len(pending), key, v, el, rate), flush=True)
                if outfile:
                    os.makedirs(os.path.dirname(outfile), exist_ok=True)
                    with open(outfile, 'w') as fh:
                        json.dump(results, fh, ensure_ascii=False, indent=1)
                if on_done:
                    try:
                        on_done(str(key), v)
                    except Exception as e:
                        print('[%s] on_done failed: %s' % (label, e), flush=True)
            q.task_done()

    ths = [threading.Thread(target=worker, args=(i,)) for i in range(workers)]
    [t.start() for t in ths]
    [t.join() for t in ths]
    return results
