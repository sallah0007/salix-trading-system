"""R83 candidate SIM checkpoint/restore boundary (isolated, NON-AUTHORITATIVE, SIMULATION; CAND_* codes are candidate codes, not governed; no real authority and no storage migration is implied).

PROBLEM (Manager R82 reproduction): replacing ONLY the outcome store of a restored image with another world's (same size, same labels) restored without any refusal: old windows replayed 993 while fresh decisions gave 113. A digest computed from the suspect image proves nothing about it.

MODEL. A `SimWitness` is a SEPARATELY RETAINED, SUPPLIED record of ONE cut over several named stores (rows/publication/acceptance, Core, outcomes, pins/view history ...): for each store, EVERY key with the SHA-256 of its exact bytes (heads and every referenced record included), plus namespace, scope, cut sequence, the hash of the PRIOR witness (continuity), the use lineage and the view history identities. Its `witness_hash` is computed over that content with a domain tag; the caller supplies the TRUSTED hash separately (a witness object is never trusted by its own hash alone) and, to prove currentness, the LATEST trusted hash.
  * `capture` reads every store twice and refuses a cut that moved between the passes or whose read raised (no atomicity across stores is assumed); a new cut must extend its prior (an existing non-head record may not change or vanish: a finalized window is never rewritten).
  * `restore` verifies the image against the witness BEFORE anything is exposed or opened (so a lost head is seen before any `acquire_epoch` could recreate an empty one), returns DETACHED copies only on success and never touches the originals. Modes are distinct: FRESH_BOOTSTRAP (explicit, all stores empty, no witness), REPLAY_VERIFIED_ORIGINAL (exact match to the LATEST trusted witness: saved decisions may be replayed and fresh use may proceed) and ARCHIVAL_INSPECTION (exact match to an OLDER or currentness-unproven witness: read-only evidence, no replay as current, no fresh permission). A consistent earlier prefix without independent latest-witness evidence can NEVER prove currentness.
LIMITS (stated): the witness is a SIM construct supplied by the caller; no custodian, signing or storage authority is defined here; a witness lost together with the stores cannot be reconstructed; equality of two stores' digests proves only content equality, not that the content was produced by the governed writer."""
import copy, dataclasses, hashlib, json, types, weakref
from ..errors import Refusal

DOMAIN = "TRK/SIM_RESTORE_WITNESS_V1"
FRESH, REPLAY, ARCHIVAL = "FRESH_BOOTSTRAP", "REPLAY_VERIFIED_ORIGINAL", "ARCHIVAL_INSPECTION"
HEAD_MARK = "/head/"          # a journal HEAD document is rewritten by every append; every other key is immutable once written

def _h(b): return hashlib.sha256(b).hexdigest()
def _canon(o): return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
def _refuse(code, detail=""): raise Refusal(detail or code, code=code)
def _is_head(k): return HEAD_MARK in k

@dataclasses.dataclass(frozen=True)
class SimWitness:
    witness_id: str
    namespace: str
    scope: tuple
    cut_seq: int
    prior_hash: str
    stores: tuple              # ((name, ((key, sha256hex), ...)), ...) sorted
    views: tuple               # view-history identities carried by this cut (strings)
    lineage: tuple             # use lineage (decided window identities, strings)
    @property
    def witness_hash(self):
        return _h(DOMAIN.encode("ascii") + b"\0" + _canon({"id": self.witness_id, "ns": self.namespace, "scope": list(self.scope), "seq": self.cut_seq, "prior": self.prior_hash,
                                                            "stores": [[n, [list(p) for p in ks]] for n, ks in self.stores], "views": list(self.views), "lineage": list(self.lineage)}))
    def store(self, name):
        for n, ks in self.stores:
            if n == name: return dict(ks)
        return None

_MINTED = {}      # id(cut) -> (weakref, witness_hash, image_digest): a RestoredCut is only valid if THIS module minted it and its bytes still hash to what was verified

def _image_digest(images): return _h(_canon({n: {k: _h(v) for k, v in sorted(images[n].items())} for n in sorted(images)}))
def _freeze(images): return types.MappingProxyType({n: types.MappingProxyType(dict(images[n])) for n in sorted(images)})

