"""R37: persisted materialized VALUE series and the L2 maintenance verification that COMPARES THEM (Registry 203-212: L2 independently recomputes the authoritative inputs AND compares the STORED materialized values (206); a required L2 that is UNAVAILABLE is UNKNOWN / NOT_HEALTHY with no L1 fallback (208-210); the path is independent (211-212)).
`persist_stored_values` writes the PRODUCER's values (the Tracker's own incremental evaluator, `materialization.stateful_materializer.IncrementalEvaluator`) bound to the ACCEPTED materialization record; `verify_stored_values` recomputes the series with the verifier's OWN reference evaluator (`source_inputs.verify_source_values`) and compares the STORED bit patterns
to it. Producer and verifier are two implementations; neither reads the other's output to produce its own.
CANDIDATE LAYOUT, NOT source-defined: the object key (`candidate/stored-values/<materialization_hash>.json`) and the record shape are this module's own; no E-09 normative key exists for stored values. The series hash encoding is the CALLER's `series_hash` (no source defines it). `stream_verified` is ALWAYS False and provider/vintage/as-of-clock proof is HELD (a stored series equal to its recomputation is not provider evidence).
`record_stored_value_maintenance` records the typed outcome into the Core as CALLER_ASSERTED evidence (never COMPOSED: the Core mints that label only for the materialization verifier run) with L1 unchanged by this check (L1 = the as-found binding) and L2 PASS / FAIL / UNAVAILABLE; there is no daemon, cadence or appointed L2."""
import json, re
from ..errors import Refusal, IntegrityFailure
from ..storage.byte_primitives import canonical_bytes, domain_hash
from .materialization.stateful_materializer import IncrementalEvaluator, _bits
from .reverification import accepted_as_found, strict_load
from .stored_scope import STORED_PREFIX
from . import source_inputs as SI
from ..storage.authority_class import authority_class_of, SIMULATION, QUALIFIED
VERIFIER_ID = "tracker.stored_values.verify_stored_values"
def segment_id(bindings) -> str:
    """R38 L2 SCOPE: the stored series is scoped to ONE source segment/window = the exact bound input set (ref + content hash per named input). LABELLED CANDIDATE encoding (no D13 bytes): a later legitimate segment has different bound hashes, hence a different id and its own write-once record under the same accepted materialization."""
    if not _check_bindings(bindings): raise Refusal("bindings", code="STORED_VALUES_INPUTS_INVALID")
    return domain_hash("SALIX_STORED_VALUE_SEGMENT_CANDIDATE_V1", canonical_bytes({n: {"ref": bindings[n]["ref"], "hash": bindings[n]["hash"]} for n in sorted(bindings)}))
def stored_values_key(materialization_hash, seg): return "%s%s/%s.json" % (STORED_PREFIX, materialization_hash, seg)
def _check_bindings(b):
    return type(b) is dict and bool(b) and all(type(n) is str and SI._shape_ok(v) for n, v in b.items())
def coherence_defect(journal, store, feature_key):
    """R57 amendment 13: the ACCEPTED journal must be the feature's OWN journal (its namespace) over the SAME keyspace as the store the stored segments live in. A clean journal of another store with identical content (same materialization hash) is not the owner's acceptance, and verifying the owner's segments against it would record for the owner. Returns a code or None. A reopened or alternate handle of the same backing store is the same keyspace and passes."""
    from .stored_scope import same_backing
    ns = getattr(journal, "namespace", None) or getattr(journal, "_ns", None)
    try: want = feature_key.namespace()
    except Exception: return "STORED_JOURNAL_NAMESPACE_UNVERIFIABLE"
    if ns != want: return "STORED_JOURNAL_FOREIGN_NAMESPACE"
    js = getattr(journal, "_s", None)
    if js is None or not same_backing(js, store): return "STORED_JOURNAL_NOT_OVER_THE_STORE"
    return None
def _require_coherent(journal, store, feature_key):
    why = coherence_defect(journal, store, feature_key)
    if why: raise Refusal(feature_key.key(), code=why)
