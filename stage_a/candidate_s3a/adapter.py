"""R70 CANDIDATE-ONLY composition/adapter path. NOT wired into any default composition; nothing here enables a blocked delivery, adopts a decision or qualifies anything.
It drives EXISTING components with candidate-coded objects: `EventContextStore` (object-store port, semantic-use port), `gateway.context_delivery.bind_event_context`, `gateway.v038.check_h1_h2_agree`,
`gateway.h1_record.TypedH1`, `gateway.v038.FinalResolutionIdentity`, `tracker.registry_semantics.TrackerSnapshotManifest`, `context.news_hub_v2.resolve_context`, and the Composer Manifest/evaluator/capability checks.
Layers: L0/L1 = codec.py/specs.py (single record). L2 = THIS module, through explicit lookups into the store (event lineage V-E5, prior-coverage lookup/containment/issue time, correction targets).
A SYNTHETIC producer (supplied by a test) can exercise H2; it is not the missing governed producer. Status labels: BUILT_CANDIDATE (the codecs), SYNTHETICALLY_INTEGRATED (this path under test fixtures),
GOVERNED_NOT_ADOPTED (every choice), OPERATIONALLY_UNQUALIFIED (always)."""
import copy, hashlib
from dataclasses import dataclass
from ..errors import Refusal, IntegrityFailure
from ..context import news_hub_v2 as N
from ..context.event_context_store import EventContextStore, FACT
from ..gateway import v038 as V
from ..gateway.context_delivery import bind_event_context
from ..schema import encoding as E
from . import profile as P, codec as C, specs as S, scalar as Z

KIND_EVENT, KIND_DAILY, KIND_OBJECT = 1, 2, 3
STATUS = {"BUILT_CANDIDATE": True, "SYNTHETICALLY_INTEGRATED": True, "GOVERNED_NOT_ADOPTED": True, "OPERATIONALLY_UNQUALIFIED": True}
STAGE_RESEARCH_FIELDS = ("CONSUMER_STAGE", "STAGE_ADVANCE_EVENT_REF", "RESEARCH_FAMILY_REFERENCE", "FAMILY_LEDGER_STATE_REF")      # carried, never interpreted (D-S3A-08)
def _bad(d, c): raise Refusal(str(d)[:80], code=c)

def _envelope(kind, rec_bytes): return E.byte_string(P.PROFILE_ID.encode("ascii")) + E.u8(kind) + rec_bytes
def _open(b, expect_kind=None):
    """Strict envelope reader: exact bytes, the V2 profile id (any other profile, including V1, refuses), and - when given - the EXPECTED kind (R71 M1)."""
    if type(b) is not bytes: _bad(type(b).__name__, "CAND_INPUT_NOT_BYTES")
    r = C.Reader(b); n = r.u(4)
    if n > 256 or r.take(n) != P.PROFILE_ID.encode("ascii"): _bad("profile", "CAND_ENVELOPE_PROFILE_MISMATCH")
    k = r.u(1)
    if expect_kind is not None and k != expect_kind: _bad("kind %d, expected %d" % (k, expect_kind), "CAND_ENVELOPE_KIND_MISMATCH")
    return k, b[r.i:]
def _is_daily(f): return type(f) is dict and "RECORD_HASH" in f
def _is_event(f): return type(f) is dict and "EVENT_RECORD_HASH" in f
def identity_of(f):
    if _is_event(f): return "EVENT:" + f["EVENT_RECORD_HASH"]
    if _is_daily(f): return "DAILY:" + f["RECORD_HASH"]
    _bad("fact", "CAND_FACT_KIND_UNKNOWN")
def opaque_of_hash(h): return {"candidate_opaque_hex": h}                                  # candidate convention: a SUPERSEDES_REF / PRIOR_COVERAGE_OBJECT_REF is the raw 32-byte record hash
def opaque_of_text(t): return {"candidate_opaque_hex": t.encode("utf-8").hex()}

@dataclass(frozen=True)
class CandidateDelivery:
    h2_record: dict; h2_bytes: bytes; h2_digest: str; used_event_ids: tuple
    used_event_hashes: tuple = ()      # R71 (M3): the exact EVENT_RECORD_HASH values the H2 refs carry, in H2 list order; used_event_ids above are the DESCRIPTIVE logical ids of the same records
    governed: bool = False; synthetic_producer: bool = True
    labels: tuple = ("SYNTHETICALLY_INTEGRATED", "GOVERNED_NOT_ADOPTED", "OPERATIONALLY_UNQUALIFIED")

