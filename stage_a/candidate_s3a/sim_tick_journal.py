"""R126/R128 (SIM ONLY; CODER_AUTHORED; SYNTHETIC ticks only; `qualified` False; NOT broker data, NOT a rights or volume authority, NOT an appointed capture source): an append-only durable SQLite journal of ORIGINAL native ticks per instrument, independent of any 15-minute delivery.
Kept per tick: instrument (exact symbol/suffix), source sequence (never invented), raw time seconds (optional) and time_msc, bid/ask/last (each optional), integer volume (optional: unknown is NULL) and volume_real, flags; capture provenance (provider, server, epoch, backfill) is kept APART from the event identity (the first capture stays the record). Same-ms distinct events are kept; a true retry is a no-op; the same source sequence with other content is a CONFLICT that stores BOTH payloads. A full journal (capacity) writes the offered tick to a durable PENDING table and an incident BEFORE the explicit hold is raised (nothing is dropped; `drain_pending` stores it later exactly once in either arrival order). Tick COUNT, trade volume (only ticks flagged LAST and VOLUME) and ticks whose volume is unknown/unflagged are three separate numbers; absence is never inferred as zero (`window` says UNKNOWN coverage unless an upstream expected range was declared). Every read verifies the instrument's WHOLE row set before filtering; manifests are taken in ONE read transaction; backups are published as immutable generations with a caller-held trust anchor and are restored only after full verification (separate creation and recovery)."""
import hashlib, json, math, os, sqlite3
from stage_a.errors import Refusal
def _hold(code, why=""): raise Refusal(str(why), code="SIM_TICK_JOURNAL_" + code)
def _h(*p): return hashlib.sha256(json.dumps(p, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
FIELDS = ("time_msc", "bid", "ask", "last", "volume_real", "flags")
MAX_MSC = 1 << 53
MAX_FLAGS = 1 << 32
FLAG_LAST, FLAG_VOLUME = 8, 16      # MT5 TICK_FLAG_LAST / TICK_FLAG_VOLUME values; a trade volume is credited only when BOTH are set
def _num(v, name, nullable):
    if v is None and nullable: return None
    if type(v) not in (int, float) or isinstance(v, bool) or (type(v) is float and not math.isfinite(v)) or (type(v) is int and abs(v) >= MAX_MSC): _hold("NUMBER_MALFORMED", name)
    if float(v) == 0.0 and math.copysign(1.0, float(v)) < 0: _hold("NUMBER_MALFORMED", name + ":NEGATIVE_ZERO")      # R128: -0.0 is not stored (SQLite versions disagree on reading it); an explicit hold, never a silent change
    return float(v).hex()
def _hx(v): return None if v is None else float(v).hex()
def _eid_of(instrument, src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags):
    return _h(instrument, src_seq, time_msc, time_s, _hx(bid), _hx(ask), _hx(last), volume, float(volume_real).hex(), flags)
COLS = "instrument, src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags"
SCHEMA = ("CREATE TABLE IF NOT EXISTS ticks(jseq INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, src_seq INTEGER NOT NULL, time_msc INTEGER NOT NULL, time_s INTEGER, bid REAL, ask REAL, last REAL, volume INTEGER, volume_real REAL NOT NULL, flags INTEGER NOT NULL, eid TEXT NOT NULL, backfill INTEGER NOT NULL, provider TEXT NOT NULL, server TEXT NOT NULL, epoch TEXT NOT NULL, UNIQUE(instrument, src_seq));"
          "CREATE TABLE IF NOT EXISTS conflicts(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT, src_seq INTEGER, kept TEXT, offered TEXT, offered_payload TEXT);"
          "CREATE TABLE IF NOT EXISTS pending(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, src_seq INTEGER NOT NULL, eid TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(instrument, src_seq));"
          "CREATE TABLE IF NOT EXISTS incidents(n INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, instrument TEXT, src_seq INTEGER, detail TEXT);"
          "CREATE TABLE IF NOT EXISTS expected(instrument TEXT PRIMARY KEY, first_seq INTEGER NOT NULL, last_seq INTEGER NOT NULL);"
          "CREATE TABLE IF NOT EXISTS counters(k TEXT PRIMARY KEY, v INTEGER NOT NULL);")
class TickJournal:
    def __init__(self, path, capacity=None, create=True):
        if type(path) is not str or not path or (capacity is not None and (type(capacity) is not int or capacity < 1)) or type(create) is not bool: _hold("MALFORMED")
        self.path, self.capacity = path, capacity
        if not os.path.exists(path):
            if not create: _hold("SOURCE_MISSING", path)      # R128: recovery and reading never create an empty source
        c = self._c(create=True); c.executescript(SCHEMA); c.commit(); c.close()
    def _c(self, create=False):
        if not create and not os.path.exists(self.path): _hold("SOURCE_MISSING", self.path)
        return sqlite3.connect(self.path, timeout=30, isolation_level=None)
    def _bump(self, c, k, n=1): c.execute("INSERT INTO counters(k, v) VALUES(?, ?) ON CONFLICT(k) DO UPDATE SET v = v + ?", (k, n, n))
    @staticmethod
    def _clean(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, backfill, volume, time_s, provider, server, epoch):
        if type(instrument) is not str or not instrument or instrument != instrument.strip() or type(src_seq) is not int or isinstance(src_seq, bool) or not 0 <= src_seq < MAX_MSC or type(time_msc) is not int or isinstance(time_msc, bool) or not 0 <= time_msc < MAX_MSC or type(flags) is not int or isinstance(flags, bool) or not 0 <= flags < MAX_FLAGS or type(backfill) is not bool: _hold("TICK_MALFORMED", instrument)
        for v, n in ((volume, "volume"), (time_s, "time_s")):
            if v is not None and (type(v) is not int or isinstance(v, bool) or not 0 <= v < MAX_MSC): _hold("TICK_MALFORMED", n)
        for v, n in ((provider, "provider"), (server, "server"), (epoch, "epoch")):
            if type(v) is not str: _hold("TICK_MALFORMED", n)
        _num(bid, "bid", True); _num(ask, "ask", True); _num(last, "last", True); _num(volume_real, "volume_real", False)
        if volume_real < 0: _hold("TICK_MALFORMED", "volume_real")
    def append(self, instrument, src_seq, time_msc, bid, ask, last, volume_real, flags=0, backfill=False, *, volume=None, time_s=None, provider="", server="", epoch=""):
        self._clean(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, backfill, volume, time_s, provider, server, epoch)
        eid = _eid_of(instrument, src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags); c = self._c()
        payload = json.dumps([instrument, src_seq, time_msc, time_s, _hx(bid), _hx(ask), _hx(last), volume, float(volume_real).hex(), flags])
        try:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT eid, " + COLS + " FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if row is not None:
                if _eid_of(*row[1:]) != row[0]: self._bump(c, "quarantined"); self._bump(c, "generation"); c.execute("COMMIT"); _hold("ROW_DIGEST_MISMATCH", instrument)
                return self._again(c, row[0], eid, instrument, src_seq, payload, backfill, provider, server, epoch, "ticks")
            pend = c.execute("SELECT eid FROM pending WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if pend is not None: return self._again(c, pend[0], eid, instrument, src_seq, payload, backfill, provider, server, epoch, "pending")
            if self.capacity is not None and c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0] >= self.capacity:
                c.execute("INSERT INTO pending(instrument, src_seq, eid, payload) VALUES(?,?,?,?)", (instrument, src_seq, eid, payload)); c.execute("INSERT INTO incidents(kind, instrument, src_seq, detail) VALUES('CAPACITY_HELD', ?, ?, ?)", (instrument, src_seq, eid))
                self._bump(c, "pending_total"); self._bump(c, "generation"); c.execute("COMMIT"); _hold("CAPACITY_HELD", instrument)      # the tick is durable in `pending` BEFORE the explicit hold
            self._store(c, instrument, src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags, eid, backfill, provider, server, epoch); c.execute("COMMIT"); return "STORED"
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: c.close()
    def _store(self, c, instrument, src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags, eid, backfill, provider, server, epoch):
        c.execute("INSERT INTO ticks(" + COLS + ", eid, backfill, provider, server, epoch) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (instrument, src_seq, time_msc, time_s, None if bid is None else float(bid), None if ask is None else float(ask), None if last is None else float(last), volume, float(volume_real), flags, eid, 1 if backfill else 0, provider, server, epoch))
        self._bump(c, "captured"); self._bump(c, "generation")
    def _again(self, c, have, eid, instrument, src_seq, payload, backfill, provider, server, epoch, where):
        if have == eid:
            self._bump(c, "retries"); self._bump(c, "generation")
            if where == "ticks":
                r = c.execute("SELECT backfill, provider, server, epoch FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
                if bool(r[0]) != backfill or (r[1], r[2], r[3]) != (provider, server, epoch): self._bump(c, "provenance_differs")      # capture provenance is kept apart from event identity
            c.execute("COMMIT"); return "RETRY"
        c.execute("INSERT INTO conflicts(instrument, src_seq, kept, offered, offered_payload) VALUES(?,?,?,?,?)", (instrument, src_seq, have, eid, payload)); self._bump(c, "conflicts"); self._bump(c, "generation"); c.execute("COMMIT"); return "CONFLICT"
    def drain_pending(self, capacity=None):
        """store pending ticks in arrival order while room remains (optionally after an operator raises the capacity); each is stored exactly once; a live append of the same event before or after the drain is a RETRY."""
        if capacity is not None:
            if type(capacity) is not int or capacity < 1: _hold("MALFORMED")
            self.capacity = capacity
        c = self._c(); done = 0
        try:
            c.execute("BEGIN IMMEDIATE")
            for n, instrument, src_seq, eid, payload in c.execute("SELECT n, instrument, src_seq, eid, payload FROM pending ORDER BY n").fetchall():
                if self.capacity is not None and c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0] >= self.capacity: break
                p = json.loads(payload); bid, ask, last = [None if x is None else float.fromhex(x) for x in p[4:7]]
                if c.execute("SELECT 1 FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone() is None:
                    self._store(c, instrument, src_seq, p[2], p[3], bid, ask, last, p[7], float.fromhex(p[8]), p[9], eid, True, "", "", "")
                c.execute("DELETE FROM pending WHERE n=?", (n,)); done += 1
            c.execute("COMMIT"); return done
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: c.close()
    def declare_expected(self, instrument, first_seq, last_seq):
        """the UPSTREAM-declared source-sequence range for an instrument (never inferred from the stored rows): head and tail coverage are judged against it."""
        if type(instrument) is not str or not instrument or type(first_seq) is not int or type(last_seq) is not int or isinstance(first_seq, bool) or isinstance(last_seq, bool) or first_seq < 0 or last_seq < first_seq: _hold("MALFORMED")
        c = self._c()
        try: c.execute("INSERT OR REPLACE INTO expected(instrument, first_seq, last_seq) VALUES(?,?,?)", (instrument, first_seq, last_seq))
        finally: c.close()
    def _rows(self, c, instrument):
        out = []
        for r in c.execute("SELECT src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags, backfill, eid FROM ticks WHERE instrument=? ORDER BY time_msc, src_seq", (instrument,)).fetchall():
            if _eid_of(instrument, r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]) != r[10]: _hold("ROW_DIGEST_MISMATCH", "%s:%d" % (instrument, r[0]))      # the WHOLE instrument is verified before any window is applied
            out.append({"src_seq": r[0], "time_msc": r[1], "time_s": r[2], "bid": r[3], "ask": r[4], "last": r[5], "volume": r[6], "volume_real": r[7], "flags": r[8], "backfill": bool(r[9])})
        return out
    def ticks(self, instrument, start_msc=0, end_msc=None):
        c = self._c()
        try: rows = self._rows(c, instrument)
        finally: c.close()
        hi = MAX_MSC if end_msc is None else end_msc
        return [r for r in rows if start_msc <= r["time_msc"] < hi]
    def read_second(self, instrument, sec): return self.ticks(instrument, sec * 1000, sec * 1000 + 1000)
    def read_minute(self, instrument, minute): return self.ticks(instrument, minute * 60000, minute * 60000 + 60000)
    def summary(self, instrument, start_msc, end_msc):
        t = self.ticks(instrument, start_msc, end_msc)
        trade = [x for x in t if x["flags"] & FLAG_LAST and x["flags"] & FLAG_VOLUME]
        return {"tick_count": len(t), "volume": sum(x["volume_real"] for x in trade), "trade_ticks": len(trade), "non_trade_ticks": len(t) - len(trade)}      # a bid-only update that carries a stale volume is NOT trade volume
    def gaps(self, instrument):
        c = self._c()
        try: s = [r[0] for r in c.execute("SELECT src_seq FROM ticks WHERE instrument=? ORDER BY src_seq", (instrument,))]
        finally: c.close()
        return [(a + 1, b - 1) for a, b in zip(s, s[1:]) if b - a > 1]
    def window(self, instrument, start_msc, end_msc):
        """ticks of a window plus the coverage verdict: GAPS (interior or declared head/tail missing, or pending captures), COMPLETE (a declared range fully stored) or UNKNOWN (nothing declared: an empty window is NOT zero ticks)."""
        c = self._c()
        try:
            c.execute("BEGIN"); rows = self._rows(c, instrument); exp = c.execute("SELECT first_seq, last_seq FROM expected WHERE instrument=?", (instrument,)).fetchone()
            pend = [r[0] for r in c.execute("SELECT src_seq FROM pending WHERE instrument=? ORDER BY src_seq", (instrument,))]; c.execute("COMMIT")
        finally: c.close()
        seqs = sorted(r["src_seq"] for r in rows); miss = [(a + 1, b - 1) for a, b in zip(seqs, seqs[1:]) if b - a > 1]
        if exp is not None:
            if not seqs: miss.append((exp[0], exp[1]))
            else:
                if seqs[0] > exp[0]: miss.append((exp[0], seqs[0] - 1))
                if seqs[-1] < exp[1]: miss.append((seqs[-1] + 1, exp[1]))
        cov = "UNKNOWN" if exp is None and not miss and not pend else ("GAPS" if miss or pend else "COMPLETE")
        t = [r for r in rows if start_msc <= r["time_msc"] < end_msc]
        return {"ticks": t, "tick_count": len(t), "coverage": cov, "missing": sorted(miss), "pending": pend}
    def _snapshot(self):
        """EVERY number of the manifest from ONE read transaction (events, conflicts with both payloads, counters, pending, incidents, expected ranges, provenance, generation)."""
        c = self._c()
        try:
            c.execute("BEGIN")
            ins = [r[0] for r in c.execute("SELECT DISTINCT instrument FROM ticks UNION SELECT DISTINCT instrument FROM pending ORDER BY 1")]
            h = hashlib.sha256(); bad = []
            for r in c.execute("SELECT " + COLS + ", eid, backfill, provider, server, epoch FROM ticks ORDER BY instrument, src_seq"):
                if _eid_of(*r[:10]) != r[10]: bad.append([r[0], r[1]])
                h.update(json.dumps([r[0], r[1], _eid_of(*r[:10]), r[11], r[12], r[13], r[14]]).encode())
            conflicts = [list(r) for r in c.execute("SELECT instrument, src_seq, kept, offered, offered_payload FROM conflicts ORDER BY n")]
            pending = [list(r) for r in c.execute("SELECT instrument, src_seq, eid, payload FROM pending ORDER BY n")]
            incidents = [list(r) for r in c.execute("SELECT kind, instrument, src_seq, detail FROM incidents ORDER BY n")]
            expected = [list(r) for r in c.execute("SELECT instrument, first_seq, last_seq FROM expected ORDER BY instrument")]
            k = dict(c.execute("SELECT k, v FROM counters")); n = c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0]
            gaps = {}
            for i in ins:
                s = [r[0] for r in c.execute("SELECT src_seq FROM ticks WHERE instrument=? ORDER BY src_seq", (i,))]; gaps[i] = [(a + 1, b - 1) for a, b in zip(s, s[1:]) if b - a > 1]
            c.execute("COMMIT")
        finally: c.close()
        stats = {"captured": k.get("captured", 0), "retries": k.get("retries", 0), "conflicts": k.get("conflicts", 0), "quarantined": k.get("quarantined", 0), "provenance_differs": k.get("provenance_differs", 0), "stored": n, "pending": len(pending), "incidents": len(incidents), "audit_capacity": self.capacity, "dropped": 0}
        return {"digest": h.hexdigest(), "stats": stats, "gaps": gaps, "generation": k.get("generation", 0), "conflicts": _h(conflicts), "pending": _h(pending), "incidents": _h(incidents), "expected": _h(expected), "row_mismatches": bad}
    def stats(self): return self._snapshot()["stats"]
    def digest(self): return self._snapshot()["digest"]
    def manifest(self): return self._snapshot()
    def verify(self, trusted):
        now = self._snapshot(); out = [k for k in trusted if now.get(k) != trusted[k]]
        if now["row_mismatches"] and "row_mismatches" not in out: out.append("row_mismatches")
        return out
    # ---- publication and recovery (R128) ----
    def publish(self, directory):
        """publish an IMMUTABLE generation `gen-<n>` (db + manifest sidecar) into `directory` via temp files and atomic replace; an existing generation file is never overwritten; the previous good generation is kept. Returns the trust ANCHOR the caller must hold elsewhere."""
        os.makedirs(directory, exist_ok=True); m = self._snapshot()
        if m["row_mismatches"]: _hold("PUBLISH_REFUSED_SOURCE_INTEGRITY", len(m["row_mismatches"]))
        g = m["generation"]; db, side = os.path.join(directory, "gen-%d.db" % g), os.path.join(directory, "gen-%d.json" % g)
        if os.path.exists(db) or os.path.exists(side): _hold("GENERATION_ALREADY_PUBLISHED", g)
        tmp = db + ".tmp"
        if os.path.exists(tmp): os.remove(tmp)
        src = self._c(); dst = sqlite3.connect(tmp)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        back = TickJournal(tmp, self.capacity, create=False).manifest()
        if back != m: os.remove(tmp); _hold("PUBLISH_COPY_DIFFERS_FROM_SOURCE")
        body = json.dumps(m, sort_keys=True); open(side + ".tmp", "w").write(body); os.replace(side + ".tmp", side); os.replace(tmp, db)
        return {"generation": g, "manifest_sha": hashlib.sha256(body.encode()).hexdigest(), "digest": m["digest"]}
    @classmethod
    def recover(cls, directory, anchor, target, capacity=None):
        """create `target` from the published generation named by the caller-held ANCHOR, after FULL verification and before any write to `target`. Missing, wrong, older (rollback) or cut generations are typed refusals and leave `target` absent."""
        if type(anchor) is not dict or set(anchor) != {"generation", "manifest_sha", "digest"} or type(anchor["generation"]) is not int: _hold("ANCHOR_MALFORMED")
        if os.path.exists(target): _hold("TARGET_EXISTS", target)
        g = anchor["generation"]; db, side = os.path.join(directory, "gen-%d.db" % g), os.path.join(directory, "gen-%d.json" % g)
        if not os.path.exists(db) or not os.path.exists(side): _hold("GENERATION_MISSING", g)
        body = open(side).read()
        if hashlib.sha256(body.encode()).hexdigest() != anchor["manifest_sha"]: _hold("MANIFEST_NOT_THE_ANCHORED_ONE", g)
        m = json.loads(body)
        if m.get("generation") != g or m.get("digest") != anchor["digest"]: _hold("MANIFEST_GENERATION_OR_DIGEST_DIFFERS", g)
        try: got = cls(db, capacity, create=False).manifest()
        except sqlite3.Error: _hold("DATABASE_UNREADABLE", g)
        if json.dumps(got, sort_keys=True) != json.dumps(m, sort_keys=True): _hold("DATABASE_NOT_THE_MANIFESTED_ONE", g)
        if got["row_mismatches"]: _hold("DATABASE_ROW_INTEGRITY", g)
        tmp = target + ".tmp"
        if os.path.exists(tmp): os.remove(tmp)
        src = sqlite3.connect(db); dst = sqlite3.connect(tmp)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        os.replace(tmp, target); return cls(target, capacity, create=False)
    def backup(self, dest):
        """legacy single-file backup: never overwrites an existing destination and never reads from a missing source; returns the copy's digest."""
        if os.path.exists(dest): _hold("BACKUP_DESTINATION_EXISTS", dest)
        src = self._c(); tmp = dest + ".tmp"; dst = sqlite3.connect(tmp)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        os.replace(tmp, dest); return TickJournal(dest, self.capacity, create=False).digest()
