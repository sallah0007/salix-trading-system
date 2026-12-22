"""R126 (SIM ONLY; CODER_AUTHORED; SYNTHETIC ticks only; `qualified` False; NOT broker data, NOT a rights or volume authority, NOT an appointed capture source): an append-only durable SQLite journal of ORIGINAL native ticks per instrument, independent of any 15-minute delivery. Properties (each tested in `test_r126_tick_journal`): same-millisecond DISTINCT events are all kept (the event identity is the full content plus the source sequence); a true retry (identical content) is an idempotent no-op counted as a retry; the same source sequence with DIFFERENT content is a recorded CONFLICT, never an overwrite; gaps in the per-instrument source sequence are listed and a backfill fills them in time order; second and minute readbacks; tick COUNT and actual VOLUME are separate numbers; a capacity limit is an explicit hold (no silent drop) and capture counters are separate from the audit capacity; a backup restores to the same ordered digest; instruments never leak into each other."""
import hashlib, json, sqlite3
from stage_a.errors import Refusal
def _hold(code, why=""): raise Refusal(str(why), code="SIM_TICK_JOURNAL_" + code)
def _h(*p): return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
FIELDS = ("time_msc", "bid", "ask", "last", "volume_real", "flags")
class TickJournal:
    def __init__(self, path, capacity=None):
        if type(path) is not str or not path or (capacity is not None and (type(capacity) is not int or capacity < 1)): _hold("MALFORMED")
        self.path, self.capacity = path, capacity
        c = self._c(); c.executescript("CREATE TABLE IF NOT EXISTS ticks(jseq INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, src_seq INTEGER NOT NULL, time_msc INTEGER NOT NULL, bid REAL, ask REAL, last REAL, volume_real REAL NOT NULL, flags INTEGER NOT NULL, eid TEXT NOT NULL, backfill INTEGER NOT NULL, UNIQUE(instrument, src_seq));"
            "CREATE TABLE IF NOT EXISTS conflicts(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT, src_seq INTEGER, kept TEXT, offered TEXT);CREATE TABLE IF NOT EXISTS counters(k TEXT PRIMARY KEY, v INTEGER NOT NULL);"); c.commit(); c.close()
    def _c(self): return sqlite3.connect(self.path, timeout=30, isolation_level=None)
    def _bump(self, c, k): c.execute("INSERT INTO counters(k, v) VALUES(?, 1) ON CONFLICT(k) DO UPDATE SET v = v + 1", (k,))
    def append(self, instrument, src_seq, time_msc, bid, ask, last, volume_real, flags=0, backfill=False):
        if type(instrument) is not str or not instrument or type(src_seq) is not int or isinstance(src_seq, bool) or src_seq < 0 or type(time_msc) is not int or isinstance(time_msc, bool) or time_msc < 0 or type(volume_real) not in (int, float) or volume_real < 0 or type(flags) is not int: _hold("TICK_MALFORMED", instrument)
        eid = _h(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags); c = self._c()
        try:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT eid FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if row is not None:
                if row[0] == eid: self._bump(c, "retries"); c.execute("COMMIT"); return "RETRY"
                c.execute("INSERT INTO conflicts(instrument, src_seq, kept, offered) VALUES(?,?,?,?)", (instrument, src_seq, row[0], eid)); self._bump(c, "conflicts"); c.execute("COMMIT"); return "CONFLICT"
            if self.capacity is not None and c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0] >= self.capacity: c.execute("ROLLBACK"); _hold("CAPACITY_HELD", instrument)      # an explicit hold: the tick is NOT silently dropped, the caller still holds it
            c.execute("INSERT INTO ticks(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, eid, backfill) VALUES(?,?,?,?,?,?,?,?,?,?)", (instrument, src_seq, time_msc, bid, ask, last, float(volume_real), flags, eid, 1 if backfill else 0)); self._bump(c, "captured"); c.execute("COMMIT"); return "STORED"
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: c.close()
    def ticks(self, instrument, start_msc=0, end_msc=None):
        c = self._c()
        try: return [dict(zip(("src_seq",) + FIELDS + ("backfill",), r)) for r in c.execute("SELECT src_seq, time_msc, bid, ask, last, volume_real, flags, backfill FROM ticks WHERE instrument=? AND time_msc>=? AND time_msc<? ORDER BY time_msc, src_seq", (instrument, start_msc, (1 << 62) if end_msc is None else end_msc))]
        finally: c.close()
    def read_second(self, instrument, sec): return self.ticks(instrument, sec * 1000, sec * 1000 + 1000)
    def read_minute(self, instrument, minute): return self.ticks(instrument, minute * 60000, minute * 60000 + 60000)
    def summary(self, instrument, start_msc, end_msc):
        t = self.ticks(instrument, start_msc, end_msc); return {"tick_count": len(t), "volume": sum(x["volume_real"] for x in t)}      # two DIFFERENT numbers: a tick is not a unit of volume
    def gaps(self, instrument):
        c = self._c()
        try: s = [r[0] for r in c.execute("SELECT src_seq FROM ticks WHERE instrument=? ORDER BY src_seq", (instrument,))]
        finally: c.close()
        out = []
        for a, b in zip(s, s[1:]):
            if b - a > 1: out.append((a + 1, b - 1))
        return out
    def stats(self):
        c = self._c()
        try: k = dict(c.execute("SELECT k, v FROM counters")); n = c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0]
        finally: c.close()
        return {"captured": k.get("captured", 0), "retries": k.get("retries", 0), "conflicts": k.get("conflicts", 0), "stored": n, "audit_capacity": self.capacity, "dropped": 0}
    def digest(self):
        c = self._c(); h = hashlib.sha256()
        try:
            for r in c.execute("SELECT instrument, src_seq, eid, backfill FROM ticks ORDER BY instrument, src_seq"): h.update(json.dumps(r).encode())
        finally: c.close()
        return h.hexdigest()
    def backup(self, dest):
        src = self._c(); dst = sqlite3.connect(dest)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        return TickJournal(dest, self.capacity).digest()
