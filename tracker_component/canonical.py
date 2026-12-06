import hashlib, json

class CanonicalError(ValueError):
    pass

def _check(o, path="$"):
    # EXACT types only: a subclass can answer the check differently from how it later serializes (stateful items()/__iter__), so it is refused, not coerced
    t = type(o)
    if o is None or t in (str, bool, int):
        return
    if t is float:
        raise CanonicalError("float not permitted at %s" % path)
    if t in (list, tuple):
        for i, v in enumerate(o):
            _check(v, "%s[%d]" % (path, i))
        return
    if t is dict:
        for k, v in o.items():
            if type(k) is not str:
                raise CanonicalError("non-string key at %s" % path)
            _check(v, "%s.%s" % (path, k))
        return
    raise CanonicalError("unsupported type %s at %s" % (type(o).__name__, path))

def canonical_json(o) -> str:
    _check(o)
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()
