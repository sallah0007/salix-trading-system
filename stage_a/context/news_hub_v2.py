"""News Hub Event/Context V2 legality rules (sections 1-2, 9.0, 9.2A) as pure validators. Field lists come from the operative
document (Drive 1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw, read read-only). Ingestion/coverage production is NOT built: that is the
News Hub component's implementation, which is not in this repository. Byte encodings are not defined by the source (D13)."""
from typing import Optional
from ..errors import Refusal

REQ = ("REQUIRED", "OPTIONAL", "NOT_REQUESTED")
SRC = ("AVAILABLE", "UNAVAILABLE", "NOT_EVALUATED")
COV = ("COMPLETE", "PARTIAL", "DELAYED", "UNKNOWN", "NOT_EVALUATED")
PRES = ("EVENTS_PRESENT", "NO_EVENT_RECORDED", "UNKNOWN", "NOT_EVALUATED")

CUTOFF_KINDS = ("DECISION_CUTOFF", "SNAPSHOT_FENCE")
def _past(stamp: int, cutoff: int, cutoff_kind) -> bool:
    """True when `stamp` is NOT consumable at `cutoff`. NewsHub V2 states ACTUAL / revised values are consumable only when their availability is <= DECISION CUTOFF (equality consumable). The Tracker snapshot fence is separately HALF-OPEN
    (available_asof < SNAPSHOT_FENCE_TS; equality excluded). The source states NO relation between a consumer's decision cutoff and a Tracker snapshot fence, so none is assumed: the caller MUST declare which comparator applies."""
    if cutoff_kind == "DECISION_CUTOFF": return stamp > cutoff
    if cutoff_kind == "SNAPSHOT_FENCE": return stamp >= cutoff
    raise Refusal(str(cutoff_kind), code="CUTOFF_KIND_UNDECLARED")

from ..timestamps import is_ts
def actual_available_asof(actual_present: bool, publicly_available_at: Optional[int], salix_received_at: Optional[int],
                          decision_cutoff: int, cutoff_kind=None) -> Optional[int]:
    """ACTUAL_AVAILABLE_ASOF = max(ACTUAL_PUBLICLY_AVAILABLE_AT, ACTUAL_SALIX_RECEIVED_AT) (NewsHub V2 p146). Missing either while ACTUAL is present => fail closed. The source applies the governed TIME_NORMALISATION_ID BEFORE the max: no normalisation
    table exists here, so the inputs are taken as ALREADY normalised (unadmitted; nothing here proves it). Consumable per the declared `cutoff_kind`: DECISION_CUTOFF (source: <= cutoff) or SNAPSHOT_FENCE (Tracker half-open: strictly before). The source
    states no relation between a decision cutoff and a snapshot fence; none is assumed or invented, and an undeclared kind is refused. (Supersedes the R21 note that treated the cutoff AS the fence.)"""
    if type(actual_present) is not bool: raise Refusal("actual_present", code="ACTUAL_PRESENCE_MALFORMED")      # R56: a truthy str/int must not select a branch
    if not actual_present:
        return None
    if publicly_available_at is None or salix_received_at is None:
        raise Refusal("ACTUAL present without both availability timestamps", code="ACTUAL_NOT_CAUSALLY_CONSUMABLE")
    if not all(is_ts(x) for x in (publicly_available_at, salix_received_at, decision_cutoff)): raise Refusal("availability stamps", code="ACTUAL_TIMESTAMP_MALFORMED")      # R56: a NaN stamp or NaN cutoff made `>`/`>=` False, i.e. CONSUMABLE (look-ahead fail-open); bool/float/negative also refused
    asof = max(publicly_available_at, salix_received_at)
    if _past(asof, decision_cutoff, cutoff_kind):
        raise Refusal("ACTUAL not consumable at the cutoff", code="ACTUAL_AFTER_CUTOFF")
    return asof

