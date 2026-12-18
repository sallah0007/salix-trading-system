"""R102 (SIM; CODER_AUTHORED; imports nothing from fw/ml/tests; no Health, Gateway or Core change; appoints NO authority).
WHY. R101 re-checked Health and the Feed prerequisite BEFORE the final reads and before the put, but a synchronous change made between that check and the REAL store insertion (a wrapper of `put_if_absent` that withdraws a prerequisite immediately before delegating, or a version that moves and returns) was not seen: the effect published and only a later current-use read said false. Another check outside the put is insufficient.
WHAT. (1) `Boundary`: ONE in-process lock for the whole conditional publication, with separately injectable VERSIONED SIM inputs (`Versioned`): each has a name, an exact identity and scope, a monotone version and a value. Mutation takes the boundary lock, so a mutation from another thread cannot interleave with an insertion that holds it; a same-thread change before the insertion advances the version (an ABA - withdraw then restore the identical value - still moves it). (2) `install` puts a thin CONDITION LAYER on a store's `put_if_absent`: the condition runs INSIDE that call, immediately before the real insertion, whatever wrapper sits in front of it. (3) `Conditioned` is the context a consumer enters around its effect put to arm the layer for exactly that store and thread.
LIMITS (named). In-process only: no cross-process exclusion and no durable-equivalent compare (that needs the storage/publisher owners). A store replaced by a wrapper that never delegates to the layer does not participate: the consumer detects that AFTER the put (typed hold, no success) because an in-process caller cannot prevent a foreign store from writing. The inputs are SIM inputs (HS_SYNTHETIC_INPUT), not governed Health, authority or approval sources."""
import contextlib, threading, types
from ..errors import Refusal
from ..storage.object_store import InMemoryObjectStore as _Store
from .sim_durable_store import DurableObjectStore as _Durable
_NATIVE_PUT = _Store.put_if_absent
_DURABLE_PUT = _Durable.put_if_absent      # R103: captured at IMPORT, before any later class-level replacement; the one trusted atomic SIM insertion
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
    def _rows(self): return {n: x.snapshot() for n, x in self._in.items()}
    def verify(self, snap, prefix="SIM_PREREQUISITE"):
        """compares NOW with the snapshot taken at the guard: any version, identity or scope difference, or a withdrawn (None/False) value, is a typed hold"""
        with self.lock: _verify(self._rows(), snap, prefix)
def _verify(rows, snap, prefix):
    for (n, i, sc, ver, val) in snap:
        cur = rows.get(n)
        if cur is None: raise Refusal(n, code=prefix + "_" + n + "_ABSENT_AT_THE_INSERTION_HELD")
        _, i2, sc2, ver2, val2 = cur
        if (i2, sc2) != (i, sc): raise Refusal(n, code=prefix + "_" + n + "_IDENTITY_OR_SCOPE_CHANGED_AT_THE_INSERTION_HELD")
        if ver2 != ver: raise Refusal(n, code=prefix + "_" + n + "_VERSION_MOVED_AT_THE_INSERTION_HELD")
        if val2 is None or val2 is False: raise Refusal(n, code=prefix + "_" + n + "_WITHDRAWN_AT_THE_INSERTION_HELD")
class _DLock:
    """the lock object of a DurableBoundary: thread-level reentrancy only; the CROSS-PROCESS exclusion is the store transaction (`store.insert_conditional` / `store.set_input`)"""
    def __init__(self, store): self.store = store; self._l = threading.RLock()
    def __enter__(self): self._l.acquire(); return self
    def __exit__(self, *a): self._l.release()
class _Row:
    def __init__(self, t): self._t = t
    def snapshot(self): return self._t
class DurableVersioned:
    """a handle on ONE shared durable input: every mutation (withdraw, restore, identity or scope change) is a store transaction, so a revoker in ANOTHER process takes the same write lock as the publisher's insertion"""
    def __init__(self, boundary, name): self._b = boundary; self.name = name
    def set(self, value=None, *, identity=None, scope=None):
        st = self._b.store
        if value is not None or identity is None and scope is None: st.set_input(self.name, value, identity=identity, scope=scope)
        else: st.set_input(self.name, identity=identity, scope=scope)
    def withdraw(self): self.set(None)
    def snapshot(self): return self._b.store.current_inputs()[self.name]
