"""Re-verification through the EXISTING materializer and the EXISTING independent verifier (R24), replacing the arbitrary injected callable as the path that produces Core health evidence.

What this composes: `StatefulMaterializer.materialize` (batch + incremental over a verifier-authored probe) -> `verify_materialization` (re-derives hashes from the stored bytes, structure, opcode/capability
declaration equality, bit-exact reference evaluation) -> `TrackerCore.record_verification` with evidence class COMPOSED_RECOMPUTATION_SIMULATION and the verifier's own `result_hash` as the result digest.

What it is NOT: not operational qualification, not an appointed L2 verifier (appointment/profile/thresholds are source-owned and unbound), not independent of its author (D4: the verifier is a second implementation
by the same author), and the producer-declared hashes must be SUPPLIED by the caller from the request record (never taken from the artifact being verified). The Core stays qualified-HELD for health in a qualified
journal; this path changes the evidence a SIMULATION Core records, nothing else."""
import json
from ..errors import Refusal
from ..storage.byte_primitives import canonical_bytes
from ..composer.expression.artifacts import build_artifact
from ..composer.expression.canonical_encoding import encode_manifest
from ..identifiers import Scope, FeatureKey
from .materialization.stateful_materializer import StatefulMaterializer
from .verification.stateful_verifier import verify_materialization, probe_for, record_shape_problems
from .verification.verification_result import PASS, FAIL, INSUFFICIENT_EVIDENCE, COMPOSED_VERIFIER_ID, split_levels
from ..storage.authority_class import authority_class_of, SIMULATION, QUALIFIED
from ..core.tracker_core import COMPOSED_RECOMPUTATION
from ..replay import replay
from ..storage.keys import accepted_materialization_key

VERIFIER_ID = COMPOSED_VERIFIER_ID

def _no_dupes(pairs):
    d = {}
    for k, v in pairs:
        if k in d: raise ValueError("duplicate member " + k)
        d[k] = v
    return d
def strict_load(raw):
    """The value of retained evidence bytes, or None. R57 amendment 5 item 3: the bytes must be STRICT UTF-8 (a UTF-16/32 recoding is never auto-detected), have no duplicate member, and equal EXACTLY what the canonical writer (`canonical_bytes`) produces for the parsed value (a trailing LF, re-spacing or a prefixed contradictory member is a different byte string). None is NEGATIVE evidence for the caller (verified as found, never repaired)."""
    try:
        v = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_dupes)
        return v if canonical_bytes(v) == raw else None
    except (ValueError, UnicodeDecodeError, AttributeError, TypeError, RecursionError): return None

def _require_class(core, store):
    want = SIMULATION if core.simulation else QUALIFIED
    got = authority_class_of(store)
    if got != want: raise Refusal("carrier class %s != core plane %s" % (got, want), code="REVERIFY_CARRIER_CLASS_MISMATCH")

RECORDING_EVIDENCE_PREFIX = "candidate-recording-evidence/"      # CANDIDATE storage reference under 2A: NOT a new canonical authority kind, not an accepted-persistence claim
def pinned_key(fk) -> str: return RECORDING_EVIDENCE_PREFIX + fk.key()

_REQUIRED = {}      # R106: ROOT backend identity -> (root, gate) for THIS process. EMPTY by default. The binding is only the in-process half: the DURABLE half is a requirement record in the backend itself (below), so a new wrapper, a fresh process or a restart over the same backend still sees "required".
REQ_KEY = "positive-requirement/v1"
GATE_KIND = "SIM_REQUIRED_GATE_V1"
def _root(store):
    n = 0
    while hasattr(store, "_i") and n < 8: store = store._i; n += 1
    return store
def _held_gate(why):
    def gate(subject, mh, st, manifest): return why
    return gate