class CandidatePlane:
    """One Event/Context plane over an ObjectStore. No cached state beyond the store: a fresh instance over the same object store sees exactly the same facts (restart-safe)."""
    def __init__(self, objstore, ctx):
        self.raw, self.ctx = objstore, ctx
        self.store = EventContextStore(objstore, encode=self._encode, decode=self._decode, identity_of=identity_of, columns_of=self._columns, semantic_validator=self._semantic)
    # -- codec port for the existing store (facts are the plain-dict records) ---------------------------------------------------------------------------------------------
    def _encode(self, f):
        if _is_event(f): return _envelope(KIND_EVENT, C.encode(S.EVENT, f, self.ctx))
        if _is_daily(f): return _envelope(KIND_DAILY, C.encode(S.DAILY, f, self.ctx))
        _bad("fact", "CAND_FACT_KIND_UNKNOWN")
    def _decode(self, b):
        kind, body = _open(bytes(b))
        if kind == KIND_EVENT: return C.decode(S.EVENT, body, self.ctx)
        if kind == KIND_DAILY: return C.decode(S.DAILY, body, self.ctx)
        _bad("kind %d is not a fact kind" % kind, "CAND_ENVELOPE_KIND_UNKNOWN")
    def _columns(self, f): return {"event_context_identity": identity_of(f), "kind": "EVENT" if _is_event(f) else "DAILY"}
    def _semantic(self, probe):
        """Semantic-use port (the store's contract: detached probe, success = None). Single-record legality only; L2 checks need a cutoff and run in `resolver`."""
        if _is_event(probe): N.check_event_record(probe)
        elif _is_daily(probe): S._daily_l1(probe, self.ctx)
        else: _bad("fact", "CAND_FACT_KIND_UNKNOWN")
        return None
    # -- scanning (no cache) ------------------------------------------------------------------------------------------------------------------------------------------------
    def _all(self):
        out = []
        for k in sorted(self.raw.list_prefix(FACT)):
            g = self.raw.get(k)
            if g is not None: out.append(self._decode(g[0]))
        return out
    def events_by_id(self, eid): return [f for f in self._all() if _is_event(f) and f["EVENT_RECORD_ID"] == eid]
    # -- L2: event lineage (V-E5) --------------------------------------------------------------------------------------------------------------------------------------------
    def verify_event_lineage(self, ev):
        """Contextual (needs stored records). Predecessor lookup is by EVENT_RECORD_HASH; the stored predecessor was re-verified against its own hash when read (codec decode)."""
        others = [f for f in self.events_by_id(ev["EVENT_RECORD_ID"]) if f["EVENT_RECORD_HASH"] != ev["EVENT_RECORD_HASH"]]
        sup = ev["SUPERSEDES_REF"]
        if sup is None:
            if any(f["REVISION_SEQ"] < ev["REVISION_SEQ"] for f in others): _bad(ev["EVENT_RECORD_ID"], "EVENT_LINEAGE_UNDECLARED_PREDECESSOR")        # a first record must have no earlier record under its id
            return
        h = sup["candidate_opaque_hex"]
        if len(h) != 64: _bad("SUPERSEDES_REF", "EVENT_LINEAGE_REF_NOT_A_RECORD_HASH")
        pred = self.store.get("EVENT:" + h)
        if pred is None: _bad(h[:16], "EVENT_LINEAGE_PREDECESSOR_ABSENT")
        if pred["EVENT_RECORD_ID"] != ev["EVENT_RECORD_ID"]: _bad("EVENT_RECORD_ID", "EVENT_LINEAGE_PREDECESSOR_OTHER_EVENT")
        if not pred["REVISION_SEQ"] < ev["REVISION_SEQ"]: _bad("REVISION_SEQ", "EVENT_LINEAGE_SEQUENCE_NOT_INCREASING")
    # -- L2: prior coverage ---------------------------------------------------------------------------------------------------------------------------------------------------
    def verify_prior_coverage(self, daily):
        """Lookup + containment of the referenced prior immutable coverage object. Returns the prior object's ISSUED_AT (derived from the OBJECT, never from the record being checked); the cutoff comparison is done
        by the existing `check_dimensions` through the resolver view. CANDIDATE rules beyond the source's 'fully contains the requested window': prior must be COMPLETE, same scope and day, and equal in every
        non-window COVERAGE_BASIS component (the basis is defined as that product); labelled candidate limitations."""
        ref = daily["PRIOR_COVERAGE_OBJECT_REF"]
        if ref is None: _bad("PRIOR_COVERAGE_OBJECT_REF", "UNAVAILABLE_COMPLETE_INVALID")
        h = ref["candidate_opaque_hex"]
        if len(h) != 64 or h == daily["RECORD_HASH"]: _bad("PRIOR_COVERAGE_OBJECT_REF", "PRIOR_COVERAGE_REF_NOT_ANOTHER_RECORD_HASH")
        prior = self.store.get("DAILY:" + h)
        if prior is None: _bad(h[:16], "PRIOR_COVERAGE_OBJECT_ABSENT")
        pb, db = prior["COVERAGE_BASIS"], daily["COVERAGE_BASIS"]
        if prior["COVERAGE_STATE"] != "COMPLETE": _bad("prior", "PRIOR_COVERAGE_NOT_COMPLETE")
        if prior["GOVERNED_SCOPE"] != daily["GOVERNED_SCOPE"] or prior["GOVERNED_DAY"] != daily["GOVERNED_DAY"]: _bad("prior", "PRIOR_COVERAGE_OTHER_SCOPE_OR_DAY")
        if not (pb["WINDOW_START"] <= db["WINDOW_START"] and db["WINDOW_END"] <= pb["WINDOW_END"]): _bad("window", "PRIOR_COVERAGE_DOES_NOT_CONTAIN_WINDOW")
        for k in ("SOURCE_SET", "EVENT_CLASSES", "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "VINTAGE_BASIS"):
            if pb[k] != db[k]: _bad(k, "PRIOR_COVERAGE_BASIS_DIFFERS")
        return prior["ISSUED_AT"]
    # -- writes (L2 BEFORE the store write) ------------------------------------------------------------------------------------------------------------------------------
    def _norm(self, obj, rec): return C.canonical(obj, rec, self.ctx).record      # ONE frozen basis: L0/L1 + canonical form (list order) as a fresh detached record, BEFORE any L2 comparison
    def put_event(self, ev):
        ev = self._norm(S.EVENT, ev); self.verify_event_lineage(ev); return self.store.put(ev)
    def put_daily(self, d, corrects=None):
        d = self._norm(S.DAILY, d)
        if corrects is not None:
            tgt = self.store.get(corrects)
            if tgt is None or not _is_daily(tgt): _bad(str(corrects), "EVENT_CONTEXT_CORRECTION_TARGET_UNKNOWN")
            if tgt["GOVERNED_SCOPE"] != d["GOVERNED_SCOPE"] or tgt["GOVERNED_DAY"] != d["GOVERNED_DAY"]: _bad("correction", "DAILY_CORRECTION_OTHER_SCOPE_OR_DAY")
            if d["CORRECTS_DAILY_EVENT_STATE_ID"] != tgt["DAILY_EVENT_STATE_ID"]: _bad("CORRECTS_DAILY_EVENT_STATE_ID", "DAILY_CORRECTION_ID_DIFFERS_FROM_TARGET")
        elif d["CORRECTS_DAILY_EVENT_STATE_ID"] is not None: _bad("CORRECTS_DAILY_EVENT_STATE_ID", "DAILY_CORRECTS_WITHOUT_TARGET")
        if d["SOURCE_AVAILABILITY_STATE"] == "UNAVAILABLE" and d["COVERAGE_STATE"] == "COMPLETE": self.verify_prior_coverage(d)
        return self.store.put(d, corrects=corrects)
    # -- resolver port for the EXISTING bind_event_context -----------------------------------------------------------------------------------------------------------
    def _daily_view(self, daily):
        """The record plus the keys the EXISTING resolver reads: applicability map lifted out of COVERAGE_BASIS (it is part of the basis in the candidate layout) and, for UNAVAILABLE+COMPLETE, the
        prior object's ISSUED_AT derived by lookup (`verify_prior_coverage`). A fresh dict; the stored fact is untouched."""
        v = C.freeze(daily); cb = v["COVERAGE_BASIS"]
        v["APPLICABILITY_MAP_ID"], v["APPLICABILITY_MAP_VERSION"] = cb["APPLICABILITY_MAP_ID"], cb["APPLICABILITY_MAP_VERSION"]
        if daily["SOURCE_AVAILABILITY_STATE"] == "UNAVAILABLE" and daily["COVERAGE_STATE"] == "COMPLETE": v["PRIOR_COVERAGE_ISSUED_AT"] = self.verify_prior_coverage(daily)
        return v
    def resolver(self, requirement, daily_ident, event_idents, decision_cutoff, governed_revision_rule, cutoff_kind, scope=None, window=None):
        if window is not None: _bad("window", "CAND_WINDOW_INVENTORY_NOT_BUILT_HELD")      # R129: the independent window inventory is built over the EventContextStore route only; this candidate store has no enumerator, so a requested inventory is held, never answered from the caller's names
        if requirement == "NOT_REQUESTED": return N.resolve_context(requirement, None, [], decision_cutoff, governed_revision_rule, cutoff_kind)
        if not self.store.semantic_port_bound: _bad("semantic port", "EVENT_CONTEXT_SEMANTIC_USE_HELD_NO_VALIDATION_PORT")
        if not isinstance(event_idents, (list, tuple)) or any(not (isinstance(i, str) and i) for i in event_idents) or len(set(event_idents)) != len(event_idents) or not (isinstance(daily_ident, str) and daily_ident):
            _bad("idents", "CONTEXT_IDENTS_INVALID")
        def one(i):
            f = self.store.get_for_semantic_use(i)
            if f is None: _bad(i, "CONTEXT_NAMED_FACT_ABSENT")
            return f
        daily = one(daily_ident)
        if not _is_daily(daily): _bad(daily_ident, "CONTEXT_FACT_NOT_A_DAILY_RECORD")
        events = [one(i) for i in event_idents]
        if any(not _is_event(e) for e in events): _bad("events", "CONTEXT_FACT_NOT_AN_EVENT_RECORD")
        for e in events: self.verify_event_lineage(e)
        view = self._daily_view(daily)
        r = N.resolve_context(requirement, view, events, decision_cutoff, governed_revision_rule, cutoff_kind, scope=scope)
        r["stored_fact_identities"] = {"daily": daily_ident, "events": list(event_idents)}
        r["daily_context"] = C.freeze({k: view.get(k) for k in ("CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE", "COVERAGE_BASIS", "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF")})
        # R71 (M3): the binder's references are the EXACT stored records selected at the cutoff (EVENT_RECORD_HASH), never the logical id (revisions share EVENT_RECORD_ID); the existing default resolver is unchanged
        sel = []
        for e in r["events"]:
            h = e.get("EVENT_RECORD_HASH"); stored = self.store.get("EVENT:" + h) if type(h) is str else None
            if stored is None or stored != e: _bad(str(h)[:16], "CAND_SELECTED_EVENT_DOES_NOT_RESOLVE_TO_A_STORED_RECORD")
            sel.append((h, e["EVENT_RECORD_ID"]))
        r["used_event_refs"] = sorted(h for h, _ in sel); r["used_event_logical_ids"] = {h: i for h, i in sel}; return r
    # -- candidate H2 delivery ----------------------------------------------------------------------------------------------------------------------------------------------------
    def bind_h2(self, h1, *, requirement, daily_ident, event_idents, window_start, window_end, producer=None):
        """H1 (candidate record) -> existing `bind_event_context` -> candidate H2 record. Refuses (delivery UNQUALIFIED) when: an H1 stage/research prerequisite is present (uninterpreted, D-S3A-08); the requested
        window is not inside the daily coverage window (L2); no producer for CONTEXT_PACKAGE_ID/HASH and omissions is supplied (the governed producer does not exist; a synthetic one is test-only).
        OWNERSHIP (R72): the resolver-established binding and the selected identities are captured as exact plain snapshots BEFORE the producer is called and are never shared with it. The producer receives its own
        detached view, may only return the three package/omissions fields (validated once, as a detached snapshot), and the final H2 is composed from the RETAINED snapshot; the resolver-owned fields and the exact
        selected record identities are then compared through the encoded/decoded H2 and against the store."""
        h1 = C.canonical(S.H1, h1, self.ctx).record        # one frozen basis: L0/L1 + canonical normalisation (list order) before any agreement comparison; private to this call
        present = [k for k in STAGE_RESEARCH_FIELDS if h1.get(k) is not None]
        if present: _bad(",".join(present), "CAND_DELIVERY_UNQUALIFIED_UNINTERPRETED_PREREQUISITE")
        ids = C.freeze(list(event_idents)) if isinstance(event_idents, (list, tuple)) else event_idents      # the binder validates the shape; a copy is what the resolver sees
        daily = self.store.get_for_semantic_use(daily_ident) if requirement != "NOT_REQUESTED" else None
        if daily is not None:
            cb = daily["COVERAGE_BASIS"]
            if not (cb["WINDOW_START"] <= window_start and window_end <= cb["WINDOW_END"]): _bad("window", "CAND_H2_WINDOW_OUTSIDE_DAILY_COVERAGE")
        cap = {}
        def resolver(*a):
            r = self.resolver(*a)                              # the resolver's own result goes to the binder; what the resolver ESTABLISHED is captured now, as detached plain snapshots, before anything else can touch it
            cap["refs"] = tuple(C.freeze(list(r["used_event_refs"])))
            cap["events"] = {e["EVENT_RECORD_HASH"]: C.freeze(e) for e in r["events"]}
            cap["daily"] = C.freeze(r["daily_context"])
            return r
        res = bind_event_context(resolver, C.freeze(h1), requirement=requirement, daily_ident=daily_ident, event_idents=ids, window_start=window_start, window_end=window_end)
        if res["h2"] is None: return res
        if producer is None: _bad("CONTEXT_PACKAGE_ID/HASH + omissions", "CAND_H2_PRODUCER_MISSING_DELIVERY_UNQUALIFIED")
        owned = C.freeze(res["h2"]); del res                   # the retained, resolver-owned binding (nothing the producer can reach)
        if sorted(owned["EVENT_RECORD_REFS"]) != sorted(cap["refs"]) or len(set(cap["refs"])) != len(cap["refs"]) or set(cap["refs"]) != set(cap["events"]): _bad("EVENT_RECORD_REFS", "CAND_H2_SELECTED_SET_DIFFERS_FROM_RESOLVER")
        dc = cap["daily"]
        for k in ("CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE", "COVERAGE_BASIS"):
            if owned[k] != dc[k]: _bad(k, "CAND_H2_BINDING_DIFFERS_FROM_RESOLVER")
        if (owned["CONSUMER_BINDING_ID"], owned["REQUESTED_WINDOW_START"], owned["REQUESTED_WINDOW_END"], owned["AVAILABLE_ASOF"]) != (h1["CONSUMER_BINDING_ID"], window_start, window_end, h1["ELIGIBILITY_AS_OF_T"]): _bad("binding", "CAND_H2_BINDING_DIFFERS_FROM_REQUEST")
        extra = producer(C.freeze(owned))                      # the producer's own detached view: it can neither read nor write the retained binding
        try: extra = C.freeze(extra)                           # the result is bound ONCE, as a detached plain snapshot; later mutation by the producer cannot reach it
        except Refusal: _bad("producer", "CAND_H2_PRODUCER_RESULT_INVALID")
        if type(extra) is not dict or set(extra) != {"CONTEXT_PACKAGE_ID", "CONTEXT_PACKAGE_HASH", "CONTEXT_OMISSIONS_REASON_CODES"}: _bad("producer", "CAND_H2_PRODUCER_RESULT_INVALID")
        g = C.freeze(owned)                                    # compose from the RETAINED snapshot, restricted to the three permitted producer fields
        g["EVENT_RECORD_REFS"] = [opaque_of_hash(h) for h in cap["refs"]]
        for k in ("OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF"): g.setdefault(k, None)
        g.update(extra)
        c = C.canonical(S.H2, g, self.ctx); back = c.record
        V.check_h1_h2_agree(h1, back)                                  # EXISTING agreement check over the candidate H2
        norm_cb = C.dec(S.COVERAGE_BASIS, C.Reader(C.enc(S.COVERAGE_BASIS, owned["COVERAGE_BASIS"], self.ctx)), self.ctx)      # the retained coverage basis in canonical (list-order) form
        for k in ("CONSUMER_BINDING_ID", "CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE", "REQUESTED_WINDOW_START", "REQUESTED_WINDOW_END", "AVAILABLE_ASOF",
                  "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF"):
            if back.get(k) != owned.get(k): _bad(k, "CAND_H2_RESOLVER_OWNED_FIELD_CHANGED")
        if back["COVERAGE_BASIS"] != norm_cb: _bad("COVERAGE_BASIS", "CAND_H2_RESOLVER_OWNED_FIELD_CHANGED")
        if any(back[k] != extra[k] for k in ("CONTEXT_PACKAGE_ID", "CONTEXT_PACKAGE_HASH")): _bad("producer fields", "CAND_H2_RESOLVER_OWNED_FIELD_CHANGED")
        if [x["candidate_opaque_hex"] for x in back["EVENT_RECORD_REFS"]] != sorted(cap["refs"]): _bad("EVENT_RECORD_REFS", "CAND_H2_SELECTED_SET_DIFFERS_FROM_RESOLVER")      # exact selected identities, through encode/decode
        hs, ids_out = [], []
        for x in back["EVENT_RECORD_REFS"]:
            h = x["candidate_opaque_hex"]; stored = self.store.get("EVENT:" + h)      # each bound ref must resolve to the exact stored record AND equal the record the resolver selected (cold-restart safe: the store is the only state)
            if stored is None or stored["EVENT_RECORD_HASH"] != h: _bad(h[:16], "CAND_H2_REF_DOES_NOT_RESOLVE")
            if stored != cap["events"][h]: _bad(h[:16], "CAND_H2_REF_RESOLVES_TO_A_DIFFERENT_RECORD_THAN_SELECTED")
            hs.append(h); ids_out.append(stored["EVENT_RECORD_ID"])
        return CandidateDelivery(back, c.bytes, c.digest, tuple(ids_out), tuple(hs))
    # -- candidate object persistence (non-event objects) ---------------------------------------------------------------------------------------------------------
    def put_object(self, obj, rec):
        """Generic (non-fact) candidate object. ONE frozen basis (R71 M1): `canonical` freezes the caller's record once and returns the validated bytes and the digest derived from those same bytes; the envelope,
        key and write use only those. The existing store conventions hold: put_if_absent; an uncertain commit (UnknownCommit) propagates and the EXACT retry is idempotent; the same key with different bytes is an
        IntegrityFailure; a successful write is READ BACK and must equal the written bytes. Event and Daily records are facts and go through put_event/put_daily."""
        if obj.kind in (S.EVENT.kind, S.DAILY.kind): _bad(obj.kind, "CAND_USE_THE_FACT_PATH")
        c = C.canonical(obj, rec, self.ctx); b = _envelope(KIND_OBJECT, c.bytes); k = "cand-s3a/%s/%s" % (obj.kind, c.digest)
        self.raw.put_if_absent(k, b)
        got = self.raw.get(k)
        if got is None or got[0] != b: raise IntegrityFailure("candidate object identity bound to different bytes or not readable after write")
        return c.digest
    def get_object(self, obj, d):
        if type(d) is not str or len(d) != 64 or d != d.lower() or any(ch not in "0123456789abcdef" for ch in d): _bad("digest", "CAND_DIGEST_SHAPE")
        got = self.raw.get("cand-s3a/%s/%s" % (obj.kind, d))
        if got is None: return None
        kind, body = _open(got[0], KIND_OBJECT)
        rec, dd = C.digest_of_bytes(obj, body, self.ctx)
        if dd != d: raise IntegrityFailure("stored candidate object does not match its digest key")
        return rec

# ---- adapters into existing records --------------------------------------------------------------------------------------------------------------------------------------------
def typed_h1(rec, decision_window=False):
    from ..gateway.h1_record import TypedH1
    return TypedH1(C.freeze(rec), decision_window)
def final_identity(rec):
    rec = C.freeze(rec); return V.FinalResolutionIdentity(rec["consumer_id"], rec["manifest_or_dataset_binding_id"], rec["scope"], rec["window_fence_id"])
def registry_snapshot(rec):
    from ..tracker.registry_semantics import TrackerSnapshotManifest
    rec = C.freeze(rec); d = dict(rec); d["external_enrichment_ids"] = tuple(rec["external_enrichment_ids"]); d["timeframe_watermarks"] = tuple((w["timeframe"], w["watermark"]) for w in rec["timeframe_watermarks"])
    return TrackerSnapshotManifest(**d).validate()

def run_candidate_program(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted=None, wire_declared=None, opcode_mapping=None):
    """bytes -> decode -> EXISTING Manifest validation -> candidate certification (candidate counting + EXISTING capability checks + compatibility gate) -> EXISTING evaluator."""
    from ..composer.expression.evaluator import evaluate
    decl, ceiling_values = copy.deepcopy(decl), copy.deepcopy(ceiling_values)      # R72: read by several EXISTING checks that do their own typing (so a deep copy, not the strict plain-data freeze): one detached snapshot of each
    class_compat_accepted = None if class_compat_accepted is None else tuple(copy.deepcopy(list(class_compat_accepted)))
    wire_declared, opcode_mapping = copy.deepcopy(wire_declared), copy.deepcopy(opcode_mapping)      # R76: detached snapshots; the SAME bytes object feeds decode, the manifest, the wire extraction and the digest
    prog, pdigest = Z.program_digest_of_bytes(program_bytes); m = Z.to_manifest(prog, meta)
    rep = Z.certify_candidate(m, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, program_bytes, opcode_mapping)
    return {"values": evaluate(m, series), "count_report": rep, "program_digest": pdigest, "labels": ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"), "wire_declaration": "NOT_SUPPLIED" if wire_declared is None else "VERIFIED_AGAINST_BYTES"}


def run_candidate_program_strict(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, opcode_mapping):
    """R77-M2 STRICT candidate certification/evaluation entry point. Nothing is optional: an absent (None) wire declaration or mapping refuses BEFORE any decode-dependent effect, and evaluation happens only after the Composer-internal checks, the independent wire-declaration check over the SAME bytes, and the compatibility gate all pass. The declaration is never generated from the bytes. A leaf-only graph refuses (retained [1..N] cardinality, source amendment required). `run_candidate_program` (the prototype route) is unchanged, reports `wire_declaration = NOT_SUPPLIED` when unsupplied, and is NOT this contract. Candidate only: unadopted, unqualified."""
    from ..composer.expression.evaluator import evaluate
    if type(program_bytes) is not bytes: _bad(type(program_bytes).__name__, "CAND_INPUT_NOT_BYTES")
    if wire_declared is None: _bad("wire_declared", "CAND_STRICT_WIRE_DECLARATION_REQUIRED")
    if opcode_mapping is None: _bad("opcode_mapping", "CAND_STRICT_MAPPING_REQUIRED")
    decl, ceiling_values, wire_declared, opcode_mapping = copy.deepcopy(decl), copy.deepcopy(ceiling_values), copy.deepcopy(wire_declared), copy.deepcopy(opcode_mapping)
    class_compat_accepted = None if class_compat_accepted is None else tuple(copy.deepcopy(list(class_compat_accepted)))
    prog, pdigest = Z.program_digest_of_bytes(program_bytes); m = Z.to_manifest(prog, meta)
    rep = Z.certify_candidate_strict(m, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, program_bytes, opcode_mapping)
    return {"values": evaluate(m, series), "count_report": rep, "program_digest": pdigest, "labels": ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"), "wire_declaration": "VERIFIED_AGAINST_BYTES", "certification_path": "STRICT_CANDIDATE_WIRE_DECLARATION"}


def run_candidate_program_bound(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, opcode_mapping, program_ref, operator_set_version, resolver):
    """R78 BOUND candidate path: the strict path plus SUPPLIED artifact binding (`artifact_binding`). The exact canonical bytes certified and evaluated must be the bytes the supplied resolver returns for the pinned typed REF (exact ref/version/hash), the declaration's PROGRAM_REF must name that REF, the resolver's resource-ceiling identity/values and operator-set version must equal the supplied ones, and the artifact must be current and unrevoked both at binding and again immediately before evaluation. Nothing is generated, defaulted or looked up elsewhere. The byte-derived opcode check and the Composer-internal name checks remain separate checks. Not governed numbering, not a hash rule, not class acceptance, not deployment; labels unchanged."""
    from ..composer.expression.evaluator import evaluate
    from . import artifact_binding as B
    if type(program_bytes) is not bytes: _bad(type(program_bytes).__name__, "CAND_INPUT_NOT_BYTES")
    if wire_declared is None: _bad("wire_declared", "CAND_STRICT_WIRE_DECLARATION_REQUIRED")
    if opcode_mapping is None: _bad("opcode_mapping", "CAND_STRICT_MAPPING_REQUIRED")
    decl, ceiling_values, wire_declared, opcode_mapping, series, meta = copy.deepcopy(decl), copy.deepcopy(ceiling_values), copy.deepcopy(wire_declared), copy.deepcopy(opcode_mapping), copy.deepcopy(series), copy.deepcopy(meta)          # R79: every caller-owned input is detached before any resolver runs
    class_compat_accepted = None if class_compat_accepted is None else tuple(copy.deepcopy(list(class_compat_accepted)))
    first = B.bind(resolver, program_ref, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl)
    prog, pdigest = Z.program_digest_of_bytes(program_bytes); m = Z.to_manifest(prog, meta)
    rep = Z.certify_candidate_strict(m, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, program_bytes, opcode_mapping)
    B.same_at_use(resolver, program_ref, first)
    return {"values": evaluate(m, series), "count_report": rep, "program_digest": pdigest, "labels": ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"), "wire_declaration": "VERIFIED_AGAINST_BYTES", "certification_path": "STRICT_CANDIDATE_BOUND_ARTIFACT",
            "artifact_binding": {"ref_type": program_ref.ref_type, "target_id": program_ref.target_id.hex(), "target_version": program_ref.target_version.hex(), "identity": first.identity.hex(), "hash_rule": "UNBOUND_SOURCE_VALUE", "operator_set_version": operator_set_version, "operator_set_to_mapping": "UNBOUND_SOURCE_VALUE"}}


def run_candidate_program_bound_typed(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, opcode_mapping, program_ref, operator_set_version, program_resolver, ceiling_pin, ceiling_resolver, expected_program_ref_type, expected_ceiling_ref_type):
    """R79 typed-resource BOUND candidate path: `run_candidate_program_bound` plus a SUPPLIED pinned RESOURCE_CEILING_REF with its own resolver and supplied role-type expectations (`artifact_binding.bind_typed`). Both artifacts are re-read immediately before evaluation and compared with the certified immutable snapshots. Reports the pins used. Hash rule and operator-set mapping stay UNBOUND_SOURCE_VALUE. Candidate; no governed id, registry, class acceptance or deployment."""
    from ..composer.expression.evaluator import evaluate
    from . import artifact_binding as B
    if type(program_bytes) is not bytes: _bad(type(program_bytes).__name__, "CAND_INPUT_NOT_BYTES")
    if wire_declared is None: _bad("wire_declared", "CAND_STRICT_WIRE_DECLARATION_REQUIRED")
    if opcode_mapping is None: _bad("opcode_mapping", "CAND_STRICT_MAPPING_REQUIRED")
    decl, ceiling_values, wire_declared, opcode_mapping, series, meta = copy.deepcopy(decl), copy.deepcopy(ceiling_values), copy.deepcopy(wire_declared), copy.deepcopy(opcode_mapping), copy.deepcopy(series), copy.deepcopy(meta)          # R79: every caller-owned input is detached before any resolver runs
    class_compat_accepted = None if class_compat_accepted is None else tuple(copy.deepcopy(list(class_compat_accepted)))
    psnap, csnap = B.bind_typed(program_resolver, program_ref, ceiling_resolver, ceiling_pin, expected_program_ref_type, expected_ceiling_ref_type, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl)
    prog, pdigest = Z.program_digest_of_bytes(program_bytes); m = Z.to_manifest(prog, meta)
    rep = Z.certify_candidate_strict(m, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, program_bytes, opcode_mapping)
    B.same_at_use_typed(program_resolver, program_ref, ceiling_resolver, ceiling_pin, psnap, csnap)
    return {"values": evaluate(m, series), "count_report": rep, "program_digest": pdigest, "labels": ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"), "wire_declaration": "VERIFIED_AGAINST_BYTES", "certification_path": "STRICT_CANDIDATE_BOUND_TYPED_RESOURCES", "approval_instant": "SEPARATE_READS_NOT_JOINT",
            "artifact_binding": {"program_pin": {"ref_type": program_ref.ref_type, "target_id": program_ref.target_id.hex(), "target_version": program_ref.target_version.hex(), "identity": psnap.identity.hex()}, "ceiling_pin": {"ref_type": ceiling_pin.ref_type, "target_id": ceiling_pin.target_id.hex(), "target_version": ceiling_pin.target_version.hex(), "identity": csnap.identity.hex()},
                                 "expected_ref_types": {"program": expected_program_ref_type, "ceiling": expected_ceiling_ref_type}, "operator_set_version": operator_set_version, "hash_rule": "UNBOUND_SOURCE_VALUE", "operator_set_to_mapping": "UNBOUND_SOURCE_VALUE"}}


def run_candidate_program_bound_joint(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, opcode_mapping, program_ref, operator_set_version, joint_resolver, ceiling_pin, expected_program_ref_type, expected_ceiling_ref_type):
    """R80 JOINT-SNAPSHOT bound candidate path (the D-INSTANT candidate criterion): program and resource-ceiling approvals are proved as of ONE defined decision immediately before evaluation, from a SUPPLIED joint source's single answer (`artifact_binding.JointResolved`: both artifacts, joint version, decision sequence). The answer is validated at binding and a fresh single answer is validated again immediately before evaluation and must be the certified one (same joint version, sequence not older, equal snapshots; currentness and revocation of BOTH from that one answer). Missing or stale proof is HELD; nothing evaluates after any refusal. The joint source's internal consistency is ITS claim (reported as CLAIMED_BY_SUPPLIED_JOINT_SOURCE_NOT_VERIFIED); atomicity across unrelated authorities is NOT claimed. The two-resolver `run_candidate_program_bound_typed` stays available and is labelled SEPARATE_READS_NOT_JOINT. Hash rule and operator-set mapping stay UNBOUND_SOURCE_VALUE. Candidate; no governed id, registry, class acceptance or deployment."""
    from ..composer.expression.evaluator import evaluate
    from . import artifact_binding as B
    if type(program_bytes) is not bytes: _bad(type(program_bytes).__name__, "CAND_INPUT_NOT_BYTES")
    if wire_declared is None: _bad("wire_declared", "CAND_STRICT_WIRE_DECLARATION_REQUIRED")
    if opcode_mapping is None: _bad("opcode_mapping", "CAND_STRICT_MAPPING_REQUIRED")
    decl, ceiling_values, wire_declared, opcode_mapping, series, meta = copy.deepcopy(decl), copy.deepcopy(ceiling_values), copy.deepcopy(wire_declared), copy.deepcopy(opcode_mapping), copy.deepcopy(series), copy.deepcopy(meta)
    class_compat_accepted = None if class_compat_accepted is None else tuple(copy.deepcopy(list(class_compat_accepted)))
    first = B.bind_joint(joint_resolver, program_ref, ceiling_pin, expected_program_ref_type, expected_ceiling_ref_type, program_bytes, ceiling_ref, ceiling_values, operator_set_version, decl)
    prog, pdigest = Z.program_digest_of_bytes(program_bytes); m = Z.to_manifest(prog, meta)
    rep = Z.certify_candidate_strict(m, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, program_bytes, opcode_mapping)
    last = B.same_at_use_joint(joint_resolver, program_ref, ceiling_pin, first)
    return {"values": evaluate(m, series), "count_report": rep, "program_digest": pdigest, "labels": ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"), "wire_declaration": "VERIFIED_AGAINST_BYTES", "certification_path": "STRICT_CANDIDATE_BOUND_JOINT_SNAPSHOT", "approval_instant": "ONE_JOINT_ANSWER_BEFORE_EVALUATION",
            "artifact_binding": {"as_of_pins": {"program": {"ref_type": program_ref.ref_type, "target_id": program_ref.target_id.hex(), "target_version": program_ref.target_version.hex(), "identity": last.psnap.identity.hex()},
                                                "ceiling": {"ref_type": ceiling_pin.ref_type, "target_id": ceiling_pin.target_id.hex(), "target_version": ceiling_pin.target_version.hex(), "identity": last.csnap.identity.hex()}},
                                 "joint_proof": {"joint_version": last.joint_version.hex(), "decision_seq_certified": first.decision_seq, "decision_seq_at_use": last.decision_seq, "consistency": "CLAIMED_BY_SUPPLIED_JOINT_SOURCE_NOT_VERIFIED", "atomicity_across_unrelated_authorities": "NOT_CLAIMED"},
                                 "expected_ref_types": {"program": expected_program_ref_type, "ceiling": expected_ceiling_ref_type}, "operator_set_version": operator_set_version, "hash_rule": "UNBOUND_SOURCE_VALUE", "operator_set_to_mapping": "UNBOUND_SOURCE_VALUE"}}
