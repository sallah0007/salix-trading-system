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
    journals: Any; rows: Any; store: Any; feature_key: Any; profile: Optional[dict]; segments: Any = None; published_feature_ids: Any = None; published_origins: Any = None      # published_feature_ids: () -> the byte feature_ids of the rows THIS feature's publication path actually published (source-bound identity link for typed rows); # segments: the feature-version StoredBinding, if the feature also has one
    @property
    def journal(self): return self.journals

def _profile_ok(p): return isinstance(p, dict) and all(k in p and p[k] is not None for k in NEED)
def _attribute(b, exp):
    """(hash -> AUTHENTICATED row) for every stored row sidecar, and `bad` = hashes whose sidecar exists but is NOT authentic. R57 amendment 9: a sidecar claim (version, feature identity, manifest hash) is relied on ONLY after `PendingRowStore.load` re-verified it: the stored row bytes hash to the key, the field document re-encodes to exactly those bytes, the independent row hash agrees, and (for an accepted row) the row's own journal namespace equals the namespace its ROW_ACCEPTED record sits in. Anything else is unauthenticated: it never excludes a row and never attributes one."""
    ok, bad = {}, []
    for k in sorted(b.store.list_prefix("pending-row-fields/")):
        h = k.rsplit("/", 1)[-1]
        try: got = b.store.get("pending-row-fields/" + h)
        except Exception: bad.append(h); continue
        if got is None: continue
        try:
            row = b.rows.load(h)
            if h in exp and RA.row_namespace(row) != exp[h][0]: bad.append(h); continue
            ok[h] = row
        except Exception: bad.append(h)
    return ok, bad
def binding_defect(b, subject=None, core=None):
    """R57 amendment 9: the nested identity of a RowBinding (and of a StoredBinding) is validated BEFORE any read, effect or promotion. A segments binding for another subject or version, another store or another journal is a defect, never evidence for THIS subject. Returns a refusal code or None."""
    fk = getattr(b, "feature_key", None)
    if fk is None: return "BINDING_FEATURE_KEY_MISSING"
    if subject is not None and fk.key() != subject: return "BINDING_SUBJECT_MISMATCH"
    def jns(j): return getattr(j, "namespace", None) or getattr(j, "_ns", None)
    from . import stored_values as SV
    od = owner_defect(core, fk.key(), getattr(b, "store", None) if not isinstance(b, RowBinding) else b.store)
    if od: return od
    if isinstance(b, RowBinding):
        rs = getattr(b.rows, "_s", None) if b.rows is not None else None
        if b.rows is not None and rs is not b.store: return "BINDING_ROW_READER_FOREIGN_STORE"          # R57 amendment 10: the sidecar AUTHENTICATOR must read the very store the rows are attributed from; a clean reader over another store (even with identical hashes and namespace) would authenticate bytes this store does not hold
        fj = getattr(b.journals, "journal", None)
        if fj is not None:
            try:
                if getattr(fj(fk.namespace()), "_s", b.store) is not b.store: return "BINDING_ROW_JOURNALS_FOREIGN_STORE"
            except Exception: return "BINDING_ROW_JOURNALS_UNREADABLE"
    s = getattr(b, "segments", None) if isinstance(b, RowBinding) else b
    if s is None: return None
    if not isinstance(s, SV.StoredBinding): return "BINDING_SEGMENTS_NOT_A_STORED_BINDING"
    if s.feature_key.key() != fk.key(): return "BINDING_SEGMENTS_FOR_ANOTHER_SUBJECT"
    if s.store is not b.store and isinstance(b, RowBinding): return "BINDING_SEGMENTS_FOREIGN_STORE"
    if jns(s.journal) != fk.namespace(): return "BINDING_SEGMENTS_FOREIGN_JOURNAL"
    cd = SV.coherence_defect(s.journal, s.store, fk)          # R57 amendment 13: the segments journal is over the SAME keyspace as the segments store
    if cd: return "BINDING_SEGMENTS_" + cd
    if isinstance(b, RowBinding) and getattr(b.journals, "journal", None) is not None:
        try:
            if jns(b.journals.journal(fk.namespace())) != fk.namespace(): return "BINDING_ROW_JOURNALS_FOREIGN"
        except Exception: return "BINDING_ROW_JOURNALS_UNREADABLE"
    return None