def require_positive(store, gate, *, core=None, subjects=()):
    """R106: bind a REQUIRED independent positive-comparison gate to the BACKEND of `store` (every wrapper over the same backend). Two halves: (1) an in-process binding of the gate object, and (2) a DURABLE requirement record written into the backend (`positive-requirement/v1`, label SIM_POSITIVE_REQUIRED_V1). A later wrapper, process or restart that finds the record but no rebound gate HOLDS every path (`POSITIVE_REQUIREMENT_BOUND_BUT_GATE_NOT_REBOUND_HELD`); it never falls back to the legacy path. A callable that is not a required gate of kind SIM_REQUIRED_GATE_V1 (a lambda, a caller function) is refused: arbitrary callables are not evidence. A late requirement durably asks for reverification of `subjects` through `core`. A second binding with a DIFFERENT gate is refused."""
    if getattr(gate, "KIND", None) != GATE_KIND or not callable(gate) or store is None: raise Refusal("required positive gate", code="SIM_POSITIVE_REQUIREMENT_MALFORMED_HELD")
    root = _root(store); cur = _REQUIRED.get(id(root))
    if cur is not None and cur[1] is not gate: raise Refusal("required gate already bound", code="SIM_POSITIVE_REQUIREMENT_REBIND_REFUSED_HELD")
    try: store.put_if_absent(REQ_KEY, canonical_bytes({"label": "SIM_POSITIVE_REQUIRED_V1", "kind": GATE_KIND}))
    except Exception as e: raise Refusal("requirement record", code="SIM_POSITIVE_REQUIREMENT_NOT_DURABLE_HELD") from e
    _REQUIRED[id(root)] = (root, gate)
    if core is not None:
        for sub in subjects: core.request_reverification(sub, "SCHEDULED")
def _effective(positive, store):
    """The gate a path actually applies: the REQUIRED gate of the backend (if bound here) or a fail-closed hold (if the backend carries the durable record but no gate was rebound), AND the caller's gate (if any); neither can weaken the other."""
    if store is None: return positive
    root = _root(store); cur = _REQUIRED.get(id(root)); req = cur[1] if cur is not None and cur[0] is root else None
    if req is None:
        try: rec = store.get(REQ_KEY)
        except Exception: rec = "UNREADABLE"
        if rec is None: return positive
        req = _held_gate("POSITIVE_REQUIREMENT_BOUND_BUT_GATE_NOT_REBOUND_HELD" if rec != "UNREADABLE" else "POSITIVE_REQUIREMENT_RECORD_UNREADABLE_HELD")
    if positive is None: return req
    def both(subject, mh, st, manifest):
        a = _positive(req, subject, mh, st, manifest)
        return a if a is not None else _positive(positive, subject, mh, st, manifest)
    return both
def _positive(positive, subject, mh, store, manifest):      # `mh` = the MANIFEST hash on the accepted path; the pinned/manifest paths hand the manifest object itself (mh is then the materialization hash and unused by the gate)
    """R104: the OPT-IN independent positive-comparison gate (`positive(subject, manifest_hash, store, manifest) -> None | problem str`). A raise or a malformed answer is a problem (fail closed). Matched refusals or zero usable outputs are NOT a positive comparison; that decision belongs to the gate, which names the problem."""
    try: why = positive(subject, mh, store, manifest)
    except Exception as e: return "POSITIVE_GATE_FAILED_CLOSED:" + type(e).__name__
    return None if why is None else (why if type(why) is str and why else "POSITIVE_GATE_RESULT_MALFORMED")
