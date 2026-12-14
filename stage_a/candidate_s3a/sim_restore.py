"""R83 candidate SIM checkpoint/restore boundary (isolated, NON-AUTHORITATIVE, SIMULATION; CAND_* codes are candidate codes, not governed; no real authority and no storage migration is implied).

PROBLEM (Manager R82 reproduction): replacing ONLY the outcome store of a restored image with another world's (same size, same labels) restored without any refusal: old windows replayed 993 while fresh decisions gave 113. A digest computed from the suspect image proves nothing about it.

MODEL. A `SimWitness` is a SEPARATELY RETAINED, SUPPLIED record of ONE cut over several named stores (rows/publication/acceptance, Core, outcomes, pins/view history ...): for each store, EVERY key with the SHA-256 of its exact bytes (heads and every referenced record included), plus namespace, scope, cut sequence, the hash of the PRIOR witness (continuity), the use lineage and the view history identities. Its `witness_hash` is computed over that content with a domain tag; the caller supplies the TRUSTED hash separately (a witness object is never trusted by its own hash alone) and, to prove currentness, the LATEST trusted hash.
  * `capture` reads every store twice and refuses a cut that moved between the passes or whose read raised (no atomicity across stores is assumed); a new cut must extend its prior (an existing non-head record may not change or vanish: a finalized window is never rewritten).
  * `restore` verifies the image against the witness BEFORE anything is exposed or opened (so a lost head is seen before any `acquire_epoch` could recreate an empty one), returns DETACHED copies only on success and never touches the originals. Modes are distinct: FRESH_BOOTSTRAP (explicit, all stores empty, no witness), REPLAY_VERIFIED_ORIGINAL (exact match to the LATEST trusted witness: saved decisions may be replayed and fresh use may proceed) and ARCHIVAL_INSPECTION (exact match to an OLDER or currentness-unproven witness: read-only evidence, no replay as current, no fresh permission). A consistent earlier prefix without independent latest-witness evidence can NEVER prove currentness.
LIMITS (stated): the witness is a SIM construct supplied by the caller; no custodian, signing or storage authority is defined here; a witness lost together with the stores cannot be reconstructed; equality of two stores' digests proves only content equality, not that the content was produced by the governed writer."""
import copy, dataclasses, hashlib, json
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

@dataclasses.dataclass(frozen=True)
class RestoredCut:
    mode: str
    images: dict               # DETACHED copies {name: {key: bytes}}
    witness_hash: str
    current: bool
    @property
    def may_replay(self): return self.mode == REPLAY
    @property
    def may_fresh(self): return self.mode in (REPLAY, FRESH)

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

def capture(readers, *, witness_id, namespace, scope=(), prior=None, views=(), lineage=(), between=None):
    """-> SimWitness over one coherent cut. `readers` {name: callable -> {key: bytes}}; `between` (test hook) runs after the first pass. A cut that moved between two full passes is refused (CAND_RESTORE_CAPTURE_MUTATED_HELD); a failed read refuses (..._INTERRUPTED_HELD); no witness exists after a refusal."""
    if not (type(witness_id) is str and witness_id and type(namespace) is str and namespace): _refuse("CAND_RESTORE_WITNESS_FIELDS_MALFORMED_HELD")
    if not (type(scope) is tuple and all(type(x) is str for x in scope) and type(views) is tuple and all(type(x) is str for x in views) and type(lineage) is tuple and all(type(x) is str for x in lineage)): _refuse("CAND_RESTORE_WITNESS_FIELDS_MALFORMED_HELD")
    a = _read_all(readers)
    if between is not None: between()
    b = _read_all(readers)
    if a != b: _refuse("CAND_RESTORE_CAPTURE_MUTATED_HELD")
    stores = tuple((n, tuple(sorted((k, _h(v)) for k, v in a[n].items()))) for n in sorted(a))
    seq, ph = 1, ""
    if prior is not None:
        if not isinstance(prior, SimWitness) or prior.namespace != namespace: _refuse("CAND_RESTORE_FOREIGN_WITNESS_HELD", "prior")
        seq, ph = prior.cut_seq + 1, prior.witness_hash
        if [n for n, _ in prior.stores] != [n for n, _ in stores]: _refuse("CAND_RESTORE_CONTINUITY_BROKEN_HELD", "store set changed")
        for n, ks in prior.stores:
            now = dict(dict(stores)[n])
            for k, d in ks:
                if _is_head(k): continue
                if now.get(k) != d: _refuse("CAND_RESTORE_CONTINUITY_BROKEN_HELD", "%s:%s rewritten or removed" % (n, k))      # a finalized/immutable record may not change or vanish between cuts
    return SimWitness(witness_id, namespace, scope, seq, ph, stores, views, lineage)