class RestoredCut:
    """VERIFIED bytes of ONE cut. Deeply immutable (mapping proxies over `bytes`); a gate re-derives the digest of the CURRENT bytes and compares it with the digest recorded when this module verified them, so a substituted entry, a user-constructed lookalike or a swap after the check is refused at the gate. `detached()` re-verifies and returns fresh mutable copies for the ONE opener. (An in-process attacker who rewrites this module's private registry is outside the SIM model: custody stays owner-held.)"""
    __slots__ = ("mode", "_images", "witness_hash", "current", "_witness", "__weakref__")
    def __init__(self, mode, images, witness_hash, current, witness=None, _mint=None):
        if _mint is not _MINT: _refuse("CAND_RESTORE_CUT_NOT_MINTED_HELD")
        object.__setattr__(self, "mode", mode); object.__setattr__(self, "_images", _freeze(images)); object.__setattr__(self, "witness_hash", witness_hash); object.__setattr__(self, "current", current); object.__setattr__(self, "_witness", witness)
        _MINTED[id(self)] = (weakref.ref(self, lambda _r, i=id(self): _MINTED.pop(i, None)), witness_hash, _image_digest(self._images))
    def __setattr__(self, k, v): _refuse("CAND_RESTORE_CUT_IMMUTABLE_HELD")
    def __delattr__(self, k): _refuse("CAND_RESTORE_CUT_IMMUTABLE_HELD")
    @property
    def images(self): return self._images
    @property
    def may_replay(self): return self.mode == REPLAY
    @property
    def may_fresh(self): return self.mode in (REPLAY, FRESH)
    def verified(self):
        reg = _MINTED.get(id(self))
        if reg is None or reg[0]() is not self or reg[1] != self.witness_hash or reg[2] != _image_digest(self._images): _refuse("CAND_RESTORE_CUT_CHANGED_AFTER_VERIFICATION_HELD")
        if self._witness is not None: _compare(self._images, self._witness)
        return self
    def detached(self):
        """re-verify, then hand out fresh mutable copies of the EXACT verified bytes (the one exclusive opener; later mutation of the copy never affects this cut)"""
        self.verified(); return {n: dict(self._images[n]) for n in self._images}

import itertools as _it, threading as _th
_GEN = _it.count(1); _GEN_LOCK = _th.Lock()
GEN_SHIFT = 24      # R87: every restored store takes a fresh generation band above anything an earlier handle could hold

def restore_store(img):
    """R87 THE ONE CHECKED RESTORE FACTORY for a detached image {key: bytes}: returns an InMemoryObjectStore whose records carry DISTINCT etags from a fresh, never-reused generation band and whose counter is seeded to the maximum, so (a) the first replace can never mint the etag a restored record already holds (R86 stale conditional replacement: a paused writer's put_if_match matched a version-1 record after a second writer also wrote 'version 1') and (b) a handle (key, etag) obtained from ANY earlier store object (the original world or an earlier reopen in this process) never matches a restored record. Raises on a non-bytes entry or on more than 2**GEN_SHIFT records."""
    from ..storage.object_store import InMemoryObjectStore
    if type(img) is not dict or len(img) >= (1 << GEN_SHIFT) or not all(type(k) is str and type(v) is bytes for k, v in img.items()): _refuse("CAND_RESTORE_FACTORY_INPUT_INVALID_HELD")
    with _GEN_LOCK: g = next(_GEN)
    base = g << GEN_SHIFT; s = InMemoryObjectStore(); n = 0
    for k in sorted(img): n += 1; s._d[k] = (img[k], base + n)
    s._etag = base + n; return s

_MINT = object()

def inmemory_reader(store):
    """reader port for an InMemoryObjectStore-like object holding `_d` {key: (bytes, etag)} (SIM fixtures); other stores supply their own callable returning {key: bytes}"""
    inner = getattr(store, "_i", store)
    return lambda: {k: v[0] for k, v in inner._d.items()}

def _read_all(readers):
    out = {}
    for name in sorted(readers):
        try: got = readers[name]()
        except Exception as e: raise Refusal(name, code="CAND_RESTORE_CAPTURE_INTERRUPTED_HELD") from e
        if type(got) is not dict or not all(type(k) is str and type(v) is bytes for k, v in got.items()): _refuse("CAND_RESTORE_STORE_READ_MALFORMED_HELD", name)
        out[name] = dict(got)
    return out

