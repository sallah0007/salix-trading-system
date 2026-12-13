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
_WATCH = weakref.WeakKeyDictionary()          # store -> [WeakMethod]
def watch(store, fn):
    """R57 amendment 12: an OWNER (a Composition) registers a bound method callable(phase, feature_key) run immediately BEFORE and AFTER every real NEW stored-segment write on `store`, whichever caller persists it, so the owner can invalidate the earlier verdict before the REQUIRED scope grows. Held weakly; an exact replay of an existing segment announces nothing."""
    if not (callable(fn) and hasattr(fn, "__self__")): return False
    try: _WATCH.setdefault(store, []).append(weakref.WeakMethod(fn))
    except TypeError: return False
    return True
def announce(store, feature_key, phase):
    reg = _WATCH.get(store, [])
    for r in list(reg):
        f = r()
        if f is None: reg.remove(r); continue
        f(phase, feature_key)
