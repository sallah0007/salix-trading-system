"""Candidate primitives and bounded readers/writers (spec 4 and 9.7). Whole-token validation, no silent normalization."""
import re
from dataclasses import dataclass
from typing import Tuple


class CodecError(Exception):
    """A malformed or out-of-profile encoding. `code` is stable; `detail` is for humans."""
    def __init__(self, code, detail=""):
        super().__init__("%s %s" % (code, detail)); self.code = code; self.detail = detail


def _int(n, bits, what):
    if type(n) is not int: raise CodecError("MALFORMED_TYPE", "%s must be an exact int, not %r" % (what, type(n).__name__))
    if n < 0 or n >= (1 << bits): raise CodecError("MALFORMED_RANGE", "%s out of range" % what)
    return n

def enum(n, allowed, what):
    """Closed enumeration: exact int only (no bool, no float, no str, no normalization), then membership. Selects NO branch before this passes."""
    if type(n) is not int: raise CodecError("MALFORMED_TYPE", "%s must be an exact int, not %s" % (what, type(n).__name__))
    if n not in allowed: raise CodecError("MALFORMED_TAG", "%s value %d not in %s" % (what, n, sorted(allowed)))
    return n

def u8(n): return _int(n, 8, "UINT8").to_bytes(1, "big")
def u16(n): return _int(n, 16, "UINT16").to_bytes(2, "big")
def u32(n): return _int(n, 32, "UINT32").to_bytes(4, "big")
def u64(n): return _int(n, 64, "UINT64").to_bytes(8, "big")

def _bytes(b, what):
    if not isinstance(b, (bytes, bytearray)): raise CodecError("MALFORMED_TYPE", "%s must be bytes" % what)
    return bytes(b)

def bstr(b, lo=0, hi=None, what="BYTE_STRING"):
    b = _bytes(b, what)
    if len(b) < lo or (hi is not None and len(b) > hi): raise CodecError("MALFORMED_BOUND", "%s length %d outside %d..%s" % (what, len(b), lo, hi))
    return u32(len(b)) + b

def fixed(b, n, what):
    b = _bytes(b, what)
    if len(b) != n: raise CodecError("MALFORMED_BOUND", "%s must be %d bytes" % (what, n))
    return b

def id128(b): return fixed(b, 16, "ID128")
def hash256(b): return fixed(b, 32, "HASH256")

def lst(items, lo, hi, what="LIST"):
    items = list(items)
    if len(items) < lo or len(items) > hi: raise CodecError("MALFORMED_BOUND", "%s count %d outside %d..%d" % (what, len(items), lo, hi))
    return u32(len(items)) + b"".join(items)


class Reader:
    """Strict sequential reader: truncation, trailing bytes and oversize counts are errors."""
    def __init__(self, data):
        self.d = _bytes(data, "input"); self.i = 0
    def take(self, n):
        if n < 0 or self.i + n > len(self.d): raise CodecError("MALFORMED_TRUNCATED", "need %d bytes at %d" % (n, self.i))
        out = self.d[self.i:self.i + n]; self.i += n; return out
    def u8(self): return self.take(1)[0]
    def u16(self): return int.from_bytes(self.take(2), "big")
    def u32(self): return int.from_bytes(self.take(4), "big")
    def u64(self): return int.from_bytes(self.take(8), "big")
    def bstr(self, lo=0, hi=None, what="BYTE_STRING"):
        n = self.u32()
        if n < lo or (hi is not None and n > hi): raise CodecError("MALFORMED_BOUND", "%s length %d outside %d..%s" % (what, n, lo, hi))
        return self.take(n)
    def fixed(self, n): return self.take(n)
    def count(self, lo, hi, what="LIST"):
        n = self.u32()
        if n < lo or n > hi: raise CodecError("MALFORMED_BOUND", "%s count %d outside %d..%d" % (what, n, lo, hi))
        return n
    def done(self):
        if self.i != len(self.d): raise CodecError("MALFORMED_TRAILING", "%d trailing bytes" % (len(self.d) - self.i))
    def rest(self): return self.d[self.i:]


# ---- profiles (candidate; whole-token, ASCII only, never normalized)
_TOKEN = re.compile(rb"\A[A-Za-z0-9][A-Za-z0-9._-]*\Z")
_NAME = re.compile(rb"\A[A-Z][A-Z0-9_]*\Z")
_OPAQUE = re.compile(rb"\A[\x21-\x7b\x7d-\x7e]+\Z")   # printable ASCII except space and '|'

def _profile(b, rx, lo, hi, what, forbid_dotdot=False):
    b = _bytes(b, what)
    if not (lo <= len(b) <= hi) or not rx.match(b) or (forbid_dotdot and b".." in b): raise CodecError("MALFORMED_PROFILE", "%s %r" % (what, b[:40]))
    return b