def _pinned(journals, ns, store=None):
    """One coherent read of a row namespace: head, records up to it, head again. Returns (head, records) or None when the basis moved or is unreadable (fail-closed; the pass can be re-run)."""
    for _ in range(2):
        try:
            j = journals.journal(ns)
            if store is not None and getattr(j, "_s", store) is not store: return None          # R57 amendment 10: a row journal over a DIFFERENT store than the one attributed from is unprovable (hold), whatever namespace or hashes it shows
            h1 = j.head(); recs = j.read_from(1) if h1.seq else []; h2 = j.head()
        except (Refusal, IntegrityFailure, KeyError, ValueError, TypeError): return None
        if h1 == h2 and (not recs or (recs[-1].seq == h1.seq and recs[-1].record_hash == h1.hash)): return h1, recs
    return None
class _Exp(dict):
    """{row_hash: (namespace, body)} plus `.meta` {row_hash: (journal seq, record hash)} of the owning ACCEPTED record."""
    meta = None
def _expected(journals, store):
    """The REQUIRED accepted row population, derived from the owning ROW_ACCEPTED journals themselves (never from what happens to be stored): {row_hash: (namespace, body)} plus the pinned heads, or (None, reason)."""
    heads, exp = {}, _Exp(); exp.meta = {}
    for k in sorted(store.list_prefix("head/rowtx/")):
        ns = k[len("head/"):]; p = _pinned(journals, ns, store)
        if p is None: return None, "ROW_ACCEPTED_JOURNAL_BASIS_NOT_COHERENT_HELD"
        heads[ns] = p[0]
        for r in p[1]:
            if r.kind != RA.KIND: return None, "ROW_NAMESPACE_FOREIGN_KIND"
            try: body = json.loads(r.body_json)
            except ValueError: return None, "ROW_ACCEPTED_RECORD_UNPARSEABLE"
            if not (isinstance(body, dict) and body.get("version") == RA.VERSION_TAG and isinstance(body.get("row_content_hash"), str)): return None, "ROW_ACCEPTED_RECORD_MALFORMED"
            exp[body["row_content_hash"]] = (ns, body); exp.meta[body["row_content_hash"]] = (r.seq, r.record_hash)
    return (heads, exp), ""
def origin_defects(journals, store, origins):
    """R57 amendment 11: every PUBLISHED row origin ({row_content_hash, row_accepted_seq, row_accepted_hash}) must equal the OWNING row journal's ACCEPTED record for that row. Returns (defects: {row_hash: code}, reason). reason != "" means the owning population could not be proven (hold)."""
    got, why = _expected(journals, store)
    if got is None: return {}, why
    exp = got[1]; bad = {}
    for o in origins:
        h = o.get("row_content_hash")
        if h not in exp: bad[h] = "PUBLISHED_ROW_NOT_ACCEPTED_BY_THE_OWNING_JOURNAL"
        elif exp.meta.get(h) != (o.get("row_accepted_seq"), o.get("row_accepted_hash")): bad[h] = "PUBLISHED_ROW_ORIGIN_DIFFERS_FROM_THE_OWNING_ACCEPTANCE"
    return bad, ""
def owner_defect(core, subject, store):
    """R57 amendment 11: the Core's durable OWNER nonce (if the subject has one) must equal the nonce the feature store carries. None = no anchor noted (a legacy/standalone subject: nothing to compare), else a code. An unreadable or missing store nonce is unverifiable provenance and refuses."""
    if core is None: return None
    try: n = core.owner(subject)
    except Exception: return "BINDING_OWNER_UNVERIFIABLE"
    if n is None: return None
    try: g = store.get(OWNER_KEY)
    except Exception: return "BINDING_OWNER_UNVERIFIABLE"
    if g is None: return "BINDING_OWNER_UNVERIFIABLE"
    return None if g[0].decode("ascii", "replace") == n else "BINDING_STORE_NOT_THE_OWNER"