def reverify_pinned(core, *, manifest, declared: dict, store, now: int, max_age: int, token: int = None, l2_resolver=None, positive=None):
    """Verifies the EXISTING pinned candidate recording evidence for this feature without rebuilding or overwriting it. If none is pinned yet the materializer builds it ONCE, it is pinned with put_if_absent
    (a race/second writer never replaces it) and the stored bytes are what gets verified. A corrupt/unparseable/altered pinned record is verified AS FOUND and fails (NOT_HEALTHY evidence); it is never repaired
    or re-derived here. Returns (result, 'PINNED_NEW' | 'PINNED_EXISTING')."""
    if not isinstance(declared, dict) or set(declared) != {"manifest_hash", "graph_hash", "program_hash"} or any(not isinstance(v, str) or not v for v in declared.values()):
        raise Refusal("producer-declared hashes are required and must come from the request record", code="DECLARED_HASHES_REQUIRED")
    _require_class(core, store)
    fk = FeatureKey(Scope(manifest.instrument, manifest.timeframe), manifest.feature_id, manifest.feature_version); k = pinned_key(fk)
    from .row_maintenance import owner_defect
    od = owner_defect(core, fk.key(), store)
    if od: raise Refusal(fk.key(), code=od)
    if token is None: token = core.request_reverification(fk.key(), "SCHEDULED")          # R57 amendment 8: the durable evaluation token precedes the pinned-record read; a newer evaluation or a stored FAIL committed meanwhile is never overwritten by this older prototype PASS
    got = store.get(k); state = "PINNED_EXISTING"
    if got is None:
        rec = StatefulMaterializer(store).materialize(manifest, probe_for(encode_manifest(manifest)))
        if record_shape_problems(rec): raise Refusal(k, code="PINNED_BUILD_RECORD_MALFORMED_HELD")      # R103: validated BEFORE it is pinned; a malformed producer record is never written as the pin
        store.put_if_absent(k, canonical_bytes(rec)); got = store.get(k); state = "PINNED_NEW"
        if got is None: raise Refusal(k, code="PINNED_EVIDENCE_NOT_READABLE")
    rec = strict_load(got[0]); rec = rec if isinstance(rec, dict) else {}          # R57 amendment 5: canonical writer bytes only; anything else is verified as found and fails
    res = verify_materialization(store_get=lambda key: (lambda g: None if g is None else g[0])(store.get(key)), record=rec, declared=declared, expect_scope_key=fk.key())
    l1, l2 = split_levels(res)
    _record_prototype(core, res, fk.key(), manifest.feature_version, now, max_age, token, store, (rec or {}).get("materialization_hash"), l2_resolver, positive=positive, manifest=manifest)
    return res, state

def reverify_manifest(core, *, manifest, declared: dict, store, now: int, max_age: int, token: int = None, l2_resolver=None, positive=None):
    """Runs the real materializer and verifier for `manifest` and records the result on `core`. `declared` = {manifest_hash, graph_hash, program_hash} from the producer's request record (required, no default)."""
    if not isinstance(declared, dict) or set(declared) != {"manifest_hash", "graph_hash", "program_hash"} or any(not isinstance(v, str) or not v for v in declared.values()):
        raise Refusal("producer-declared hashes are required and must come from the request record", code="DECLARED_HASHES_REQUIRED")
    _require_class(core, store)      # checked BEFORE any materialization write
    fk = FeatureKey(Scope(manifest.instrument, manifest.timeframe), manifest.feature_id, manifest.feature_version)
    from .row_maintenance import owner_defect
    od = owner_defect(core, fk.key(), store)
    if od: raise Refusal(fk.key(), code=od)          # R57 amendment 12: direct prototype writers also record only for the owning store
    if token is None: token = core.request_reverification(fk.key(), "SCHEDULED")          # R57 amendment 7: the durable evaluation token precedes every read; only the LATEST evaluation may promote
    raw = encode_manifest(manifest)
    rec = StatefulMaterializer(store).materialize(manifest, probe_for(raw))
    if record_shape_problems(rec): raise Refusal(fk.key(), code="MATERIALIZATION_RECORD_MALFORMED_HELD")      # R103
    res = verify_materialization(store_get=lambda k: (lambda g: None if g is None else g[0])(store.get(k)), record=rec, declared=declared, expect_scope_key=fk.key())
    _record_prototype(core, res, fk.key(), manifest.feature_version, now, max_age, token, store, (rec or {}).get("materialization_hash"), l2_resolver, positive=positive, manifest=manifest)
    return res
def prototype_held(core, subject, store=None, mh=None) -> bool:
    """R57 amendment 8: True when a prototype PASS must NOT become Health for `subject`: ANY durably required coverage (stored segments, rows or a required/unresolved L2 scope), any stored-scope key the Core ever saw, or a stored scope that exists or cannot be read. Nothing is inferred from EMPTY storage: only a subject with no recorded requirement at all may use the prototype path."""
    if core.required_coverage(subject) or core.known_scope_keys(subject): return True
    if store is not None and isinstance(mh, str):
        from .stored_scope import scope_known
        return scope_known(store, mh) is not False
    return False