class DurableBoundary(Boundary):
    """R104: the boundary of SHARED durable inputs. Same interface as `Boundary` (snapshot / verify / joint helpers), but every read is the shared database's current rows. Bound to ONE `DurableObjectStore`; the armed insertion refuses any other store (and a durable store refuses an in-memory boundary)."""
    def __init__(self, store):
        if type(store) is not _Durable: raise Refusal("store", code="SIM_PREREQ_DURABLE_BOUNDARY_NEEDS_A_DURABLE_STORE_HELD")
        self.store = store; self.lock = _DLock(store)
    @property
    def _in(self): return {n: _Row(t) for n, t in self.store.current_inputs().items()}
    def _rows(self): return self.store.current_inputs()
    def _reg(self, x): raise Refusal(x.name, code="SIM_PREREQ_DURABLE_BOUNDARY_INPUTS_ARE_DECLARED_IN_THE_STORE_HELD")
    def declare(self, name, identity, scope, value=True): self.store.declare_input(name, identity, scope, value); return DurableVersioned(self, name)
    def snapshot(self): return tuple(t for _, t in sorted(self.store.current_inputs().items()))
_BOUNDARIES = (Boundary, DurableBoundary)
def install(store):
    """idempotent; -> True when the layer is in place (a store with no callable `put_if_absent` cannot participate -> False)"""
    cur = getattr(store, "put_if_absent", None)
    if not callable(cur): return False
    if getattr(cur, "_r102_layer", False) or getattr(store, "_r102_pq", None) is not None: return True      # R103: idempotent even when a wrapper was put IN FRONT of the layer after the first install
    orig = cur
    native = type(store) is _Store and getattr(orig, "__func__", None) is _NATIVE_PUT and getattr(orig, "__self__", None) is store      # R103: the captured delegate IS the pristine in-memory insertion
    durable = type(store) is _Durable and getattr(orig, "__func__", None) is _DURABLE_PUT and getattr(orig, "__self__", None) is store      # R104: the shared transactional SIM store with its own pristine insertion
    def put(key, data):
        arm = getattr(_TL, "arm", None)
        if arm is not None and arm[0] == id(store):
            _, cond, lock, flag = arm; flag["ran"] = True
            if durable:      # R104: the condition and the insertion are ONE database transaction shared by every process; the boundary must be the durable one of THIS store
                if type(lock) is not _DLock or lock.store is not store: raise Refusal(key, code="SIM_PREREQ_DURABLE_STORE_NEEDS_ITS_OWN_DURABLE_BOUNDARY_HELD")
                with lock: return store.insert_conditional(key, data, lambda: cond(key))
            if type(lock) is _DLock: raise Refusal(key, code="SIM_PREREQ_DURABLE_BOUNDARY_NEEDS_A_DURABLE_STORE_HELD")      # R104: a durable boundary on a non-durable store would pretend a cross-process decision
            if not native: raise Refusal(key, code="SIM_PREREQ_STORE_INSERTION_NOT_NATIVE_HELD")      # R103: an unsupported store is refused BEFORE the effect
            with (lock if lock is not None else contextlib.nullcontext()):
                cond(key); return _NATIVE_PUT(store, key, data)      # R103: the condition and the real insertion are ONE step under the boundary lock; no foreign callback runs between the final comparison and the insertion
        return orig(key, data)
    put._r102_layer = True; put._orig = orig; store.put_if_absent = put
    try: store._r102_pq = native or durable
    except AttributeError: pass
    return True
@contextlib.contextmanager
def conditioned(store, cond, lock=None):
    """arm the layer of `store` for this thread: `cond(key)` runs inside the store call immediately before the real insertion. Yields a dict whose `ran` is True when the layer evaluated the condition (False: the store did not participate)"""
    st = {"ran": False}; prev = getattr(_TL, "arm", None); _TL.arm = (id(store), cond, lock, st)
    try: yield st
    finally: _TL.arm = prev

JOINT_NAMES = ("APPROVAL", "AUTHORITY", "HEALTH", "PREREQUISITE")
def joint_freeze(boundary, expected):
    """R103 (explicit strict JOINT mode): -> an immutable attempt token ((id of THIS boundary), the frozen expectation) or a typed hold. `expected` is supplied OUTSIDE the boundary by the caller (an independently held expectation of identity and scope per input): a boundary describing itself cannot establish anything. Missing, extra or duplicate names, non-str identities, a swapped object type or no expectation at all are holds."""
    if type(boundary) not in _BOUNDARIES: raise Refusal("joint", code="SIM_JOINT_BOUNDARY_ABSENT_OR_FOREIGN_HELD")
    if type(expected) not in (dict, types.MappingProxyType) or set(expected) != set(JOINT_NAMES): raise Refusal("joint", code="SIM_JOINT_EXPECTATION_NOT_THE_EXACT_TYPED_SET_HELD")      # R105: a connected object holds a read-only mapping
    for n, v in expected.items():
        if type(v) is not tuple or len(v) != 2 or type(v[0]) is not str or type(v[1]) is not str or not v[0] or not v[1]: raise Refusal(n, code="SIM_JOINT_EXPECTATION_MALFORMED_HELD")
    return (id(boundary), tuple((n, expected[n]) for n in JOINT_NAMES))
