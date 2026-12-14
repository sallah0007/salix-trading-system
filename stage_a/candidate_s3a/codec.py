"""R70 CANDIDATE S-3a codec engine: table-driven encode/decode over the existing Annex V1.2 primitive writers (`schema.encoding`), with a strict reader (the Annex module has writers only).
Records are PLAIN dicts (str / int / list / dict / None) so existing dict-based Gateway, News Hub and EventContextStore code can consume them unchanged:
text = str, raw bytes (hashes, ID128) = lowercase hex str, enums = symbol str, structured REF = {"ref_type","target_id_hex","target_version_hex","target_hash_hex"},
candidate opaque reference = {"candidate_opaque_hex": ...} (labelled; establishes no authority).
Validation layers: L0 = this module (types, bounds, enum/vocabulary membership, presence bytes, list order, exact round trip, self-hash); L1 = same-record checks in `specs.py` validators.
L2 (needs another object or store) is NOT here: see adapter.py. CODER_AUTHORED; nothing here is governed."""
import hashlib, re, math, struct
from ..errors import Refusal
from ..schema import encoding as E
from . import profile as P

_TOKEN64 = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_HEX = re.compile(r"(?:[0-9a-f]{2})*")
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")

def _bad(detail, code): raise Refusal(str(detail)[:80], code=code)

_MAX_DEPTH = 16
def freeze(v, _d=0):
    """R71 (M1): ONE exact detached plain snapshot of caller data. Only exact dict (str keys) / list / tuple / str / int / None are accepted (no subclasses, bool, float, bytes or objects that could change between reads);
    dict/list are rebuilt, so later mutation of the caller's object cannot reach any value used after this call. A depth bound makes cycles refuse."""
    if _d > _MAX_DEPTH: _bad("depth", "CAND_NOT_PLAIN_DATA")
    t = type(v)
    if t is str or t is int or v is None: return v
    if t is dict:
        if any(type(k) is not str for k in v): _bad("key", "CAND_NOT_PLAIN_DATA")
        return {k: freeze(x, _d + 1) for k, x in list(v.items())}
    if t is list or t is tuple: return [freeze(x, _d + 1) for x in list(v)]
    _bad(t.__name__, "CAND_NOT_PLAIN_DATA")

# R71 (M4): the table's UINT8 tags (not ENUM UINT16): scope_kind and TAGGED_VALUE value_kind
SCOPE_KINDS = {"INSTRUMENT": 1, "MARKET": 2, "CONTEXT": 3}
VALUE_KINDS = {"BINARY64_BITS": 1, "BYTE_STRING": 2}

class Reader:
    def __init__(self, b):
        if type(b) is not bytes: _bad(type(b).__name__, "CAND_INPUT_NOT_BYTES")
        self.b, self.i = b, 0
    def take(self, n):
        if n < 0 or self.i + n > len(self.b): _bad("short read", "CAND_TRUNCATED")
        v = self.b[self.i:self.i + n]; self.i += n; return v
    def u(self, n): return int.from_bytes(self.take(n), "big")
    def s(self, n): return int.from_bytes(self.take(n), "big", signed=True)
    def remaining(self): return len(self.b) - self.i
    def end(self):
        if self.i != len(self.b): _bad("%d trailing bytes" % (len(self.b) - self.i), "CAND_TRAILING_BYTES")

class Ctx:
    """Codec parameters: code tables (provisional) and the CLOSED VOCABULARY sets supplied by the caller. Absent set => every use refuses (no default set exists)."""
    def __init__(self, tables, vocab=None):
        # R71 (M1): private immutable copies; later mutation of the caller's tables/sets cannot change this codec's behaviour
        self.tables = E.CodeTables(enums={n: dict(t) for n, t in tables.enums.items()}, ref_types=dict(tables.ref_types), admitted_source=tables.admitted_source)
        self.vocab = {}
        for k, v in (vocab or {}).items():
            members = frozenset(v)
            if type(k) is not str or any(type(m) is not str or not _TOKEN64.fullmatch(m) for m in members): _bad(str(k), "CAND_VOCABULARY_CONFIG_NOT_TOKEN64")
            self.vocab[k] = members
        tables = self.tables
        self._rev = {n: {c: s for s, c in t.items()} for n, t in tables.enums.items()}
        self._rrev = {c: n for n, c in tables.ref_types.items()}