OWNER_KEY = "tracker-owner/nonce"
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
    heads, exp = got; fields, bad = _attribute(b, exp); badset = set(bad); out, p = {}, b.profile; evid = {}
    try: pubo = [] if b.published_origins is None else list(b.published_origins())
    except Exception: return non("UNAVAILABLE", "PUBLISHED_ROW_ORIGINS_UNREADABLE_HELD")
    for o in pubo:          # R57 amendment 11: a row the publication path ALREADY published must be accepted by THIS feature's owning row journal with the very record the publication cites; a published row is never skipped as 'pending'
        h = o.get("row_content_hash")
        if not isinstance(h, str) or h not in exp: out[h if isinstance(h, str) else "?"] = ("FAIL", "PUBLISHED_ROW_NOT_ACCEPTED_BY_THE_OWNING_JOURNAL")
        elif exp.meta.get(h) != (o.get("row_accepted_seq"), o.get("row_accepted_hash")): out[h] = ("FAIL", "PUBLISHED_ROW_ORIGIN_DIFFERS_FROM_THE_OWNING_ACCEPTANCE")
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
    pubhex = None if not pubset else {bytes(x).hex() for x in pubset}
    for h, (ns, body) in exp.items():
        if h in mine: continue
        if h in fields: continue                                                               # an AUTHENTICATED sidecar of ANOTHER feature/version: not ours
        nf = _fid(ns)                                                                          # the feature id of the OWNING JOURNAL namespace (not a sidecar claim)
        if (my_fids and nf not in my_fids) or (not my_fids and pubhex and nf not in pubhex): continue          # provably another feature (by the journal namespace and this feature's own published identities): never poisoned by an unauthenticated sidecar
        if my_fids: todo[h] = "SIDECAR_NOT_AUTHENTIC" if h in badset else "SIDECAR_ABSENT_OR_UNREADABLE"          # this feature has authenticated rows under this identity: an accepted row with no AUTHENTIC sidecar cannot be excluded (R57 amendment 10: the reason says whether a sidecar EXISTED and failed authentication or was absent)
        else: unattributable.append(h)                                                         # nothing authenticated attributes it (even when this feature's path published under that id): HELD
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
                                  recompute_row_hash=lambda r: X.row_hash(RS.independent_dict(p["tables"], r), p["tables"].enums).hex(), expect_row_hash=h, schema_registry=p["schema_registry"], invariant_resolver=p.get("invariant_resolver"), typed_manifest_check=p.get("typed_manifest_check"), typed_certification=p.get("typed_certification"), typed_projection=p.get("typed_projection"), requested_expression=(mh if typed_hex is not None else None))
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
def population_basis(b: RowBinding):
    """R57 amendment 9: ONE comparable snapshot of the REQUIRED population a combined evaluation answers for: every row namespace head and accepted row hash, the feature ids this feature's publication path published, and (when segments are bound) the accepted stored-segment key set (listing UNION ledger). None = unprovable (fail closed). It is read before and after an evaluation; a difference means the verdict answers for a different population than the one that exists at completion."""
    try: got, why = _expected(b.journals, b.store)
    except Exception: return None          # unreadable journals/store: unprovable, never a basis
    if got is None: return None
    heads, exp = got
    try: pub = None if b.published_feature_ids is None else tuple(sorted(bytes(x).hex() for x in b.published_feature_ids()))
    except Exception: return None
    seg = None
    if b.segments is not None:
        from . import stored_values as SV, source_inputs as SI
        from .stored_scope import read_ledger
        try:
            found = SI._as_found_full(b.segments.journal, b.segments.store, b.segments.feature_key)
            if found[0] is None: return None
            mh = found[4]["materialization_hash"]; led, _e = read_ledger(b.segments.store, mh)
            if led is None: return None
            seg = (mh, tuple(sorted(set(b.segments.store.list_prefix("%s%s/" % (SV.STORED_PREFIX, mh))) | led)))
        except Exception: return None
    try: po = () if b.published_origins is None else tuple(sorted((str(o.get('row_content_hash')), o.get('row_accepted_seq'), str(o.get('row_accepted_hash'))) for o in b.published_origins()))
    except Exception: return None
    return (tuple(sorted((ns, h.seq, h.hash) for ns, h in heads.items())), tuple(sorted(exp)), pub, seg, po)