def persist_stored_values(*, journal, store, feature_key, bindings, fetch, series_hash) -> dict:
    """Write-once producer record for the ACCEPTED materialization: values evaluated by the producer path over the fetched series whose hashes equal the supplied bindings. Identical retry idempotent; different bytes under the same accepted materialization AND SEGMENT refuse (IntegrityFailure); a different segment (different bound input hashes) is a different record (R38)."""
    bindings = SI.snap_bindings(bindings)          # R57 amendment 5 item 1: one detached binding map for every later read and callback
    if not (_check_bindings(bindings) and callable(fetch) and callable(series_hash)): raise Refusal("inputs", code="STORED_VALUES_INPUTS_INVALID")
    if authority_class_of(journal) != authority_class_of(store): raise Refusal("journal/store class", code="STORED_VALUES_CLASS_MISMATCH")      # R38: before any write
    _require_coherent(journal, store, feature_key)          # R57 amendment 13: the journal is the feature's own over THIS keyspace, before any write
    names, raw, p, why = SI._as_found(journal, store, feature_key)
    if names is None: raise Refusal(why, code="STORED_VALUES_ACCEPTED_RECORD_NOT_AS_FOUND")
    body = accepted_as_found(journal, store, feature_key)[0]
    if set(bindings) != set(names): raise Refusal(",".join(sorted(set(bindings) ^ set(names))), code="STORED_VALUES_INPUT_SET_MISMATCH")
    series = {}
    for n in sorted(names):
        try: d, bad = SI.detach_series(fetch(bindings[n]["ref"]))          # detached ONCE: validated, hashed and evaluated as the SAME copy
        except Exception: raise Refusal(n, code="STORED_VALUES_SERIES_UNUSABLE")          # a raising source is unusable (typed), never an escaping OSError
        if bad is not None: raise Refusal(n, code="STORED_VALUES_SERIES_UNUSABLE")
        try: hh = series_hash(list(d))
        except Exception: raise Refusal(n, code="STORED_VALUES_SERIES_UNUSABLE")
        if type(hh) is not str: raise Refusal(n, code="STORED_VALUES_SERIES_UNUSABLE")          # R64: a malformed callback result (ANY, subclass, bytes, None) is unusable evidence
        if not SI.hash_equal(hh, bindings[n]["hash"]): raise Refusal(n, code="STORED_VALUES_SERIES_HASH_MISMATCH")
        series[n] = d
    if len({len(v) for v in series.values()}) != 1: raise Refusal("length", code="STORED_VALUES_SERIES_LENGTH_DIFFERS")
    from ..composer.expression.manifest import Manifest
    inc = IncrementalEvaluator(Manifest.from_dict(p)); length = len(next(iter(series.values())))
    vals = [_bits(inc.push({k: v[t] for k, v in series.items()})) for t in range(length)]
    rec = {"feature_key": feature_key.key(), "feature_version": feature_key.feature_version, "materialization_hash": body["materialization_hash"], "bindings": {n: dict(bindings[n]) for n in sorted(bindings)}, "values": vals}
    rec["segment_id"] = segment_id(bindings); data = canonical_bytes(rec); k = stored_values_key(body["materialization_hash"], rec["segment_id"])
    fresh = store.get(k) is None
    if fresh: announce(store, feature_key, "BEFORE")          # R57 amendment 12: every owner invalidates BEFORE the required scope can grow (and again after), whoever persists
    ok = note_known(store, body["materialization_hash"], {k})
    if fresh: announce(store, feature_key, "KNOWN")          # R57 amendment 13: a verdict recorded between the BEFORE announcement and this write (a pass that did not yet see the key) is superseded now that the scope is known, even when the write below is lost or the process stops before AFTER; announced whether or not the ledger write is confirmed (an unconfirmed write may still have landed)
    if not ok: raise Refusal(k, code="STORED_VALUES_SCOPE_NOT_RECORDABLE")          # R57 amendment 7: the REQUIRED scope is durably known BEFORE the segment exists (a lost write refuses the persist; a crash leaves a known-absent key = UNAVAILABLE, never a narrower scope)
    if not store.put_if_absent(k, data):
        got = store.get(k)
        if got is None or got[0] != data: raise IntegrityFailure("stored values for %s differ" % body["materialization_hash"])
    if fresh: announce(store, feature_key, "AFTER")
    return rec
SEG_FIELDS = frozenset({"feature_key", "feature_version", "materialization_hash", "bindings", "values", "segment_id"})
_BITS16 = re.compile(r"[0-9a-f]{16}\Z")
def _segment_shape_ok(rec):
    """EXACT writer shape of a stored-value record (persist_stored_values): exactly these fields, string identity, a bound input map, and a values list of None or 16-hex-digit binary64 bit patterns. An extra foreign field, a missing field or a wrongly typed value is not a stored record."""
    return (type(rec) is dict and set(rec) == SEG_FIELDS and all(type(rec[k]) is str and rec[k] for k in ("feature_key", "feature_version", "materialization_hash", "segment_id")) and _check_bindings(rec["bindings"])
            and type(rec["values"]) is list and all(v is None or (type(v) is str and _BITS16.match(v)) for v in rec["values"]))