def token64(b): return _profile(b, _TOKEN, 1, 64, "TOKEN64", True)
def version_id(b): return _profile(b, _TOKEN, 1, 128, "VERSION_ID", True)
def opaque128(b): return _profile(b, _OPAQUE, 1, 128, "OPAQUE128")
def name64(b): return _profile(b, _NAME, 1, 64, "NAME")


def _sorted_unique(keys, what):
    for a, b in zip(keys, keys[1:]):
        if not a < b: raise CodecError("MALFORMED_ORDER", "%s must be strictly ascending by raw key bytes" % what)


# ---- composite types
@dataclass(frozen=True)
class Scope:
    instrument: bytes; timeframe: bytes; era_id: bytes
    def key(self): return (self.instrument, self.timeframe, self.era_id)
    def encode(self): return bstr(token64(self.instrument)) + bstr(token64(self.timeframe)) + bstr(token64(self.era_id))
    @staticmethod
    def read(r): return Scope(token64(r.bstr(1, 64)), token64(r.bstr(1, 64)), token64(r.bstr(1, 64)))

@dataclass(frozen=True)
class PolicyRef:
    id: bytes; version: bytes; hash: bytes
    def encode(self): return bstr(token64(self.id)) + bstr(version_id(self.version)) + hash256(self.hash)
    @staticmethod
    def read(r): return PolicyRef(token64(r.bstr(1, 64)), version_id(r.bstr(1, 128)), r.fixed(32))

@dataclass(frozen=True)
class Proof:
    """Shape only. A valid shape is never authority (I-PROOF-1 / I-AUTH-1 held)."""
    type: bytes; signer_ref: bytes; statement: bytes
    def encode(self): return bstr(token64(self.type)) + bstr(opaque128(self.signer_ref)) + bstr(self.statement, 0, 4096, "PROOF.statement")
    @staticmethod
    def read(r): return Proof(token64(r.bstr(1, 64)), opaque128(r.bstr(1, 128)), r.bstr(0, 4096, "PROOF.statement"))

@dataclass(frozen=True)
class Basis:
    journal_id: bytes; epoch: int; seq: int; head_hash: bytes
    def encode(self): return bstr(token64(self.journal_id)) + u64(self.epoch) + u64(self.seq) + hash256(self.head_hash)
    @staticmethod
    def read(r): return Basis(token64(r.bstr(1, 64)), r.u64(), r.u64(), r.fixed(32))

@dataclass(frozen=True)
class BasisVector:
    entries: Tuple[Basis, ...]
    def encode(self):
        _sorted_unique([e.journal_id for e in self.entries], "BASIS_VECTOR journal ids")
        return lst([e.encode() for e in self.entries], 1, 8, "BASIS_VECTOR")
    @staticmethod
    def read(r):
        n = r.count(1, 8, "BASIS_VECTOR"); es = tuple(Basis.read(r) for _ in range(n))
        _sorted_unique([e.journal_id for e in es], "BASIS_VECTOR journal ids"); return BasisVector(es)

@dataclass(frozen=True)
class BasisSlot:
    vector: object = None          # None means present = 0
    def encode(self): return u8(0) if self.vector is None else u8(1) + self.vector.encode()
    @staticmethod
    def read(r):
        p = r.u8()
        if p == 0: return BasisSlot(None)
        if p == 1: return BasisSlot(BasisVector.read(r))
        raise CodecError("MALFORMED_TAG", "BASIS_SLOT present must be 0 or 1")

@dataclass(frozen=True)
class ScopeHeads:
    items: Tuple[Tuple[Scope, bytes], ...]
    def encode(self):
        _sorted_unique([s.key() for s, _ in self.items], "SCOPE_HEADS scopes")
        return lst([s.encode() + bstr(token64(j)) for s, j in self.items], 1, 64, "SCOPE_HEADS")
    @staticmethod
    def read(r):
        n = r.count(1, 64, "SCOPE_HEADS"); it = tuple((Scope.read(r), token64(r.bstr(1, 64))) for _ in range(n))
        _sorted_unique([s.key() for s, _ in it], "SCOPE_HEADS scopes"); return ScopeHeads(it)

def read_scope_list(r, lo, hi, what):
    n = r.count(lo, hi, what); xs = tuple(Scope.read(r) for _ in range(n)); _sorted_unique([s.key() for s in xs], what); return xs
def enc_scope_list(xs, lo, hi, what):
    xs = tuple(xs); _sorted_unique([s.key() for s in xs], what); return lst([s.encode() for s in xs], lo, hi, what)