# ---- spec constructors (plain tuples) ---------------------------------------------------------------------------------------------------------------------------------------
def txt(lo, hi): return ("txt", lo, hi)
TOK = ("tok",); VER = ("ver",); TS = ("ts",); U8 = ("u8",); U64 = ("u64",); H = ("h",); ID = ("id128",); F64 = ("f64",); SCOPE = ("scope",); TVAL = ("tval",); DAY = ("day",)
def enum(name): return ("enum", name)
def voc(name): return ("voc", name)
def ref(family): return ("ref", family)
def opq(lo=1, hi=512): return ("opq", lo, hi)
def opt(s): return ("opt", s)
def lst(s, order="asc", lo=0, key=None): return ("lst", s, order, lo, key)      # key = name of a struct element field whose RAW bytes order and uniquify the list (R71 M2)
def st(*fields): return ("st", tuple(fields))
def tag(enum_name, family): return ("tag", enum_name, family)
def pgroup(*fields): return ("pgroup", tuple(fields))      # ONE presence byte for a group of optional fields that are all present or all absent (R71 M4)
def F(name, spec): return (name, spec)

def _text_bytes(v, lo, hi, name):
    if type(v) is not str: _bad(name, "CAND_NOT_EXACT_STR")
    try: b = str.encode(v, "utf-8")
    except UnicodeEncodeError: _bad(name, "CAND_UNENCODABLE_TEXT")
    if not lo <= len(b) <= hi: _bad("%s len %d" % (name, len(b)), "CAND_BOUND")
    return b
def _hexbytes(v, n, name):
    if type(v) is not str or not _HEX.fullmatch(v) or len(v) != 2 * n: _bad(name, "CAND_BAD_HEX")
    return bytes.fromhex(v)
def _hexany(v, name):
    if type(v) is not str or not _HEX.fullmatch(v): _bad(name, "CAND_BAD_HEX")
    return bytes.fromhex(v)
def _exact_int(v, name):
    if type(v) is not int: _bad(name, "CAND_NOT_EXACT_INT")
    return v

def _st_names(spec):
    out = []
    for fn, fs in spec[1]: out += [g for g, _ in fs[1]] if fs[0] == "pgroup" else [fn]
    return out
def _key_bytes(spec, x, name):
    """Raw bytes of the keyed field of a struct element (text only); the element itself was already validated by enc."""
    kv = x.get(spec[4]) if type(x) is dict else None
    if type(kv) is not str: _bad(name, "CAND_LIST_KEY_NOT_TEXT")
    return kv.encode("utf-8")