def _verify_segment(found, journal, store, feature_key, bindings, raw, fetch, series_hash, base):
    """Verifies ONE segment from the bytes `raw` the caller ALREADY READ (R57 amendment 6 item 3: the enumerated snapshot IS the verified snapshot; the key is never re-read for a second answer) against the ONE as-found snapshot `found`=(names, artifact, p, why, body)."""
    names, _raw, p, why, body = found; mh = body["materialization_hash"]
    rec = strict_load(raw)
    if rec is None or not _segment_shape_ok(rec): return dict(base, overall="FAIL", reason="STORED_VALUES_UNPARSEABLE", l1="PASS", l2="FAIL", health_effect="NOT_HEALTHY")
    if not (rec["materialization_hash"] == mh and rec["feature_key"] == feature_key.key() and rec["feature_version"] == feature_key.feature_version and rec["segment_id"] == segment_id(bindings)):
        return dict(base, overall="FAIL", reason="STORED_VALUES_NOT_BOUND_TO_ACCEPTED_MATERIALIZATION", l1="PASS", l2="FAIL", health_effect="NOT_HEALTHY")
    if rec["bindings"] != {n: dict(bindings[n]) for n in sorted(bindings)}: return dict(base, overall="FAIL", reason="STORED_INPUT_BINDINGS_DIFFER_FROM_SUPPLIED", l1="PASS", l2="FAIL", health_effect="NOT_HEALTHY")
    v = SI._verify_values(found, bindings, fetch, series_hash)
    if v["overall"] != "VERIFIED_RECOMPUTED":
        unavailable = any(s in ("UNRESOLVED", "MISSING") for s in v["inputs"].values())
        return dict(base, overall="UNAVAILABLE" if unavailable else "FAIL", reason="RECOMPUTATION_" + v["overall"] + ":" + v["reason"], l1="PASS", l2="UNAVAILABLE" if unavailable else "FAIL", health_effect="NOT_HEALTHY", inputs=v["inputs"])
    same = rec["values"] == v["recomputed"]
    return dict(base, stored_values_compared=True, overall="VERIFIED_STORED_EQUALS_RECOMPUTED" if same else "FAIL", reason="" if same else "STORED_VALUES_DIFFER_FROM_INDEPENDENT_RECOMPUTATION",
                l1="PASS", l2="PASS" if same else "FAIL", health_effect="NONE_ASSERTED" if same else "NOT_HEALTHY", inputs=v["inputs"], recomputed=v["recomputed"])
_BASE = {"stream_verified": False, "provider_vintage_clock_proof": "HELD", "l1_fallback": False, "stored_values_compared": False}
def verify_stored_values(*, journal, store, feature_key, bindings, fetch, series_hash) -> dict:
    """L2 maintenance verification of ONE segment. overall: VERIFIED_STORED_EQUALS_RECOMPUTED | FAIL | UNAVAILABLE. UNAVAILABLE (no accepted-as-found record, no stored record, or no usable inputs) is `l2 = UNAVAILABLE`, `health_effect = NOT_HEALTHY`, `l1_fallback = False`: no L1 fallback. The stored record is read ONCE and the as-found snapshot is taken ONCE."""
    base = dict(_BASE)
    bindings = SI.snap_bindings(bindings)
    if not (_check_bindings(bindings) and callable(fetch) and callable(series_hash)): raise Refusal("inputs", code="STORED_VALUES_INPUTS_INVALID")
    _require_coherent(journal, store, feature_key)          # R57 amendment 13
    found = SI._as_found_full(journal, store, feature_key)
    if found[0] is None: return dict(base, overall="UNAVAILABLE", reason=found[3], l1="FAIL", l2="UNAVAILABLE", health_effect="NOT_HEALTHY")
    got = store.get(stored_values_key(found[4]["materialization_hash"], segment_id(bindings)))
    if got is None: return dict(base, overall="UNAVAILABLE", reason="STORED_VALUES_ABSENT", l1="PASS", l2="UNAVAILABLE", health_effect="NOT_HEALTHY")
    return _verify_segment(found, journal, store, feature_key, bindings, got[0], fetch, series_hash, base)