def check_dimensions(req, src, cov, pres, coverage_basis=None, optional_degraded_policy_ref=None,
                     prior_coverage_contains_window: Optional[bool] = None, prior_coverage_issued_at: Optional[int] = None,
                     decision_cutoff: Optional[int] = None, cutoff_kind=None) -> str:
    """Returns USABLE or raises. Encodes the section-2 LEGALITY lines and the section-9.3 test matrix.
    `cutoff_kind` (R56 Root153) selects the prior-coverage comparator: DECISION_CUTOFF => prior ISSUED_AT <= cutoff (section 2 'ISSUED_AT <= decision cutoff');
    SNAPSHOT_FENCE => strictly before; None => the legacy direct-helper default (strict), unchanged. Any other value refuses CUTOFF_KIND_UNDECLARED."""
    if cutoff_kind is not None and cutoff_kind not in CUTOFF_KINDS: raise Refusal(str(cutoff_kind), code="CUTOFF_KIND_UNDECLARED")
    for v, dom in ((req, REQ), (src, SRC), (cov, COV), (pres, PRES)):
        if v not in dom:
            raise Refusal(str(v), code="BAD_CONTEXT_DIMENSION")
    if pres == "NO_EVENT_RECORDED" and cov != "COMPLETE":
        raise Refusal("NO_EVENT_RECORDED requires COMPLETE", code="NO_EVENT_WITHOUT_COMPLETE")
    if cov == "COMPLETE" and (coverage_basis is None or (type(coverage_basis) is str and not coverage_basis.strip())):      # R132 item 6: a whitespace-only basis is no basis
        raise Refusal("COMPLETE requires exact COVERAGE_BASIS", code="COMPLETE_WITHOUT_BASIS")
    if src == "UNAVAILABLE" and cov == "COMPLETE":
        ok = prior_coverage_contains_window is True and prior_coverage_issued_at is not None and decision_cutoff is not None \
             and (prior_coverage_issued_at <= decision_cutoff if cutoff_kind == "DECISION_CUTOFF" else prior_coverage_issued_at < decision_cutoff)
        if not ok:
            raise Refusal("UNAVAILABLE+COMPLETE needs a prior immutable coverage object containing the window",
                          code="UNAVAILABLE_COMPLETE_INVALID")
    if req == "NOT_REQUESTED":
        return "USABLE"
    if req == "REQUIRED":
        # PROPOSED (source gives only UNKNOWN => fail closed): anything short of AVAILABLE + COMPLETE fails closed for REQUIRED.
        # PARTIAL/DELAYED are legal objects but not a satisfied REQUIREMENT; the contract is silent, so fail closed (D14).
        # (UNAVAILABLE + COMPLETE reaches here only after the prior-coverage-object check above passed.)
        if cov != "COMPLETE" or pres in ("UNKNOWN", "NOT_EVALUATED") or src == "NOT_EVALUATED" or (src == "UNAVAILABLE" and cov != "COMPLETE"):
            raise Refusal("REQUIRED context not AVAILABLE+COMPLETE", code="REQUIRED_CONTEXT_FAIL_CLOSED")
        return "USABLE"
    degraded = pres in ("UNKNOWN", "NOT_EVALUATED") or cov != "COMPLETE" or src != "AVAILABLE"
    if degraded and optional_degraded_policy_ref is None:
        raise Refusal("OPTIONAL alone is not permission to degrade", code="OPTIONAL_DEGRADED_WITHOUT_POLICY")
    return "USABLE"

def daily_record_joinable(issued_at: int, bar_or_decision_time: int, cutoff_kind=None) -> bool:
    """NEWS-03: default (cutoff_kind None) = the record's ISSUED_AT must be STRICTLY before the fence; issued exactly at the fence is excluded (half-open, legacy contract unchanged).
    R56 Root153: with the declared kind DECISION_CUTOFF the source rule is 'may not join EARLIER than ISSUED_AT' (9.2A) => joinable when ISSUED_AT <= cutoff; SNAPSHOT_FENCE stays strict."""
    if not all(is_ts(x) for x in (issued_at, bar_or_decision_time)): raise Refusal("daily record times", code="DAILY_RECORD_TIME_MALFORMED")
    if cutoff_kind not in (None,) + CUTOFF_KINDS: raise Refusal(str(cutoff_kind), code="CUTOFF_KIND_UNDECLARED")
    return bar_or_decision_time >= issued_at if cutoff_kind == "DECISION_CUTOFF" else bar_or_decision_time > issued_at

def missing_daily_record() -> str:
    """A missing DAILY_EVENT_STATE_RECORD is UNKNOWN / alarm, never a quiet-day inference."""
    return "UNKNOWN"

# ---- R13: EVENT_RECORD (9.0) and DAILY_EVENT_STATE_RECORD (9.2A) validators + a deterministic context resolver ---------------------------------------------
# Source: News Hub V2 (Drive 1GSaxvVSkRmJDOgr7SqbPO2vHmuWEASVHzmn6Nuc5Ehw) sections 1-6, 9.0, 9.2A, 9.3; the pre-union list 9.1 and legacy 9.2 are historical and are not used
# except 9.2 as the legacy->V2 input mapping. 'A / B' entries in the source are modelled as 'either name'. Prose-only entries ('MISSINGNESS / STALENESS STATE',
# 'REVISION / CORRECTION LINEAGE', 'GOVERNING_MANIFEST_OR_PACKAGE_ID / HASH') have no token key names and are NOT enforced (no key invented).
# This is the market Event/Context resolver; it is NOT Decision Context (governance) and grants no authority. The Gateway's strict AVAILABLE_ASOF < SNAPSHOT_FENCE_TS
# binding rule is untouched: this resolver applies the document's own '<= decision cutoff' wording to ITS causal view only (D14 records the difference).
KNOWABILITY = ("OBSERVED", "MODELED_VALIDATED", "MODELED_EXPLORATORY", "UNKNOWN")
EVENT_REQUIRED = (("EVENT_ID", "EVENT_RECORD_ID"), ("EVENT_TYPE", "EVENT_CLASS"), ("SOURCE_ID",), ("SOURCE_PROVIDER_ID", "PROVIDER_ID"),
                  ("SOURCE_VERSION", "SOURCE_VINTAGE"), ("SOURCE_CONTRACT_VERSION",), ("INSTRUMENT", "MARKET", "CONTEXT_SCOPE"), ("EVENT_SCHEDULED_AT",),
                  ("SCHEDULE_VINTAGE",), ("SCHEDULE_CLOCK_DOMAIN",), ("VALUE_VINTAGE",), ("RELEASE_NUMBER",), ("REVISION_ID", "REVISION_SEQ"),
                  ("REVISION_AVAILABLE_AT",), ("PUBLICLY_AVAILABLE_AT",), ("SALIX_RECEIVED_AT",), ("AVAILABLE_ASOF",), ("SOURCE_TIMEZONE",),
                  ("TIME_NORMALISATION_ID",), ("KNOWABILITY_MODE",), ("FACTUAL_PAYLOAD_HASH",), ("QUALITY_STATE",), ("SOURCE_CONTRACT_STATE",), ("CAUSAL_AVAILABILITY",))