def capture(readers, *, witness_id, namespace, scope=(), prior=None, views=(), lineage=(), between=None, transitions=None, prior_bytes=None, expected_roles=None):
    """-> SimWitness over one coherent cut. `readers` {name: callable -> {key: bytes}}; `between` (test hook) runs after the first pass. A cut that moved between two full passes is refused (CAND_RESTORE_CAPTURE_MUTATED_HELD); a failed read refuses (..._INTERRUPTED_HELD); no witness exists after a refusal."""
    if not (type(witness_id) is str and witness_id and type(namespace) is str and namespace): _refuse("CAND_RESTORE_WITNESS_FIELDS_MALFORMED_HELD")
    if not (type(scope) is tuple and all(type(x) is str for x in scope) and type(views) is tuple and all(type(x) is str for x in views) and type(lineage) is tuple and all(type(x) is str for x in lineage)): _refuse("CAND_RESTORE_WITNESS_FIELDS_MALFORMED_HELD")
    if expected_roles is not None and (type(expected_roles) is not tuple or sorted(readers) != sorted(expected_roles)): _refuse("CAND_RESTORE_ROLE_SET_DIFFERS_HELD", "capture")      # R85: the EXACT role set is supplied from outside the image and enforced at capture too
    a = _read_all(readers)
    if between is not None: between()
    b = _read_all(readers)
    if a != b: _refuse("CAND_RESTORE_CAPTURE_MUTATED_HELD")
    stores = tuple((n, tuple(sorted((k, _h(v)) for k, v in a[n].items()))) for n in sorted(a))
    bad = chain_problems(a)
    if bad: _refuse("CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", "; ".join(bad)[:300])      # R87: initial capture, growth and every later cut
    seq, ph = 1, ""
    if prior is not None:
        if not isinstance(prior, SimWitness) or prior.namespace != namespace: _refuse("CAND_RESTORE_FOREIGN_WITNESS_HELD", "prior")
        seq, ph = prior.cut_seq + 1, prior.witness_hash
        if [n for n, _ in prior.stores] != [n for n, _ in stores]: _refuse("CAND_RESTORE_CONTINUITY_BROKEN_HELD", "store set changed")
        for n, ks in prior.stores:
            now = dict(dict(stores)[n])
            for k, d in ks:
                if _is_head(k):
                    if now.get(k) != d:
                        old = (prior_bytes or {}).get(n, {}).get(k)
                        if old is None or _h(old) != d: _refuse("CAND_RESTORE_CONTINUITY_BROKEN_HELD", "%s:%s head changed without the prior bytes to verify it" % (n, k))
                        why = head_problem(a[n], k, old, a[n].get(k), growth=True)
                        if why: _refuse("CAND_RESTORE_CONTINUITY_BROKEN_HELD", "%s:%s %s" % (n, k, why))
                    continue
                if now.get(k) != d:
                    rule = _rule(transitions, n, k); old = (prior_bytes or {}).get(n, {}).get(k); new = a[n].get(k)
                    if not (rule is not None and old is not None and new is not None and _h(old) == d and rule(old, new) is True): _refuse("CAND_RESTORE_CONTINUITY_BROKEN_HELD", "%s:%s rewritten or removed" % (n, k))      # a finalized/immutable record may not change or vanish between cuts
    return SimWitness(witness_id, namespace, scope, seq, ph, stores, views, lineage)

def _parse_head(b):
    """a journal HEAD document: exactly {"epoch": int>=0, "hash": 64 lowercase hex, "seq": int>=0}, strict; anything else -> None"""
    try: d = json.loads(b)
    except (ValueError, TypeError): return None
    if type(d) is not dict or set(d) != {"epoch", "hash", "seq"}: return None
    e, h, q = d["epoch"], d["hash"], d["seq"]
    if type(e) is not int or type(q) is not int or type(e) is bool or type(q) is bool or e < 0 or q < 0 or type(h) is not str or len(h) != 64 or any(c not in "0123456789abcdef" for c in h): return None
    return d

