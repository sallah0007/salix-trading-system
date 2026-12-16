"""R102 (SIM; CODER_AUTHORED; imports nothing from fw/ml/tests; no Health, Gateway or Core change; appoints NO authority).
WHY. R101 re-checked Health and the Feed prerequisite BEFORE the final reads and before the put, but a synchronous change made between that check and the REAL store insertion (a wrapper of `put_if_absent` that withdraws a prerequisite immediately before delegating, or a version that moves and returns) was not seen: the effect published and only a later current-use read said false. Another check outside the put is insufficient.
WHAT. (1) `Boundary`: ONE in-process lock for the whole conditional publication, with separately injectable VERSIONED SIM inputs (`Versioned`): each has a name, an exact identity and scope, a monotone version and a value. Mutation takes the boundary lock, so a mutation from another thread cannot interleave with an insertion that holds it; a same-thread change before the insertion advances the version (an ABA - withdraw then restore the identical value - still moves it). (2) `install` puts a thin CONDITION LAYER on a store's `put_if_absent`: the condition runs INSIDE that call, immediately before the real insertion, whatever wrapper sits in front of it. (3) `Conditioned` is the context a consumer enters around its effect put to arm the layer for exactly that store and thread.
LIMITS (named). In-process only: no cross-process exclusion and no durable-equivalent compare (that needs the storage/publisher owners). A store replaced by a wrapper that never delegates to the layer does not participate: the consumer detects that AFTER the put (typed hold, no success) because an in-process caller cannot prevent a foreign store from writing. The inputs are SIM inputs (HS_SYNTHETIC_INPUT), not governed Health, authority or approval sources."""
import contextlib, threading
from ..errors import Refusal
_TL = threading.local()
class Versioned:
    def __init__(self, boundary, name, identity, scope, value=True):
        self._b = boundary; self.name = name; self._id = identity; self._scope = scope; self._v = value; self.version = 1; boundary._reg(self)
    def set(self, value=None, *, identity=None, scope=None):
        with self._b.lock:
            if value is not None or identity is None and scope is None: self._v = value
            if identity is not None: self._id = identity
            if scope is not None: self._scope = scope
            self.version += 1
    def withdraw(self): self.set(None)
    def snapshot(self): return (self.name, self._id, self._scope, self.version, self._v)
class Boundary:
    def __init__(self): self.lock = threading.RLock(); self._in = {}
    def _reg(self, x):
        if x.name in self._in: raise ValueError("duplicate prerequisite name " + x.name)
        self._in[x.name] = x
    def snapshot(self):
        with self.lock: return tuple(self._in[n].snapshot() for n in sorted(self._in))
    def verify(self, snap, prefix="SIM_PREREQUISITE"):
        """compares NOW with the snapshot taken at the guard: any version, identity or scope difference, or a withdrawn (None/False) value, is a typed hold"""
        with self.lock:
            for (n, i, sc, ver, val) in snap:
                cur = self._in.get(n)
                if cur is None: raise Refusal(n, code=prefix + "_" + n + "_ABSENT_AT_THE_INSERTION_HELD")
                _, i2, sc2, ver2, val2 = cur.snapshot()
                if (i2, sc2) != (i, sc): raise Refusal(n, code=prefix + "_" + n + "_IDENTITY_OR_SCOPE_CHANGED_AT_THE_INSERTION_HELD")
                if ver2 != ver: raise Refusal(n, code=prefix + "_" + n + "_VERSION_MOVED_AT_THE_INSERTION_HELD")
                if val2 is None or val2 is False: raise Refusal(n, code=prefix + "_" + n + "_WITHDRAWN_AT_THE_INSERTION_HELD")
def install(store):
    """idempotent; -> True when the layer is in place (a store with no callable `put_if_absent` cannot participate -> False)"""
    cur = getattr(store, "put_if_absent", None)
    if not callable(cur): return False
    if getattr(cur, "_r102_layer", False): return True
    orig = cur
    def put(key, data):
        arm = getattr(_TL, "arm", None)
        if arm is not None and arm[0] == id(store):
            _, cond, lock, flag = arm; flag["ran"] = True
            with (lock if lock is not None else contextlib.nullcontext()):
                cond(key); return orig(key, data)
        return orig(key, data)
    put._r102_layer = True; put._orig = orig; store.put_if_absent = put; return True
@contextlib.contextmanager
def conditioned(store, cond, lock=None):
    """arm the layer of `store` for this thread: `cond(key)` runs inside the store call immediately before the real insertion. Yields a dict whose `ran` is True when the layer evaluated the condition (False: the store did not participate)"""
    st = {"ran": False}; prev = getattr(_TL, "arm", None); _TL.arm = (id(store), cond, lock, st)
    try: yield st
    finally: _TL.arm = prev
