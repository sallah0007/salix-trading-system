"""Decision Context V4 envelope/domain rules (A0, A1, F, H, FAIL-CLOSED SAFETY RULE) as pure validators. Source: Drive
1dwGRh2EOxzhQGwV6x6TS4K5FFTu3_TJaES4R4BpW-PQ (read read-only). CONTEXT != AUTHORITY: nothing here grants anything.
No storage/mirror producer is built; DRIVE mirror comparison needs Drive bytes the Coder may read but never write."""
import copy
from ..errors import Refusal

DOMAINS = ("TRACKER_LIFECYCLE", "FW_RESEARCH", "ML_GOVERNANCE", "HEALTH_GOVERNANCE",
           "TRACKER_CONSTRUCTION", "OWNER_GOVERNANCE", "CONSUMER_STAGE_GOVERNANCE")
EVENT_DOMAIN = {"construction_order": "TRACKER_CONSTRUCTION", "registration_constraint": "TRACKER_CONSTRUCTION",
                "feature_candidate_lifecycle": "TRACKER_LIFECYCLE", "manifest_change_approval": "TRACKER_CONSTRUCTION",
                "import_package_registry_approval": "TRACKER_CONSTRUCTION", "fw_promotion": "FW_RESEARCH",
                "ml_generation_certification": "ML_GOVERNANCE", "owner_decision_or_waiver": "OWNER_GOVERNANCE",
                "consumer_stage_advancement": "CONSUMER_STAGE_GOVERNANCE", "holdout_unseal": "CONSUMER_STAGE_GOVERNANCE"}
SUBJECT_DOMAIN = {"TRACKER": "TRACKER_LIFECYCLE", "ML": "ML_GOVERNANCE", "HEALTH": "HEALTH_GOVERNANCE"}
ENVELOPE_REQUIRED = ("DECISION_CONTEXT_ID", "CONTEXT_DOMAIN", "ORIGIN", "REASON_CODE", "REASON_CODE_VERSION", "DECLARED_SCOPE",
                     "CONSEQUENCE_CLASS", "PREREQUISITES", "RESIDUALS", "NARRATIVE", "DOMAIN_PAYLOAD", "CREATED_AT", "AVAILABLE_ASOF",
                     "DECISION_EFFECTIVE_AT", "NEXT_ELIGIBLE_ACTION_CLASS", "DECIDED_BY", "EVIDENCE_REFS", "CREATED_BY_SYSTEM_OR_HUMAN",
                     "IMMUTABLE_CONTEXT_HASH")
HUMAN_MIRROR = ("DRIVE_FILE_ID", "DRIVE_REVISION_ID", "CONTENT_HASH", "FULL_DECISION_TEXT", "CANONICAL_CONTEXT_OBJECT_HASH")
STATUS_EVENT_REQUIRED = ("STATUS_EVENT_ID", "SUBJECT_TYPE", "SUBJECT_ID", "PRIOR_STATE", "NEW_STATE", "CREATED_AT", "AVAILABLE_ASOF",
                         "EFFECTIVE_AT", "MACHINE_REASON_CODE", "MACHINE_REASON_CODE_VERSION", "DECISION_CONTEXT_ID", "AUTHORITY_STATE",
                         "RELATED_EVIDENCE_REFS", "EVENT_HASH")

def domain_for_event(event_class: str) -> str:
    d = EVENT_DOMAIN.get(event_class)
    if d is None:
        raise Refusal(event_class, code="UNREGISTERED_CONTEXT_EVENT_CLASS")          # implementers may not invent domains
    return d