DAILY_REQUIRED = ("DAILY_EVENT_STATE_ID", "GOVERNED_SCOPE", "GOVERNED_DAY", "ISSUED_AT", "CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE",
                  "EVENT_PRESENCE_STATE", "COVERAGE_BASIS", "RECORD_HASH")
LEGACY_COVERAGE = {"COVERED_WITH_EVENTS": ("AVAILABLE", "COMPLETE", "EVENTS_PRESENT", True), "COVERED_NO_EVENTS": ("AVAILABLE", "COMPLETE", "NO_EVENT_RECORDED", True)}

def _has(rec, names): return any(rec.get(n) is not None for n in names)

TS_FIELDS = ("REVISION_AVAILABLE_AT", "PUBLICLY_AVAILABLE_AT", "SALIX_RECEIVED_AT", "AVAILABLE_ASOF")
ACTUAL_TS_FIELDS = ("ACTUAL_PUBLICLY_AVAILABLE_AT", "ACTUAL_SALIX_RECEIVED_AT", "ACTUAL_AVAILABLE_ASOF")
# Per-value availability stamps (News Hub V2 sec 9.0 conditional list + legacy body; paraphrased, not copied): a consensus/previous value is consumable only with its own
# available-as-of stamp; a value present WITHOUT its stamp is unverified => withheld (fail closed).
VALUE_STAMPS = (("CONSENSUS_VALUE", "CONSENSUS", "CONSENSUS_AVAILABLE_ASOF"), ("PREVIOUS", "PREVIOUS", "PREVIOUS_AVAILABLE_ASOF"))
KNOWN_REVISION_RULES = ("HIGHEST_REVISION_SEQ",)

def _is_ts(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)

def _need_ts(rec: dict, names, code: str) -> None:
    bad = [n for n in names if not _is_ts(rec.get(n))]
    if bad:
        raise Refusal(",".join(bad), code=code)

# Registry (S4) p293 names these four interpretive labels and adds "or equivalent": ONLY the four named tokens are enforced (exact, case-insensitive, as a field name or a top-level string value); the unenumerated equivalents are NOT guessed (held: needs an owner list).
INTERPRETIVE_LABELS = ("BULLISH_FOR_GOLD", "BEARISH_FOR_GOLD", "CAUSED_MOVE", "MAJOR_MOVE")
def check_event_record(rec: dict) -> None:
    if not isinstance(rec, dict):
        raise Refusal("event record not a mapping", code="EVENT_RECORD_MALFORMED")
    bad = [k for k in rec if str(k).upper() in INTERPRETIVE_LABELS] + [v for v in rec.values() if isinstance(v, str) and v.strip().upper() in INTERPRETIVE_LABELS]
    if bad:
        raise Refusal(",".join(map(str, bad)), code="EVENT_RECORD_INTERPRETIVE_LABEL")      # Registry p293: event maintenance may not write interpretive labels into factual event truth
    missing = [("/".join(g)) for g in EVENT_REQUIRED if not _has(rec, g)]
    if missing:
        raise Refusal(",".join(missing), code="EVENT_RECORD_FIELD_MISSING")
    if rec["KNOWABILITY_MODE"] not in KNOWABILITY:
        raise Refusal(str(rec["KNOWABILITY_MODE"]), code="BAD_KNOWABILITY_MODE")
    _need_ts(rec, TS_FIELDS, "EVENT_TIMESTAMP_MALFORMED")                                 # missing / non-integer / bool causal stamps fail closed
    if _has(rec, ("ACTUAL_VALUE", "ACTUAL")):
        need = [k for k in ACTUAL_TS_FIELDS if rec.get(k) is None]
        if need:
            raise Refusal(",".join(need), code="ACTUAL_NOT_CAUSALLY_CONSUMABLE")             # fail closed for authority-bearing use
        _need_ts(rec, ACTUAL_TS_FIELDS, "EVENT_TIMESTAMP_MALFORMED")
        if rec["ACTUAL_AVAILABLE_ASOF"] != max(rec["ACTUAL_PUBLICLY_AVAILABLE_AT"], rec["ACTUAL_SALIX_RECEIVED_AT"]):
            raise Refusal("ACTUAL_AVAILABLE_ASOF", code="ACTUAL_AVAILABLE_ASOF_NOT_MAX_OF_PUBLIC_AND_RECEIPT")
    for a, b, stamp in VALUE_STAMPS:
        if rec.get(stamp) is not None and not _is_ts(rec[stamp]):
            raise Refusal(stamp, code="EVENT_TIMESTAMP_MALFORMED")
    if rec.get("IMPACT_RATING") is not None and rec.get("IMPACT_RATING_VINTAGE") is None:
        raise Refusal("IMPACT_RATING", code="IMPACT_RATING_WITHOUT_VINTAGE")

