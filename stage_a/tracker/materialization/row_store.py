"""R53 stored PendingRow + committed-predecessor receipt (CANDIDATE storage keys; NOT governed schema, no byte layout invented).
Authority of a stored row = the Annex row hash recomputed from the stored bytes by BOTH the producer encoder and the independent verifier encoder; the JSON field
document is a non-authoritative sidecar used only to rebuild the object and is accepted only if the rebuilt object re-encodes to exactly the stored bytes.
A 'committed predecessor' is therefore a row LOADED from this store by hash (bytes + both hashes re-verified), never a caller-supplied object.
One successor per predecessor (and one origin per profile identity) is claimed by a content-addressed claim key: the same row is idempotent, a different row is a FORK refusal.
Held: who may write (principal), commit-point id rule, clock, accepted-transition linkage (this store is the PENDING candidate scope only)."""
import copy, hashlib, json
from dataclasses import dataclass
from ...errors import Refusal, IntegrityFailure
from ...schema import objects as O, independent as X
from ...schema.encoding import Ref
from ...storage.byte_primitives import canonical_bytes, domain_hash

CLAIM_DOMAIN = "SALIX_PENDING_ROW_CLAIM_V1"
def row_key(h): return "pending-row/%s" % _hex(h)
def fields_key(h): return "pending-row-fields/%s" % _hex(h)
def claim_key(c): return "pending-row-claim/%s" % _hex(c)
def _hex(h):
    if not (type(h) is str and len(h) == 64 and all(c in "0123456789abcdef" for c in h)): raise Refusal(repr(h), code="BAD_ROW_HASH")
    return h

@dataclass(frozen=True)
class RowReceipt:
    row_hash: str; key: str; byte_length: int; independent_hash_equal: bool

def _xref(t, r): return (t.ref_types[r.ref_type], r.target_id, r.target_version, r.target_hash)
def independent_dict(t, r):
    d = dict(r.__dict__)
    d["input_refs_and_hashes"] = tuple((_xref(t, a), h) for a, h in r.input_refs_and_hashes)
    for k in ("fit_generation_ref", "step_class_ref", "state_origin_ref"): d[k] = None if getattr(r, k) is None else _xref(t, getattr(r, k))
    d["speculation_mode"] = t.enums["SPECULATION_MODE"][r.speculation_mode]
    return d

def _ref_j(r): return None if r is None else [r.ref_type, r.target_id.hex(), r.target_version.hex(), None if r.target_hash is None else r.target_hash.hex()]
def _ref_o(j): return None if j is None else Ref(j[0], bytes.fromhex(j[1]), bytes.fromhex(j[2]), None if j[3] is None else bytes.fromhex(j[3]))
_B = ("feature_id", "quant_manifest_hash", "instrument_id", "timeframe_id", "state_tuple", "published_projection_bits", "predecessor_row_hash", "gate_dependency_hash", "materializer_implementation_id")
_S = ("feature_version", "materialization_version", "state_schema_version", "logical_encoding_version", "arithmetic_contract_version", "published_projection_name", "speculation_mode")
def _to_json(r):
    d = {k: (None if getattr(r, k) is None else getattr(r, k).hex()) for k in _B}; d.update({k: getattr(r, k) for k in _S}); d["step_index"] = r.step_index; d["event_time"] = r.event_time
    d["input_refs_and_hashes"] = [[_ref_j(a), h.hex()] for a, h in r.input_refs_and_hashes]
    for k in ("fit_generation_ref", "step_class_ref", "state_origin_ref"): d[k] = _ref_j(getattr(r, k))
    return json.dumps(d, sort_keys=True, separators=(",", ":")).encode("utf-8")
def _from_json(b):
    d = json.loads(b.decode("utf-8"))
    kw = {k: (None if d[k] is None else bytes.fromhex(d[k])) for k in _B}; kw.update({k: d[k] for k in _S}); kw["step_index"] = d["step_index"]; kw["event_time"] = d["event_time"]
    kw["input_refs_and_hashes"] = tuple((_ref_o(a), bytes.fromhex(h)) for a, h in d["input_refs_and_hashes"])
    for k in ("fit_generation_ref", "step_class_ref", "state_origin_ref"): kw[k] = _ref_o(d[k])
    return O.PendingRow(**kw)

