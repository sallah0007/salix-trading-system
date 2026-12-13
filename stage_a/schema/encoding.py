"""Frozen Typed Schema Annex V1.2 §I primitive byte writers (producer/materializer side).
All integers big-endian. Optional = 0x00 | 0x01+value. Lists = UINT32 count + elements in declared order.

OPEN (D3): the Annex says ENUM and REF_TYPE are 'closed numeric code under schema version' but the sources read
define NO code tables. CodeTables must therefore be supplied by an admitted source; until then every encoding made
with an unadmitted table is PROVISIONAL and the pipeline refuses to treat it as canonical."""
import struct
from dataclasses import dataclass
from typing import Dict, Optional
from ..errors import Refusal

@dataclass(frozen=True)
class CodeTables:
    enums: Dict[str, Dict[str, int]]          # enum name -> {symbol: UINT16 code}
    ref_types: Dict[str, int]                 # ref type name -> UINT16 code
    admitted_source: Optional[str] = None     # None = NOT admitted (test/provisional)
    @property
    def provisional(self):
        return self.admitted_source is None

@dataclass(frozen=True)
class Ref:
    ref_type: str
    target_id: bytes
    target_version: bytes = b""
    target_hash: Optional[bytes] = None       # 32 raw bytes or None

def _chk_int(x, lo, hi, name):
    if isinstance(x, bool) or not isinstance(x, int) or not lo <= x <= hi:
        raise Refusal("%s=%r" % (name, x), code="INTEGER_OUT_OF_RANGE")
    return x

def u8(x): return struct.pack(">B", _chk_int(x, 0, 255, "u8"))
def u16(x): return struct.pack(">H", _chk_int(x, 0, 65535, "u16"))
def u32(x): return struct.pack(">I", _chk_int(x, 0, 2**32 - 1, "u32"))
def u64(x): return struct.pack(">Q", _chk_int(x, 0, 2**64 - 1, "u64"))
def i64(x): return struct.pack(">q", _chk_int(x, -2**63, 2**63 - 1, "i64"))
def boolean(x):
    if x is not True and x is not False:
        raise Refusal(repr(x), code="NOT_A_BOOL")
    return b"\x01" if x else b"\x00"
timestamp_utc = i64

def _snap_bytes(b):
    """R56: pin the emitted plain bytes ONCE; every later check, frame and return uses that same snapshot (a subclass whose __bytes__/__len__ changes between calls is measured on what is actually emitted)."""
    if not isinstance(b, (bytes, bytearray)): return None
    try: v = bytes(b)
    except Exception: return None
    try: return bytes(memoryview(v))           # `bytes(b)` may itself return a bytes SUBCLASS (a `__bytes__` returning self): the raw buffer copy is a REAL plain immutable bytes object whose content is what is validated, framed and returned
    except Exception: return None
def byte_string(b, max_len=2**32 - 1):
    v = _snap_bytes(b)
    if v is None or len(v) > max_len:
        raise Refusal("byte string", code="BAD_BYTE_STRING")
    return u32(len(v)) + v

def version_id(s):
    if not isinstance(s, str):
        raise Refusal(repr(s), code="BAD_VERSION_ID")
    try: b = str.encode(s, "utf-8")             # R56 Root151: the builtin on the actual string value; a str subclass's own `encode` override is never consulted
    except UnicodeEncodeError: raise Refusal("unencodable VERSION_ID", code="BAD_VERSION_ID")
    if not 1 <= len(b) <= 128:
        raise Refusal("VERSION_ID length %d" % len(b), code="VERSION_ID_LENGTH")
    return u32(len(b)) + b

def id128(b):
    v = _snap_bytes(b)
    if v is None or len(v) != 16:
        raise Refusal("ID128 must be 16 raw bytes", code="BAD_ID128")
    return v

def hash256(b):
    v = _snap_bytes(b)
    if v is None or len(v) != 32:
        raise Refusal("HASH256 must be 32 raw bytes", code="BAD_HASH256")
    return v

def binary64_bits(b):
    v = _snap_bytes(b)
    if v is None or len(v) != 8:
        raise Refusal("BINARY64_BITS must be 8 raw bytes", code="BAD_BINARY64_BITS")
    return v

def enum(tables: CodeTables, name, symbol):
    try:
        return u16(tables.enums[name][symbol])
    except KeyError:
        raise Refusal("%s.%s" % (name, symbol), code="UNKNOWN_ENUM_CODE")

def ref(tables: CodeTables, r: Ref):
    if r.ref_type not in tables.ref_types:
        raise Refusal(r.ref_type, code="UNKNOWN_REF_TYPE")
    out = u16(tables.ref_types[r.ref_type]) + byte_string(r.target_id) + byte_string(r.target_version)
    if r.target_hash is None:
        return out + u8(0)
    return out + u8(1) + hash256(r.target_hash)

def optional(enc):
    return b"\x00" if enc is None else b"\x01" + enc

def lst(encs):
    return u32(len(encs)) + b"".join(encs)

def tagged_enum_or_ref(tables, v):
    """v = ('ENUM', enum_name, symbol) | ('REF', Ref): exactly ONE selected payload per item (Annex I TAGGED_ENUM_OR_REF). The branch SHAPE is checked before any field is read or hashed: a non-tuple, an empty tuple, an unknown tag, a missing payload or an EXTRA
    tail field is refused BAD_TAGGED_UNION (an extra field is never silently dropped from the bytes)."""
    if type(v) is not tuple or not v: raise Refusal("tagged union must be a non-empty tuple", code="BAD_TAGGED_UNION")
    tag = v[0]
    if type(tag) is str and tag == "ENUM" and len(v) == 3:
        if type(v[1]) is not str or type(v[2]) is not str: raise Refusal("ENUM set/symbol must be exact str", code="BAD_TAGGED_UNION")      # no equality/hash impostor selects a table entry
        return b"\x01" + enum(tables, v[1], v[2])
    if type(tag) is str and tag == "REF" and len(v) == 2:
        return b"\x02" + ref(tables, v[1])
    raise Refusal("%r/%d" % (tag, len(v)), code="BAD_TAGGED_UNION")