CONTROL_PAIR = ("CONTROL_ID", "CONTROL_VERSION")
def _present(v): return type(v) is str and bool(v.strip())
def _control_pair(o, origin, applicability):
    """Decision Context V4 A0 lists CONTROL_ID / CONTROL_VERSION; the retained V3 applicability (Drive 1dwGRh2E..., 'V3 COMMON ENVELOPE APPLICABILITY', still current via V4) says: REQUIRED when ORIGIN = SYSTEM and a governed control/policy produced the context, otherwise NOT_APPLICABLE with reason; human contexts do not invent them.
    The envelope has NO carrier for 'a governed control produced this' or for the N/A reason, and none is invented: `applicability(o)` is an OPTIONAL SUPPLIED readback returning True (a governed control/policy produced it: BOTH required) or ("NOT_APPLICABLE", non-blank reason: BOTH must be absent). Without it: a partial pair is refused, a complete pair on a SYSTEM context is accepted as supplied (its governed provenance is NOT verified here), and a SYSTEM context with neither is HELD (applicability unstated), never defaulted. HUMAN_GOVERNANCE never requires the pair; a partial pair is refused. Presence of a value proves no control exists."""
    vals = [o.get(k) for k in CONTROL_PAIR]; pres = [v is not None for v in vals]
    if any(pres) and not all(_present(v) for v in vals): raise Refusal("CONTROL_ID/CONTROL_VERSION", code="CONTROL_PAIR_PARTIAL_OR_MALFORMED")      # one without the other, or blank/non-string
    both = all(pres)
    if origin == "HUMAN_GOVERNANCE":
        if applicability is not None: raise Refusal("applicability", code="CONTROL_APPLICABILITY_NOT_FOR_HUMAN_CONTEXT")
        return
    if applicability is None:
        if not both: raise Refusal("CONTROL_ID/CONTROL_VERSION", code="CONTROL_APPLICABILITY_NOT_STATED_HELD")
        return
    if not callable(applicability): raise Refusal("applicability", code="CONTROL_APPLICABILITY_PORT_INVALID")
    try: a = applicability(copy.deepcopy(o))                                  # the readback gets a DETACHED copy: it can never alter the envelope that was (or is being) validated
    except Exception: raise Refusal("applicability", code="CONTROL_APPLICABILITY_PORT_RAISED")
    if a is True:
        if not both: raise Refusal("CONTROL_ID/CONTROL_VERSION", code="CONTROL_PAIR_REQUIRED_FOR_GOVERNED_SYSTEM_CONTEXT")
    elif type(a) is tuple and len(a) == 2 and type(a[0]) is str and str.__eq__(a[0], "NOT_APPLICABLE") and _present(a[1]):
        if any(pres): raise Refusal("CONTROL_ID/CONTROL_VERSION", code="CONTROL_PAIR_PRESENT_FOR_NOT_APPLICABLE_CONTEXT")      # contradictory branch
    else: raise Refusal("applicability", code="CONTROL_APPLICABILITY_RESULT_MALFORMED_HELD")

def check_envelope(o: dict, control_applicability=None) -> None:
    if "NEXT_PERMITTED_ACTION" in o:
        raise Refusal("NEXT_PERMITTED_ACTION", code="PERMISSION_FIELD_IN_CONTEXT")   # eligibility is not authorization
    missing = [k for k in ENVELOPE_REQUIRED if o.get(k) is None]
    if missing:
        raise Refusal(",".join(missing), code="ENVELOPE_FIELD_MISSING")
    if o["CONTEXT_DOMAIN"] not in DOMAINS:
        raise Refusal(o["CONTEXT_DOMAIN"], code="UNREGISTERED_CONTEXT_DOMAIN")
    if o["ORIGIN"] not in ("HUMAN_GOVERNANCE", "SYSTEM"):
        raise Refusal(o["ORIGIN"], code="BAD_ORIGIN")
    if o["ORIGIN"] == "HUMAN_GOVERNANCE":
        m = [k for k in HUMAN_MIRROR if o.get(k) is None]
        if m:
            raise Refusal(",".join(m), code="HUMAN_MIRROR_FIELD_MISSING")
    check_lineage(o)
    basis = copy.deepcopy(o)
    _control_pair(o, o["ORIGIN"], control_applicability)
    if o != basis: raise Refusal("envelope", code="CONTROL_APPLICABILITY_ENVELOPE_CHANGED_DURING_CHECK")          # defensive: the accepted input must be exactly what was validated (readback once)