def _compare(images, w):
    if sorted(images) != [n for n, _ in w.stores]: _refuse("CAND_RESTORE_STORE_SET_DIFFERS_HELD")
    for n, ks in w.stores:
        want = dict(ks); got = images[n]
        if type(got) is not dict or not all(type(k) is str and type(v) is bytes for k, v in got.items()): _refuse("CAND_RESTORE_STORE_READ_MALFORMED_HELD", n)
        have = {k: _h(v) for k, v in got.items()}
        missing = [k for k in want if k not in have]; extra = [k for k in have if k not in want]; changed = [k for k in want if k in have and have[k] != want[k]]
        if changed or (missing and extra): _refuse("CAND_RESTORE_CONTENT_DIFFERS_HELD", "%s: %d changed, %d missing, %d extra" % (n, len(changed), len(missing), len(extra)))
        if extra: _refuse("CAND_RESTORE_IMAGE_AHEAD_OF_WITNESS_HELD", n)
        if missing: _refuse("CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD", n)

def _check_witness(w, trusted_hash, expect_namespace):
    if w is None: _refuse("CAND_RESTORE_WITNESS_MISSING_HELD")
    if not isinstance(w, SimWitness): _refuse("CAND_RESTORE_WITNESS_NOT_TRUSTED_HELD", "type")
    if type(trusted_hash) is not str or w.witness_hash != trusted_hash: _refuse("CAND_RESTORE_WITNESS_NOT_TRUSTED_HELD")
    if w.namespace != expect_namespace: _refuse("CAND_RESTORE_FOREIGN_WITNESS_HELD")

def restore(images, witness=None, *, trusted_hash=None, latest_hash=None, expect_namespace=None, bootstrap=False):
    """-> RestoredCut. Verification precedes ANY exposure; the originals are never modified (detached deep copies are returned). Replay as current needs the LATEST trusted witness hash (independent currentness evidence); otherwise only archival inspection is possible."""
    if not (type(images) is dict and images): _refuse("CAND_RESTORE_STORE_READ_MALFORMED_HELD")
    if bootstrap:
        if witness is not None: _refuse("CAND_RESTORE_BOOTSTRAP_WITH_WITNESS_HELD")
        if any(images[n] for n in images): _refuse("CAND_RESTORE_BOOTSTRAP_ON_ESTABLISHED_HISTORY_HELD")      # established history is never a fresh start
        return RestoredCut(FRESH, {n: {} for n in images}, "", True)
    _check_witness(witness, trusted_hash, expect_namespace)
    _compare(images, witness)
    cur = type(latest_hash) is str and witness.witness_hash == latest_hash
    return RestoredCut(REPLAY if cur else ARCHIVAL, copy.deepcopy(images), witness.witness_hash, cur)

def require_replay(cut):
    """the gate a consumer of saved decisions must pass: archival or unproven cuts hold (their decisions stay evidence, never current)"""
    if not isinstance(cut, RestoredCut) or not cut.may_replay: _refuse("CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD")
    return cut

def require_fresh(cut):
    """the gate for NEW decisions: only a verified current cut or an explicit empty bootstrap"""
    if not isinstance(cut, RestoredCut) or not cut.may_fresh: _refuse("CAND_RESTORE_ARCHIVAL_CUT_NOT_PERMITTED_FOR_FRESH_USE_HELD")
    return cut
