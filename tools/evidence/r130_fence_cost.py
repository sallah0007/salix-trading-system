"""R130 item 3 (SIM; CODER_AUTHORED_EXECUTION; measurements on this machine, not a benchmark claim): per-instrument advisory fence versus one database write lock for the same job. Prints median microseconds."""
import os, sqlite3, statistics, sys, tempfile, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T
KW = dict(volume=19, time_s=1, provider="P", server="S", epoch="e")
def new(): return T(os.path.join(tempfile.mkdtemp(), "t.db"))
def med(f, n):
    xs = []
    for i in range(n): t = time.perf_counter(); f(i); xs.append((time.perf_counter() - t) * 1e6)
    return round(statistics.median(xs), 1)
j = new(); print("append median us (shared fence taken per append):", med(lambda i: j.append("XAUUSD", i, 1000 + i, 1.0 + i, 2.0, 1.0, 1.0, 2, False, **KW), 400))
j = new(); j._appending = lambda ins: __import__("contextlib").nullcontext(); print("append median us (fence bypassed, same code otherwise):", med(lambda i: j.append("XAUUSD", i, 1000 + i, 1.0 + i, 2.0, 1.0, 1.0, 2, False, **KW), 400))
for n in (4, 100, 1000):
    j = new()
    for i in range(n): j.append("XAUUSD", i, 1000 + i, 1.0 + i, 2.0, 1.0, 1.0, 2, False, **KW)
    print("verify %d stored offers (full-field) ms:" % n, round(med(lambda _: [j.verify_offer("XAUUSD", i, 1000 + i, 1.0 + i, 2.0, 1.0, 1.0, 2, False, **KW) for i in range(n)], 5) / 1000, 2))
def blocked(kind):
    j = new(); j.append("XAUUSD", 0, 1000, 1.0, 2.0, 1.0, 1.0, 2, False, **KW); ready = threading.Event(); go = threading.Event(); out = {}
    def holder():
        if kind == "fence":
            with j.fence({"XAUUSD"}): ready.set(); go.wait(5)
        else:
            c = sqlite3.connect(j.path, timeout=30, isolation_level=None); c.execute("BEGIN IMMEDIATE"); ready.set(); go.wait(5); c.execute("ROLLBACK"); c.close()
    t = threading.Thread(target=holder); t.start(); ready.wait(5)
    def other():
        t0 = time.perf_counter(); j.append("EURUSD", 1, 1000, 1.1, 2.0, 1.0, 1.0, 2, False, **KW); out["eur_ms"] = round((time.perf_counter() - t0) * 1e3, 1)
    o = threading.Thread(target=other); o.start(); time.sleep(0.3); go.set(); o.join(); t.join(); return out["eur_ms"]
print("unrelated EURUSD append wait while the effect holds for 300 ms, per-instrument fence ms:", blocked("fence")); print("same, one database write lock (the transactional alternative) ms:", blocked("db"))