LINEAGE_FIELDS = ("CORRECTS_CONTEXT_ID", "RESPONDS_TO_CONTEXT_ID", "SUPERSEDES_CONTEXT_ID")


def check_lineage(o: dict) -> None:
    """V4 A0/C: CORRECTS_/RESPONDS_TO_/SUPERSEDES_CONTEXT_ID are conditional lineage references to a PRIOR context. When present they must be non-blank strings and may never name the
    context itself (a context is immutable and append-only: it cannot correct, answer or replace itself). Whether the referenced prior context exists is the store's check (not here);
    the source states no further relation, none is invented."""
    for k in LINEAGE_FIELDS:
        if k in o and o[k] is not None:
            if not _present(o[k]): raise Refusal(k, code="CONTEXT_LINEAGE_REF_MALFORMED")
            if o[k] == o.get("DECISION_CONTEXT_ID"): raise Refusal(k, code="CONTEXT_LINEAGE_SELF_REFERENCE")


def verify_drive_mirror(o: dict, read_pinned_revision, content_hash_fn, canonical_object_hash_fn=None) -> dict:
    """V4 F: DRIVE_MIRROR_DIVERGENCE is evaluated against the EXACT pinned DRIVE_REVISION_ID and its mirrored FULL_DECISION_TEXT / CONTENT_HASH, never a later Drive head. Supplied ports (the
    Coder may read Drive but never write it): `read_pinned_revision(DRIVE_FILE_ID, DRIVE_REVISION_ID) -> str` (the pinned revision's text), `content_hash_fn(text) -> str` (the SALIX CONTENT_HASH rule is NOT
    specified by the source, so it is supplied, never defaulted), optional `canonical_object_hash_fn(envelope) -> str`. A pinned-revision text/hash mismatch, a mirror whose own text no longer
    hashes to its CONTENT_HASH, an unrecoverable pinned revision, or a canonical-object mismatch is FAIL-CLOSED (raises); with no canonical hash rule supplied the canonical check is reported
    NOT_PERFORMED, never silently passed. R56 Root167: ONE detached basis is pinned before any supplied port runs and every check uses that basis; if a port mutated the caller's envelope the
    result is refused (the accepted input must be exactly what was verified). A pass is not a gate clearance and creates no authority."""
    basis = copy.deepcopy(o)
    if basis.get("ORIGIN") != "HUMAN_GOVERNANCE": raise Refusal(str(basis.get("ORIGIN")), code="DRIVE_MIRROR_ONLY_FOR_HUMAN_GOVERNANCE")
    m = [k for k in HUMAN_MIRROR if basis.get(k) is None]
    if m: raise Refusal(",".join(m), code="HUMAN_MIRROR_FIELD_MISSING")
    if not (callable(read_pinned_revision) and callable(content_hash_fn)): raise Refusal("ports", code="DRIVE_MIRROR_PORT_INVALID")
    text, want = basis["FULL_DECISION_TEXT"], basis["CONTENT_HASH"]
    try: mirrored_ok = content_hash_fn(text) == want
    except Exception: raise Refusal("content_hash_fn", code="DRIVE_MIRROR_PORT_RAISED")
    if not mirrored_ok: raise Refusal("mirror text vs CONTENT_HASH", code="DRIVE_MIRROR_DIVERGENCE")
    try: pinned = read_pinned_revision(basis["DRIVE_FILE_ID"], basis["DRIVE_REVISION_ID"])
    except Exception: raise Refusal("pinned revision", code="DRIVE_PINNED_REVISION_UNRECOVERABLE")
    if not isinstance(pinned, str): raise Refusal("pinned revision", code="DRIVE_PINNED_REVISION_UNRECOVERABLE")
    try: pinned_ok = pinned == text and content_hash_fn(pinned) == want
    except Exception: raise Refusal("content_hash_fn", code="DRIVE_MIRROR_PORT_RAISED")
    if not pinned_ok: raise Refusal("pinned revision text/hash", code="DRIVE_MIRROR_DIVERGENCE")
    canon = "NOT_PERFORMED_NO_HASH_RULE_SUPPLIED"
    if canonical_object_hash_fn is not None:
        if not callable(canonical_object_hash_fn): raise Refusal("ports", code="DRIVE_MIRROR_PORT_INVALID")
        try: ok = canonical_object_hash_fn(copy.deepcopy(basis)) == basis["CANONICAL_CONTEXT_OBJECT_HASH"]
        except Exception: raise Refusal("canonical_object_hash_fn", code="DRIVE_MIRROR_PORT_RAISED")
        if not ok: raise Refusal("canonical object", code="DRIVE_MIRROR_DIVERGENCE")
        canon = "VERIFIED"
    if o != basis: raise Refusal("envelope", code="DRIVE_MIRROR_ENVELOPE_CHANGED_DURING_CHECK")          # a port changed the caller's envelope: what was verified is not what was supplied
    return {"pinned_revision": "VERIFIED", "canonical_object": canon, "AUTHORITATIVE": False}