_REC_FIELDS = {"seq", "prev_hash", "kind", "body_json", "record_hash", "epoch", "writer"}
def _journal_prefix(key):
    pre, name = key.split(HEAD_MARK, 1); return ("%s/journal/%s/" % (pre.rstrip("/"), name) if pre else "journal/%s/" % name)

def chain_walk(now, key):
    """R87 (Manager journal reproduction): validate the HASH-LINKED ACCEPTED CHAIN reachable from the journal HEAD `key` inside ONE image `now` {key: bytes} exactly as the real reader does (exact record shape and types, seq, prev link, record_hash recomputed from seq/prev/kind/body_json, body_json a canonical JSON text, epoch never rising towards the head, genesis reached) and in the SAME image as the HEAD (records in a crossed store are absent). -> (problem or None, {seq: record_hash}, orphan_keys). Orphans are journal objects NOT on the reachable chain (a fenced or lost-ack writer's pre-written record): they carry no authority and are neither a failure nor deleted - they are reported as evidence; reachable corruption is a problem."""
    from tracker_component.journal_port import record_hash, GENESIS_HASH
    from tracker_component.canonical import canonical_json
    jp = _journal_prefix(key); hd = _parse_head(now[key]) if key in now else None
    if hd is None: return "head malformed or absent", {}, []
    chain, h, s_, last = {}, hd["hash"], hd["seq"], hd["epoch"]
    while s_ >= 1:
        k = "%s%020d/%s" % (jp, s_, h); b = now.get(k)
        if b is None: return "head chain names an absent record at seq %d" % s_, chain, []
        try:
            r = json.loads(b.decode("ascii"))
            if type(r) is not dict or set(r) != _REC_FIELDS or type(r["seq"]) is not int or type(r["epoch"]) is not int or type(r["seq"]) is bool or type(r["epoch"]) is bool or not all(type(r[f]) is str for f in ("prev_hash", "kind", "body_json", "record_hash", "writer")): return "malformed record at seq %d" % s_, chain, []
            if r["seq"] != s_ or r["record_hash"] != h or record_hash(r["seq"], r["prev_hash"], r["kind"], r["body_json"]) != h: return "record hash mismatch at seq %d" % s_, chain, []
            if canonical_json(json.loads(r["body_json"])) != r["body_json"]: return "body_json is not a canonical JSON text at seq %d" % s_, chain, []
        except (ValueError, UnicodeDecodeError, TypeError, KeyError): return "malformed record at seq %d" % s_, chain, []
        if r["epoch"] > last: return "epoch regression at seq %d" % s_, chain, []
        last = r["epoch"]; chain[s_] = h; h, s_ = r["prev_hash"], s_ - 1
    if h != GENESIS_HASH: return "chain does not reach genesis", chain, []
    keep = {"%s%020d/%s" % (jp, q, hh) for q, hh in chain.items()}
    return None, chain, sorted(k for k in now if k.startswith(jp) and k not in keep)

def chain_problems(images):
    """every journal HEAD in every named image must carry a valid accepted chain (initial capture, growth and open all call this)"""
    out = []
    for n in sorted(images):
        for k in sorted(images[n]):
            if _is_head(k):
                why = chain_walk(images[n], k)[0]
                if why: out.append("%s:%s %s" % (n, k, why))
    return out

def head_problem(now, key, old, new, *, growth):
    """R85: a journal HEAD is NOT a free-form exempt key. Legitimate evolution is verified from the journal CONTENTS present in the new image: the epoch may only rise; with `growth=False` (an OPEN: acquire_epoch) seq and hash must be IDENTICAL; with `growth=True` (a later CUT) the head may advance only to a seq whose records (one per seq, no fork) all exist, the old head's record still exists and the new head's record is the one it names. Deletion, malformed bytes, rollback, fork or a head naming an absent record -> a reason string; None = legitimate."""
    if new is None: return "head deleted"
    o, n = _parse_head(old), _parse_head(new)
    if o is None or n is None: return "head malformed"
    if n["epoch"] < o["epoch"]: return "epoch rolled back"
    pre, name = key.split(HEAD_MARK, 1); jp = "%s/journal/%s/" % (pre.rstrip("/"), name) if pre else "journal/%s/" % name
    def recs(seq): return [k for k in now if k.startswith(jp + "%020d/" % seq)]
    if not growth:
        if (n["seq"], n["hash"]) != (o["seq"], o["hash"]): return "head changed during open"
    else:
        if n["seq"] < o["seq"]: return "head rolled back"
        if n["seq"] == o["seq"] and n["hash"] != o["hash"]: return "head forked"
        why, chain, _orph = chain_walk(now, key)
        if why: return "accepted chain invalid: " + why
        if o["seq"] > 0 and chain.get(o["seq"]) != o["hash"]: return "prior trusted head %d is not on the new accepted chain" % o["seq"]
    if n["seq"] > 0 and (jp + "%020d/%s" % (n["seq"], n["hash"])) not in now: return "head names an absent record"
    if not growth:
        why = chain_walk(now, key)[0]
        if why: return "accepted chain invalid: " + why
    return None