def check_daily_record(rec: dict) -> None:
    if not isinstance(rec, dict):
        raise Refusal("daily record not a mapping", code="DAILY_RECORD_MALFORMED")
    if "NO_EVENT_RECORDED" in rec:
        raise Refusal("NO_EVENT_RECORDED", code="NO_EVENT_RECORDED_IS_A_VALUE_NOT_A_BOOLEAN_FIELD")
    missing = [k for k in DAILY_REQUIRED if rec.get(k) is None]
    if missing:
        raise Refusal(",".join(missing), code="DAILY_RECORD_FIELD_MISSING")
    if not _is_ts(rec["ISSUED_AT"]):
        raise Refusal("ISSUED_AT", code="DAILY_TIMESTAMP_MALFORMED")
    if rec.get("PRIOR_COVERAGE_ISSUED_AT") is not None and not _is_ts(rec["PRIOR_COVERAGE_ISSUED_AT"]):
        raise Refusal("PRIOR_COVERAGE_ISSUED_AT", code="DAILY_TIMESTAMP_MALFORMED")
    if not (rec.get("SOURCE_SET") is not None or rec.get("SOURCE_POLICY_VERSION") is not None):
        raise Refusal("SOURCE_SET/SOURCE_POLICY_VERSION", code="DAILY_RECORD_FIELD_MISSING")
    # R52 (News Hub V2 s9.2A, re-read from the live source): "OMISSIONS / DELAYS / REASON_CODES" is a REQUIRED item. The source writes it in slash notation and names no single field, so the repo's existing slash convention (as for SOURCE_SET / SOURCE_POLICY_VERSION) is used: at least ONE of the three must be PRESENT; an empty list is a stated empty set, absence is not. APPLICABILITY_MAP_ID / APPLICABILITY_MAP_VERSION is one pair "where applicability mapping is used": a half-present pair cannot satisfy it. Whether applicability mapping is used is the Gateway's fact, so a wholly absent pair stays legal (no default invented).
    if not (rec.get("OMISSIONS") is not None or rec.get("DELAYS") is not None or rec.get("REASON_CODES") is not None):
        raise Refusal("OMISSIONS/DELAYS/REASON_CODES", code="DAILY_RECORD_FIELD_MISSING")
    if (rec.get("APPLICABILITY_MAP_ID") is None) != (rec.get("APPLICABILITY_MAP_VERSION") is None):
        raise Refusal("APPLICABILITY_MAP_ID/APPLICABILITY_MAP_VERSION", code="DAILY_RECORD_CONDITIONAL_GROUP_INCOMPLETE")
    req = rec["CONTEXT_REQUIREMENT_CLASS"]
    if req not in REQ:
        raise Refusal(str(req), code="BAD_CONTEXT_DIMENSION")
    # Record legality only (section 2 lines + conditional OPTIONAL_DEGRADED_POLICY_REF). 'Is this usable for a REQUIRED consumer' is a consumer decision (resolve_context).
    check_dimensions("OPTIONAL" if req == "OPTIONAL" else "NOT_REQUESTED", rec["SOURCE_AVAILABILITY_STATE"], rec["COVERAGE_STATE"], rec["EVENT_PRESENCE_STATE"],
                     rec["COVERAGE_BASIS"], rec.get("OPTIONAL_DEGRADED_POLICY_REF"), rec.get("PRIOR_COVERAGE_OBJECT_REF") is not None,
                     rec.get("PRIOR_COVERAGE_ISSUED_AT"), rec["ISSUED_AT"], "DECISION_CUTOFF")   # R56 Root157: prior coverage may not be issued AFTER this record (<=); the source states no strict prior < record relation, none invented

