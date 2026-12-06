"""Byte-level primitives shared by storage/coordination. (The independent verifier deliberately does not use these.)"""
import hashlib, json

def canonical_bytes(obj) -> bytes:
    def chk(o, p="$"):
        t = type(o)   # EXACT types only: a subclass may answer this check differently from how json later serializes it
        if o is None or t in (str, bool, int):
            return
        if t is float:
            raise ValueError("float not permitted at %s" % p)
        if t in (list, tuple):
            for i, v in enumerate(o):
                chk(v, "%s[%d]" % (p, i))
            return
        if t is dict:
            for k, v in o.items():
                if type(k) is not str:
                    raise ValueError("non-string key at %s" % p)
                chk(v, p + "." + k)
            return
        raise ValueError("unsupported type at %s" % p)
    chk(obj)
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")

def domain_hash(domain: str, payload: bytes) -> str:
    return hashlib.sha256(domain.encode("ascii") + b"\x00" + payload).hexdigest()
