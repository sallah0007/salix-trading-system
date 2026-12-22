"""R126 (SIM ONLY; CODER_AUTHORED; SYNTHETIC ticks only; `qualified` False; NOT broker data, NOT a rights or volume authority, NOT an appointed capture source): an append-only durable SQLite journal of ORIGINAL native ticks per instrument, independent of any 15-minute delivery. Properties (each tested in `test_r126_tick_journal`): same-millisecond DISTINCT events are all kept (the event identity is the full content plus the source sequence); a true retry (identical content) is an idempotent no-op counted as a retry; the same source sequence with DIFFERENT content is a recorded CONFLICT, never an overwrite; gaps in the per-instrument source sequence are listed and a backfill fills them in time order; second and minute readbacks; tick COUNT and actual VOLUME are separate numbers; a capacity limit is an explicit hold (no silent drop) and capture counters are separate from the audit capacity; a backup restores to the same ordered digest; instruments never leak into each other."""
import hashlib, json, math, sqlite3
from stage_a.errors import Refusal
def _hold(code, why=""): raise Refusal(str(why), code="SIM_TICK_JOURNAL_" + code)
def _h(*p): return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
FIELDS = ("time_msc", "bid", "ask", "last", "volume_real", "flags")
MAX_MSC = 1 << 53      # R127: a stored time must be exactly representable as a REAL-safe integer; anything beyond is a typed hold, never a row the default read cannot see
MAX_FLAGS = 1 << 32
def _num(v, name, nullable):
    """R127: one STABLE LOSSLESS representation per number. JSON typed identity (102 vs 102.0) no longer differs from the REAL column: the identity is float.hex of the finite float, so int 102 and float 102.0 are the SAME event, while text, bool, NaN and infinities are typed holds BEFORE any write."""
    if v is None and nullable: return None
    if type(v) not in (int, float) or isinstance(v, bool) or (type(v) is float and not math.isfinite(v)) or (type(v) is int and abs(v) >= MAX_MSC): _hold("NUMBER_MALFORMED", name)
    return float(v).hex()
def _eid_of(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags):
    return _h(instrument, src_seq, time_msc, None if bid is None else float(bid).hex(), None if ask is None else float(ask).hex(), None if last is None else float(last).hex(), float(volume_real).hex(), flags)
