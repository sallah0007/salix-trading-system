"""R104 (SIM; CODER_AUTHORED; imports nothing from fw/ml/tests/gateway/core; no production, protocol, migration or authority change; `qualified` stays False).
WHY. R103 made ONE in-process linearization point (the `sim_prerequisites` layer + boundary lock). A second PROCESS sharing the same durable state was not excluded (R103 named limit).
WHAT. `DurableObjectStore`: a SHARED TRANSACTIONAL SIM store (one sqlite3 file; ObjectStore protocol: get / put_if_absent / put_if_match / list_prefix) that ALSO holds the versioned prerequisite INPUTS (name, identity, scope, version, value) in the SAME database. `insert_conditional(key, data, cond)` evaluates the caller's condition and performs the insertion inside ONE `BEGIN IMMEDIATE` transaction, and `set_input` (publisher AND revoker) takes the same write lock, so the decision at the actual effect is one atomic step across processes: either the inputs are exactly the guarded ones and the record lands, or nothing is written.
TEST-STORE PROOF IS NOT PRODUCTION QUALIFICATION: this is a SIM file store (no provider, no durability qualification, no fsync policy claim, no network filesystem claim). It qualifies nothing and appoints no authority.
FAULT POINTS (named; spawned-process tests only): `R104_CRASH_AT` in {before_begin, after_check, after_insert, after_commit} hard-exits the process (`os._exit(97)`) at that point; `lose_ack_on_next_write` commits and then raises `UnknownCommit` (the caller sees an ambiguous result and must retry exactly)."""
import contextlib, os, sqlite3, threading, types
from ..errors import Refusal, UnknownCommit