def _require_same_class(core, journal, store):
    """R38: Core plane, accepted journal and store must be ONE class before any read-for-recording or write (same rule as reverification._require_class, extended to the journal). A cross-plane combination would file a SIMULATION-derived L2 outcome into an ordinary Core HEAD."""
    want = SIMULATION if core.simulation else QUALIFIED
    got = (authority_class_of(journal), authority_class_of(store))
    if got != (want, want): raise Refusal("core plane %s, journal %s, store %s" % ((want,) + got), code="STORED_VALUES_CLASS_MISMATCH")
from .stored_scope import LEDGER_PREFIX, ledger_key, read_ledger, note_known, scope_known, announce
note_unverified = note_known          # historical name: the ledger is now the grow-only KNOWN scope (every segment listed, persisted, requested or observed), a superset of the failures it used to hold
_RK = {"FAIL": 2, "UNAVAILABLE": 1}
def _rank(o): return _RK.get(o, 0)
def verify_all_stored_segments(*, journal, store, feature_key, fetch, series_hash, requested=None, anchor=frozenset()) -> dict:
    """R38 'compare stored values AS FOUND': ONE enumeration of the REQUIRED scope = the segments the store LISTS UNION every segment ever known (`stored_scope`: persisted, listed, requested or observed; no provider completeness is assumed) UNION the `requested` segment (the caller's own bindings), each read ONCE and verified from the SAME bytes against its OWN recorded bindings (the requested segment against the SUPPLIED bindings). R57 amendment 7: the known scope is extended with everything observed here and, if that write is not durable (lost race, raising store, malformed ledger), the outcome can never be VERIFIED. `segments` keeps the file-name -> overall shape; detail is in `unverified_keys` and `by_key`."""
    base = dict(_BASE)
    if not (callable(fetch) and callable(series_hash)): raise Refusal("inputs", code="STORED_VALUES_INPUTS_INVALID")
    if requested is not None:          # R64: a malformed requested map is REFUSED, never read as "no requested segment" (the snapshot of a non-plain map is None)
        requested = SI.snap_bindings(requested)
        if requested is None or not _check_bindings(requested): raise Refusal("bindings", code="STORED_VALUES_INPUTS_INVALID")
    def non(overall, reason, l1="PASS", mh=None): return dict(base, overall=overall, reason=reason, l1=l1, l2=overall, health_effect="NOT_HEALTHY", segments={}, unverified_keys=[], materialization_hash=mh, by_key={})
    _require_coherent(journal, store, feature_key)          # R57 amendment 13
    found = SI._as_found_full(journal, store, feature_key)
    if found[0] is None: return non("UNAVAILABLE", found[3], l1="FAIL")
    mh = found[4]["materialization_hash"]; led, _e = read_ledger(store, mh)
    if led is None: return non("UNAVAILABLE", "STORED_VALUES_LEDGER_MALFORMED", mh=mh)
    try: listed = set(store.list_prefix("%s%s/" % (STORED_PREFIX, mh)))
    except Exception: return non("UNAVAILABLE", "STORED_VALUES_LIST_UNAVAILABLE", mh=mh)
    req_key = None if requested is None else stored_values_key(mh, segment_id(requested))
    anchor = set(anchor or ()); pre = "%s%s/" % (STORED_PREFIX, mh); anchor = {k for k in anchor if type(k) is str and k.startswith(pre)}          # R57 amendment 8: the Core's own grow-only record of keys it EVER saw is the freshness anchor; a ledger or listing that omits one is stale, and the key is read and counted regardless
    keys = sorted(listed | led | anchor | ({req_key} if req_key else set()))
    if not keys: return non("UNAVAILABLE", "STORED_VALUES_ABSENT", mh=mh)
    out, known = {}, set(listed | led | anchor)
    for k in keys:
        try: got = store.get(k)
        except Exception: out[k] = dict(base, overall="UNAVAILABLE", reason="STORED_SEGMENT_UNREADABLE", l1="PASS", l2="UNAVAILABLE", health_effect="NOT_HEALTHY"); continue
        if got is None:
            out[k] = dict(base, overall="UNAVAILABLE", reason="STORED_SEGMENT_ABSENT_BUT_KNOWN" if k in known else "STORED_VALUES_ABSENT", l1="PASS", l2="UNAVAILABLE", health_effect="NOT_HEALTHY"); continue
        known.add(k)
        if k == req_key: out[k] = _verify_segment(found, journal, store, feature_key, requested, got[0], fetch, series_hash, base); continue
        rec = strict_load(got[0]); b = SI.snap_bindings(rec["bindings"]) if (type(rec) is dict and _segment_shape_ok(rec)) else None
        if b is None: out[k] = dict(base, overall="FAIL", reason="STORED_VALUES_UNPARSEABLE", l1="PASS", l2="FAIL", health_effect="NOT_HEALTHY"); continue
        if k != stored_values_key(mh, segment_id(b)) or rec["segment_id"] != segment_id(b) or rec["materialization_hash"] != mh or rec["feature_key"] != feature_key.key():      # R39: the ENUMERATED key/body/segment/accepted identity must agree; never follow another record
            out[k] = dict(base, overall="FAIL", reason="STORED_VALUES_KEY_BODY_SEGMENT_MISMATCH", l1="PASS", l2="FAIL", health_effect="NOT_HEALTHY"); continue
        out[k] = _verify_segment(found, journal, store, feature_key, b, got[0], fetch, series_hash, base)          # the SAME bytes that were enumerated
    again = _population(store, mh, pre)          # R57 amendment 12: the SAME enumeration again AFTER every segment was read; a key that appeared (or became known) meanwhile was not verified by this pass
    grown = set() if again is None else again - set(keys)
    recorded = note_known(store, mh, known | grown)
    ov = [v["overall"] for v in out.values()]; overall = "FAIL" if "FAIL" in ov else "UNAVAILABLE" if "UNAVAILABLE" in ov else "VERIFIED_STORED_EQUALS_RECOMPUTED"; reason = "" if overall.startswith("VERIFIED") else "SEGMENT_" + overall
    stale = sorted(anchor - (led | listed))          # R57 amendment 8: a key the Core saw that neither the ledger nor the listing carries means the ledger/listing is STALE or LOST: every anchored key was still read (a failure is never hidden), but freshness cannot be established, so the observation is HELD (UNAVAILABLE) this time, never VERIFIED
    if overall.startswith("VERIFIED") and stale: overall, reason = "UNAVAILABLE", "STORED_VALUES_LEDGER_STALE_HELD"
    if overall.startswith("VERIFIED") and again is None: overall, reason = "UNAVAILABLE", "STORED_VALUES_POPULATION_UNREADABLE_HELD"
    if overall.startswith("VERIFIED") and grown: overall, reason = "UNAVAILABLE", "STORED_VALUES_POPULATION_CHANGED_HELD"          # the verdict answers only for the population enumerated at its start; the grown scope is durably known now and the next pass must cover it
    if overall.startswith("VERIFIED") and not recorded: overall, reason = "UNAVAILABLE", "STORED_VALUES_SCOPE_NOT_RECORDED"          # an observation whose scope could not be made durable is never a PASS
    good = overall.startswith("VERIFIED")
    l1 = "FAIL" if any(v["l1"] == "FAIL" for v in out.values()) else "PASS"
    return dict(base, overall=overall, reason=reason, l1=l1, l2="PASS" if good else overall, stored_values_compared=good, health_effect="NONE_ASSERTED" if good else "NOT_HEALTHY",
                segments={k.rsplit("/", 1)[1]: v["overall"] for k, v in out.items()}, unverified_keys=sorted(k for k, v in out.items() if not v["overall"].startswith("VERIFIED")), materialization_hash=mh, scope_recorded=recorded, by_key=out, requested_key=req_key)
