"""R126/R128 (SIM ONLY; CODER_AUTHORED; SYNTHETIC ticks only; `qualified` False; NOT broker data, NOT a rights or volume authority, NOT an appointed capture source): an append-only durable SQLite journal of ORIGINAL native ticks per instrument, independent of any 15-minute delivery.
Kept per tick: instrument (exact symbol/suffix), source sequence (never invented), raw time seconds (optional) and time_msc, bid/ask/last (each optional), integer volume (optional: unknown is NULL) and volume_real, flags; capture provenance (provider, server, epoch, backfill) is kept APART from the event identity (the first capture stays the record). Same-ms distinct events are kept; a true retry is a no-op; the same source sequence with other content is a CONFLICT that stores BOTH payloads. A full journal (capacity) writes the offered tick to a durable PENDING table and an incident BEFORE the explicit hold is raised (nothing is dropped; `drain_pending` stores it later exactly once in either arrival order). Tick COUNT, trade volume (only ticks flagged LAST and VOLUME) and ticks whose volume is unknown/unflagged are three separate numbers; absence is never inferred as zero (`window` says UNKNOWN coverage unless an upstream expected range was declared). Every read verifies the instrument's WHOLE row set before filtering; manifests are taken in ONE read transaction; backups are published as immutable generations with a caller-held trust anchor and are restored only after full verification (separate creation and recovery)."""
import contextlib, tempfile, fcntl, hashlib, itertools, json, math, os, sqlite3, threading, time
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
          "CREATE TABLE IF NOT EXISTS conflicts(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT, src_seq INTEGER, kept TEXT, offered TEXT, offered_payload TEXT, offered_provenance TEXT);"
          "CREATE TABLE IF NOT EXISTS pending(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, src_seq INTEGER NOT NULL, eid TEXT NOT NULL, payload TEXT NOT NULL, backfill INTEGER NOT NULL, provider TEXT NOT NULL, server TEXT NOT NULL, epoch TEXT NOT NULL, UNIQUE(instrument, src_seq));"
          "CREATE TABLE IF NOT EXISTS incidents(n INTEGER PRIMARY KEY AUTOINCREMENT, kind TEXT, instrument TEXT, src_seq INTEGER, detail TEXT);"
          "CREATE TABLE IF NOT EXISTS expected(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, first_seq INTEGER NOT NULL, last_seq INTEGER NOT NULL, scope TEXT NOT NULL);"
          "CREATE TABLE IF NOT EXISTS retry_log(n INTEGER PRIMARY KEY AUTOINCREMENT, instrument TEXT NOT NULL, src_seq INTEGER NOT NULL, eid TEXT NOT NULL, backfill INTEGER NOT NULL, provider TEXT NOT NULL, server TEXT NOT NULL, epoch TEXT NOT NULL, against TEXT NOT NULL);"
          "CREATE TABLE IF NOT EXISTS counters(k TEXT PRIMARY KEY, v INTEGER NOT NULL);")
def _layout():
    m = sqlite3.connect(":memory:"); m.executescript(SCHEMA)
    out = {t: tuple(r[1] for r in m.execute("PRAGMA table_info(%s)" % t)) for (t,) in m.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}; m.close(); return out