_UNSET = object()
CRASH_POINTS = ("before_begin", "before_read", "after_check", "after_insert", "after_commit")
CRASH_EXIT = 97
def _val_to_db(v): return "N" if v is None else ("T" if v is True else ("F" if v is False else None))
def _val_from_db(s): return {"N": None, "T": True, "F": False}[s]
class DurableObjectStore:
    _R104_DURABLE = True
    def __init__(self, path, busy_ms=60000):
        if type(path) is not str or not path: raise Refusal("path", code="SIM_DURABLE_STORE_PATH_MALFORMED_HELD")
        if type(busy_ms) is not int or isinstance(busy_ms, bool) or busy_ms < 0: raise Refusal("busy_ms", code="SIM_DURABLE_STORE_BUSY_TIMEOUT_MALFORMED_HELD")
        self.path = path; self.busy_ms = busy_ms; self._lock = threading.RLock(); self._tx = False; self._armed = False; self._nth = 0; self.lose_ack_on_next_write = False; self.drop_next_write = False
        self._c = self._connect()
        with self._lock:
            self._c.execute("CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, data BLOB NOT NULL, etag INTEGER NOT NULL)")
            self._c.execute("CREATE TABLE IF NOT EXISTS inputs(name TEXT PRIMARY KEY, identity TEXT NOT NULL, scope TEXT NOT NULL, version INTEGER NOT NULL, value TEXT NOT NULL)")
    def _connect(self):
        c = sqlite3.connect(self.path, timeout=self.busy_ms / 1000.0, isolation_level=None, check_same_thread=False); c.execute("PRAGMA busy_timeout=%d" % self.busy_ms); return c
    def _reopen(self):
        """R105 item 3: after a commit whose outcome and rollback are both uncertain the connection is DROPPED and re-opened (a connection left inside a transaction is never reused)"""
        try: self._c.close()
        except Exception: pass
        self._c = self._connect()
    # ---- fault points ----
    def _pt(self, name):
        if not self._armed or str(self._nth) != os.environ.get("R104_NTH", "1"): return      # fault points apply ONLY to the N-th conditional publication insertion of this process (default the first; never setup, declarations or revocations)
        if os.environ.get("R104_CRASH_AT") == name: os._exit(CRASH_EXIT)
        if os.environ.get("R104_PAUSE_AT") == name:      # deterministic interleaving for spawned-process tests: announce, then block until the release file exists (bounded)
            import time
            rd, wt = os.environ.get("R104_PAUSE_READY"), os.environ.get("R104_PAUSE_WAIT")
            if rd: open(rd, "w").write("paused")
            t0 = time.time()
            while wt and not os.path.exists(wt) and time.time() - t0 < 90: time.sleep(0.02)
    # ---- transactions: ONE write lock for every publisher and every revoker, across processes ----
    @contextlib.contextmanager
    def transaction(self):
        with self._lock:
            if self._tx: yield; return      # nested use joins the open transaction (same thread; the RLock is held)
            self._pt("before_begin")
            try: self._c.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError as e: raise Refusal("store", code="SIM_DURABLE_STORE_BUSY_AT_ENTRY_HELD") from e      # R105: bounded by busy_ms; NOTHING was started, so nothing was changed
            self._tx = True
            try: yield
            except BaseException:
                self._tx = False
                try: self._c.execute("ROLLBACK")
                except sqlite3.Error: self._reopen()
                raise
            else:
                self._pt("after_insert")
                try: self._c.execute("COMMIT")
                except sqlite3.Error as e: self._commit_failed(e)
                self._tx = False; self._pt("after_commit")
    def _commit_failed(self, e):
        """R105 item 3: a COMMIT that raised (e.g. SQLITE_BUSY while a reader on another connection holds its lock) leaves the transaction OPEN. R104 left `_tx` True, so the NEXT insertion joined that transaction and returned True, and a later close lost both. Now: roll back; when the rollback is confirmed the write definitely did NOT happen (typed, exact retry is safe); when it cannot be confirmed the connection is dropped and the outcome is UnknownCommit (the caller retries the idempotent write exactly and reads back). Never a false success"""
        self._tx = False
        try: self._c.execute("ROLLBACK"); rolled = not self._c.in_transaction
        except sqlite3.Error: rolled = False
        if rolled: raise Refusal("store", code="SIM_DURABLE_COMMIT_FAILED_NOT_APPLIED_HELD") from e
        self._reopen(); raise UnknownCommit("commit failed and the rollback is unconfirmed") from e
    def _next_etag(self): return (self._c.execute("SELECT COALESCE(MAX(etag),0)+1 FROM kv").fetchone()[0])
    # ---- ObjectStore protocol ----
    def get(self, key):
        with self._lock:
            r = self._c.execute("SELECT data, etag FROM kv WHERE key=?", (key,)).fetchone()
        return None if r is None else (bytes(r[0]), r[1])
    def _maybe_fault(self):
        if self.drop_next_write: self.drop_next_write = False; raise UnknownCommit("dropped write")
    def _ack(self):
        if self.lose_ack_on_next_write: self.lose_ack_on_next_write = False; raise UnknownCommit("ack lost")
    def put_if_absent(self, key, data):
        self._maybe_fault()
        with self.transaction():
            cur = self._c.execute("INSERT OR IGNORE INTO kv(key,data,etag) VALUES(?,?,?)", (key, bytes(data), self._next_etag())); created = cur.rowcount == 1
        self._ack(); return created
    def insert_conditional(self, key, data, cond):
        """the ONE atomic decision at the actual effect: `cond()` is evaluated INSIDE the write transaction (it reads the shared inputs through `current_inputs`), then the insertion; a Refusal from `cond` rolls everything back"""
        self._maybe_fault()
        with self._lock:
            self._armed = True; self._nth += 1
            try:
                with self.transaction():
                    self._pt("before_read"); cond(); self._pt("after_check")
                    cur = self._c.execute("INSERT OR IGNORE INTO kv(key,data,etag) VALUES(?,?,?)", (key, bytes(data), self._next_etag())); created = cur.rowcount == 1
            finally: self._armed = False
        self._ack(); return created
    def put_if_match(self, key, data, etag):
        self._maybe_fault()
        with self.transaction():
            r = self._c.execute("SELECT etag FROM kv WHERE key=?", (key,)).fetchone()
            if r is None or r[0] != etag: return False
            self._c.execute("UPDATE kv SET data=?, etag=? WHERE key=?", (bytes(data), self._next_etag(), key))
        self._ack(); return True
    TRANSACTIONAL = True
    TXN_ADAPTER_VERSION = "SIM_TXN_V1"
    def txn(self, checks, writes):
        """R122 (S1): the SIM_TXN_V1 multi-key conditional write as ONE `BEGIN IMMEDIATE` SQLite transaction (all checks read inside the write lock, then every write, then COMMIT). The named R104 fault points apply to the N-th such commit of this process. False = a check failed and nothing was written; a lost acknowledgement or a dropped write raises UnknownCommit (the outcome is read back by the caller)."""
        from ..storage.txn_contract import prepare
        checks, writes = prepare(checks, writes)
        self._maybe_fault()
        ok = True
        with self._lock:
            self._armed = True; self._nth += 1
            try:
                with self.transaction():
                    self._pt("before_read")
                    for k, e in checks:
                        r = self._c.execute("SELECT etag FROM kv WHERE key=?", (k,)).fetchone()
                        if (r is None) != (e is None) or (r is not None and r[0] != e): ok = False; break
                    self._pt("after_check")
                    if ok:
                        for k, d in writes: self._c.execute("INSERT OR REPLACE INTO kv(key,data,etag) VALUES(?,?,?)", (k, d, self._next_etag()))
            finally: self._armed = False
        self._ack(); return ok
    def list_prefix(self, prefix):
        with self._lock: return sorted(k for (k,) in self._c.execute("SELECT key FROM kv") if k.startswith(prefix))
    @property
    def _d(self):
        """READ-ONLY compatibility view ({key: (bytes, etag)}) for code and tests that inspect `_d`; it never writes"""
        with self._lock: return types.MappingProxyType({k: (bytes(d), e) for k, d, e in self._c.execute("SELECT key,data,etag FROM kv")})
    # ---- the shared versioned inputs (publishers AND revokers use the same write lock) ----
    @staticmethod
    def _typed(name, identity, scope, value, *, need_ident):
        """R105 item 2: VALIDATE before any SQLite conversion. SQLite's TEXT affinity silently turns the integer 1 into '1' (and True into '1'), so an identity or scope of the wrong TYPE would equal the expected text '1'. Names, identities and scopes must be non-empty `str` exactly; a value must be exactly True, False or None"""
        if type(name) is not str or not name: raise Refusal(str(name), code="SIM_DURABLE_INPUT_MALFORMED_HELD")
        for x in (identity, scope):
            if (x is None and need_ident) or (x is not None and (type(x) is not str or not x)): raise Refusal(name, code="SIM_DURABLE_INPUT_MALFORMED_HELD")
        if value is not _UNSET and _val_to_db(value) is None: raise Refusal(name, code="SIM_DURABLE_INPUT_MALFORMED_HELD")
    def declare_input(self, name, identity, scope, value=True):
        """idempotent: an input that already exists is NEVER overwritten by a declaration (a second process must not reset a revocation)"""
        self._typed(name, identity, scope, value, need_ident=True)
        with self.transaction(): self._c.execute("INSERT OR IGNORE INTO inputs(name,identity,scope,version,value) VALUES(?,?,?,?,?)", (name, identity, scope, 1, _val_to_db(value)))
    def set_input(self, name, value=_UNSET, *, identity=None, scope=None):
        self._typed(name, identity, scope, value, need_ident=False)      # before the transaction and before any conversion
        with self.transaction():
            r = self._c.execute("SELECT identity,scope,value FROM inputs WHERE name=?", (name,)).fetchone()
            if r is None: raise Refusal(name, code="SIM_DURABLE_INPUT_UNDECLARED_HELD")
            ident, sc, v = r; nv = v if value is _UNSET else _val_to_db(value)
            if nv is None: raise Refusal(name, code="SIM_DURABLE_INPUT_MALFORMED_HELD")
            self._c.execute("UPDATE inputs SET identity=?, scope=?, value=?, version=version+1 WHERE name=?", (ident if identity is None else identity, sc if scope is None else scope, nv, name))
    def current_inputs(self):
        """-> {name: (name, identity, scope, version, value)} as of NOW (inside an open transaction: that transaction's view, which holds the write lock)"""
        with self._lock: return {n: (n, i, s, ver, _val_from_db(v)) for n, i, s, ver, v in self._c.execute("SELECT name,identity,scope,version,value FROM inputs")}
    def close(self):
        with self._lock: self._c.close()

def _approve():
    from ..storage.authority_class import approve_test_adapter
    approve_test_adapter(DurableObjectStore)      # R122: a LABELLED SIM test adapter, so a `SimulationStore` can wrap it (physical SIMULATION/ prefix); nothing is qualified by this
_approve()