def _rp(cond, what):
    if not cond: raise Refusal(what, code="PENDING_ROW_INPUT_NOT_PLAIN")
def _snap_ref(r, name, optional=False):
    if r is None and optional: return None
    _rp(type(r) is Ref and type(r.ref_type) is str and type(r.target_id) is bytes and type(r.target_version) is bytes and (r.target_hash is None or type(r.target_hash) is bytes), name)
    return Ref(r.ref_type, r.target_id, r.target_version, r.target_hash)
def snapshot_row(row):
    """R66: ONE exact, detached, plain copy of a caller-supplied PendingRow, taken once before any encoding, hashing, claim or write (same class of defect as the typed manifest store: a tuple subclass or a callback that changes what a second read returns must not make the bytes, the claim and the sidecar describe different rows). Exact PendingRow, exact bytes / str / int (not bool) / None leaves, exact tuple-or-list containers, exact Ref."""
    _rp(type(row) is O.PendingRow, "row"); kw = {}
    for k in _B: v = getattr(row, k); _rp(v is None or type(v) is bytes, k); kw[k] = v
    for k in _S: _rp(type(getattr(row, k)) is str, k); kw[k] = getattr(row, k)
    for k in ("step_index", "event_time"): _rp(type(getattr(row, k)) is int, k); kw[k] = getattr(row, k)
    v = row.input_refs_and_hashes; _rp(type(v) in (tuple, list), "input_refs_and_hashes"); out = []
    for e in v: _rp(type(e) is tuple and len(e) == 2 and type(e[1]) is bytes, "input_refs_and_hashes"); out.append((_snap_ref(e[0], "input_ref"), e[1]))
    kw["input_refs_and_hashes"] = tuple(out)
    for k in ("fit_generation_ref", "step_class_ref", "state_origin_ref"): kw[k] = _snap_ref(getattr(row, k), k, optional=k != "step_class_ref")
    return O.PendingRow(**kw)

def _claim_of(row, pred_hash_hex):
    if pred_hash_hex is not None: return domain_hash(CLAIM_DOMAIN, canonical_bytes({"succ_of": pred_hash_hex}))
    ident = {"feature_id": row.feature_id.hex(), "feature_version": row.feature_version, "instrument_id": row.instrument_id.hex(), "timeframe_id": row.timeframe_id.hex(),
             "materialization_version": row.materialization_version, "state_schema_version": row.state_schema_version, "quant_manifest_hash": row.quant_manifest_hash.hex()}
    return domain_hash(CLAIM_DOMAIN, canonical_bytes({"origin_of": ident}))