def enc(spec, v, ctx, name="?"):
    k = spec[0]
    if k == "txt": return E.byte_string(_text_bytes(v, spec[1], spec[2], name))
    if k == "tok":
        b = _text_bytes(v, 1, 64, name)
        if not _TOKEN64.fullmatch(v): _bad(name, "CAND_BAD_TOKEN")
        return E.byte_string(b)
    if k == "ver": return E.version_id(v)
    if k == "ts": return E.timestamp_utc(_exact_int(v, name))
    if k == "u8": return E.u8(_exact_int(v, name))
    if k == "u64": return E.u64(_exact_int(v, name))
    if k == "h": return E.hash256(_hexbytes(v, 32, name))
    if k == "id128": return E.id128(_hexbytes(v, 16, name))
    if k == "f64":
        b = E.binary64_bits(_hexbytes(v, 8, name))
        if not math.isfinite(struct.unpack(">d", b)[0]): _bad(name, "CAND_NON_FINITE")
        return b
    if k == "day":
        if type(v) is not str or not _DAY.fullmatch(v): _bad(name, "CAND_BAD_DAY")
        import datetime
        try: datetime.date.fromisoformat(v)
        except ValueError: _bad(name, "CAND_BAD_DAY")
        return E.byte_string(v.encode("ascii"))
    if k == "enum":
        if type(v) is not str: _bad(name, "CAND_NOT_EXACT_STR")
        return E.enum(ctx.tables, spec[1], v)
    if k == "voc":
        s = ctx.vocab.get(spec[1])
        if s is None: _bad("%s: no closed set supplied" % spec[1], "CAND_VOCABULARY_NOT_SUPPLIED")
        _text_bytes(v, 1, 64, name)
        if not _TOKEN64.fullmatch(v): _bad(name, "CAND_BAD_TOKEN")
        if v not in s: _bad("%s=%r" % (spec[1], v), "CAND_VOCABULARY_VALUE_UNKNOWN")
        return E.byte_string(v.encode("utf-8"))
    if k == "ref": return _enc_ref(spec[1], v, ctx, name)
    if k == "opq":
        if type(v) is not dict or set(v) != {"candidate_opaque_hex"}: _bad(name, "CAND_OPAQUE_SHAPE")
        h = v["candidate_opaque_hex"]
        if type(h) is not str or not _HEX.fullmatch(h) or not spec[1] <= len(h) // 2 <= spec[2]: _bad(name, "CAND_OPAQUE_BOUND")
        return E.byte_string(bytes.fromhex(h))
    if k == "opt": return b"\x00" if v is None else b"\x01" + enc(spec[1], v, ctx, name)
    if k == "lst":
        if type(v) not in (list, tuple): _bad(name, "CAND_NOT_A_LIST")
        encs = [enc(spec[1], x, ctx, "%s[]" % name) for x in v]
        if len(encs) < spec[3]: _bad("%s count %d" % (name, len(encs)), "CAND_LIST_TOO_SHORT")
        if spec[2] == "asc":
            if spec[4] is not None:
                keys = [_key_bytes(spec, x, name) for x in v]
                if len(set(keys)) != len(keys): _bad(name, "CAND_LIST_DUPLICATE_KEY")
                encs = [e for _, e in sorted(zip(keys, encs))]
            else:
                if len(set(encs)) != len(encs): _bad(name, "CAND_LIST_DUPLICATE")
                encs.sort()
        return E.u32(len(encs)) + b"".join(encs)
    if k == "st":
        if type(v) is not dict: _bad(name, "CAND_NOT_A_RECORD")
        names = _st_names(spec)
        extra = sorted(set(v) - set(names))
        if extra: _bad(",".join(map(str, extra)), "CAND_UNKNOWN_FIELD")
        out = b""
        for fn, fs in spec[1]:
            if fs[0] == "pgroup":
                vals = [v.get(g) for g, _ in fs[1]]
                if all(x is None for x in vals): out += b"\x00"; continue
                if any(x is None for x in vals): _bad("%s.%s" % (name, fn), "CAND_COVERAGE_BASIS_APPLICABILITY_GROUP_INCOMPLETE")
                out += b"\x01" + b"".join(enc(gs, x, ctx, "%s.%s" % (name, g)) for (g, gs), x in zip(fs[1], vals)); continue
            val = v.get(fn)
            if val is None and fs[0] != "opt": _bad("%s.%s" % (name, fn), "CAND_REQUIRED_FIELD_MISSING")
            out += enc(fs, val, ctx, "%s.%s" % (name, fn))
        return out
    if k == "tag":
        if type(v) is not dict or len(v) != 1: _bad(name, "CAND_TAGGED_SHAPE")
        (t, p), = v.items()
        if t == "enum": return E.tagged_enum_or_ref(ctx.tables, ("ENUM", spec[1], p))
        if t == "ref": return b"\x02" + _enc_ref(spec[2], p, ctx, name)
        _bad(str(t), "CAND_TAGGED_SHAPE")
    if k == "tval":
        if type(v) is not dict or "value_kind" not in v: _bad(name, "CAND_TVALUE_SHAPE")
        kind = v["value_kind"]
        if type(kind) is not str: _bad(name, "CAND_NOT_EXACT_STR")
        if kind == "BINARY64_BITS" and set(v) == {"value_kind", "bits_hex"}: return E.u8(VALUE_KINDS[kind]) + enc(F64, v["bits_hex"], ctx, name)
        if kind == "BYTE_STRING" and set(v) == {"value_kind", "value_hex"}:
            h = v["value_hex"]
            if type(h) is not str or not _HEX.fullmatch(h) or not 1 <= len(h) // 2 <= 256: _bad(name, "CAND_BOUND")
            return E.u8(VALUE_KINDS[kind]) + E.byte_string(bytes.fromhex(h))
        _bad(str(kind), "CAND_TVALUE_SHAPE")
    if k == "scope":
        if type(v) is not dict or set(v) != {"scope_kind", "value"}: _bad(name, "CAND_SCOPE_SHAPE")
        sk = v["scope_kind"]
        if type(sk) is not str or sk not in SCOPE_KINDS: _bad(str(sk)[:40], "CAND_SCOPE_KIND_UNKNOWN")
        return E.u8(SCOPE_KINDS[sk]) + enc(txt(1, 256), v["value"], ctx, name)
    _bad(k, "CAND_SPEC_UNKNOWN")