def event_consumable(ev: dict, cutoff: int, cutoff_kind=None):
    """(consumable: bool, reason). Every causal stamp must be a verified integer that is NOT past the cutoff under the DECLARED `cutoff_kind`: DECISION_CUTOFF => stamp <= cutoff (NewsHub V2 p146/185/187/231); SNAPSHOT_FENCE => stamp < cutoff (Tracker half-open,
    equality excluded). The source states no relation between the two and none is assumed; an undeclared kind is refused. Stamps: REVISION_AVAILABLE_AT (sec 9.0 revision rule), PUBLICLY_AVAILABLE_AT and SALIX_RECEIVED_AT (sec 9.0 keeps them distinct and forbids backfilling a
    publicly-earlier fact into an earlier SALIX state), the general AVAILABLE_ASOF, and ACTUAL_AVAILABLE_ASOF when ACTUAL is present. The check that AVAILABLE_ASOF is not earlier than max(PUBLIC, RECEIPT) is a fail-closed DERIVATION, NOT a source formula.
    Per-value stamps gate consensus/previous: unstamped => withheld. Malformed/missing stamps raise rather than compare. Which comparator the actual Tracker/Gateway caller must use is UNBOUND until that boundary is source-bound."""
    if not _is_ts(cutoff):
        raise Refusal("decision cutoff", code="CUTOFF_MALFORMED")
    check_event_record(ev)                                                              # never rely on the caller having validated
    if _past(ev["REVISION_AVAILABLE_AT"], cutoff, cutoff_kind):
        return False, "REVISION_NOT_YET_AVAILABLE"
    if _past(ev["PUBLICLY_AVAILABLE_AT"], cutoff, cutoff_kind):
        return False, "PUBLICLY_NOT_YET_AVAILABLE"
    if _past(ev["SALIX_RECEIVED_AT"], cutoff, cutoff_kind):
        return False, "SALIX_NOT_YET_RECEIVED"
    if _past(ev["AVAILABLE_ASOF"], cutoff, cutoff_kind):
        return False, "AVAILABLE_ASOF_AFTER_CUTOFF"
    if ev["AVAILABLE_ASOF"] < max(ev["PUBLICLY_AVAILABLE_AT"], ev["SALIX_RECEIVED_AT"]):
        return False, "AVAILABLE_ASOF_BEFORE_PUBLIC_OR_RECEIPT"
    if _has(ev, ("ACTUAL_VALUE", "ACTUAL")) and _past(ev["ACTUAL_AVAILABLE_ASOF"], cutoff, cutoff_kind):
        return False, "ACTUAL_NOT_YET_AVAILABLE"
    for a, b, stamp in VALUE_STAMPS:
        if _has(ev, (a, b)):
            if ev.get(stamp) is None:
                return False, stamp + "_MISSING_VALUE_UNVERIFIED"
            if _past(ev[stamp], cutoff, cutoff_kind):
                return False, stamp + "_AFTER_CUTOFF"
    return True, ""

def event_scope(ev):
    for n in ("INSTRUMENT", "MARKET", "CONTEXT_SCOPE"):
        if ev.get(n) is not None: return ev[n]
    return None