def _boundary(core, journal, store, feature_key, fetch, series_hash):
    """Every real RECORDING boundary, direct or scheduled: the store must be the OWNER the Core's durable nonce names (a clean foreign journal/store/fetch for the same feature never records for the owner), and the inputs must be well formed, before any request, read or Core effect."""
    from .row_maintenance import owner_defect
    if not (callable(getattr(feature_key, "key", None)) and callable(fetch) and callable(series_hash)): raise Refusal("inputs", code="STORED_VALUES_INPUTS_INVALID")
    od = owner_defect(core, feature_key.key(), store)
    if od: raise Refusal(feature_key.key(), code=od)
    _require_coherent(journal, store, feature_key)          # R57 amendment 13: the journal is THIS feature's own over THIS keyspace (a clean journal of another store never records for the owner)
def _population(store, mh, pre):
    """The currently known stored-segment keys (listing UNION ledger) or None when either cannot be read."""
    led, _e = read_ledger(store, mh)
    if led is None: return None
    try: return set(store.list_prefix(pre)) | led
    except Exception: return None
def _block_during_evaluation(core, subject, trigger="SCHEDULED"):
    """R57 amendment 6 item 2 / amendment 7: BEFORE any source callback runs, the subject's earlier health evidence is superseded by a durable reverification request (existing Core mechanism) and the request's seq is returned as the evaluation TOKEN: only the completion that presents the LATEST token may promote (Core `record_verification(token=...)`), so a callback that re-enters a consumer, a crash mid-evaluation, an overlapping or older evaluation can never see or restore a prior pass."""
    return core.request_reverification(subject, trigger)