def _enc_ref(family, v, ctx, name):
    if type(v) is not dict or set(v) != {"ref_type", "target_id_hex", "target_version_hex", "target_hash_hex"}: _bad(name, "CAND_REF_SHAPE")
    if type(v["ref_type"]) is not str or v["ref_type"] != family: _bad("%s: %r is not %s" % (name, v["ref_type"], family), "CAND_REF_FAMILY_MISMATCH")
    tid, tv = _hexany(v["target_id_hex"], name), _hexany(v["target_version_hex"], name)
    if not 1 <= len(tid) <= 256 or len(tv) > 128: _bad(name, "CAND_REF_BOUND")
    th = None if v["target_hash_hex"] is None else _hexbytes(v["target_hash_hex"], 32, name)
    return E.ref(ctx.tables, E.Ref(family, tid, tv, th))

def dec(spec, r, ctx, name="?"):
    k = spec[0]
    if k == "txt" or k == "tok" or k == "day" or k == "voc":
        lo, hi = (spec[1], spec[2]) if k == "txt" else ((1, 64) if k in ("tok", "voc") else (10, 10))
        n = r.u(4)
        if not lo <= n <= hi: _bad("%s len %d" % (name, n), "CAND_BOUND")
        raw = r.take(n)
        try: v = raw.decode("utf-8")
        except UnicodeDecodeError: _bad(name, "CAND_BAD_UTF8")
        if k in ("tok", "voc") and not _TOKEN64.fullmatch(v): _bad(name, "CAND_BAD_TOKEN")
        if k == "day": enc(DAY, v, ctx, name)
        if k == "voc":
            s = ctx.vocab.get(spec[1])
            if s is None: _bad(spec[1], "CAND_VOCABULARY_NOT_SUPPLIED")
            if v not in s: _bad("%s=%r" % (spec[1], v), "CAND_VOCABULARY_VALUE_UNKNOWN")
        return v
    if k == "ver":
        n = r.u(4)
        if not 1 <= n <= 128: _bad(name, "CAND_BOUND")
        try: return r.take(n).decode("utf-8")
        except UnicodeDecodeError: _bad(name, "CAND_BAD_UTF8")
    if k == "ts": return r.s(8)
    if k == "u8": return r.u(1)
    if k == "u64": return r.u(8)
    if k == "h": return r.take(32).hex()
    if k == "id128": return r.take(16).hex()
    if k == "f64":
        b = r.take(8)
        if not math.isfinite(struct.unpack(">d", b)[0]): _bad(name, "CAND_NON_FINITE")
        return b.hex()
    if k == "enum":
        c = r.u(2); s = ctx._rev.get(spec[1], {}).get(c)
        if s is None: _bad("%s code %d" % (spec[1], c), "UNKNOWN_ENUM_CODE")
        return s
    if k == "ref": return _dec_ref(spec[1], r, ctx, name)
    if k == "opq":
        n = r.u(4)
        if not spec[1] <= n <= spec[2]: _bad(name, "CAND_OPAQUE_BOUND")
        return {"candidate_opaque_hex": r.take(n).hex()}
    if k == "opt":
        p = r.u(1)
        if p == 0: return None
        if p != 1: _bad("%s presence byte %d" % (name, p), "CAND_BAD_PRESENCE_BYTE")
        return dec(spec[1], r, ctx, name)
    if k == "lst":
        n = r.u(4)
        if n < spec[3]: _bad(name, "CAND_LIST_TOO_SHORT")
        if n > r.remaining(): _bad("%s count %d" % (name, n), "CAND_TRUNCATED")      # every element is at least one byte: a structural guard, not a ceiling
        out, prev = [], None
        for _ in range(n):
            a = r.i; out.append(dec(spec[1], r, ctx, "%s[]" % name)); e = r.b[a:r.i]
            if spec[2] == "asc":
                e = _key_bytes(spec, out[-1], name) if spec[4] is not None else e
                if prev is not None and e <= prev: _bad(name, "CAND_LIST_NOT_ASCENDING_OR_DUPLICATE")
                prev = e
        return out
    if k == "st":
        out = {}
        for fn, fs in spec[1]:
            if fs[0] == "pgroup":
                p = r.u(1)
                if p not in (0, 1): _bad("%s.%s presence byte %d" % (name, fn, p), "CAND_BAD_PRESENCE_BYTE")
                for g, gs in fs[1]: out[g] = dec(gs, r, ctx, "%s.%s" % (name, g)) if p else None
            else: out[fn] = dec(fs, r, ctx, "%s.%s" % (name, fn))
        return out
    if k == "tag":
        t = r.u(1)
        if t == 1: return {"enum": dec(enum(spec[1]), r, ctx, name)}
        if t == 2: return {"ref": _dec_ref(spec[2], r, ctx, name)}
        _bad("tag %d" % t, "CAND_TAGGED_SHAPE")
    if k == "tval":
        c = r.u(1); kind = {v: k for k, v in VALUE_KINDS.items()}.get(c)
        if kind is None: _bad("value_kind %d" % c, "CAND_TVALUE_SHAPE")
        if kind == "BINARY64_BITS": return {"value_kind": kind, "bits_hex": dec(F64, r, ctx, name)}
        n = r.u(4)
        if not 1 <= n <= 256: _bad(name, "CAND_BOUND")
        return {"value_kind": kind, "value_hex": r.take(n).hex()}
    if k == "scope":
        c = r.u(1); sk = {v: k for k, v in SCOPE_KINDS.items()}.get(c)
        if sk is None: _bad("scope_kind %d" % c, "CAND_SCOPE_KIND_UNKNOWN")
        return {"scope_kind": sk, "value": dec(txt(1, 256), r, ctx, name)}
    _bad(k, "CAND_SPEC_UNKNOWN")