def resolve_context(requirement: str, daily_record, event_records, decision_cutoff: int, governed_revision_rule: Optional[str] = None, cutoff_kind=None, *, scope=None) -> dict:
    """Deterministic view of context at a decision cutoff. Never infers a quiet day: a missing or not-yet-issued daily record is UNKNOWN, and for REQUIRED it refuses.
    The supplied daily record and every event record are VALIDATED here (check_daily_record / event_consumable -> check_event_record), not trusted to the caller.
    Revisions: News Hub V2 gives no revision-selection rule; the frozen Tracker architecture (sec 7A, raw DOCX 15mPi14mG5MAOerZTnhbWfWXwcOIpzWsA) says that when several causally
    valid, non-equivalent candidates exist and NO GOVERNED deterministic rule authorizes one, the resolver returns MULTIPLE_CANDIDATES / REQUIRE_EXPLICIT_SELECTION. So by default
    (governed_revision_rule=None) distinct payloads for one event id => multiple_candidates; only a caller-supplied rule NAME that this module implements ('HIGHEST_REVISION_SEQ') selects, and then the verdict is NON_AUTHORITATIVE_SELECTION (never USABLE): the rule's governed
    ref/version is a named gap, so a caller string is not proof of governed selection (selection_rule_verified is always False here). Consumers must use consumer_events()."""
    if cutoff_kind not in CUTOFF_KINDS: raise Refusal(str(cutoff_kind), code="CUTOFF_KIND_UNDECLARED")        # declared up front: never depends on whether an event happens to be present
    if requirement not in REQ:
        raise Refusal(str(requirement), code="BAD_CONTEXT_DIMENSION")
    if not _is_ts(decision_cutoff):
        raise Refusal("decision cutoff", code="CUTOFF_MALFORMED")
    if governed_revision_rule is not None and governed_revision_rule not in KNOWN_REVISION_RULES:
        raise Refusal(str(governed_revision_rule), code="UNKNOWN_REVISION_RULE")
    if requirement == "NOT_REQUESTED":
        return {"verdict": "USABLE", "coverage": "NOT_REQUESTED", "exhaustive": False, "events": [], "withheld": [], "multiple_candidates": [], "selection_rule": None,
                "selection_rule_verified": False, "admission": ADMISSION_STATE}
    if daily_record is None:
        if requirement == "REQUIRED":
            raise Refusal("daily record missing", code="REQUIRED_CONTEXT_FAIL_CLOSED")
        raise Refusal("OPTIONAL with no joinable daily record", code="OPTIONAL_DEGRADED_WITHOUT_POLICY")     # UNKNOWN is never quiet-day inference
    check_daily_record(daily_record)
    if not daily_record_joinable(daily_record["ISSUED_AT"], decision_cutoff, cutoff_kind):
        if requirement == "REQUIRED":
            raise Refusal("daily record not yet issued", code="REQUIRED_CONTEXT_FAIL_CLOSED")
        raise Refusal("OPTIONAL with no joinable daily record", code="OPTIONAL_DEGRADED_WITHOUT_POLICY")
    check_dimensions(requirement, daily_record["SOURCE_AVAILABILITY_STATE"], daily_record["COVERAGE_STATE"], daily_record["EVENT_PRESENCE_STATE"],
                     daily_record.get("COVERAGE_BASIS"), daily_record.get("OPTIONAL_DEGRADED_POLICY_REF"),
                     daily_record.get("PRIOR_COVERAGE_OBJECT_REF") is not None, daily_record.get("PRIOR_COVERAGE_ISSUED_AT"), decision_cutoff, cutoff_kind)
    if scope is not None:      # R129: the daily record and every named event must belong to the REQUESTED scope; a record for another instrument is a hold, never bound as this instrument's context
        if type(scope) is not str or not scope: raise Refusal(str(scope), code="CONTEXT_SCOPE_INVALID")
        if daily_record["GOVERNED_SCOPE"] != scope: raise Refusal("%s!=%s" % (daily_record["GOVERNED_SCOPE"], scope), code="CONTEXT_DAILY_SCOPE_DIFFERS_FROM_REQUEST_HELD")
        for ev in event_records:
            check_event_record(ev)
            if event_scope(ev) != scope: raise Refusal("%s!=%s" % (event_scope(ev), scope), code="CONTEXT_EVENT_SCOPE_DIFFERS_FROM_REQUEST_HELD")
    by_id = {}
    for ev in event_records:
        check_event_record(ev)
        by_id.setdefault(ev.get("EVENT_ID") or ev.get("EVENT_RECORD_ID"), []).append(ev)
    used, withheld, multi, rule_selected = [], [], [], False
    for eid in sorted(by_id, key=str):
        avail = []
        for ev in by_id[eid]:
            ok, why = event_consumable(ev, decision_cutoff, cutoff_kind)
            if ok:
                avail.append(ev)
            else:
                withheld.append((eid, why))
        if not avail:
            continue
        distinct = {e["FACTUAL_PAYLOAD_HASH"] for e in avail}
        if len(distinct) == 1:
            used.append(avail[0])
            continue
        if governed_revision_rule is None:
            multi.append(eid)                                                            # REQUIRE_EXPLICIT_SELECTION: no governed rule authorizes a choice
            continue
        top = max(e.get("REVISION_SEQ", 0) for e in avail)
        cands = [e for e in avail if e.get("REVISION_SEQ", 0) == top]
        if len({e["FACTUAL_PAYLOAD_HASH"] for e in cands}) > 1:
            multi.append(eid)
        else:
            used.append(cands[0])
            rule_selected = True
    if daily_record["EVENT_PRESENCE_STATE"] == "NO_EVENT_RECORDED" and used:
        # DERIVATION (fail-closed, not a source clause): a COMPLETE no-event attestation cannot coexist with a consumable event in the same view; the source says late
        # information creates a CORRECTING daily record, it never silently coexists.
        raise Refusal("NO_EVENT_RECORDED with consumable events", code="DAILY_PRESENCE_CONTRADICTS_EVENTS")
    if multi:
        verdict = "MULTIPLE_CANDIDATES"                                                  # REQUIRE_EXPLICIT_SELECTION: never readable as USABLE by an unaware consumer
    elif rule_selected:
        verdict = "NON_AUTHORITATIVE_SELECTION"                                          # a caller string chose among distinct payloads; no governed rule ref/version is verified
    else:
        verdict = "USABLE"
    return {"verdict": verdict, "coverage": daily_record["COVERAGE_STATE"], "exhaustive": daily_record["COVERAGE_STATE"] == "COMPLETE",
            "events": used, "withheld": withheld, "multiple_candidates": multi, "selection_rule": governed_revision_rule, "selection_rule_verified": False,
            "admission": ADMISSION_STATE}

