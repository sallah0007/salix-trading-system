"""R57 amendment 7: the REQUIRED stored-value scope of one accepted materialization, kept where every owning caller can reach it without importing the verifier stack.

CANDIDATE LAYOUT, not source-defined. The scope of a materialization is the set of stored-segment keys EVER KNOWN for it: listed by the store, written by `persist_stored_values`, requested by a caller or observed by any verification. The set only grows (put_if_absent / put_if_match, bounded retries), so a provider list that later omits a segment cannot narrow it, and a verification can never be wider in one reader than in another. No provider completeness guarantee is assumed and none is claimed: a segment that was never listed, persisted, requested or observed through this code is unknown to it (named limit).

Fail closed: a malformed or unreadable ledger is UNKNOWN scope (`None`), never an empty one, and a lost/raising ledger write is reported as `False` so the caller cannot record a promotable result."""
from ..storage.byte_primitives import canonical_bytes
STORED_PREFIX = "candidate/stored-values/"
LEDGER_PREFIX = "candidate/stored-values-observed/"
def ledger_key(mh): return "%s%s.json" % (LEDGER_PREFIX, mh)
def read_ledger(store, mh):
    """(set_of_known_segment_keys, etag) | (None, etag) when the ledger exists but is malformed/unreadable. A missing ledger is the empty set; a raising store is UNKNOWN (None)."""
    from .reverification import strict_load
    try: g = store.get(ledger_key(mh))
    except Exception: return None, None
    if g is None: return set(), None
    v = strict_load(g[0]); pre = "%s%s/" % (STORED_PREFIX, mh)
    if not (type(v) is dict and set(v) == {"keys"} and type(v["keys"]) is list and all(type(k) is str and k.startswith(pre) for k in v["keys"])): return None, g[1]
    return set(v["keys"]), g[1]
def note_known(store, mh, keys):
    """Adds `keys` to the grow-only known-scope ledger. True only when EVERY key is durably recorded; False on a malformed ledger, a lost race after four attempts or a raising store (never an exception)."""
    keys = set(keys)
    if not keys: return True
    try:
        for _ in range(4):
            cur, etag = read_ledger(store, mh)
            if cur is None: return False
            if keys <= cur: return True
            data = canonical_bytes({"keys": sorted(cur | keys)})
            if (store.put_if_absent(ledger_key(mh), data) if etag is None else store.put_if_match(ledger_key(mh), data, etag)): return True
    except Exception: return False
    return False
def scope_known(store, mh):
    """True / False / None(unknown). True when ANY segment is listed or recorded for this materialization; None when the ledger is unreadable (a required scope that cannot be read is never treated as absent)."""
    led, _e = read_ledger(store, mh)
    if led is None: return None
    try: listed = store.list_prefix("%s%s/" % (STORED_PREFIX, mh))
    except Exception: return None
    return bool(led or listed)

import weakref
def backing(store):
    """R57 amendment 13: the physical keyspace a store handle reads. Two `SimulationStore` wrappers over ONE inner store are two handles of the same keyspace (a reopened or alternate handle); everything else is its own keyspace. A registry keyed by the handle object would miss a writer on another handle."""
    from ..storage.authority_class import SimulationStore
    return store._i if type(store) is SimulationStore else store
class WeakCall:
    """A bound method held WITHOUT a weakref callback: the owner object is held weakly, the function strongly. No callback means no finalisation-order hazard (an unraisable error when the registry entry and its owner die in one collection); dead entries are pruned by the registry's own calls."""
    __slots__ = ("_o", "_f")
    def __init__(self, fn): self._o, self._f = weakref.ref(fn.__self__), fn.__func__
    def alive(self): return self._o() is not None
    def __call__(self, *a):
        o = self._o()
        if o is None: return False
        self._f(o, *a); return True
def same_backing(a, b): return a is b or backing(a) is backing(b)
_WATCH = weakref.WeakKeyDictionary()          # backing keyspace -> [WeakCall]
def watch(store, fn):
    """R57 amendments 12/13: an OWNER (a Composition) registers a bound method callable(phase, feature_key) run BEFORE, after the scope is durably KNOWN, and AFTER every real NEW stored-segment write on the store's keyspace (any handle of it), whichever caller persists it, so the owner can invalidate the earlier verdict before and after the REQUIRED scope grows. Held weakly; dead entries are pruned here. An exact replay of an existing segment announces nothing."""
    if not (callable(fn) and hasattr(fn, "__self__") and hasattr(fn, "__func__")): return False
    try: reg = _WATCH.setdefault(backing(store), [])
    except TypeError: return False
    reg[:] = [r for r in reg if r.alive()]; reg.append(WeakCall(fn)); return True
def announce(store, feature_key, phase):
    try: reg = _WATCH.get(backing(store), [])
    except TypeError: return
    for r in list(reg):
        if not r(phase, feature_key): 
            try: reg.remove(r)
            except ValueError: pass
def watcher_count(store): return len(_WATCH.get(backing(store), []))