def _dec_ref(family, r, ctx, name):
    c = r.u(2); fam = ctx._rrev.get(c)
    if fam is None: _bad("ref code %d" % c, "UNKNOWN_REF_TYPE")
    if fam != family: _bad("%s: %s is not %s" % (name, fam, family), "CAND_REF_FAMILY_MISMATCH")
    n = r.u(4)
    if not 1 <= n <= 256: _bad(name, "CAND_REF_BOUND")
    tid = r.take(n); n = r.u(4)
    if n > 128: _bad(name, "CAND_REF_BOUND")
    tv = r.take(n); p = r.u(1)
    if p not in (0, 1): _bad(name, "CAND_BAD_PRESENCE_BYTE")
    return {"ref_type": fam, "target_id_hex": tid.hex(), "target_version_hex": tv.hex(), "target_hash_hex": r.take(32).hex() if p else None}

# ---- object level ---------------------------------------------------------------------------------------------------------------------------------------------------------------
class Obj:
    """kind, ordered field spec, optional self-hash field name (LAST field), L1 validator (record, ctx) -> None | raises Refusal."""
    def __init__(self, kind, fields, self_hash=None, l1=None):
        self.kind, self.fields, self.self_hash, self.l1 = kind, tuple(fields), self_hash, l1
        if self_hash is not None and fields[-1][0] != self_hash: raise ValueError("self-hash must be the last field")
    @property
    def domain(self): return P.domain(self.kind)

def _parts(obj, snap, ctx, with_hash=True):
    """Field encodings in table order from an ALREADY FROZEN snapshot: the single traversal every later step (bytes, preimage, hash, L1) uses (R71 M1)."""
    if type(snap) is not dict: _bad(type(snap).__name__, "CAND_NOT_A_RECORD")
    extra = sorted(set(snap) - {n for n, _ in obj.fields})
    if extra: _bad(",".join(map(str, extra)), "CAND_UNKNOWN_FIELD")
    fields = obj.fields if with_hash or obj.self_hash is None else obj.fields[:-1]
    out = []
    for fn, fs in fields:
        val = snap.get(fn)
        if val is None and fs[0] != "opt": _bad("%s.%s" % (obj.kind, fn), "CAND_REQUIRED_FIELD_MISSING")
        out.append(enc(fs, val, ctx, fn))
    return out