def resolve_context_from_store(store, requirement: str, daily_ident, event_idents, decision_cutoff: int, governed_revision_rule: Optional[str] = None, cutoff_kind=None, *, scope=None, window=None, source_policy=None, coverage_members=None) -> dict:
    """R55 (integrated caller): the OWNING route from stored Event/Context facts to the resolver. Every fact is read ONLY through `EventContextStore.get_for_semantic_use` (pinned raw bytes, detached validation, exact-None success): there is NO raw `get` fallback here.
    Fail-closed: store not an EventContextStore -> CONTEXT_STORE_NOT_SUPPLIED; semantic port unbound -> EVENT_CONTEXT_SEMANTIC_USE_HELD_NO_VALIDATION_PORT (checked BEFORE any read, so an unbound port cannot be bypassed by naming no fact); a NAMED fact that is absent/hidden-pending -> CONTEXT_NAMED_FACT_ABSENT (not 'no daily record'); a non-dict decoded fact -> CONTEXT_FACT_NOT_A_RECORD.
    NOT_REQUESTED touches the store not at all (the independent context route is preserved). Raw/history/forensic reads (`get`, `corrections_of`, `source`) are unchanged. Declared-edge / cutoff / currentness / late-actual / coverage rules are `resolve_context`'s, unchanged.
    The semantic port is SUPPLIED: the four-token / check_event_record style checker is structural only, not a complete governed factual-semantics validator; its real instance and the store's codec (D13) remain source-owned HELD."""
    from .event_context_store import EventContextStore
    if requirement == "NOT_REQUESTED": return resolve_context(requirement, None, [], decision_cutoff, governed_revision_rule, cutoff_kind)
    if not isinstance(store, EventContextStore): raise Refusal("store", code="CONTEXT_STORE_NOT_SUPPLIED")
    if not store.semantic_port_bound: raise Refusal("semantic port", code="EVENT_CONTEXT_SEMANTIC_USE_HELD_NO_VALIDATION_PORT")
    if not isinstance(event_idents, (list, tuple)) or any(not (isinstance(i, str) and i) for i in event_idents) or len(set(event_idents)) != len(event_idents) or not (daily_ident is None or (isinstance(daily_ident, str) and daily_ident)): raise Refusal("idents", code="CONTEXT_IDENTS_INVALID")
    def one(i):
        f = store.get_for_semantic_use(i)
        if f is None: raise Refusal(i, code="CONTEXT_NAMED_FACT_ABSENT")
        if not isinstance(f, dict): raise Refusal(i, code="CONTEXT_FACT_NOT_A_RECORD")
        return f
    daily = None if daily_ident is None else one(daily_ident)
    if scope is not None and daily is not None and daily.get("GOVERNED_SCOPE") != scope: raise Refusal("%s!=%s" % (daily.get("GOVERNED_SCOPE"), scope), code="CONTEXT_DAILY_SCOPE_DIFFERS_FROM_REQUEST_HELD")      # R129: the daily record's scope is judged before the inventory, so a swapped scope is named as such
    ss = daily.get("SOURCE_SET") if daily is not None and type(daily.get("SOURCE_SET")) is list else None
    if ss is not None and (not ss or any(type(x) is not str or not x.strip() or x != x.strip() for x in ss)): raise Refusal(str(ss), code="CONTEXT_SOURCE_SET_EMPTY_OR_BLANK_HELD")      # R132 item 6: an empty or blank list excludes EVERY event and so could prove a quiet day
    pol = None
    if source_policy is not None:
        if daily is None: raise Refusal("daily", code="CONTEXT_SOURCE_SET_UNRESOLVED_HELD")
        pol = resolve_source_set(daily.get("SOURCE_SET"), source_policy); ss = pol[0]
        if daily.get("EVENT_PRESENCE_STATE") == "NO_EVENT_RECORDED" and (coverage_members is None or frozenset(tuple(x) for x in coverage_members) != ss): raise Refusal("members %s covered %s" % (sorted(ss), None if coverage_members is None else sorted(tuple(x) for x in coverage_members)), code="CONTEXT_QUIET_DAY_WITHOUT_MEMBER_COVERAGE_HELD")
    got = {}
    def one_ev(i):
        f = one(i); got[id(f)] = i
        if ss is not None and not in_source_set(f, ss): raise Refusal("%s %s" % (i, contributor(f)), code="CONTEXT_EVENT_SOURCE_NOT_IN_DAILY_SOURCE_SET_HELD")      # R130
        return f
    inv = None
    if window is not None:
        if scope is None or type(window) not in (tuple, list) or len(window) != 2 or not all(_is_ts(x) for x in window) or window[0] > window[1]: raise Refusal("window", code="CONTEXT_INVENTORY_WINDOW_INVALID")
        inv = window_inventory(store, scope, window, decision_cutoff, cutoff_kind, source_set=ss)
        if set(event_idents) != set(inv["identities"]):
            miss = sorted(set(inv["identities"]) - set(event_idents)); extra = sorted(set(event_idents) - set(inv["identities"]))
            raise Refusal("not named %s; named but not in the inventory %s" % (miss, extra), code="CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD")
        if daily is not None and daily.get("EVENT_PRESENCE_STATE") == "EVENTS_PRESENT" and not inv["identities"]: raise Refusal("EVENTS_PRESENT", code="DAILY_PRESENCE_CONTRADICTS_WINDOW_INVENTORY_HELD")
    facts = [one_ev(i) for i in event_idents]; by = {}
    for f in facts: by.setdefault(f.get("EVENT_ID") or f.get("EVENT_RECORD_ID"), set()).add(contributor(f))
    amb = sorted(str(e) for e, c in by.items() if len(c) > 1)
    if amb: raise Refusal(amb[0], code="CONTEXT_EVENT_CONTRIBUTORS_AMBIGUOUS_HELD")      # R130: one event id named from two independent contributors (provider or dataset): never chosen by caller order; the exact refs are preserved only by naming one contributor
    r = resolve_context(requirement, daily, facts, decision_cutoff, governed_revision_rule, cutoff_kind, scope=scope)
    if inv is not None: r["inventory"] = inv      # without a requested window no key is added (the result stays equal to the direct resolver's); the binder types the missing basis
    r["stored_fact_identities"] = {"daily": daily_ident, "events": list(event_idents)}
    if pol is not None: r["source_set_resolution"] = {"members": sorted(pol[0]), "event_class": pol[1], "map_version": pol[2], "policy_version": pol[3]}
    r["daily_context"] = None if daily is None else {k: daily.get(k) for k in ("CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE", "COVERAGE_BASIS", "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF")}
    r["used_event_refs"] = sorted(str(e.get("EVENT_ID") or e.get("EVENT_RECORD_ID")) for e in r["events"])
    if window is not None: r["used_event_refs"] = sorted(got[id(e)] for e in r["events"])      # R129: with an inventory the pin names the EXACT stored revision selected (its identity), never the logical event id that two revisions share
    return r