class PendingRowStore:
    def __init__(self, store, tables):
        self._s, self._t = store, copy.deepcopy(tables)      # R53: pin the declared codec/profile identity; later caller mutation must not reinterpret stored rows

    def _verified_bytes(self, row):
        b = O.row_content_bytes(self._t, row); h = hashlib.sha256(b).hexdigest()
        ih = X.row_hash(independent_dict(self._t, row), self._t.enums)
        if ih.hex() != h: raise IntegrityFailure("independent row hash disagrees with producer hash for %s" % h)
        return b, h

    def _claim_readback(self, row, pred, h):
        """R74: exact claim readback. The claim for this row's slot (one successor per predecessor; one origin per profile identity) must be present and hold EXACTLY this row's hash. Missing (a lost or dropped claim) = PENDING_ROW_CLAIM_MISSING; a well-formed different hash = PENDING_ROW_FORK; any other content = PENDING_ROW_CLAIM_CORRUPT. Nothing is overwritten and no repair is attempted: the store provider's promise (a claim, once acknowledged, stays readable and unique) was not kept, which this layer can only report."""
        got = self._s.get(claim_key(_claim_of(row, pred)))
        if got is None: raise Refusal(h, code="PENDING_ROW_CLAIM_MISSING")
        v = got[0] if isinstance(got, tuple) and got else None
        if type(v) is not bytes: raise Refusal(h, code="PENDING_ROW_CLAIM_CORRUPT")
        if v == h.encode("ascii"): return
        ok = len(v) == 64 and all(c in b"0123456789abcdef" for c in v)
        raise Refusal(h, code="PENDING_ROW_FORK" if ok else "PENDING_ROW_CLAIM_CORRUPT")

    def commit(self, row) -> RowReceipt:
        row = snapshot_row(row)                                                 # R66: the caller's row is read ONCE; everything below uses this detached copy
        b, h = self._verified_bytes(row)
        pred = None if row.predecessor_row_hash is None else row.predecessor_row_hash.hex()
        fj = _to_json(row)                                                      # the sidecar is prepared and validated against the bytes BEFORE any claim or write
        try: ok = self._verified_bytes(_from_json(fj)) == (b, h)
        except Exception: ok = False
        if not ok: raise IntegrityFailure("row field document for %s does not re-encode to the row bytes" % h)
        if pred is not None:
            self.load(pred)                                                     # the predecessor must itself be a committed, re-verified row
        ex = self._s.get(row_key(h))
        if ex is not None and ex[0] != b: raise IntegrityFailure("row key %s holds different bytes" % h)
        if ex is None: self._s.put_if_absent(claim_key(_claim_of(row, pred)), h.encode("ascii"))      # R74: a slot is claimed ONLY before its row first exists; a row that already exists with a missing claim is never silently re-claimed (no repair policy: the slot may since have been taken by another row)
        # R74: the acknowledgement is NOT evidence; the claim is judged only by the exact readback below, before ANY dependent write (row bytes, sidecar) or receipt
        self._claim_readback(row, pred, h)
        if not self._s.put_if_absent(row_key(h), b):
            got = self._s.get(row_key(h))
            if got is None or got[0] != b: raise IntegrityFailure("row key %s holds different bytes" % h)
        if not self._s.put_if_absent(fields_key(h), fj):                         # never overwrite: an existing sidecar is judged by the exact readback below
            got = self._s.get(fields_key(h))
            if got is None: raise IntegrityFailure("field document for %s vanished" % h)
        back = self.load(h)                                                      # exact persisted readback BEFORE any success claim (unreadable/conflicting sidecar => no receipt)
        if back != row: raise IntegrityFailure("persisted row for %s differs from the committed row" % h)
        return RowReceipt(h, row_key(h), len(b), True)

    def load(self, h):
        h = _hex(h); got = self._s.get(row_key(h)); fl = self._s.get(fields_key(h))
        if got is None or fl is None: raise Refusal(h, code="PREDECESSOR_NOT_COMMITTED")
        if hashlib.sha256(got[0]).hexdigest() != h: raise IntegrityFailure("stored row bytes do not hash to their key %s" % h)
        try: row = _from_json(fl[0])
        except Exception as e: raise IntegrityFailure("row field document unreadable for %s" % h) from e
        b, h2 = self._verified_bytes(row)
        if h2 != h or b != got[0]: raise IntegrityFailure("row field document does not re-encode to the stored bytes for %s" % h)
        self._claim_readback(row, None if row.predecessor_row_hash is None else row.predecessor_row_hash.hex(), h)      # R74: a row is "committed" only while its slot claim reads back as exactly this row (predecessor and receipt paths load through here)
        return row

    def receipt_for(self, h):
        row = self.load(h); b, h2 = self._verified_bytes(row); return RowReceipt(h2, row_key(h2), len(b), True)