def check_status_event(e: dict, context_known: bool) -> None:
    """A status event without its DECISION_CONTEXT_ID is refused (STATUS_WITHOUT_REQUIRED_CONTEXT = FAIL_CLOSED) -- except the
    risk-reducing fail-closed rule handled by fail_closed_transition."""
    missing = [k for k in STATUS_EVENT_REQUIRED if e.get(k) is None]
    if missing:
        raise Refusal(",".join(missing), code="STATUS_EVENT_FIELD_MISSING")
    # R56 BATCH 49 (Coder finding): `context_known` is a flag, not a truthiness test (a str/1 passed as "known"), and the three stamps are TIMESTAMP_UTC (signed INT64; stage_a/timestamps.py), so bool/float/NaN/str are refused BEFORE the status event is built or written (as_of_visible would otherwise refuse them only at read time). EFFECTIVE_AT is typed by the same name convention (a type check only; no value range or epoch floor is introduced).
    if type(context_known) is not bool:
        raise Refusal("context_known", code="STATUS_CONTEXT_FLAG_MALFORMED")
    from ..timestamps import is_ts
    for k in ("CREATED_AT", "AVAILABLE_ASOF", "EFFECTIVE_AT"):
        if k in e and e[k] is not None and not is_ts(e[k]):
            raise Refusal(k, code="STATUS_EVENT_TIMESTAMP_MALFORMED")
    if not context_known:
        raise Refusal(e["DECISION_CONTEXT_ID"], code="STATUS_WITHOUT_REQUIRED_CONTEXT")

def as_of_visible(e: dict, t: int) -> bool:
    """As-of views filter on CREATED_AT / AVAILABLE_ASOF, never retroactive EFFECTIVE_AT."""
    for v in (e.get("CREATED_AT"), e.get("AVAILABLE_ASOF"), t):
        if isinstance(v, bool) or not isinstance(v, int):
            raise Refusal(repr(v), code="AS_OF_TIMESTAMP_MALFORMED")            # missing/malformed stamps fail closed, never compare
    return e["CREATED_AT"] <= t and e["AVAILABLE_ASOF"] <= t

def fail_closed_transition(subject_kind: str, risk_reducing: bool, domain_resolvable: bool) -> dict:
    """FAIL-CLOSED SAFETY RULE: a risk-reducing quarantine/withdrawal is never refused merely because domain metadata cannot be
    resolved; the transition applies, REVIEW/CONTEXT_DOMAIN_RESOLUTION_FAILURE is raised, restoration is prohibited until the
    required governed context exists. A non-risk-reducing transition with unresolved domain is refused."""
    if not risk_reducing:
        if not domain_resolvable:
            raise Refusal(subject_kind, code="CONTEXT_DOMAIN_UNRESOLVED")
        return dict(apply=True, review=None, restoration_allowed=True)
    if domain_resolvable:
        return dict(apply=True, review=None, restoration_allowed=True)
    return dict(apply=True, review="CONTEXT_DOMAIN_RESOLUTION_FAILURE", restoration_allowed=False)


