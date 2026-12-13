"""R58: ONE exact, stable content rule for the values the Gateway pins, replays and compares (H1 / H2 records, window governing parameters).
Python equality is NOT content identity: 1 == True == 1.0 and 0.0 == -0.0, while their JSON text, their hash and the bytes the FinalBindingRegistry stores all differ. A comparison that used `==` therefore accepted a retry whose pinned value was
replaced by an alias while the stored/hashed bytes still named the original. This module defines the single comparison: values are SNAPSHOT ONCE into plain JSON-compatible containers (so a caller mutating its own object afterwards changes nothing) and
compared as their canonical, TYPE-PRESERVING JSON text (`true` != `1` != `1.0`, `-0.0` != `0.0`).
Supported: exact str, int, bool, float (finite only), None, exact list/tuple (both normalise to a list, as the stored pin already does), exact dict / read-only mapping view with exact-str keys. REFUSED, with no effect: str/int/float subclasses (a forged __eq__/__hash__),
bytes/bytearray and any other mutable or opaque object, non-finite floats, non-str keys (JSON would silently turn 1 into "1"), and cyclic or over-deep structures. No byte codec is defined here (D13 stays HELD): this is the existing candidate JSON text, compared exactly."""
import json
from types import MappingProxyType
from ..errors import Refusal
MAX_DEPTH = 64
def snapshot(x):
    """R59: the supported value as plain JSON-compatible containers, ONE read, AND provably round-trippable: the canonical JSON text of the snapshot must decode back to exactly the same content (type for type). That refuses, with no effect, what a store/registry that writes JSON text would silently change: a lone surrogate (two different Python strings, one JSON text), keys that collide once escaped, an int beyond the interpreter's text-conversion limit, a structure the codec cannot nest. It defines no byte layout (D13 stays HELD): only that the content the Gateway compares is the content it can store and read back."""
    s = _snap(x)
    try:
        back = json.loads(json.dumps(s, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False))
    except (ValueError, TypeError, RecursionError, OverflowError): raise Refusal("roundtrip", code="CONTENT_VALUE_UNSUPPORTED")
    if not exact_equal(back, s): raise Refusal("roundtrip", code="CONTENT_VALUE_UNSUPPORTED")
    return s
def _snap(x, _depth=0, _path=()):
    t = type(x)
    if x is None or t is str or t is bool or t is int: return x
    if t is float:
        if x != x or x in (float("inf"), float("-inf")): raise Refusal("/".join(map(str, _path)), code="CONTENT_VALUE_UNSUPPORTED")
        return x
    if _depth >= MAX_DEPTH: raise Refusal("/".join(map(str, _path)), code="CONTENT_VALUE_UNSUPPORTED")
    if t is list or t is tuple:
        items = tuple(x)                                                      # ONE read of the caller's container
        return [_snap(v, _depth + 1, _path + (i,)) for i, v in enumerate(items)]
    if t is dict or t is MappingProxyType:
        items = tuple(x.items())
        for k, _v in items:
            if type(k) is not str: raise Refusal("/".join(map(str, _path)), code="CONTENT_VALUE_UNSUPPORTED")
        return {k: _snap(v, _depth + 1, _path + (k,)) for k, v in items}
    raise Refusal("%s@%s" % (t.__name__, "/".join(map(str, _path))), code="CONTENT_VALUE_UNSUPPORTED")
def canon(x):
    """canonical type-preserving text of a SNAPSHOT-able value (refuses what `snapshot` refuses)."""
    return json.dumps(snapshot(x), sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
def same(a, b): return canon(a) == canon(b)
def exact_equal(a, b, _depth=0):
    """R58: structural equality that does NOT use Python's cross-type numeric equality: same exact type everywhere (1 != True != 1.0, 0.0 != -0.0), dataclasses (including Ref) field by field, tuples/lists/dicts/frozensets element by element. For comparing an ISSUED object with the one a consumer presents back;
    values of a type this module does not know are compared by exact type and their own ==."""
    import dataclasses
    if _depth > MAX_DEPTH: return False
    ta = type(a)
    if ta is not type(b): return False
    if a is None or ta in (str, bytes, bool, int): return a == b
    if ta is float: return repr(a) == repr(b)
    if dataclasses.is_dataclass(a) and not isinstance(a, type): return all(exact_equal(getattr(a, f.name), getattr(b, f.name), _depth + 1) for f in dataclasses.fields(a))
    if ta in (tuple, list): return len(a) == len(b) and all(exact_equal(x, y, _depth + 1) for x, y in zip(a, b))
    if ta is dict: return set(a) == set(b) and all(exact_equal(a[k], b[k], _depth + 1) for k in a)
    if ta is frozenset or ta is set: return len(a) == len(b) and all(any(exact_equal(x, y, _depth + 1) for y in b) for x in a)
    return a == b