class TickJournal:
    def __init__(self, path, capacity=None):
        if type(path) is not str or not path or (capacity is not None and (type(capacity) is not int or capacity < 1)): _hold("MALFORMED")
        self.path, self.capacity = path, capacity
        c = self._c(); c.executescript("CREATE TABLE IF NOT EXISTS ticks(jseq INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, src_seq INTEGER NOT NULL, time_msc INTEGER NOT NULL, bid REAL, ask REAL, last REAL, volume_real REAL NOT NULL, flags INTEGER NOT NULL, eid TEXT NOT NULL, backfill INTEGER NOT NULL, UNIQUE(instrument, src_seq));"
            "CREATE TABLE IF NOT EXISTS conflicts(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT, src_seq INTEGER, kept TEXT, offered TEXT);CREATE TABLE IF NOT EXISTS counters(k TEXT PRIMARY KEY, v INTEGER NOT NULL);"); c.commit(); c.close()
    def _c(self): return sqlite3.connect(self.path, timeout=30, isolation_level=None)
    def _bump(self, c, k): c.execute("INSERT INTO counters(k, v) VALUES(?, 1) ON CONFLICT(k) DO UPDATE SET v = v + 1", (k,))
    def append(self, instrument, src_seq, time_msc, bid, ask, last, volume_real, flags=0, backfill=False):
        if type(instrument) is not str or not instrument or instrument != instrument.strip() or type(src_seq) is not int or isinstance(src_seq, bool) or not 0 <= src_seq < MAX_MSC or type(time_msc) is not int or isinstance(time_msc, bool) or not 0 <= time_msc < MAX_MSC or type(flags) is not int or isinstance(flags, bool) or not 0 <= flags < MAX_FLAGS or type(backfill) is not bool: _hold("TICK_MALFORMED", instrument)
        _num(bid, "bid", True); _num(ask, "ask", True); _num(last, "last", True); _num(volume_real, "volume_real", False)
        if volume_real < 0: _hold("TICK_MALFORMED", "volume_real")
        eid = _eid_of(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags); c = self._c()
        try:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT eid, time_msc, bid, ask, last, volume_real, flags, backfill FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if row is not None:
                if _eid_of(instrument, src_seq, *row[1:7]) != row[0]: self._bump(c, "quarantined"); c.execute("COMMIT"); _hold("ROW_DIGEST_MISMATCH", instrument)      # R127: the stored fields are re-derived, never trusted through the stored digest alone
                if row[0] == eid:
                    self._bump(c, "retries")
                    if bool(row[7]) != backfill: self._bump(c, "provenance_differs")      # capture provenance is kept apart from event identity: the first capture stays the record
                    c.execute("COMMIT"); return "RETRY"
                c.execute("INSERT INTO conflicts(instrument, src_seq, kept, offered) VALUES(?,?,?,?)", (instrument, src_seq, row[0], eid)); self._bump(c, "conflicts"); c.execute("COMMIT"); return "CONFLICT"
            if self.capacity is not None and c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0] >= self.capacity: c.execute("ROLLBACK"); _hold("CAPACITY_HELD", instrument)      # an explicit hold: the tick is NOT silently dropped, the caller still holds it
            c.execute("INSERT INTO ticks(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, eid, backfill) VALUES(?,?,?,?,?,?,?,?,?,?)", (instrument, src_seq, time_msc, None if bid is None else float(bid), None if ask is None else float(ask), None if last is None else float(last), float(volume_real), flags, eid, 1 if backfill else 0)); self._bump(c, "captured"); c.execute("COMMIT"); return "STORED"
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: c.close()
    def ticks(self, instrument, start_msc=0, end_msc=None):
        c = self._c()
        try:
            out = []
            for r in c.execute("SELECT src_seq, time_msc, bid, ask, last, volume_real, flags, backfill, eid FROM ticks WHERE instrument=? AND time_msc>=? AND time_msc<? ORDER BY time_msc, src_seq", (instrument, start_msc, MAX_MSC if end_msc is None else end_msc)).fetchall():
                if _eid_of(instrument, r[0], *r[1:7]) != r[8]: _hold("ROW_DIGEST_MISMATCH", "%s:%d" % (instrument, r[0]))      # R127: quarantine before summary or use
                out.append(dict(zip(("src_seq",) + FIELDS + ("backfill",), r[:7] + (bool(r[7]),))))
            return out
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
        return {"captured": k.get("captured", 0), "retries": k.get("retries", 0), "conflicts": k.get("conflicts", 0), "quarantined": k.get("quarantined", 0), "provenance_differs": k.get("provenance_differs", 0), "stored": n, "audit_capacity": self.capacity, "dropped": 0}
    def digest(self):
        c = self._c(); h = hashlib.sha256()
        try:
            for r in c.execute("SELECT instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, backfill FROM ticks ORDER BY instrument, src_seq"): h.update(json.dumps([r[0], r[1], _eid_of(*r[:8]), r[8]]).encode())      # R127: recomputed from the ACTUAL fields
        finally: c.close()
        return h.hexdigest()
    def manifest(self):
        """R127: the independent trusted prior manifest (digest from actual fields, counters, conflicts, gaps); a restore or a later reader compares against it with `verify`."""
        c = self._c()
        try: ins = [r[0] for r in c.execute("SELECT DISTINCT instrument FROM ticks ORDER BY 1")]
        finally: c.close()
        return {"digest": self.digest(), "stats": self.stats(), "gaps": {i: self.gaps(i) for i in ins}}
    def verify(self, trusted):
        now = self.manifest(); return [k for k in ("digest", "stats", "gaps") if now[k] != trusted.get(k)]
    def backup(self, dest):
        src = self._c(); dst = sqlite3.connect(dest)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        return TickJournal(dest, self.capacity).digest()