def _rule(transitions, store, key):
    """a typed, per-key-PREFIX transition rule (never a global exemption of mutable keys): rule(old_bytes, new_bytes) -> exactly True when the change is a VALID monotone transition"""
    for (st, prefix), fn in sorted((transitions or {}).items(), key=lambda kv: -len(kv[0][1])):
        if st == store and (key.startswith(prefix) or ("/" + prefix) in key): return fn      # segment-aligned (a namespace prefix such as SIMULATION/ may precede)
    return None

def pin_transition_ok(old, new):
    """`sim-route/pin/*`: ONLY PENDING -> DECIDED with every other field byte-identical (no rollback, no changed binding/pin/key)"""
    try: o, n = json.loads(old), json.loads(new)
    except ValueError: return False
    return type(o) is dict and type(n) is dict and o.get("state") == "PENDING" and n.get("state") == "DECIDED" and {k: v for k, v in o.items() if k != "state"} == {k: v for k, v in n.items() if k != "state"}

def op_transition_ok(old, new):
    """`sim-route/op/*`: identity fields fixed; a leg may move PENDING -> DONE/NON_DELIVERY/ENTRY_DIFFERS or ENTRY_DIFFERS -> DONE; DONE/NON_DELIVERY never change; `complete` only false -> true"""
    try: o, n = json.loads(old), json.loads(new)
    except ValueError: return False
    if type(o) is not dict or type(n) is not dict or {k: v for k, v in o.items() if k not in ("legs", "complete")} != {k: v for k, v in n.items() if k not in ("legs", "complete")} or set(o.get("legs", {})) != set(n.get("legs", {})): return False
    if o.get("complete") is True and n.get("complete") is not True: return False
    from .sim_route import op_record_problem
    if op_record_problem(n) or op_record_problem(o): return False                                  # R85: the NEW record must itself be a valid operation record (complete iff every leg terminal, terminal legs name complete receipts, denials name type and reason)
    for k, lo in o["legs"].items():
        ln = n["legs"][k]
        if lo == ln: continue
        if lo.get("state") in ("DONE", "NON_DELIVERY") or ln.get("state") not in ("DONE", "NON_DELIVERY", "ENTRY_DIFFERS", "PENDING") or (lo.get("state") == "ENTRY_DIFFERS" and ln.get("state") == "PENDING"): return False
    return True

def _compare(images, w):
    if sorted(images) != [n for n, _ in w.stores]: _refuse("CAND_RESTORE_STORE_SET_DIFFERS_HELD")
    for n, ks in w.stores:
        want = dict(ks); got = images[n]
        if type(got) not in (dict, types.MappingProxyType) or not all(type(k) is str and type(v) is bytes for k, v in got.items()): _refuse("CAND_RESTORE_STORE_READ_MALFORMED_HELD", n)
        have = {k: _h(v) for k, v in got.items()}
        missing = [k for k in want if k not in have]; extra = [k for k in have if k not in want]; changed = [k for k in want if k in have and have[k] != want[k]]
        if changed or (missing and extra): _refuse("CAND_RESTORE_CONTENT_DIFFERS_HELD", "%s: %d changed, %d missing, %d extra" % (n, len(changed), len(missing), len(extra)))
        if extra: _refuse("CAND_RESTORE_IMAGE_AHEAD_OF_WITNESS_HELD", n)
        if missing: _refuse("CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD", n)
    bad = chain_problems(images)
    if bad: _refuse("CAND_RESTORE_JOURNAL_CHAIN_INVALID_HELD", "; ".join(bad)[:300])      # R87: a witness never authenticates a corrupt chain (a bad NEW witness is not substitution against an older digest)

