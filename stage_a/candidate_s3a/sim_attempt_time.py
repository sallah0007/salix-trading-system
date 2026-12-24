"""R115 item 10 (SIM / test source ONLY; NOT an appointed time source; the production acceptance-time source stays UNAPPOINTED; `qualified` False).
An explicit DURABLE, PROCESS-SAFE attempt-time source in the fence's time domain for the per-CAS-attempt protocol (`coordination/attempt_time`): every `mint()` is an atomic fetch-and-increment on a durable backend, so a value is minted exactly once across processes, restarts and instances, and is strictly increasing. It never reads a wall, bar or report clock, has no default start (the start and the fence are SUPPLIED), and refuses to mint at or after the fence (an acceptance time is strictly before the fence). It is a port the protocol consumes; it decides nothing about which writer wins (that is the journal CAS)."""
import json, os, threading
from ..coordination import attempt_time as _AT
from ..errors import Refusal

class MemBackend:
    """in-process durable stand-in (a dict that outlives the objects using it); thread-safe"""
    def __init__(self): self._d = {}; self._l = threading.Lock()
    def update(self, key, fn):
        with self._l: v = fn(self._d.get(key)); self._d[key] = v; return v
    def read(self, key):
        with self._l: return self._d.get(key)

class FileBackend:
    """a file with an exclusive advisory lock (fcntl.flock) and fsync'd atomic replace: safe across simultaneous OS processes on one host. R116: ALL keys are kept (one JSON object); an unreadable file is a typed MALFORMED hold, never an empty state"""
    def __init__(self, path): self.path = path
    def _load(self):
        if not os.path.exists(self.path): return {}
        try:
            with open(self.path) as fh: d = json.load(fh)
        except (ValueError, OSError) as e: raise Refusal(self.path, code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD") from e
        if type(d) is not dict: raise Refusal(self.path, code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        return d
    def update(self, key, fn):
        import fcntl
        lock = self.path + ".lock"
        with open(lock, "a+") as lf:
            fcntl.flock(lf, fcntl.LOCK_EX)
            try:
                d = self._load(); v = fn(d.get(key)); d[key] = v; tmp = self.path + ".tmp.%d" % os.getpid()
                with open(tmp, "w") as fh: json.dump(d, fh); fh.flush(); os.fsync(fh.fileno())
                os.replace(tmp, self.path); fd = os.open(os.path.dirname(self.path) or ".", os.O_RDONLY)
                try: os.fsync(fd)
                finally: os.close(fd)
                return v
            finally: fcntl.flock(lf, fcntl.LOCK_UN)
    def read(self, key): return self._load().get(key)

class FileWitness:
    """SIM witness over a directory: one file per key, created with O_EXCL (put-if-absent is atomic across simultaneous OS processes) and fsync'd; the key is hex-encoded in the file name"""
    def __init__(self, root): self.root = root; os.makedirs(root, exist_ok=True)
    def _p(self, key): return os.path.join(self.root, key.encode().hex())
    def put_if_absent(self, key, data):
        try: fd = os.open(self._p(key), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        except FileExistsError: return False
        try: os.write(fd, data); os.fsync(fd)
        finally: os.close(fd)
        d = os.open(self.root, os.O_RDONLY)
        try: os.fsync(d)
        finally: os.close(d)
        return True
    def get(self, key):
        try:
            with open(self._p(key), "rb") as fh: return fh.read(), 1
        except FileNotFoundError: return None
    def list_prefix(self, prefix):
        out = []
        for n in os.listdir(self.root):
            try: k = bytes.fromhex(n).decode()
            except ValueError: continue
            if k.startswith(prefix): out.append(k)
        return sorted(out)

_NAME = "SIM_ATTEMPT_TIME_V2"
_DOMAIN = "SIM_FENCE_TIME_DOMAIN"
def _int(v): return type(v) is int and v >= 0
class DurableAttemptTime:
    """R116 (item 10; SIM only; NOT an appointed production source; `qualified` False). The counter state is a typed, versioned, bound record; because that record is REPLACEABLE, two independent facts live in a separate durable WITNESS store (put-if-absent): the creation marker (the binding) and one `minted/<n>` key per minted value, BURNED (never committed) attempts included. `create` happens only when BOTH the state and the witness are empty; `recover` needs both and the state at or above the witness high-water. A lost, emptied, reset, retyped or re-bound state is a named CONTINUITY / BINDING / MALFORMED hold, never a silent re-creation. `floor` is an optional independent chain proof (the highest accepted time in the authoritative journals)."""
    KEY = "sim/attempt_time/state"; CREATED = "sim/attempt_time/created"; MINTED = "sim/attempt_time/minted/"
    SIM_DURABLE = True
    def __init__(self, backend, *, start, fence, domain=_DOMAIN, witness=None, recover=False, floor=None):
        if type(start) is not int or isinstance(start, bool) or start < 0 or type(fence) is not int or isinstance(fence, bool) or fence <= start: raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        if not callable(getattr(backend, "update", None)) or not callable(getattr(backend, "read", None)): raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        if witness is None or not all(callable(getattr(witness, m, None)) for m in ("put_if_absent", "get", "list_prefix")): raise Refusal("attempt-time witness", code="ATTEMPT_TIME_WITNESS_REQUIRED_HELD")
        if type(domain) is not str or not domain or type(recover) is not bool or (floor is not None and not callable(floor)): raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        self._b, self._w, self.start, self.fence, self.domain, self._floor = backend, witness, start, fence, domain, floor
        self.legacy_scope = _AT.legacy_split_scope_now()      # R123: the explicit legacy scope is CAPTURED here, in the constructing context; the strict acceptor reads this object (and whether it is still active), never ambient state
        self.binding = {"name": _NAME, "domain": domain, "start": start, "fence": fence}; self._bj = json.dumps(self.binding, sort_keys=True).encode()
        if not recover:
            def create(cur):      # under the backend lock: creation is serialised, so two creators cannot both see an empty state and neither can mistake the other for a loss
                if cur is not None: return cur
                if not self._w.put_if_absent(self.CREATED, self._bj): raise Refusal("the witness exists but the state is gone", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
                return self._new()
            self._b.update(self.KEY, create)
        have = self._witness_created(); cur = self._b.read(self.KEY)
        if have is None or cur is None: raise Refusal("the state or the witness is missing", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        if have != self._bj: raise Refusal("binding", code="ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD")
        self._state(cur); self._continuity()
    def _new(self): return {"name": _NAME, "domain": self.domain, "start": self.start, "fence": self.fence, "last": self.start}
    def _witness_created(self):
        g = self._w.get(self.CREATED); return None if g is None else g[0]
    def _state(self, st):
        if type(st) is not dict or set(st) != {"name", "domain", "start", "fence", "last"} or not all(_int(st[k]) for k in ("start", "fence", "last")) or type(st["name"]) is not str or type(st["domain"]) is not str: raise Refusal("state", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        if {k: st[k] for k in ("name", "domain", "start", "fence")} != self.binding: raise Refusal("state", code="ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD")
        if st["last"] < st["start"] or st["last"] > st["fence"]: raise Refusal("state", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        return st["last"]
    def _witness_high_water(self):
        hw = None
        for k in self._w.list_prefix(self.MINTED):
            n = k[len(self.MINTED):]
            if not n.isdigit(): raise Refusal(k, code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
            hw = int(n) if hw is None or int(n) > hw else hw
        return hw
    def _continuity(self):
        hw = self._witness_high_water(); last = self._state(self._b.read(self.KEY)); fl = None if self._floor is None else self._floor()      # the witness is read FIRST: a mint writes the state before the witness, so on an intact source `last >= hw` holds even while other processes mint
        if hw is not None and last < hw: raise Refusal("state behind the witness: %r < %r" % (last, hw), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        if fl is not None and (not _int(fl) or last < fl): raise Refusal("state behind the chain: %r < %r" % (last, fl), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        return last
    def assert_floor(self, hw):
        """an independent chain proof supplied AFTER construction (the accepted high-water of the reopened journals)"""
        if hw is not None and (not _int(hw) or self._state(self._b.read(self.KEY)) < hw): raise Refusal("state behind the chain: %r" % (hw,), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
    def verify(self):
        """R118 (item 1): the FULL source proof, re-run at every mint and before every new effect (not only at construction): the durable creation marker must still equal this binding, the state must carry the same binding, and the witness/floor continuity must hold"""
        have = self._witness_created()
        if have is None: raise Refusal("the creation marker is gone", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        if have != self._bj: raise Refusal("binding", code="ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD")
        return self._continuity()
    def mint(self):
        self.verify()
        def inc(cur):
            n = self._state(cur) + 1
            if n >= self.fence: raise Refusal(repr(n), code="ATTEMPT_TIME_NOT_BEFORE_FENCE_HELD")      # acceptance time is STRICTLY before the fence; the counter is not advanced by a refusal
            st = dict(cur); st["last"] = n; return st
        n = self._b.update(self.KEY, inc)["last"]
        if not self._w.put_if_absent(self.MINTED + "%020d" % n, b"1"): raise Refusal(repr(n), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")      # this value was already minted by someone: the state was replaced
        return n
    def last(self): return self._state(self._b.read(self.KEY))

class AtomicAttemptTime:
    """R122 (S1; SIM only; NOT an appointed production source; `qualified` False). The attempt-time source whose ENTIRE proof state lives in the SAME transactional store as the journal it stamps (the physical SIM prefix included), so one `SIM_TXN_V1` commit carries the journal-head compare (and with it the fencing epoch), the record, the NEW proof generation (value, writer epoch, expected head, journal key) and the per-value continuity witness together. A value is therefore authorised only by the winning HEAD transition: a failed compare writes nothing and the next attempt re-reads the generation (a FRESH attempt). `mint()` is refused on purpose: no value exists outside a commit.
    Built unbound (`start`, `fence`, `domain`) and bound to the journal's store by `RowAcceptor` (`bind(store)`); `recover=True` requires the marker and state to exist. Continuity (R116-R118 semantics): the creation marker must still equal the binding, the state must carry it, the witnessed high-water must not exceed the state, and an optional floor (the accepted chain) must not exceed it. The marker and the minted witnesses are compared INSIDE the commit, so deleting the marker between the read and the commit fails the commit."""
    SIM_DURABLE = True; ATOMIC_TXN = True
    NAME = "SIM_ATTEMPT_TIME_ATOMIC_V1"
    KEY = "sim/attempt_time/atomic/state"; CREATED = "sim/attempt_time/atomic/created"; MINTED = "sim/attempt_time/atomic/minted/"
    def __init__(self, *, start, fence, domain=_DOMAIN, recover=False, floor=None):
        if type(start) is not int or isinstance(start, bool) or start < 0 or type(fence) is not int or isinstance(fence, bool) or fence <= start: raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        if type(domain) is not str or not domain or type(recover) is not bool or (floor is not None and not callable(floor)): raise Refusal("attempt-time source", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        self.start, self.fence, self.domain, self._recover, self._floor = start, fence, domain, recover, floor; self._s = None
        self.binding = {"name": self.NAME, "domain": domain, "start": start, "fence": fence}; self._bj = json.dumps(self.binding, sort_keys=True).encode()
    def _new_state(self): return {**self.binding, "last": self.start, "generation": 0, "epoch": 0, "head": [0, ""], "journal_key": ""}
    @staticmethod
    def _enc(st): return json.dumps(st, sort_keys=True).encode()
    def bind(self, store):
        """-> a BOUND copy over `store` (the journal's store). Creating needs a transactional store: the marker and the first state are written in one commit and only when both are absent."""
        if getattr(store, "TRANSACTIONAL", False) is not True or not callable(getattr(store, "txn", None)): raise Refusal("store", code="STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD")
        b = AtomicAttemptTime(start=self.start, fence=self.fence, domain=self.domain, recover=self._recover, floor=self._floor); b._s = store
        if not self._recover:
            m, st = store.get(self.CREATED), store.get(self.KEY)
            if m is None and st is None:
                if not store.txn([(self.CREATED, None), (self.KEY, None)], [(self.CREATED, self._bj), (self.KEY, self._enc(b._new_state()))]) and (store.get(self.CREATED) is None or store.get(self.KEY) is None): raise Refusal("create", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
            elif m is None or st is None: raise Refusal("the state or the marker exists without the other", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        b.verify(); return b
    def _need(self):
        if self._s is None: raise Refusal("source", code="ATTEMPT_TIME_SOURCE_UNBOUND_HELD")
        return self._s
    def _parse(self, raw):
        try: st = json.loads(raw.decode())
        except (ValueError, UnicodeDecodeError, AttributeError) as e: raise Refusal("state", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD") from e
        keys = {"name", "domain", "start", "fence", "last", "generation", "epoch", "head", "journal_key"}
        if type(st) is not dict or set(st) != keys or not all(_int(st[k]) for k in ("start", "fence", "last", "generation", "epoch")) or type(st["journal_key"]) is not str or type(st["head"]) is not list or len(st["head"]) != 2 or not _int(st["head"][0]) or type(st["head"][1]) is not str: raise Refusal("state", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        if {k: st[k] for k in ("name", "domain", "start", "fence")} != self.binding: raise Refusal("state", code="ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD")
        if st["last"] < st["start"] or st["last"] > st["fence"]: raise Refusal("state", code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
        return st
    def _witness_high_water(self):
        hw = None
        for k in self._need().list_prefix(self.MINTED):
            n = k[len(self.MINTED):]
            if not n.isdigit(): raise Refusal(k, code="ATTEMPT_TIME_SOURCE_MALFORMED_HELD")
            hw = int(n) if hw is None or int(n) > hw else hw
        return hw
    def verify(self):
        s = self._need(); m = s.get(self.CREATED)
        if m is None: raise Refusal("the creation marker is gone", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        if m[0] != self._bj: raise Refusal("binding", code="ATTEMPT_TIME_SOURCE_BINDING_DIFFERS_HELD")
        hw = self._witness_high_water(); g = s.get(self.KEY)
        if g is None: raise Refusal("the state is gone", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        st = self._parse(g[0]); last = st["last"]; fl = None if self._floor is None else self._floor()
        if hw is not None and last < hw: raise Refusal("state behind the witness: %r < %r" % (last, hw), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        # R123: every commit moves the state by EXACTLY one witnessed value and one generation in the same transaction, so the state must equal the witnessed high water (the start before any commit) and its generation must equal the number of witnesses; a state moved ahead alone (30 -> 31), a deleted witness, or a generation reset is an integrity failure at open and at every re-proof, never accepted silently
        n = sum(1 for _ in s.list_prefix(self.MINTED))
        if last != (self.start if hw is None else hw): raise Refusal("state %r is not the witnessed high water %r" % (last, hw), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        if st["generation"] != n: raise Refusal("generation %r but %r witnesses" % (st["generation"], n), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        if fl is not None and (not _int(fl) or last < fl): raise Refusal("state behind the chain: %r < %r" % (last, fl), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
        return last
    def assert_floor(self, hw):
        if hw is not None and (not _int(hw) or self._parse(self._need().get(self.KEY)[0])["last"] < hw): raise Refusal("state behind the chain: %r" % (hw,), code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")
    def mint(self): raise Refusal("atomic source", code="ATTEMPT_TIME_ATOMIC_SOURCE_CANNOT_MINT_OUTSIDE_THE_COMMIT_HELD")
    def last(self): return self._parse(self._need().get(self.KEY)[0])["last"]
    def begin(self, burned=()):
        """R123: `burned` = candidate times of EARLIER abandoned attempts of this call: the new candidate is strictly after every one of them (a fresh time, hence a fresh record hash and key, after a failed or unresolved commit; the abandoned value is never reused). -> (t, TxnProof): the candidate value of this ATTEMPT and the proof generation it is derived from. Nothing is written; the value is authorised only if the journal commit that carries `proof` wins."""
        from ..storage.txn_contract import TxnProof
        self.verify(); s = self._need(); g = s.get(self.KEY); st = self._parse(g[0]); n = max([st["last"]] + [b for b in burned if _int(b)]) + 1
        if n >= self.fence: raise Refusal(repr(n), code="ATTEMPT_TIME_NOT_BEFORE_FENCE_HELD")
        def build(ctx): return self._enc({**{k: st[k] for k in ("name", "domain", "start", "fence")}, "last": n, "generation": st["generation"] + 1, "epoch": ctx.epoch, "head": [ctx.expected_head.seq, ctx.expected_head.hash], "journal_key": ctx.journal_key})
        return n, TxnProof(self.KEY, g[0], build, expect={self.CREATED: self._bj}, creates=[(self.MINTED + "%020d" % n, b"1")])