def record_stored_value_maintenance(core, *, journal, store, feature_key, bindings, fetch, series_hash, now, max_age, token=None, mark=True) -> dict:
    """One bounded maintenance call for the supplied segment. The supplied segment is verified INSIDE the one all-known-segment snapshot (one read per key), and the recorded outcome is the worst of the supplied segment and the rest of the scope, so the supplied segment can never make the subject healthy while ANOTHER known segment is failed/unavailable, and its own failure is always part of the known scope. `token` = the evaluation token of a caller that already requested (accept_and_publish); absent = this call issues its own request. Digest = domain-separated hash of the typed outcome."""
    _require_same_class(core, journal, store)
    _boundary(core, journal, store, feature_key, fetch, series_hash)          # R57 amendment 12: owner provenance and input shape BEFORE any request or effect
    bindings = SI.snap_bindings(bindings)
    if bindings is None or not _check_bindings(bindings): raise Refusal("inputs", code="STORED_VALUES_INPUTS_INVALID")
    if token is None: token = _block_during_evaluation(core, feature_key.key())
    allv = verify_all_stored_segments(journal=journal, store=store, feature_key=feature_key, fetch=fetch, series_hash=series_hash, requested=bindings, anchor=core.known_scope_keys(feature_key.key())); _observe_scope(core, feature_key, allv, mark)
    req = allv["by_key"].get(allv.get("requested_key"))
    if req is None: r = dict(allv, stored_values_compared=False)
    elif _rank(allv["overall"]) > _rank(req["overall"]) or (allv["overall"].startswith("VERIFIED") != req["overall"].startswith("VERIFIED")):
        r = dict(req, overall=allv["overall"], reason="SEGMENT_SET_" + allv["overall"] + ":" + allv["reason"], l1=allv["l1"], l2=allv["l2"], stored_values_compared=False, health_effect="NOT_HEALTHY")
    else: r = dict(req)
    r.update(segments=allv["segments"], unverified_keys=allv["unverified_keys"], materialization_hash=allv["materialization_hash"], scope_recorded=allv.get("scope_recorded", False))
    digest = domain_hash("SALIX_STORED_VALUE_L2_V1", canonical_bytes({k: r[k] for k in ("overall", "reason", "l1", "l2", "stored_values_compared")}))
    core.record_verification(feature_key.key(), feature_key.feature_version, "REQUIRED", r["l2"], r["l1"], now, max_age, VERIFIER_ID, digest, token=token, covers=("SEGMENTS",))
    return dict(r, result_digest=digest)
def _observe_scope(core, feature_key, allv, mark=True):
    """R57 amendment 8: durable Core marks, written BEFORE the result is recorded: the subject REQUIRES its stored segments from now on, and every key observed is part of the Core's own freshness anchor."""
    if mark: core.require_coverage(feature_key.key(), "SEGMENTS")
    core.note_scope_keys(feature_key.key(), [k for k, v in allv.get("by_key", {}).items() if v.get("reason") != "STORED_VALUES_ABSENT"])
def record_stored_value_maintenance_all(core, *, journal, store, feature_key, fetch, series_hash, now, max_age, token=None, mark=True) -> dict:
    _require_same_class(core, journal, store)
    _boundary(core, journal, store, feature_key, fetch, series_hash)
    if token is None: token = _block_during_evaluation(core, feature_key.key())
    r = verify_all_stored_segments(journal=journal, store=store, feature_key=feature_key, fetch=fetch, series_hash=series_hash, anchor=core.known_scope_keys(feature_key.key())); _observe_scope(core, feature_key, r, mark)
    digest = domain_hash("SALIX_STORED_VALUE_L2_ALL_V1", canonical_bytes({k: r[k] for k in ("overall", "reason", "l1", "l2", "stored_values_compared", "segments")}))
    core.record_verification(feature_key.key(), feature_key.feature_version, "REQUIRED", r["l2"], r["l1"], now, max_age, VERIFIER_ID, digest, token=token, covers=("SEGMENTS",))
    return dict(r, result_digest=digest)