def _check_witness(w, trusted_hash, expect_namespace):
    if w is None: _refuse("CAND_RESTORE_WITNESS_MISSING_HELD")
    if not isinstance(w, SimWitness): _refuse("CAND_RESTORE_WITNESS_NOT_TRUSTED_HELD", "type")
    if type(trusted_hash) is not str or w.witness_hash != trusted_hash: _refuse("CAND_RESTORE_WITNESS_NOT_TRUSTED_HELD")
    if w.namespace != expect_namespace: _refuse("CAND_RESTORE_FOREIGN_WITNESS_HELD")

@dataclasses.dataclass(frozen=True)
class EmptyNamespaceProof:
    """a SUPPLIED synthetic proof that a namespace is EMPTY for exactly this role set (owner-held; this module cannot prove emptiness of a store it did not create)"""
    namespace: str
    roles: tuple
    proof_id: str

def restore(images, witness=None, *, trusted_hash=None, latest_hash=None, expect_namespace=None, bootstrap=False, roles=None, empty_proof=None):
    """-> RestoredCut. Verification precedes ANY exposure; the originals are never modified. Replay as current needs the LATEST trusted witness hash (supplied separately from the image); otherwise only archival inspection is possible. A FRESH_BOOTSTRAP needs ALL of: the complete expected role set (`roles`) present in `images` and empty, an `EmptyNamespaceProof` for exactly that namespace and role set, NO witness, and NO known-history evidence (`trusted_hash`/`latest_hash` supplied means history is known: an empty or partial image is then a LOSS, never a start)."""
    if not (type(images) is dict and images): _refuse("CAND_RESTORE_STORE_READ_MALFORMED_HELD")
    if bootstrap:
        if witness is not None: _refuse("CAND_RESTORE_BOOTSTRAP_WITH_WITNESS_HELD")
        if trusted_hash is not None or latest_hash is not None: _refuse("CAND_RESTORE_BOOTSTRAP_WITH_KNOWN_HISTORY_HELD")
        if not (type(roles) is tuple and roles and all(type(r) is str and r for r in roles) and len(set(roles)) == len(roles)) or sorted(images) != sorted(roles): _refuse("CAND_RESTORE_BOOTSTRAP_ROLE_SET_INCOMPLETE_HELD")
        if not (isinstance(empty_proof, EmptyNamespaceProof) and type(expect_namespace) is str and empty_proof.namespace == expect_namespace and tuple(sorted(empty_proof.roles)) == tuple(sorted(roles)) and type(empty_proof.proof_id) is str and empty_proof.proof_id): _refuse("CAND_RESTORE_EMPTY_NAMESPACE_PROOF_MISSING_HELD")
        if any(type(images[n]) is not dict or images[n] for n in images): _refuse("CAND_RESTORE_BOOTSTRAP_ON_ESTABLISHED_HISTORY_HELD")      # established history is never a fresh start
        return RestoredCut(FRESH, {n: {} for n in images}, "", True, None, _mint=_MINT)
    _check_witness(witness, trusted_hash, expect_namespace)
    _compare(images, witness)
    cur = type(latest_hash) is str and witness.witness_hash == latest_hash
    return RestoredCut(REPLAY if cur else ARCHIVAL, copy.deepcopy(images), witness.witness_hash, cur, witness, _mint=_MINT)

def require_replay(cut):
    """the gate a consumer of saved decisions must pass: archival or unproven cuts hold (their decisions stay evidence, never current)"""
    if not isinstance(cut, RestoredCut) or not cut.may_replay: _refuse("CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD")
    return cut.verified()

def require_fresh(cut):
    """the gate for NEW decisions: only a verified current cut or an explicit empty bootstrap"""
    if not isinstance(cut, RestoredCut) or not cut.may_fresh: _refuse("CAND_RESTORE_ARCHIVAL_CUT_NOT_PERMITTED_FOR_FRESH_USE_HELD")
    return cut.verified()
