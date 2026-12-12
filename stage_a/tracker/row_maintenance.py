"""R53 generic per-ROW L2 maintenance (Registry p203-212: L2 independently recomputes stored/materialized values from authoritative inputs; a REQUIRED L2 that is unavailable is UNKNOWN/NOT_HEALTHY and L1 never substitutes; the verifier path differs from the producer; FrozenParent p455-465: every registered feature resolves its inputs, predecessor, step and independent verification).

REUSES existing pieces only: the committed `PendingRowStore` rows (INPUT_REFS, predecessor, state schema/version), the ROW_ACCEPTED records, the independent `verify_row_step` through a SUPPLIED profile port (the same port the separated row handlers use), the Core `record_verification`, and the existing StoredBinding maintenance scope (`run_stored_value_pass` dispatches here; a RowBinding may carry the feature-version `StoredBinding` and the two results are combined WORST-OF in ONE Core record, because the Core holds one health slot per subject and a later PASS must not mask an earlier FAIL).

Per stored row of the feature: re-read the row (bytes re-hashed, independent hash recomputed), its predecessor, its inputs; re-run the independent verifier; the re-derived result hash must equal the evidence hash the ACCEPTED record carries. PASS => VERIFIED. Verifier FAIL / unreadable or corrupt stored row / predecessor / differing evidence => FAIL. Inputs not re-readable, profile ports or schema/invariant identity unbound => UNAVAILABLE (never PASS, never the L1 result). A stored row with no ROW_ACCEPTED record is PENDING (listed, not part of the accepted set); zero accepted rows is UNAVAILABLE, not a completed search.
The original accepted records are untouched: this pass only RECORDS current trust in the Core. Not appointed: no real profile, input codec, hash rule, source, currentness, cadence or calendar is defined here; a SUPPLIED profile is the instance, and an absent/incomplete one is HELD. Candidate/SIM; clears no gate or hold."""
import json
from dataclasses import dataclass
from typing import Any, Optional
from ..errors import Refusal, IntegrityFailure
from ..storage.byte_primitives import canonical_bytes, domain_hash
from ..schema import independent as X
from . import row_acceptance as RA
from .materialization import row_store as RS
from .verification.row_step_verifier import verify_row_step, SCOPE_ROW_STEP
from .verification.verification_result import PASS, FAIL
VERIFIER_ID = "tracker.row_maintenance.verify_stored_rows"
NEED = ("tables", "schema", "schema_registry", "reference_step", "decode", "encode", "resolve_inputs", "input_symbols")

@dataclass(frozen=True)
class RowBinding:
    journals: Any; rows: Any; store: Any; feature_key: Any; profile: Optional[dict]; segments: Any = None; published_feature_ids: Any = None      # published_feature_ids: () -> the byte feature_ids of the rows THIS feature's publication path actually published (source-bound identity link for typed rows); # segments: the feature-version StoredBinding, if the feature also has one
    @property
    def journal(self): return self.journals

def _profile_ok(p): return isinstance(p, dict) and all(k in p and p[k] is not None for k in NEED)
def _attribute(store):
    """(hash -> fields) for every stored row sidecar that parses; `bad` = hashes whose sidecar exists but cannot be parsed."""
    ok, bad = {}, []
    for k in sorted(store.list_prefix("pending-row-fields/")):
        h = k.rsplit("/", 1)[-1]; got = store.get("pending-row-fields/" + h)
        if got is None: continue
        try: ok[h] = RS._from_json(got[0])
        except Exception: bad.append(h)
    return ok, bad
def _pinned(journals, ns):
    """One coherent read of a row namespace: head, records up to it, head again. Returns (head, records) or None when the basis moved or is unreadable (fail-closed; the pass can be re-run)."""
    for _ in range(2):
        try:
            j = journals.journal(ns); h1 = j.head(); recs = j.read_from(1) if h1.seq else []; h2 = j.head()
        except (Refusal, IntegrityFailure, KeyError, ValueError, TypeError): return None
        if h1 == h2 and (not recs or (recs[-1].seq == h1.seq and recs[-1].record_hash == h1.hash)): return h1, recs
    return None