from dataclasses import dataclass
@dataclass(frozen=True)
class StoredBinding:
    journal: object; store: object; feature_key: object; fetch: object; series_hash: object
def run_stored_value_pass(core, bindings: dict, subjects, events=(), *, now: int, max_age: int, max_items: int, plan_of=None):
    """R38 due/trigger wiring (one bounded pass, NOT a daemon/cadence): work = Core-due subjects UNION supplied (subject, trigger) events, one item per subject (Core's own trigger wins), at most `max_items` (the rest reported SKIPPED_BOUND_EXCEEDED); a subject without a StoredBinding is UNBOUND. Each run records `request_reverification` then the all-segment maintenance outcome in the SAME Core. Unrelated healthy subjects are untouched."""
    if type(max_items) is not int or max_items < 1: raise Refusal("max_items", code="SCHEDULER_BOUND_INVALID")
    from .row_maintenance import RowBinding, record_row_maintenance
    vers = {k: b.feature_key.feature_version for k, b in bindings.items() if isinstance(b, (StoredBinding, RowBinding))}; work = {}
    for sub, trig in core.due_for_reverification(list(subjects), now, vers): work[sub] = trig
    for sub, trig in sorted(events): work.setdefault(sub, trig)
    order = sorted(work)
    if plan_of is not None:                                    # OPTIONAL SUPPLIED owning-path selection seam (R56): the SAME due/event union and trigger precedence, ordered by the supplied plan; validated for the exact population BEFORE any Core/B0 effect; absent = unchanged legacy lexicographic order
        if not callable(plan_of): raise Refusal("plan_of", code="SCHEDULER_PLAN_PORT_INVALID")
        try: order = plan_of(dict(work))
        except Refusal: raise
        except Exception: raise Refusal("plan_of", code="SCHEDULER_PLAN_RAISED")
        if not isinstance(order, (list, tuple)): raise Refusal("plan", code="SCHEDULER_PLAN_MALFORMED")
        try: order = tuple(order)                              # ONE plain immutable snapshot, detached BEFORE validation; the SAME snapshot is validated and executed (a list subclass / hostile iterator cannot answer differently on a later iteration)
        except Exception: raise Refusal("plan", code="SCHEDULER_PLAN_MALFORMED")
        if not all(type(x) is str for x in order): raise Refusal("plan", code="SCHEDULER_PLAN_MALFORMED")
        if len(set(order)) != len(order): raise Refusal("plan", code="SCHEDULER_PLAN_DUPLICATE_WORK")
        if set(order) - set(work): raise Refusal("plan", code="SCHEDULER_PLAN_FOREIGN_WORK")
        if set(work) - set(order): raise Refusal("plan", code="SCHEDULER_PLAN_MISSING_WORK")
    out = []
    for n, sub in enumerate(order):
        b = bindings.get(sub)
        if n >= max_items: out.append((sub, work[sub], "SKIPPED_BOUND_EXCEEDED", "")); continue
        if not isinstance(b, (StoredBinding, RowBinding)) or b.feature_key.key() != sub: out.append((sub, work[sub], "UNBOUND", "")); continue
        from .row_maintenance import binding_defect
        why = binding_defect(b, sub, core)
        if why is not None: out.append((sub, work[sub], "REFUSED", why)); continue          # R57 amendment 9: a nested binding for another subject/version/store/journal is refused BEFORE any request, read or Core effect
        try:
            tok = core.request_reverification(sub, work[sub]); r = (record_row_maintenance(core, b, now=now, max_age=max_age, token=tok) if isinstance(b, RowBinding) else record_stored_value_maintenance_all(core, journal=b.journal, store=b.store, feature_key=b.feature_key, fetch=b.fetch, series_hash=b.series_hash, now=now, max_age=max_age, token=tok)); out.append((sub, work[sub], "VERIFIED" if r["l2"] == "PASS" else "RECORDED_NOT_PASS", r["overall"]))
        except Refusal as e: out.append((sub, work[sub], "REFUSED", e.code))
    return out