class CommittedRowChain:
    """Owning integration: steps a StateRowBuilder ONLY from a predecessor LOADED from the store, then commits the result. No caller-supplied predecessor object path."""
    def __init__(self, builder, rows: PendingRowStore):
        self._b, self._rows = builder, rows
    @staticmethod
    def _check_staging(row, staging, failed_inputs=None):
        """R56 (Parent p21-29, Annex p20-29): a GATED_ONE_STEP row is a STAGED candidate. With an OPTIONAL SUPPLIED lineage port `staging(row) -> (StagedCandidate, known) | None` the candidate is admitted through the EXISTING `speculation.admit` and its effective depth is independently recomputed BEFORE the row is committed (no candidate exists on refusal). Missing = HELD, raising/malformed/foreign = refused. The port, not this code, owns the relation between the candidate's staged source and the row's GATE_DEPENDENCY_HASH (no source defines an equality). No future accepted transition is required here (it is a post-accept stage). Ungated rows and the absence of a port are legacy, unchanged."""
        if row.speculation_mode != "GATED_ONE_STEP": return
        if staging is None:
            if failed_inputs is not None: raise Refusal("staging", code="STAGING_LINEAGE_NOT_SUPPLIED_HELD")     # Root #306: supplying the failed-input port is an opt-in to the gate; without the staging lineage it can NEVER silently become the legacy no-lineage commit
            return
        from .. import speculation as SP
        try: got = staging(row)
        except Exception: raise Refusal("staging port", code="STAGING_LINEAGE_PORT_RAISED")
        if got is None: raise Refusal("staging", code="STAGING_LINEAGE_NOT_SUPPLIED_HELD")
        if not (type(got) is tuple and len(got) == 2 and type(got[0]) is SP.StagedCandidate and type(got[1]) is dict): raise Refusal("staging", code="STAGING_LINEAGE_MALFORMED")
        cand, known = got; SP.admit(cand, dict(known))
        if cand.input_speculation_class != SP.ONE_HOP: raise Refusal(cand.candidate_id, code="GATED_ROW_CANDIDATE_NOT_ONE_HOP")
        if failed_inputs is not None:                                         # Parent V1.2 s1 p29: a failed speculative input stops ONLY its directly dependent staged work proven by lineage, BEFORE the row is committed; optional SUPPLIED readback `failed_inputs(row) -> tuple[str] | None`
            try: fl = failed_inputs(row)
            except Exception: raise Refusal(cand.candidate_id, code="STAGING_FAILED_INPUT_PORT_RAISED")
            if fl is None: raise Refusal(cand.candidate_id, code="STAGING_FAILED_INPUT_LINEAGE_HELD")
            if not (type(fl) is tuple and all(type(x) is str and x for x in fl)): raise Refusal(cand.candidate_id, code="STAGING_FAILED_INPUT_RESULT_MALFORMED")
            k3 = dict(known); k3[cand.candidate_id] = cand
            for fid in fl:
                if cand.candidate_id == fid or cand.candidate_id in SP.directly_dependent(fid, k3): raise Refusal(cand.candidate_id, code="STAGED_CANDIDATE_DEPENDS_ON_FAILED_INPUT")
        k2 = dict(known); k2[cand.candidate_id] = cand
        if SP.effective_depth(cand.candidate_id, k2) != cand.transitive_speculation_depth or cand.transitive_speculation_depth > 1: raise Refusal(cand.candidate_id, code="EFFECTIVE_DEPTH_DIFFERS_FROM_DECLARED")
    def step(self, step_fn, predecessor_hash, inputs, staging=None, failed_inputs=None, **row_kw):
        pred = None if predecessor_hash is None else self._rows.load(predecessor_hash)
        row = self._b.step(step_fn, pred, inputs, **row_kw)
        self._check_staging(row, staging, failed_inputs)
        return row, self._rows.commit(row)
    def step_typed(self, route, predecessor_hash, inputs, staging=None, failed_inputs=None, **row_kw):
        """R56 OPTIONAL typed route: `route.prepare` certifies and binds BEFORE the predecessor is stepped or anything is committed; the transition is the typed manifest's own program set from the exact LOADED prior tuple; the projection is the declared supplied program. Legacy `step` is unchanged."""
        step_fn, b = route.prepare(self._b)
        pred = None if predecessor_hash is None else self._rows.load(predecessor_hash)
        row = b.step(step_fn, pred, inputs, **row_kw)
        self._check_staging(row, staging, failed_inputs)
        return row, self._rows.commit(row)