def _expected(journals, store):
    """The REQUIRED accepted row population, derived from the owning ROW_ACCEPTED journals themselves (never from what happens to be stored): {row_hash: (namespace, body)} plus the pinned heads, or (None, reason)."""
    heads, exp = {}, {}
    for k in sorted(store.list_prefix("head/rowtx/")):
        ns = k[len("head/"):]; p = _pinned(journals, ns)
        if p is None: return None, "ROW_ACCEPTED_JOURNAL_BASIS_NOT_COHERENT_HELD"
        heads[ns] = p[0]
        for r in p[1]:
            if r.kind != RA.KIND: return None, "ROW_NAMESPACE_FOREIGN_KIND"
            try: body = json.loads(r.body_json)
            except ValueError: return None, "ROW_ACCEPTED_RECORD_UNPARSEABLE"
            if not (isinstance(body, dict) and body.get("version") == RA.VERSION_TAG and isinstance(body.get("row_content_hash"), str)): return None, "ROW_ACCEPTED_RECORD_MALFORMED"
            exp[body["row_content_hash"]] = (ns, body)
    return (heads, exp), ""
def _fid(ns): return ns.split("/")[1] if ns.count("/") >= 4 else None
def verify_stored_rows(b: RowBinding) -> dict:
    base = {"stream_verified": False, "provider_vintage_clock_proof": "HELD", "l1_fallback": False, "stored_values_compared": False, "route": "ROWS"}
    fk = b.feature_key
    def non(overall, reason, rows=None, l1="PASS"): return dict(base, overall=overall, reason=reason, l1=l1, l2=overall if overall in ("FAIL", "UNAVAILABLE") else "PASS", health_effect="NOT_HEALTHY", rows=rows or {})
    if not _profile_ok(b.profile): return non("UNAVAILABLE", "ROW_PROFILE_HELD")
    from . import accepted_manifest as AM
    try: mh = AM.read_accepted_manifest(b.journals.journal(fk.namespace()), b.store, fk).manifest_hash
    except (Refusal, IntegrityFailure, KeyError, ValueError, TypeError): return non("UNAVAILABLE", "ACCEPTED_MANIFEST_UNAVAILABLE", l1="FAIL")
    got, why = _expected(b.journals, b.store)
    if got is None: return non("UNAVAILABLE", why)
    heads, exp = got; fields, bad = _attribute(b.store); out, p = {}, b.profile; evid = {}
    rel = getattr(p.get("typed_manifest_check"), "relation", None); typed_hex = typed_m = None; typed_why = None          # R55: the SOURCE-BOUND expression -> persisted typed manifest relation (supplied mapping port + persisted, re-verified typed manifest) used ONLY for attribution; never a guessed equality or a caller boolean
    if rel is not None:
        try: typed_hex, typed_m = rel(mh)
        except Refusal as e: typed_why = e.code
        except (IntegrityFailure, KeyError, ValueError, TypeError) as e: typed_why = type(e).__name__
        if typed_hex is not None and typed_m.feature_version != fk.feature_version: typed_hex, typed_why = None, "TYPED_MANIFEST_FEATURE_VERSION_NOT_THE_FEATURES"
        if typed_hex is not None:                                                              # exact identity: the typed manifest's feature_id must be one this feature's OWN publication path published rows under; a valid typed manifest of ANOTHER genuine feature never witnesses this feature
            try: pub = None if b.published_feature_ids is None else set(b.published_feature_ids())
            except Exception: pub = None
            if not pub or typed_m.feature_id.hex() not in {x.hex() if isinstance(x, (bytes, bytearray)) else str(x) for x in pub}: typed_hex, typed_why = None, "TYPED_MANIFEST_FEATURE_IDENTITY_NOT_PUBLISHED_BY_THIS_FEATURE"
    mine = {h for h, r in fields.items() if r.feature_version == fk.feature_version and (r.quant_manifest_hash.hex() == mh or (typed_hex is not None and r.quant_manifest_hash.hex() == typed_hex and r.feature_id == typed_m.feature_id))}
    try: pubset = None if b.published_feature_ids is None else {bytes(x) for x in b.published_feature_ids()}
    except Exception: pubset = None
    if typed_hex is not None:                                                                  # REQUIRED population: EVERY accepted row of this feature (feature_id published by this feature's path, this feature version), across ALL its materialization versions, must satisfy the governing binding; none is silently discarded
        for h, r in fields.items():
            if h not in mine and h in exp and r.feature_version == fk.feature_version and r.feature_id == typed_m.feature_id: out[h] = ("FAIL", "ACCEPTED_ROW_OF_THIS_FEATURE_NOT_UNDER_THE_GOVERNING_TYPED_BINDING")
    elif typed_why is not None:                                                                # the typed port is supplied but the relation is unavailable: only rows PROVABLY of this feature (feature_id published by its own path) are failed here; others are not this feature's evidence
        for h, r in fields.items():
            if h in mine or h not in exp or r.feature_version != fk.feature_version: continue
            if pubset and r.feature_id in pubset: out[h] = ("FAIL", "TYPED_MANIFEST_RELATION_UNAVAILABLE:" + typed_why)
            elif not pubset: out[h] = ("UNAVAILABLE", "TYPED_MANIFEST_RELATION_UNAVAILABLE_ROW_ATTRIBUTION_UNPROVEN:" + typed_why)
    expf = getattr(p.get("typed_manifest_check"), "expression_of", None)
    if typed_hex is not None and expf is not None:                                              # re-verification is bound to the SAME requested accepted expression identity as attribution
        for h in sorted(mine):
            try: ok = expf(fields[h]) == mh or fields[h].quant_manifest_hash.hex() == mh
            except Exception: ok = False
            if not ok: out[h] = ("FAIL", "TYPED_ROW_EXPRESSION_NOT_THE_REQUESTED_ACCEPTED_MANIFEST")
    my_fids = {_fid(RA.row_namespace(fields[h])) for h in mine}; unattributable = []
    todo = {}                                                                                  # hashes this feature must account for
    for h in mine: todo[h] = "STORED"
    for h, (ns, body) in exp.items():
        if h in mine: continue
        if h in fields: continue                                                               # a readable sidecar of ANOTHER feature/version: not ours
        if my_fids and _fid(ns) not in my_fids: continue                                       # a different feature_id: provably not this feature's
        if my_fids: todo[h] = "SIDECAR_ABSENT_OR_UNREADABLE"                                   # same feature_id, expected accepted row with no usable sidecar: cannot be excluded
        else: unattributable.append(h)                                                         # no attributed row at all: no basis to attribute or to exclude
    for h in sorted(todo):
        if h in out and out[h][0] == "FAIL": continue                                          # already refused by the identity binding
        acc = exp.get(h, (None, None))[1]
        if acc is None: out[h] = ("PENDING", "NO_ROW_ACCEPTED_RECORD"); continue
        if todo[h] != "STORED": out[h] = ("FAIL", "ACCEPTED_ROW_" + todo[h]); continue
        try:
            rows = b.rows; stored = rows.load(h); pred = None if stored.predecessor_row_hash is None else rows.load(stored.predecessor_row_hash.hex())
        except (IntegrityFailure, Refusal, KeyError, ValueError, TypeError) as e: out[h] = ("FAIL", "STORED_ROW_OR_PREDECESSOR_UNREADABLE:" + getattr(e, "code", type(e).__name__)); continue
        try:
            res = verify_row_step(row=stored, predecessor=pred, schema=p["schema"], reference_step=p["reference_step"], decode=p["decode"], encode=p["encode"], resolve_inputs=p["resolve_inputs"], input_symbols=p["input_symbols"],
                                  recompute_row_hash=lambda r: X.row_hash(RS.independent_dict(p["tables"], r), p["tables"].enums).hex(), expect_row_hash=h, schema_registry=p["schema_registry"], invariant_resolver=p.get("invariant_resolver"), typed_manifest_check=p.get("typed_manifest_check"), typed_certification=p.get("typed_certification"), typed_projection=p.get("typed_projection"))
        except Exception as e: out[h] = ("UNAVAILABLE", "ROW_VERIFIER_PORT_ERROR:" + type(e).__name__); continue
        if res.scope != SCOPE_ROW_STEP: out[h] = ("FAIL", "VERIFIER_SCOPE"); continue
        if res.status == FAIL: out[h] = ("FAIL", "ROW_REVERIFICATION_FAIL:" + ",".join(res.reasons)); continue
        if res.status != PASS: out[h] = ("UNAVAILABLE", "ROW_REVERIFICATION_" + res.status + ":" + ",".join(res.reasons)); continue
        ev = acc.get("verification_evidence_ref"); ok = isinstance(ev, list) and len(ev) == 4 and ev[3] == res.result_hash
        evid[h[:16]] = res.result_hash
        out[h] = ("VERIFIED", "") if ok else ("FAIL", "ROW_REVERIFICATION_DIFFERS_FROM_ACCEPTED_EVIDENCE")
    for ns, h0 in heads.items():                                                               # the read basis must not have moved while verifying
        try: now_head = b.journals.journal(ns).head()
        except (Refusal, IntegrityFailure, KeyError, ValueError, TypeError): return non("UNAVAILABLE", "ROW_ACCEPTED_JOURNAL_BASIS_NOT_COHERENT_HELD", {h[:16]: v for h, v in out.items()})
        if now_head != h0: return non("UNAVAILABLE", "ROW_ACCEPTED_JOURNAL_ADVANCED_DURING_READ_HELD", {h[:16]: v for h, v in out.items()})
    counted = {h: v for h, v in out.items() if v[0] != "PENDING"}; st = [v[0] for v in counted.values()]
    if "FAIL" in st: overall, reason = "FAIL", "ROW_FAIL"
    elif "UNAVAILABLE" in st: overall, reason = "UNAVAILABLE", "ROW_UNAVAILABLE"
    elif unattributable: overall, reason = "UNAVAILABLE", "ROW_ACCEPTED_NAMESPACE_UNATTRIBUTABLE_HELD"
    elif not counted: overall, reason = "UNAVAILABLE", "ACCEPTED_ROWS_ABSENT"
    else: overall, reason = "VERIFIED_ROWS_EQUAL_RECOMPUTED", ""
    good = overall.startswith("VERIFIED")
    return dict(base, overall=overall, reason=reason, l1="PASS", l2="PASS" if good else overall, stored_values_compared=good, health_effect="NONE_ASSERTED" if good else "NOT_HEALTHY", rows={h[:16]: v for h, v in sorted(out.items())}, unattributable=[h[:16] for h in unattributable], pinned_heads={ns: (h.seq, h.hash) for ns, h in heads.items()}, evidence=evid)