def exempt_renewal(core, subject, version, store, mh, l2_resolver, token, evaluation):
    """R57 amendments 10/11: returns a FRESH `Adjudication` when a prototype PASS may renew Health ONLY because the subject's L2 is governed by an admitted NOT-REQUIRED scope that RE-RESOLVES now (exact subject/version, admitted, current, unrevoked, required=False) through the supplied resolver, under THIS evaluation token and the DURABLE (scope_ref, contract_ref) basis. Otherwise None (held): any stored segment, row, ever-seen scope key or unreadable store, a missing basis or resolver, a revoked/stale/candidate/required/foreign/unknown/raising scope."""
    from .l2_scope import adjudicate
    basis = core.l2_basis(subject)
    if basis is None or core.known_scope_keys(subject) or set(core.required_coverage(subject)) - {"L2"}: return None
    if store is not None and isinstance(mh, str):
        from .stored_scope import scope_known
        if scope_known(store, mh) is not False: return None
    _state, _why, proof = adjudicate(l2_resolver, basis[0], basis[1], subject, version, token, evaluation)
    return proof
def _record_prototype(core, res, subject, version, now, max_age, token, store=None, mh=None, l2_resolver=None, positive=None, manifest=None):
    """The ONE Core record of a manifest/pinned prototype result. A promotable PASS under a required scope is HELD (not recorded: the earlier verdicts, including a stored FAIL, stand); every other result is recorded as before. Returns True when a Health record was committed."""
    l1, l2 = split_levels(res)
    ex = None
    positive = _effective(positive, store)
    if positive is not None and l2 == "PASS" and l1 != "FAIL" and _positive(positive, subject, mh, store, manifest) is not None: return False      # R104: a PASS whose independent positive comparison is not established (matched refusals, zero usable outputs, no series, unreadable manifest) is NOT recorded as Health: the earlier verdicts stand, exactly as for a held scope; a FAIL is still recorded; this gate sits BEFORE the renewal exemption, so a renewal needs it too
    if l2 == "PASS" and l1 != "FAIL" and prototype_held(core, subject, store, mh):
        ex = exempt_renewal(core, subject, version, store, mh, l2_resolver, token, res.result_hash)
        if ex is None: return False
    core.record_verification(subject, version, "REQUIRED", l2, l1, now, max_age, VERIFIER_ID, res.result_hash, evidence_class=COMPOSED_RECOMPUTATION, result=res, token=token, **({} if ex is None else dict(covers=("L2_NOT_REQUIRED",), l2_basis=ex)))
    return True

ACCEPTED_FIELDS = ("feature_key", "feature_version", "manifest_hash", "graph_hash", "program_hash", "materialization_hash")
def accepted_as_found(journal, store, feature_key):
    """Shared AS-FOUND binding of the journal's CANONICAL_ACCEPTED record to the stored materialization record (R36: also used by source-input verification so no consumer follows `object_key` of an unbound record).
    Returns (body, rec, state, declared); state is 'ACCEPTED_RECORD_AS_FOUND' only when the record's materialization_hash, feature key and version equal the acceptance. Nothing is rebuilt or overwritten."""
    st = replay(feature_key.namespace(), journal.read_from(1)).get(feature_key.feature_version)
    if st is None: raise Refusal(feature_key.key(), code="NO_ACCEPTED_RECORD")
    body = st.accepted_body
    if st.legacy_binding_absent: raise Refusal(feature_key.key(), code="ACCEPTED_RECORD_LEGACY_MAINTENANCE_HOLD")      # pre-R34 acceptance: no accepted-materialization binding exists; nothing is verified, back-filled or pinned
    for k in ACCEPTED_FIELDS:
        if not isinstance(body.get(k), str) or not body[k]: raise Refusal(k, code="ACCEPTED_RECORD_FIELD_MISSING")
    if (body["feature_key"], body["feature_version"]) != (feature_key.key(), feature_key.feature_version): raise Refusal(feature_key.key(), code="ACCEPTED_RECORD_IDENTITY_MISMATCH")
    declared = {"manifest_hash": body["manifest_hash"], "graph_hash": body["graph_hash"], "program_hash": body["program_hash"]}
    rec, state = {}, "ACCEPTED_RECORD_UNBOUND_OR_ABSENT"
    try: got = store.get(accepted_materialization_key(body["materialization_hash"]))
    except Refusal: got = None
    if got is not None:
        r = strict_load(got[0])          # R57 amendment 5 item 3: canonical writer bytes, no duplicate member, strict UTF-8; otherwise the accepted copy is UNBOUND (negative evidence, never repaired)
        if isinstance(r, dict) and r.get("materialization_hash") == body["materialization_hash"] and r.get("feature_key") == feature_key.key() and r.get("feature_version") == feature_key.feature_version: rec, state = r, "ACCEPTED_RECORD_AS_FOUND"
    return body, rec, state, declared