def context_views(contexts, t: int) -> dict:
    """V2 s8 / V4 E: the THREE REQUIRED VIEWS over a SUPPLIED set of Decision Context envelopes (the store/selection owner is not decided here; no field->store correlation is invented).
    AS_KNOWN_THEN(t): ids whose CREATED_AT and AVAILABLE_ASOF are <= t (never EFFECTIVE_AT). CURRENT_CORRECTED: for every context, the TIPS of its CORRECTS_CONTEXT_ID chain over the whole supplied set
    (correction never rewrites the prior context, which stays listed); more than one tip is reported AMBIGUOUS_FORK and NO tip is chosen. CURRENT_GOVERNING: contexts not replaced by any
    SUPERSEDES_CONTEXT_ID (correction does not remove a context from governing). Lineage targets must exist in the set, may not form a cycle, and a corrector/superseder may not be CREATED before its
    target. RESPONDS_TO_ is explanatory lineage only and affects no view. Derived, AUTHORITATIVE=False; creates no authority."""
    if isinstance(t, bool) or not isinstance(t, int): raise Refusal(repr(t), code="AS_OF_TIMESTAMP_MALFORMED")
    by = {}
    for c in contexts:                                        # source iterable consumed ONCE; each element detached AS YIELDED, before any check, so later source mutation cannot mix bases
        if not isinstance(c, dict): raise Refusal(type(c).__name__, code="CONTEXT_ID_MISSING_OR_DUPLICATE")
        c = copy.deepcopy(c)
        i = c.get("DECISION_CONTEXT_ID")
        if not _present(i) or i in by: raise Refusal(repr(i), code="CONTEXT_ID_MISSING_OR_DUPLICATE")
        check_lineage(c); by[i] = c
    corr, sup = {}, {}
    for i, c in by.items():
        for k, into in (("CORRECTS_CONTEXT_ID", corr), ("SUPERSEDES_CONTEXT_ID", sup)):
            tgt = c.get(k)
            if tgt is None: continue
            if tgt not in by: raise Refusal(tgt, code="CONTEXT_LINEAGE_TARGET_UNKNOWN")
            if isinstance(c.get("CREATED_AT"), bool) or not isinstance(c.get("CREATED_AT"), int) or isinstance(by[tgt].get("CREATED_AT"), bool) or not isinstance(by[tgt].get("CREATED_AT"), int):
                raise Refusal(i, code="AS_OF_TIMESTAMP_MALFORMED")
            if c["CREATED_AT"] < by[tgt]["CREATED_AT"]: raise Refusal(i, code="CONTEXT_LINEAGE_CREATED_BEFORE_TARGET")
            into.setdefault(tgt, []).append(i)
    for into in (corr, sup):                                  # cycle check over each lineage relation (target -> referrers)
        for start in by:
            seen, stack = set(), [start]
            while stack:
                n = stack.pop()
                for m in into.get(n, ()):
                    if m == start: raise Refusal(start, code="CONTEXT_LINEAGE_CYCLE")
                    if m not in seen: seen.add(m); stack.append(m)
    def tips(i):
        out, stack, seen = [], [i], set()
        while stack:
            n = stack.pop()
            nxt = corr.get(n, [])
            if not nxt and n != i: out.append(n)
            for m in nxt:
                if m not in seen: seen.add(m); stack.append(m)
        return sorted(out)
    known = sorted(i for i, c in by.items() if as_of_visible(c, t))
    cc = {i: (tips(i) or [i]) for i in sorted(by)}
    return {"AS_KNOWN_THEN": known, "CURRENT_CORRECTED": {i: {"tips": v, "status": "AMBIGUOUS_FORK" if len(v) > 1 else "SINGLE"} for i, v in cc.items()},
            "CURRENT_GOVERNING": sorted(i for i in by if i not in sup), "AUTHORITATIVE": False}