def _hash_of_preimage_parts(obj, parts): return hashlib.sha256(E.byte_string(obj.domain) + b"".join(parts)).hexdigest()

def preimage(obj, rec, ctx):
    """hash preimage = BYTE_STRING(domain) + record bytes of every field EXCEPT the self-hash field."""
    return E.byte_string(obj.domain) + b"".join(_parts(obj, freeze(rec), ctx, False))

def compute_hash(obj, rec, ctx): return _hash_of_preimage_parts(obj, _parts(obj, freeze(rec), ctx, False))

def seal(obj, rec, ctx):
    """Producer helper for self-hash objects: returns a NEW dict with the self-hash set (refuses if one is present and differs)."""
    if obj.self_hash is None: _bad(obj.kind, "CAND_OBJECT_HAS_NO_SELF_HASH")
    snap = freeze(rec); given = snap.pop(obj.self_hash, None)
    h = _hash_of_preimage_parts(obj, _parts(obj, snap, ctx, False))
    if given not in (None, h): _bad(obj.kind, "CAND_SELF_HASH_DISAGREES_WITH_CONTENT")
    snap[obj.self_hash] = h; return snap

class Canon:
    """Result of `canonical`: the validated record bytes, the decoded (fresh, detached, canonical-form) record and the candidate identity digest, all from ONE frozen basis."""
    __slots__ = ("bytes", "record", "digest")
    def __init__(self, b, record, digest): self.bytes, self.record, self.digest = b, record, digest

def canonical(obj, rec, ctx):
    """ONE path: freeze the caller's record once; encode once; verify the self-hash from those exact bytes; run L1; then decode the SAME bytes (which re-verifies hash, L1 and the canonical round trip) and take the identity digest from those bytes.
    The caller's object is never read again after `freeze`. A self-hash object must already carry the CORRECT hash (use `seal`)."""
    snap = freeze(rec)
    parts = _parts(obj, snap, ctx, True); b = b"".join(parts)
    if obj.self_hash is not None and snap[obj.self_hash] != _hash_of_preimage_parts(obj, parts[:-1]): _bad(obj.kind, "CAND_SELF_HASH_DISAGREES_WITH_CONTENT")
    if obj.l1 is not None: obj.l1({fn: snap.get(fn) for fn, _ in obj.fields}, ctx)      # L1 always sees every field (None = absent optional)
    rec2 = decode(obj, b, ctx)
    return Canon(b, rec2, rec2[obj.self_hash] if obj.self_hash is not None else hashlib.sha256(E.byte_string(obj.domain) + b).hexdigest())

def encode(obj, rec, ctx):
    """Canonical record bytes (L0 + L1)."""
    return canonical(obj, rec, ctx).bytes

def decode(obj, b, ctx):
    r = Reader(b)
    rec, hash_off = {}, None
    for fn, fs in obj.fields:
        if fn == obj.self_hash: hash_off = r.i
        rec[fn] = dec(fs, r, ctx, fn)
    r.end()
    if obj.self_hash is not None and rec[obj.self_hash] != hashlib.sha256(E.byte_string(obj.domain) + b[:hash_off]).hexdigest(): _bad(obj.kind, "CAND_SELF_HASH_DISAGREES_WITH_CONTENT")
    if obj.l1 is not None: obj.l1(rec, ctx)
    if b"".join(_parts(obj, rec, ctx, True)) != b: _bad(obj.kind, "CAND_NOT_CANONICAL_ROUND_TRIP")
    return rec

def digest(obj, rec, ctx):
    """Candidate identity digest. Self-hash objects: the stored hash. Others: sha256(domain-prefixed record bytes). NEVER a governed identity."""
    return canonical(obj, rec, ctx).digest

def digest_of_bytes(obj, b, ctx):
    """Decode-verify exactly these record bytes and return (record, digest) derived from them (no re-encoding of a caller object)."""
    rec = decode(obj, b, ctx)
    return rec, (rec[obj.self_hash] if obj.self_hash is not None else hashlib.sha256(E.byte_string(obj.domain) + b).hexdigest())