def reverify_accepted(core, *, journal, store, feature_key, now: int, max_age: int, record: bool = True, token: int = None, l2_resolver=None, positive=None):
    """Verifies the ACCEPTED materialization AS FOUND (R34). The subject is the journal's CANONICAL_ACCEPTED record for `feature_key` (identifiers.FeatureKey) and the exact verified materialization record it names by `materialization_hash`;
    the three hashes the verifier compares against come from THAT accepted record, never from a caller manifest, so a different manifest under the same feature key/version cannot pass or be pinned. Nothing is rebuilt or overwritten: an absent,
    unparseable, unbound (record hash / feature key / version differ from the acceptance) or altered record, or altered manifest bytes, is verified as found and yields FAIL evidence (NOT_HEALTHY), never repaired. No accepted record -> refusal (nothing to
    bind). Evidence class stays COMPOSED_RECOMPUTATION_SIMULATION (verifier authored, same author, not an appointed L2). Returns (result, 'ACCEPTED_RECORD_AS_FOUND' | 'ACCEPTED_RECORD_UNBOUND_OR_ABSENT')."""
    _require_class(core, store)
    from .row_maintenance import owner_defect
    od = owner_defect(core, feature_key.key(), store)
    if od: raise Refusal(feature_key.key(), code=od)          # R57 amendment 11: a foreign journal/store never renews THIS subject
    from .stored_values import coherence_defect
    cd = coherence_defect(journal, store, feature_key)
    if cd: raise Refusal(feature_key.key(), code=cd)          # R57 amendment 13: a clean journal of ANOTHER store (same content, same feature) never renews for the owner
    if token is None: token = core.request_reverification(feature_key.key(), "SCHEDULED")          # R57 amendment 7: durable request BEFORE any read; the prior pass can never stand while this evaluation runs, and only the LATEST evaluation may promote
    body, rec, state, declared = accepted_as_found(journal, store, feature_key)
    res = verify_materialization(store_get=lambda key: (lambda g: None if g is None else g[0])(store.get(key)), record=rec, declared=declared, expect_scope_key=feature_key.key())
    l1, l2 = split_levels(res)
    if record:
        positive = _effective(positive, store)
        if positive is not None and l2 == "PASS" and l1 != "FAIL" and _positive(positive, feature_key.key(), body["manifest_hash"], store, None) is not None: return res, state      # R104: the same independent positive-comparison gate on the ACCEPTED path (before the renewal exemption and before any Health record)
        if l2 == "PASS" and l1 != "FAIL" and prototype_held(core, feature_key.key(), store, body["materialization_hash"]):
            ex = exempt_renewal(core, feature_key.key(), feature_key.feature_version, store, body["materialization_hash"], l2_resolver, token, res.result_hash)          # R57 amendment 10: the ONLY renewal under a held scope is a RE-RESOLVED admitted not-required scope
            if ex is None: return res, state
            record_accepted_result(core, res, feature_key, now, max_age, token, exemption=ex); return res, state          # R57 amendment 7: a REQUIRED stored-value scope exists (or cannot be read): the prototype PASS is NOT health evidence for this subject and is never recorded as promotable; the stored-value maintenance owns the final record (the request above keeps the subject UNKNOWN meanwhile, across a crash or restart)
        record_accepted_result(core, res, feature_key, now, max_age, token)
    return res, state
def record_accepted_result(core, res, feature_key, now: int, max_age: int, token, exemption=None):
    """The ONE Core record of a prototype recomputation result, conditional on the caller's evaluation `token` (`Core.record_verification(token=...)`). R57 amendment 12: this prototype recorder takes NO caller coverage claim: a prototype result never covers SEGMENTS or ROWS (nothing stored was compared here), and it covers the not-required L2 scope only through `exemption`, the `Adjudication` the judge issued for THIS token and THIS result's digest (the Core re-checks all of it)."""
    l1, l2 = split_levels(res)
    core.record_verification(feature_key.key(), feature_key.feature_version, "REQUIRED", l2, l1, now, max_age, VERIFIER_ID, res.result_hash, evidence_class=COMPOSED_RECOMPUTATION, result=res, token=token, **({} if exemption is None else dict(covers=("L2_NOT_REQUIRED",), l2_basis=exemption)))