def joint_state(boundary, token):
    """R105 item 1: -> (problems, versions). ALL rows are read in ONE snapshot (`boundary._rows()`: one database read for a durable boundary, one critical section otherwise), then judged: R104 read the name set and then each row separately, so a durable input changed between those reads produced a decision no single instant satisfied. `versions` (name, identity, scope, version, value) lets a caller prove two reads saw the same rows"""
    if type(boundary) not in _BOUNDARIES or id(boundary) != token[0]: return ["BOUNDARY_SWAPPED"], ()
    with boundary.lock: rows = dict(boundary._rows())
    vers = tuple(rows[n] for n in sorted(rows))
    names = set(rows)
    if names != set(JOINT_NAMES): return ["INPUT_SET_NOT_EXACT:" + ",".join(sorted(names ^ set(JOINT_NAMES)))], vers
    out = []
    for n, (i, sc) in token[1]:
        _, i2, sc2, ver, val = rows[n]
        if val is not True: out.append(n + ":NOT_AFFIRMATIVE_TRUE")
        if (i2, sc2) != (i, sc): out.append(n + ":IDENTITY_OR_SCOPE_NOT_THE_EXPECTED")
    return out, vers
def joint_problems(boundary, token):
    """-> [] or the reasons the CURRENT state is not the exact joint approval (one snapshot: see `joint_state`)"""
    return joint_state(boundary, token)[0]
def joint_check(boundary, token, prefix):
    pb = joint_problems(boundary, token)
    if pb: raise Refusal("joint", code=prefix + "_JOINT_" + pb[0].replace(":", "_") + "_HELD")

class ConnectedMixin:
    """R104: the CONNECTED mode of a consume object (`sim_sources.connect`). Once connected, the strict joint mode, its independently supplied expectation, the boundary and the mode itself cannot be switched off, replaced or omitted by a caller (a held result can never be made eligible by a switch); a connected object whose joint configuration is incomplete refuses BEFORE any write; and the CURRENT eligibility never accepts LEGACY_ABSENT."""
    connected = False
    def _joint_read(self):
        """R105: (status, versions) from ONE snapshot of every joint row; LEGACY_ABSENT when the strict mode is not selected"""
        if not self.joint_strict: return "LEGACY_ABSENT", ()
        try: jt = joint_freeze(getattr(self, "prereq", None), self.joint_expected)
        except Refusal as e: return "HELD:" + e.code, ()
        pb, vers = joint_state(self.prereq, jt); return ("ELIGIBLE" if not pb else "HELD:" + ",".join(pb)), vers
    def joint_current(self): return self._joint_read()[0]
    def _stable_read(self, read):
        """R105 item 1: ONE consistent decision. `read()` returns a tuple of every current input (Health, the joint rows with their versions, ...); it is taken twice and the decision stands only when both reads are identical and affirmative. A value changed between the reads (either order, withdraw+restore ABA through the row versions) is HELD:TORN_DECISION, never a mix of two instants"""
        a = read(); b = read(); return a, a == b
    _CONNECTED_LOCKED = ("joint_strict", "joint_expected", "prereq", "connected")
    def _lock_connected(self):
        """switch THIS instance to a locked subclass (the lock is a class-level `__setattr__` of that subclass only: a legacy instance has no `__setattr__` hook, so legacy behaviour and the R103 call trace are byte-identical)"""
        base = type(self); sub = _LOCKED.get(base)
        if sub is None: sub = _LOCKED[base] = type("Connected" + base.__name__, (base,), {"__setattr__": _locked_setattr, "__delattr__": _locked_delattr})
        self.__class__ = sub
_LOCKED = {}
def _locked_delattr(self, name):
    if self.__dict__.get("connected") and name in ConnectedMixin._CONNECTED_LOCKED: raise Refusal(name, code="SIM_CONNECTED_JOINT_MODE_IS_LOCKED_HELD")      # R105: `del c.connected` re-exposed the class default (legacy) and let joint_strict / prereq be reset
    object.__delattr__(self, name)
def _locked_setattr(self, name, value):
    if self.__dict__.get("connected") and name in ConnectedMixin._CONNECTED_LOCKED and value is not self.__dict__.get(name): raise Refusal(name, code="SIM_CONNECTED_JOINT_MODE_IS_LOCKED_HELD")
    object.__setattr__(self, name, value)