def contributor(f): return (f.get("SOURCE_PROVIDER_ID") or f.get("PROVIDER_ID"), f.get("SOURCE_ID"), f.get("DATASET_ID"))      # R131: the dataset is part of the contributor (two datasets of one source are two stored claims)
def in_source_set(f, source_set):
    """R130 (SIM assumption, source-owned): a daily record whose SOURCE_SET is a LIST admits an event whose provider id, or provider/source-id pair, is a member; any other SOURCE_SET value is not judged here."""
    if type(source_set) is frozenset: return contributor(f) in source_set      # R132: a POLICY-resolved set is EXACT (provider, source, dataset) triples: never a provider wildcard, never a substring
    p, sid = contributor(f)[:2]; return p in source_set or ("%s/%s" % (p, sid)) in source_set
def resolve_source_set(value, policy):
    """R132 item 6 (SIM; NOT an appointed source policy; real enrolment stays source-owned): the daily SOURCE_SET is resolved through an INDEPENDENT, versioned SIM policy {"version", "sets": {id: {"event_class", "map_version", "members": [{"provider","source","dataset"}]}}} into EXACT members. Returns (frozenset of triples, event_class, map_version, policy_version). An unknown id, a non-string value, an empty or blank or wildcard member, or a duplicate member is a typed hold: a value that is not understood is never 'not judged'."""
    def bad(w): raise Refusal(str(w), code="CONTEXT_SOURCE_SET_UNRESOLVED_HELD")
    if type(policy) is not dict or set(policy) != {"version", "sets"} or type(policy["version"]) is not str or not policy["version"].strip() or type(policy["sets"]) is not dict: bad("policy")
    if type(value) is not str or value not in policy["sets"]: bad(value)
    e = policy["sets"][value]
    if type(e) is not dict or set(e) != {"event_class", "map_version", "members"} or not all(type(e[k]) is str and e[k].strip() for k in ("event_class", "map_version")) or type(e["members"]) not in (list, tuple) or not e["members"]: bad(value)
    out = []
    for m in e["members"]:
        if type(m) is not dict or set(m) != {"provider", "source", "dataset"} or any(type(v) is not str or not v.strip() or v != v.strip() or "*" in v for v in m.values()): bad(m)
        out.append((m["provider"], m["source"], m["dataset"]))
    if len(set(out)) != len(out): bad("duplicate member")
    return frozenset(out), e["event_class"], e["map_version"], policy["version"]
def window_inventory(store, scope, window, cutoff, cutoff_kind, source_set=None):
    """R129: the INDEPENDENT window inventory, enumerated from the store itself (never from the caller's names): every visible event fact in `scope` whose scheduled time lies in [window[0], window[1]]. An in-scope event with an unreadable scheduled time is a hold (it cannot be placed in or out of the window). An original is dropped from the inventory only when a visible correction in scope is consumable at the cutoff; a correction not yet consumable (e.g. at the fence) leaves the original in and is itself listed with its reason. Source, class, map, version and governed-day selection stay with the governed inventory source: this is the SIM derivation from what the store holds."""
    ids, why = [], {}; evs = {}
    for ident in store.visible_identities():
        f = store.get(ident)
        if not isinstance(f, dict) or f.get("DAILY_EVENT_STATE_ID") is not None or not (f.get("EVENT_ID") or f.get("EVENT_RECORD_ID")): continue
        if event_scope(f) != scope: continue
        if source_set is not None and not in_source_set(f, source_set): continue      # R130: another source's event is not in this daily record's source set
        t = f.get("EVENT_SCHEDULED_AT")
        if not _is_ts(t): raise Refusal(ident, code="CONTEXT_INVENTORY_EVENT_TIME_UNKNOWN_HELD")
        if window[0] <= t <= window[1]: evs[ident] = f
    for ident, f in evs.items():
        sup = [c for c in store.corrections_of(ident) if c in evs and event_consumable(evs[c], cutoff, cutoff_kind)[0]]
        if sup: why[ident] = "SUPERSEDED_BY:" + ",".join(sup)
        else: ids.append(ident)
    return {"basis": "STORE_ENUMERATION_IN_SCOPE_AND_WINDOW", "identities": sorted(ids), "superseded": why, "scope": scope, "window": list(window)}

ADMISSION_STATE = "STRUCTURAL_ONLY_NOT_PROVIDER_OR_SOURCE_ADMITTED"

def consumer_events(result: dict) -> list:
    """The ONLY sanctioned way for a consumer to take events from a resolution. Refuses anything that is not plainly USABLE (MULTIPLE_CANDIDATES, NON_AUTHORITATIVE_SELECTION),
    and a REQUIRED consumer must additionally hold a provider/source admission, which this module cannot supply (structural validation only): see 'admission'."""
    if not isinstance(result, dict) or result.get("verdict") != "USABLE":
        raise Refusal(str(result.get("verdict") if isinstance(result, dict) else type(result).__name__), code="CONTEXT_NOT_CONSUMER_RELIANCE_SAFE")
    return list(result["events"])