def verify_feature(b: RowBinding, core=None) -> dict:
    """Rows, and (when the feature also carries a feature-version StoredBinding) its segments; the WORST of the two is the single L2 outcome (FAIL > UNAVAILABLE > PASS). L1 stays the as-found binding (FAIL if either L1 FAIL). R57 amendment 9: the nested binding is validated first, and the REQUIRED population (rows, publication identities, segment keys) must be the SAME at the start and at the end of the whole combined evaluation, or the verdict is HELD."""
    from . import stored_values as SV
    why = binding_defect(b, None, core)
    if why is not None: return dict(_HELD_BASE, overall="UNAVAILABLE", reason=why, l1="PASS", l2="UNAVAILABLE", health_effect="NOT_HEALTHY", rows={})
    p0 = population_basis(b)
    r = verify_stored_rows(b)
    if b.segments is None: s = None
    else:
        s = SV.verify_all_stored_segments(journal=b.segments.journal, store=b.segments.store, feature_key=b.segments.feature_key, fetch=b.segments.fetch, series_hash=b.segments.series_hash, anchor=(core.known_scope_keys(b.segments.feature_key.key()) if core is not None else frozenset()))
        if core is not None: SV._observe_scope(core, b.segments.feature_key, s)
    p1 = population_basis(b)
    if p0 is None or p1 is None or p0 != p1:
        if r["l2"] == "FAIL" or (s is not None and s["l2"] == "FAIL"): pass          # a recorded FAIL is never softened by a moving population
        else: return dict(r, overall="UNAVAILABLE", reason="COVERAGE_POPULATION_CHANGED_DURING_EVALUATION" if p0 is not None and p1 is not None else "COVERAGE_POPULATION_UNPROVABLE", l2="UNAVAILABLE", health_effect="NOT_HEALTHY", stored_values_compared=False, segments_overall=None if s is None else s["overall"], segments={} if s is None else s.get("segments", {}))
    if s is None: return r
    worst = r if _RANK[r["l2"]] >= _RANK[s["l2"]] else s
    return dict(r, overall=worst["overall"], reason=("ROWS:%s|SEGMENTS:%s" % (r["overall"], s["overall"])) if worst["l2"] != "PASS" else "", l1="FAIL" if "FAIL" in (r["l1"], s["l1"]) else "PASS", l2=worst["l2"],
                health_effect="NONE_ASSERTED" if worst["l2"] == "PASS" else "NOT_HEALTHY", stored_values_compared=r["stored_values_compared"] and s["stored_values_compared"], segments_overall=s["overall"], segments=s.get("segments", {}))
_HELD_BASE = {"stream_verified": False, "provider_vintage_clock_proof": "HELD", "l1_fallback": False, "stored_values_compared": False, "route": "ROWS"}
def _segment_scope_known(core, b):
    """R57 amendment 9: True when the ACCEPTED/PERSISTED basis of this subject already has stored segments (the store lists or records one, or the Core ever saw a key), None when that cannot be read. Derived from what exists, never from which route registered first."""
    from . import source_inputs as SI
    from .stored_scope import scope_known
    if core.known_scope_keys(b.feature_key.key()): return True
    try:
        found = SI._as_found_full(b.journals.journal(b.feature_key.namespace()), b.store, b.feature_key)
        if found[0] is None: return None
        return scope_known(b.store, found[4]["materialization_hash"])
    except Exception: return None
def record_row_maintenance(core, b: RowBinding, *, now, max_age, token=None) -> dict:
    from . import stored_values as SV
    why = binding_defect(b, None, core)
    if why is not None: raise Refusal(why, code=why)          # R57 amendment 9: validated BEFORE any request, read or Core effect
    SV._require_same_class(core, b.journals, b.store)
    if token is None: token = SV._block_during_evaluation(core, b.feature_key.key())          # R57 amendment 7: durable request BEFORE any read; only the LATEST evaluation may promote
    core.require_coverage(b.feature_key.key(), "ROWS")          # R57 amendment 8: the subject REQUIRES its rows from now on (durable, grow-only)
    seg = _segment_scope_known(core, b)
    if b.segments is not None or seg is not False: core.require_coverage(b.feature_key.key(), "SEGMENTS")          # R57 amendment 9: known (or unreadable) stored segments are a REQUIREMENT whatever route registered first
    if b.segments is None and seg is not False: raise Refusal(b.feature_key.key(), code="COVERAGE_NARROWER_THAN_REQUIRED")          # a rows-only registration cannot complete a subject whose accepted basis has stored segments (it stays UNKNOWN under its own request)
    r = verify_feature(b, core)
    digest = domain_hash("SALIX_ROW_L2_V1", canonical_bytes({k: r[k] for k in ("overall", "reason", "l1", "l2", "stored_values_compared", "rows")}))
    core.record_verification(b.feature_key.key(), b.feature_key.feature_version, "REQUIRED", r["l2"], r["l1"], now, max_age, VERIFIER_ID, digest, token=token, covers=("ROWS", "SEGMENTS") if b.segments is not None else ("ROWS",))
    return dict(r, result_digest=digest)