LAYOUT = _layout()
_SEQ = itertools.count()
class TickJournal:
    def __init__(self, path, capacity=None, create=True):
        self._id0 = None; self._init(path, capacity, create); self._ident()      # R131: the OPEN storage identity (device, inode) is pinned at open
    def _ident(self):
        """R131: the lock and every effect are bound to the OPEN STORAGE (device, inode), not to a path string: a symlink or a hard link to the same file is the same journal, a file replaced behind the path is another one and is a typed hold, never the old lock."""
        try: st = os.stat(self.path)
        except OSError: _hold("SOURCE_MISSING", self.path)
        cur = (st.st_dev, st.st_ino)
        if self._id0 is None: self._id0 = cur
        elif self._id0 != cur: _hold("STORAGE_REPLACED_BEHIND_THE_PATH", self.path)
        return cur
    def _init(self, path, capacity=None, create=True):
        if type(path) is not str or not path or (capacity is not None and (type(capacity) is not int or capacity < 1)) or type(create) is not bool: _hold("MALFORMED")
        self.path, self.capacity = path, capacity
        if not os.path.exists(path):
            if not create: _hold("SOURCE_MISSING", path)      # R128: recovery and reading never create an empty source
            c = self._c(create=True); c.executescript(SCHEMA); self._mint_id(c); c.commit(); c.close(); return
        self._preflight(create)
    def _preflight(self, create):
        """R129: an EXISTING file is checked READ-ONLY before any write: an unreadable/foreign file, an empty file opened with create=False, or a file whose tables or columns are not exactly this layout (an R126/R127/R128 journal, a mixed or wrong feed) is a typed hold with NO write and no migration; only an EMPTY file may be initialised, and only with create=True."""
        try:
            c = sqlite3.connect("file:%s?mode=ro" % self.path, uri=True, timeout=30)
            try: have = {t: tuple(r[1] for r in c.execute("PRAGMA table_info(%s)" % t)) for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            finally: c.close()
        except sqlite3.Error: _hold("SOURCE_UNREADABLE", self.path)
        if not have:
            if not create: _hold("SOURCE_EMPTY", self.path)
            c = self._c(create=True); c.executescript(SCHEMA); self._mint_id(c); c.commit(); c.close(); return
        if have != LAYOUT: _hold("SCHEMA_UNSUPPORTED_NO_MIGRATION", ",".join(sorted(set(have) ^ set(LAYOUT)) or sorted(t for t in LAYOUT if have.get(t) != LAYOUT[t])))
    def _c(self, create=False):
        if not create and not os.path.exists(self.path): _hold("SOURCE_MISSING", self.path)
        return sqlite3.connect(self.path, timeout=30, isolation_level=None)

    @staticmethod
    def _mint_id(c): c.execute("INSERT INTO incidents(kind, instrument, src_seq, detail) VALUES('JOURNAL_ID', ?, -1, 'created')", (os.urandom(16).hex(),))
    def anchor(self):
        """R130: the journal's own identity, minted once at creation and carried by every published copy (copy-first publish keeps the incident row); a journal rebuilt from scratch has another one. None = a journal made before R130 (no identity: it cannot be required by an operation)."""
        c = self._c()
        try: return self._one_id(c)
        finally: c.close()
    @staticmethod
    def _one_id(c):
        """R131: EXACTLY ONE identity row (or none for a pre-R130 journal); a duplicate is a typed hold, never "the first one"."""
        ids = [r[0] for r in c.execute("SELECT instrument FROM incidents WHERE kind='JOURNAL_ID' ORDER BY n")]
        if len(ids) > 1: _hold("JOURNAL_IDENTITY_NOT_UNIQUE", len(ids))
        return ids[0] if ids else None
    # ---- R130 per-instrument cross-process fence (advisory flock: released by the OS when a holder dies, no clock, no lease) ----
    _TL = threading.local()
    def _lockfile(self, instrument):
        dev, ino = self._ident(); d = os.path.join(tempfile.gettempdir(), ".salix-tickfence-%d" % os.getuid()); os.makedirs(d, mode=0o700, exist_ok=True)
        return os.path.join(d, "%x-%x-%s" % (dev, ino, hashlib.sha256(instrument.encode()).hexdigest()[:16]))
    @contextlib.contextmanager
    def _flock(self, instruments, mode):
        held = []; names = sorted(set(instruments))
        try:
            for ins in names:
                fd = os.open(self._lockfile(ins), os.O_CREAT | os.O_RDWR, 0o600); held.append(fd); deadline = time.monotonic() + 30
                while True:
                    try: fcntl.flock(fd, mode | fcntl.LOCK_NB); break
                    except OSError:
                        if time.monotonic() > deadline: _hold("FENCE_WAIT_TIMEOUT", ins)
                        time.sleep(0.002)
            yield
        finally:
            for fd in reversed(held):
                try: fcntl.flock(fd, fcntl.LOCK_UN)
                finally: os.close(fd)
    @contextlib.contextmanager
    def fence(self, instruments):
        """R130: EXCLUSIVE hold on the named depended-on instruments for the whole of {verify, durable effect}: an appender of THESE instruments (any process using this class) waits until release and then lands AFTER the effect (a later fact, ordered after it); appenders of other instruments are never blocked. Same-thread appends during the hold are refused (no self-deadlock)."""
        if type(instruments) not in (set, frozenset, tuple, list) or not instruments or not all(type(x) is str and x for x in instruments): _hold("MALFORMED", "fence")
        h = getattr(self._TL, "held", None)
        if h:
            if set(instruments) <= h: yield self; return      # the same thread already holds these instruments: nested effects share the one hold
            _hold("FENCE_WIDENED_REFUSED", self.path)
        with self._flock(instruments, fcntl.LOCK_EX):
            self._TL.held = set(instruments)
            try: yield self
            finally: self._TL.held = None
    @contextlib.contextmanager
    def _appending(self, instruments):
        h = getattr(self._TL, "held", None)
        if h and set(instruments) & h: _hold("FENCED_BY_EFFECT_SAME_THREAD", ",".join(sorted(h)))      # the tick is NOT stored and NOT lost: the caller still holds it and offers it again after the effect
        with self._flock(instruments, fcntl.LOCK_SH): yield
    def foreign_rows(self, instrument, lo, hi, allowed):
        """R130: stored rows of `instrument` with a source sequence in [lo, hi] whose (provider, server, epoch) is not in `allowed`: one authenticated stream per instrument is read, a second stream's rows are never merged into it."""
        c = self._c()
        try:
            a = [(r[0], r[1], r[2], r[3]) for r in c.execute("SELECT src_seq, provider, server, epoch FROM ticks WHERE instrument=? AND src_seq BETWEEN ? AND ? ORDER BY src_seq", (instrument, lo, hi)) if (r[1], r[2], r[3]) not in allowed]
            b = [(r[0], r[1], r[2], r[3]) for r in c.execute("SELECT src_seq, provider, server, epoch FROM retry_log WHERE instrument=? AND src_seq BETWEEN ? AND ? ORDER BY n", (instrument, lo, hi)) if (r[1], r[2], r[3]) not in allowed]      # a foreign stream that re-offered the same key is a second claim on it
            return a + b
        finally: c.close()
    def verify_offer(self, instrument, src_seq, time_msc, bid, ask, last, volume_real, flags=0, backfill=False, *, volume=None, time_s=None, provider="", server="", epoch=""):
        """R130: the stored row is compared FIELD BY FIELD with the offer (and its own digest recomputed from the stored fields), never by the stored eid alone; a recorded conflict for the key makes the row contested. Returns "" when the offer is exactly and uncontestedly stored, else a short reason."""
        self._clean(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, backfill, volume, time_s, provider, server, epoch)
        c = self._c()
        try:
            r = c.execute("SELECT eid, " + COLS + ", backfill, provider, server, epoch FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if r is None: return "NOT_STORED"
            r, prov = r[:-4], r[-4:]
            if _eid_of(*r[1:]) != r[0]: return "ROW_DIGEST_MISMATCH"
            want = (instrument, src_seq, time_msc, time_s, None if bid is None else float(bid), None if ask is None else float(ask), None if last is None else float(last), volume, float(volume_real), flags)
            if tuple(r[1:]) != want: return "FIELDS_DIFFER"
            if (bool(prov[0]), prov[1], prov[2], prov[3]) != (bool(backfill), provider, server, epoch): return "CAPTURE_PROVENANCE_DIFFERS"      # R130: the same bytes first captured from another provider, server, epoch or as a backfill are another source's evidence, not this operation's
            if c.execute("SELECT 1 FROM conflicts WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone(): return "CONTESTED"
            return ""
        finally: c.close()
    def _sealed(self, c):
        if c.execute("SELECT v FROM counters WHERE k='sealed'").fetchone(): _hold("SEALED_READ_ONLY", self.path)      # R129: a published generation (and a historical restore) is never a writer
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
        with self._appending((instrument,)): return self._append(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, backfill, volume=volume, time_s=time_s, provider=provider, server=server, epoch=epoch)
    def _append(self, instrument, src_seq, time_msc, bid, ask, last, volume_real, flags=0, backfill=False, *, volume=None, time_s=None, provider="", server="", epoch=""):
        self._clean(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, backfill, volume, time_s, provider, server, epoch)
        eid = _eid_of(instrument, src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags); c = self._c()
        payload = json.dumps([instrument, src_seq, time_msc, time_s, _hx(bid), _hx(ask), _hx(last), volume, float(volume_real).hex(), flags])
        try:
            c.execute("BEGIN IMMEDIATE"); self._sealed(c)
            row = c.execute("SELECT eid, " + COLS + " FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if row is not None:
                if _eid_of(*row[1:]) != row[0]: self._bump(c, "quarantined"); self._bump(c, "generation"); c.execute("COMMIT"); _hold("ROW_DIGEST_MISMATCH", instrument)
                return self._again(c, row[0], eid, instrument, src_seq, payload, backfill, provider, server, epoch, "ticks")
            pend = c.execute("SELECT eid FROM pending WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if pend is not None: return self._again(c, pend[0], eid, instrument, src_seq, payload, backfill, provider, server, epoch, "pending")
            if self.capacity is not None and c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0] >= self.capacity:
                c.execute("INSERT INTO pending(instrument, src_seq, eid, payload, backfill, provider, server, epoch) VALUES(?,?,?,?,?,?,?,?)", (instrument, src_seq, eid, payload, 1 if backfill else 0, provider, server, epoch)); c.execute("INSERT INTO incidents(kind, instrument, src_seq, detail) VALUES('CAPACITY_HELD', ?, ?, ?)", (instrument, src_seq, eid))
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
            r = c.execute("SELECT backfill, provider, server, epoch FROM %s WHERE instrument=? AND src_seq=?" % where, (instrument, src_seq)).fetchone()
            if bool(r[0]) != backfill or (r[1], r[2], r[3]) != (provider, server, epoch): self._bump(c, "provenance_differs")      # capture provenance is kept apart from event identity
            c.execute("INSERT INTO retry_log(instrument, src_seq, eid, backfill, provider, server, epoch, against) VALUES(?,?,?,?,?,?,?,?)", (instrument, src_seq, eid, 1 if backfill else 0, provider, server, epoch, where))      # R129: WHICH event was retried, and from which source, is recorded (not only a total)
            c.execute("COMMIT"); return "RETRY"
        c.execute("INSERT INTO conflicts(instrument, src_seq, kept, offered, offered_payload, offered_provenance) VALUES(?,?,?,?,?,?)", (instrument, src_seq, have, eid, payload, json.dumps([1 if backfill else 0, provider, server, epoch]))); self._bump(c, "conflicts"); self._bump(c, "generation"); c.execute("COMMIT"); return "CONFLICT"
    @classmethod
    def offer_eid(cls, instrument, src_seq, time_msc, bid, ask, last, volume_real, flags=0, backfill=False, *, volume=None, time_s=None, provider="", server="", epoch=""):
        """R129: the economic identity an offer WOULD have, computed from the offer itself (never from what `append` returned)."""
        cls._clean(instrument, src_seq, time_msc, bid, ask, last, volume_real, flags, backfill, volume, time_s, provider, server, epoch)
        return _eid_of(instrument, src_seq, time_msc, time_s, bid, ask, last, volume, volume_real, flags)
    def disposition(self, instrument, src_seq, eid):
        """R129: INDEPENDENT read-back of one offer from the stored state: STORED (same event stored), PENDING (durably pending), CONFLICT (another event holds the key and this offer is on file as a conflict), NOT_ON_FILE."""
        c = self._c()
        try:
            r = c.execute("SELECT eid FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone()
            if r is not None and r[0] == eid:
                if c.execute("SELECT 1 FROM conflicts WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone(): return "STORED_CONTESTED"      # another event was offered under the same key: the stored one is not uncontested evidence
                return "STORED"
            if c.execute("SELECT 1 FROM pending WHERE instrument=? AND src_seq=? AND eid=?", (instrument, src_seq, eid)).fetchone(): return "PENDING"
            if c.execute("SELECT 1 FROM conflicts WHERE instrument=? AND src_seq=? AND offered=?", (instrument, src_seq, eid)).fetchone(): return "CONFLICT"
            return "NOT_ON_FILE"
        finally: c.close()
    def note(self, kind, instrument, src_seq, detail):
        """R129: an explicit, durable incident for an offer or a batch that cannot be stored (a malformed offer, an empty offered batch): nothing is dropped silently and no zero is inferred."""
        c = self._c()
        try:
            c.execute("BEGIN IMMEDIATE"); self._sealed(c); c.execute("INSERT INTO incidents(kind, instrument, src_seq, detail) VALUES(?,?,?,?)", (str(kind), str(instrument), src_seq if type(src_seq) is int else -1, str(detail)[:300])); self._bump(c, "generation"); c.execute("COMMIT")
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: c.close()
    def bind_feed(self, op, digest):
        """R129: the plan's offered-tick map is bound ONCE per operation; a restart with another map is a typed hold."""
        c = self._c()
        try:
            c.execute("BEGIN IMMEDIATE"); self._sealed(c); r = c.execute("SELECT detail FROM incidents WHERE kind='FEED_BINDING' AND instrument=?", (op,)).fetchone()
            if r is not None:
                c.execute("COMMIT")
                if r[0] != digest: _hold("FEED_BINDING_DIFFERS", op)
                return "RETRY"
            c.execute("INSERT INTO incidents(kind, instrument, src_seq, detail) VALUES('FEED_BINDING', ?, -1, ?)", (op, digest)); self._bump(c, "generation"); c.execute("COMMIT"); return "BOUND"
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: c.close()
    def drain_pending(self, capacity=None):
        c = self._c()
        try: ins = [r[0] for r in c.execute("SELECT DISTINCT instrument FROM pending")]
        finally: c.close()
        with self._appending(ins) if ins else contextlib.nullcontext(): return self._drain(capacity)
    def _drain(self, capacity=None):
        """store pending ticks in arrival order while room remains (optionally after an operator raises the capacity); each is stored exactly once; a live append of the same event before or after the drain is a RETRY."""
        if capacity is not None:
            if type(capacity) is not int or capacity < 1: _hold("MALFORMED")
            self.capacity = capacity
        c = self._c(); done = 0
        try:
            c.execute("BEGIN IMMEDIATE"); self._sealed(c)
            for n, instrument, src_seq, eid, payload, bf, pv, sv, ep in c.execute("SELECT n, instrument, src_seq, eid, payload, backfill, provider, server, epoch FROM pending ORDER BY n").fetchall():
                if self.capacity is not None and c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0] >= self.capacity: break
                p = json.loads(payload); bid, ask, last = [None if x is None else float.fromhex(x) for x in p[4:7]]
                if c.execute("SELECT 1 FROM ticks WHERE instrument=? AND src_seq=?", (instrument, src_seq)).fetchone() is None:
                    self._store(c, instrument, src_seq, p[2], p[3], bid, ask, last, p[7], float.fromhex(p[8]), p[9], eid, bool(bf), pv, sv, ep)      # R129: the EXACT offered provenance and backfill flag, never constants
                c.execute("DELETE FROM pending WHERE n=?", (n,)); done += 1
            c.execute("COMMIT"); return done
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
        finally: c.close()
    def declare_expected(self, instrument, first_seq, last_seq, scope="UPSTREAM_DECLARED"):
        with self._appending((instrument,) if type(instrument) is str and instrument else ()) if type(instrument) is str and instrument else contextlib.nullcontext(): return self._declare(instrument, first_seq, last_seq, scope)
    def _declare(self, instrument, first_seq, last_seq, scope="UPSTREAM_DECLARED"):
        """the UPSTREAM-declared source-sequence range for an instrument (never inferred from the stored rows). R129: declarations are an IMMUTABLE, scoped history: an identical repeat is a no-op, a wider range is appended (and counts as a mutation: the generation moves), a NARROWER or disjoint range is a typed hold; coverage is judged against the union of the history."""
        if type(instrument) is not str or not instrument or type(scope) is not str or not scope or type(first_seq) is not int or type(last_seq) is not int or isinstance(first_seq, bool) or isinstance(last_seq, bool) or first_seq < 0 or last_seq < first_seq: _hold("MALFORMED")
        c = self._c()
        try:
            c.execute("BEGIN IMMEDIATE"); self._sealed(c); h = c.execute("SELECT MIN(first_seq), MAX(last_seq) FROM expected WHERE instrument=?", (instrument,)).fetchone()
            if h[0] is not None:
                if (first_seq, last_seq) == (h[0], h[1]): c.execute("COMMIT"); return "RETRY"
                if first_seq > h[0] or last_seq < h[1]: c.execute("ROLLBACK"); _hold("EXPECTED_RANGE_NARROWED", instrument)
            c.execute("INSERT INTO expected(instrument, first_seq, last_seq, scope) VALUES(?,?,?,?)", (instrument, first_seq, last_seq, scope)); self._bump(c, "generation"); c.execute("COMMIT"); return "DECLARED"
        except sqlite3.Error:
            try: c.execute("ROLLBACK")
            except sqlite3.Error: pass
            raise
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
    def any_rows(self, instrument, lo, hi):
        """R131: True when ANY stream holds a stored row, retry, pending capture or conflict of `instrument` with a source sequence in [lo, hi], or an expected range is declared for it (an instrument proven empty is none of these)."""
        c = self._c()
        try:
            for q in ("SELECT 1 FROM ticks WHERE instrument=? AND src_seq BETWEEN ? AND ?", "SELECT 1 FROM retry_log WHERE instrument=? AND src_seq BETWEEN ? AND ?", "SELECT 1 FROM pending WHERE instrument=? AND src_seq BETWEEN ? AND ?", "SELECT 1 FROM conflicts WHERE instrument=? AND src_seq BETWEEN ? AND ?"):
                if c.execute(q + " LIMIT 1", (instrument, lo, hi)).fetchone(): return True
            return c.execute("SELECT 1 FROM expected WHERE instrument=? LIMIT 1", (instrument,)).fetchone() is not None
        finally: c.close()
    def expected_hull(self, instrument):
        """R131: (min first_seq, max last_seq) over every declared expected range of `instrument`, or None: part of the REQUIRED inventory of an effect, whatever the offers cover."""
        c = self._c()
        try:
            r = c.execute("SELECT MIN(first_seq), MAX(last_seq) FROM expected WHERE instrument=?", (instrument,)).fetchone()
            return None if r[0] is None else (r[0], r[1])
        finally: c.close()
    def window(self, instrument, start_msc, end_msc, source=None):
        """ticks of a window plus the coverage verdict: GAPS (interior or declared head/tail missing, or pending captures), COMPLETE (a declared range fully stored), UNKNOWN (nothing declared: an empty window is NOT zero ticks) or MIXED_SOURCES (R131: rows or pending captures of more than one (provider, server, epoch) stream: two streams never add up to one complete history). `source=(provider, server, epoch)` reads ONE stream only: another stream's rows and pending captures neither fill its gaps nor count in it. `sources` lists every stream present."""
        c = self._c()
        try:
            c.execute("BEGIN"); rows = self._rows(c, instrument); exp = c.execute("SELECT MIN(first_seq), MAX(last_seq) FROM expected WHERE instrument=?", (instrument,)).fetchone(); exp = None if exp[0] is None else exp
            prov = {r[0]: (r[1], r[2], r[3]) for r in c.execute("SELECT src_seq, provider, server, epoch FROM ticks WHERE instrument=?", (instrument,))}
            pend = [(r[0], (r[1], r[2], r[3])) for r in c.execute("SELECT src_seq, provider, server, epoch FROM pending WHERE instrument=? ORDER BY src_seq", (instrument,))]; c.execute("COMMIT")
        finally: c.close()
        sources = sorted(set(prov.values()) | {p for _, p in pend})
        if source is not None:
            source = tuple(source); rows = [r for r in rows if prov.get(r["src_seq"]) == source]; pend = [x for x in pend if x[1] == source]
        pend = [x[0] for x in pend]
        seqs = sorted(r["src_seq"] for r in rows); miss = [(a + 1, b - 1) for a, b in zip(seqs, seqs[1:]) if b - a > 1]
        if exp is not None:
            if not seqs: miss.append((exp[0], exp[1]))
            else:
                if seqs[0] > exp[0]: miss.append((exp[0], seqs[0] - 1))
                if seqs[-1] < exp[1]: miss.append((seqs[-1] + 1, exp[1]))
        cov = "UNKNOWN" if exp is None and not miss and not pend else ("GAPS" if miss or pend else "COMPLETE")
        if source is None and len(sources) > 1 and cov != "GAPS": cov = "MIXED_SOURCES"
        t = [r for r in rows if start_msc <= r["time_msc"] < end_msc]
        return {"ticks": t, "tick_count": len(t), "coverage": cov, "missing": sorted(miss), "pending": pend, "sources": sources}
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
            conflicts = [list(r) for r in c.execute("SELECT instrument, src_seq, kept, offered, offered_payload, offered_provenance FROM conflicts ORDER BY n")]
            pending = [list(r) for r in c.execute("SELECT instrument, src_seq, eid, payload, backfill, provider, server, epoch FROM pending ORDER BY n")]
            retries = [list(r) for r in c.execute("SELECT instrument, src_seq, eid, backfill, provider, server, epoch, against FROM retry_log ORDER BY n")]
            incidents = [list(r) for r in c.execute("SELECT kind, instrument, src_seq, detail FROM incidents WHERE kind != 'JOURNAL_ID' ORDER BY n")]
            jid = self._one_id(c)      # R131: the identity is part of the MANIFEST (so a published generation names its journal and another journal with the same bytes cannot be recovered under it), not of the economic digest  # R130: the anchor row is identity, not an incident, and not part of the content digest
            expected = [list(r) for r in c.execute("SELECT instrument, first_seq, last_seq, scope FROM expected ORDER BY n")]
            k = dict(c.execute("SELECT k, v FROM counters")); n = c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0]
            gaps = {}
            for i in ins:
                s = [r[0] for r in c.execute("SELECT src_seq FROM ticks WHERE instrument=? ORDER BY src_seq", (i,))]; gaps[i] = [(a + 1, b - 1) for a, b in zip(s, s[1:]) if b - a > 1]
            c.execute("COMMIT")
        finally: c.close()
        stats = {"captured": k.get("captured", 0), "retries": k.get("retries", 0), "conflicts": k.get("conflicts", 0), "quarantined": k.get("quarantined", 0), "provenance_differs": k.get("provenance_differs", 0), "stored": n, "pending": len(pending), "incidents": len(incidents), "audit_capacity": self.capacity, "dropped": 0}
        return {"digest": h.hexdigest(), "journal_id": jid, "stats": stats, "gaps": gaps, "generation": k.get("generation", 0), "conflicts": _h(conflicts), "pending": _h(pending), "incidents": _h(incidents), "expected": _h(expected), "retries": _h(retries), "row_mismatches": bad}
    def stats(self): return self._snapshot()["stats"]
    def digest(self): return self._snapshot()["digest"]
    def manifest(self): return self._snapshot()
    def verify(self, trusted):
        now = self._snapshot(); out = [k for k in trusted if now.get(k) != trusted[k]]
        if now["row_mismatches"] and "row_mismatches" not in out: out.append("row_mismatches")
        return out
    # ---- publication and recovery (R128) ----
    def publish(self, directory):
        """publish an IMMUTABLE generation `gen-<n>` (db + manifest sidecar). R129: the snapshot is COPIED first (one sqlite backup = one consistent state) and the manifest is computed from the COPY, so the published pair is always self-consistent whatever a concurrent writer does after the copy; the copy is sealed read-only; the database is linked into place exclusively, the sidecar (the commit marker) last and exclusively, so two publishers, a cut before the sidecar, or an existing generation never overwrite or destroy the last good one. Returns the trust ANCHOR the caller must hold elsewhere."""
        os.makedirs(directory, exist_ok=True)
        with self._dirlock(directory): return self._publish(directory)      # R131: ONE publisher per directory from the first link to the marker: a second publisher never removes another's in-progress database
    @staticmethod
    @contextlib.contextmanager
    def _dirlock(directory):
        fd = os.open(os.path.join(directory, ".publish.lock"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            deadline = time.monotonic() + 30
            while True:
                try: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB); break
                except OSError:
                    if time.monotonic() > deadline: _hold("PUBLISH_LOCK_TIMEOUT", directory)
                    time.sleep(0.002)
            yield
        finally:
            try: fcntl.flock(fd, fcntl.LOCK_UN)
            finally: os.close(fd)
    def _publish(self, directory):
        tag = "%d.%d.%d" % (os.getpid(), threading.get_ident(), next(_SEQ)); tmp = os.path.join(directory, ".tmp-" + tag + ".db")
        for x in (tmp, tmp + ".side"):
            if os.path.exists(x): os.remove(x)
        src = self._c(); dst = sqlite3.connect(tmp)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        try:
            m = TickJournal(tmp, self.capacity, create=False).manifest()
            if m["row_mismatches"]: _hold("PUBLISH_REFUSED_SOURCE_INTEGRITY", len(m["row_mismatches"]))
            c = sqlite3.connect(tmp); c.execute("INSERT OR REPLACE INTO counters(k, v) VALUES('sealed', 1)"); c.commit(); c.close()
            g = m["generation"]; db, side = os.path.join(directory, "gen-%d.db" % g), os.path.join(directory, "gen-%d.json" % g)
            if os.path.exists(side): _hold("GENERATION_ALREADY_PUBLISHED", g)
            committed = self.committed_generations(directory)
            if committed:      # R132 item 5: ONLY the successor of the exact CURRENT committed parent may become current. The writer's recorded parent (set by a CURRENT_WRITER recovery or by its own last publication) must equal the directory head's generation AND manifest digest, compared here under the directory lock: a clone that was recovered from an older generation, or whose parent was replaced by another publisher, is refused even when its own generation counter has moved past the head
                hg = max(committed); hm = json.load(open(os.path.join(directory, "gen-%d.json" % hg)))
                if self._parent() != (hg, hm.get("digest")) or g <= hg: _hold("PUBLISH_NOT_A_SUCCESSOR_OF_THE_CURRENT_PARENT", "parent=%r head=%d new=%d" % (self._parent(), hg, g))
            if os.path.exists(db): os.remove(db)      # a database WITHOUT its sidecar is an incomplete publication (a cut before the commit marker); the committed generations are untouched
            body = json.dumps(m, sort_keys=True); open(tmp + ".side", "w").write(body)
            try: os.link(tmp, db)
            except FileExistsError: _hold("GENERATION_ALREADY_PUBLISHED", g)
            try: os.link(tmp + ".side", side)
            except FileExistsError: _hold("GENERATION_ALREADY_PUBLISHED", g)
            self._set_parent(g, m["digest"]); return {"generation": g, "manifest_sha": hashlib.sha256(body.encode()).hexdigest(), "digest": m["digest"]}
        finally:
            for x in (tmp, tmp + ".side"):
                if os.path.exists(x): os.remove(x)
    @staticmethod
    def _parent_of(path):      # the parent record is a SIDECAR next to the journal file (the journal's own schema is closed: an extra table is an unsupported schema); a missing or unreadable sidecar is "no parent", which can never publish into a directory that already has a generation
        try: r = json.load(open(path + ".lineage")); return (int(r["parent_gen"]), str(r["parent_digest"]))
        except (OSError, ValueError, KeyError, TypeError): return None
    def _parent(self): return self._parent_of(self.path)
    @staticmethod
    def _put_parent(path, g, digest):
        t = path + ".lineage.tmp"; open(t, "w").write(json.dumps({"parent_gen": g, "parent_digest": digest}, sort_keys=True)); os.replace(t, path + ".lineage")
    def _set_parent(self, g, digest): self._put_parent(self.path, g, digest)
    @staticmethod
    def committed_generations(directory):
        return sorted(int(f[4:-5]) for f in os.listdir(directory) if f.startswith("gen-") and f.endswith(".json") and os.path.exists(os.path.join(directory, f[:-5] + ".db")))
    @classmethod
    def recover(cls, directory, anchor, target, capacity=None, purpose="HISTORICAL"):
        """create `target` from the published generation named by the caller-held ANCHOR, after FULL verification and before any write to `target`. Missing, wrong, cut or unreadable generations are typed refusals and leave `target` absent. R129: historical restore and current-writer eligibility are separate: purpose HISTORICAL (default) yields a SEALED read-only journal of that state (an older anchor is a valid historical reading); purpose CURRENT_WRITER is allowed only for the NEWEST committed generation in the directory and yields a writer."""
        if purpose not in ("HISTORICAL", "CURRENT_WRITER"): _hold("PURPOSE_MALFORMED")
        if type(anchor) is not dict or set(anchor) != {"generation", "manifest_sha", "digest"} or type(anchor["generation"]) is not int: _hold("ANCHOR_MALFORMED")
        if os.path.exists(target): _hold("TARGET_EXISTS", target)
        g = anchor["generation"]; db, side = os.path.join(directory, "gen-%d.db" % g), os.path.join(directory, "gen-%d.json" % g)
        if not os.path.exists(db) or not os.path.exists(side): _hold("GENERATION_MISSING", g)
        body = open(side).read()
        if hashlib.sha256(body.encode()).hexdigest() != anchor["manifest_sha"]: _hold("MANIFEST_NOT_THE_ANCHORED_ONE", g)
        m = json.loads(body)
        if m.get("generation") != g or m.get("digest") != anchor["digest"]: _hold("MANIFEST_GENERATION_OR_DIGEST_DIFFERS", g)
        capacity = m.get("stats", {}).get("audit_capacity") if capacity is None else capacity      # the audited capacity is part of the manifest; a restore keeps it unless the caller sets another
        try: got = cls(db, capacity, create=False).manifest()
        except sqlite3.Error: _hold("DATABASE_UNREADABLE", g)
        if json.dumps(got, sort_keys=True) != json.dumps(m, sort_keys=True): _hold("DATABASE_NOT_THE_MANIFESTED_ONE", g)
        if got["row_mismatches"]: _hold("DATABASE_ROW_INTEGRITY", g)
        if purpose == "CURRENT_WRITER" and g != max(cls.committed_generations(directory)): _hold("ROLLBACK_NOT_ELIGIBLE_AS_WRITER", g)
        tmp = target + ".tmp"
        if os.path.exists(tmp): os.remove(tmp)
        src = sqlite3.connect("file:%s?mode=ro" % db, uri=True); dst = sqlite3.connect(tmp)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        if purpose == "CURRENT_WRITER":
            c = sqlite3.connect(tmp); c.execute("DELETE FROM counters WHERE k='sealed'"); c.commit(); c.close(); cls._put_parent(target, g, anchor["digest"])      # R132 item 5: a writer clone records the EXACT parent it was recovered from
        os.replace(tmp, target); return cls(target, capacity, create=False)
    def backup(self, dest):
        """legacy single-file backup: never overwrites an existing destination and never reads from a missing source; returns the copy's digest."""
        if os.path.exists(dest): _hold("BACKUP_DESTINATION_EXISTS", dest)
        src = self._c(); tmp = dest + ".tmp"; dst = sqlite3.connect(tmp)
        try: src.backup(dst)
        finally: dst.close(); src.close()
        os.replace(tmp, dest); return TickJournal(dest, self.capacity, create=False).digest()