_RANK = {"PASS": 0, "UNAVAILABLE": 1, "FAIL": 2}
def verify_feature(b: RowBinding, core=None) -> dict:
    """Rows, and (when the feature also carries a feature-version StoredBinding) its segments; the WORST of the two is the single L2 outcome (FAIL > UNAVAILABLE > PASS). L1 stays the as-found binding (FAIL if either L1 FAIL)."""
    from . import stored_values as SV
    r = verify_stored_rows(b)
    if b.segments is None: return r
    s = SV.verify_all_stored_segments(journal=b.segments.journal, store=b.segments.store, feature_key=b.segments.feature_key, fetch=b.segments.fetch, series_hash=b.segments.series_hash, anchor=(core.known_scope_keys(b.segments.feature_key.key()) if core is not None else frozenset()))
    if core is not None: SV._observe_scope(core, b.segments.feature_key, s)
    worst = r if _RANK[r["l2"]] >= _RANK[s["l2"]] else s
    return dict(r, overall=worst["overall"], reason=("ROWS:%s|SEGMENTS:%s" % (r["overall"], s["overall"])) if worst["l2"] != "PASS" else "", l1="FAIL" if "FAIL" in (r["l1"], s["l1"]) else "PASS", l2=worst["l2"],
                health_effect="NONE_ASSERTED" if worst["l2"] == "PASS" else "NOT_HEALTHY", stored_values_compared=r["stored_values_compared"] and s["stored_values_compared"], segments_overall=s["overall"], segments=s.get("segments", {}))
def record_row_maintenance(core, b: RowBinding, *, now, max_age, token=None) -> dict:
    from . import stored_values as SV
    SV._require_same_class(core, b.journals, b.store)
    if token is None: token = SV._block_during_evaluation(core, b.feature_key.key())          # R57 amendment 7: durable request BEFORE any read; only the LATEST evaluation may promote
    core.require_coverage(b.feature_key.key(), "ROWS")          # R57 amendment 8: the subject REQUIRES its rows from now on (durable, grow-only)
    if b.segments is not None: core.require_coverage(b.feature_key.key(), "SEGMENTS")
    r = verify_feature(b, core)
    digest = domain_hash("SALIX_ROW_L2_V1", canonical_bytes({k: r[k] for k in ("overall", "reason", "l1", "l2", "stored_values_compared", "rows")}))
    core.record_verification(b.feature_key.key(), b.feature_key.feature_version, "REQUIRED", r["l2"], r["l1"], now, max_age, VERIFIER_ID, digest, token=token, covers=("ROWS", "SEGMENTS") if b.segments is not None else ("ROWS",))
    return dict(r, result_digest=digest)
