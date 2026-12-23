"""R55 (Registry p294, Contract H2): the Gateway-side route that turns STORED Event/Context facts into an H2 EVENT_CONTEXT_DELIVERY_BINDING for a consumer binding. Ordinary factual Event/Context delivery goes THROUGH the Gateway; the consumer never reads the store or calls the resolver.
Flow (all under SUPPLIED ports): H1 consumer binding (`check_h1`) -> a SUPPLIED resolver port (composed outside the Gateway by `ops.context_delivery_wiring.store_resolver`: semantic-use read only, no raw-get fallback) -> H2 fields (`check_h2`) -> `check_h1_h2_agree`. `resolve_both` then refuses BOTH lanes when a requested-context H1 has no matching H2 (or an unrequested one has an H2), before any evaluation, and the final-window outcome stays immutable.
Only source-named H2 fields are produced; AVAILABLE_ASOF is the binding cutoff (Contract H2) and, because this route uses SNAPSHOT_FENCE, it IS the governing H1 ELIGIBILITY_AS_OF_T (an optional caller cutoff must equal it or the route refuses); the evaluated requirement must equal the H1 class. The two slash-notation items (CONTEXT_PACKAGE_ID / HASH, CONTEXT_OMISSIONS / REASON_CODES) name no separate field in the source: they stay HELD and are listed, never invented; the resolver's withheld list is returned as evidence, not as an H2 field.
NOT proved: that the stored facts are true or provider-admitted, the real codec (D13) or the real factual-semantics validator (the supplied port may be structural), or consumer-side use."""
from ..errors import Refusal
from . import v038 as V
def _ts(x): return isinstance(x, int) and not isinstance(x, bool) and x >= 0
FENCE_KIND = "SNAPSHOT_FENCE"      # the Gateway uses ONLY the frozen half-open snapshot fence (D14); the inclusive decision-cutoff comparator never feeds Gateway inclusion, so it is not a parameter here
def bind_event_context(resolver, h1: dict, *, requirement: str, daily_ident, event_idents, window_start: int, window_end: int, decision_cutoff=None, governed_revision_rule=None, scope=None, scope_required=False) -> dict:
    if scope_required is True and requirement != "NOT_REQUESTED" and scope is None: raise Refusal("scope", code="CONTEXT_SCOPE_AUTHORITY_MISSING_HELD")      # R130: a strict caller never receives an unscoped, unproven inventory
    if not callable(resolver): raise Refusal("resolver", code="H2_CONTEXT_RESOLVER_PORT_UNBOUND_HELD")
    V.check_h1(h1)
    if requirement == "NOT_REQUESTED":
        if V.h1_has_context_request(h1): raise Refusal(str(h1.get("CONTEXT_REQUIREMENT_CLASS")), code="H2_H1_CONTEXT_REQUESTED_BUT_NONE_BOUND")
        return {"h2": None, "state": "NOT_REQUESTED", "held_slots": V.H2_HELD_SLASH_ITEMS, "withheld": []}              # independent context route: the resolver is not called
    if h1.get("CONTEXT_REQUIREMENT_CLASS") != requirement: raise Refusal("%r!=%r" % (requirement, h1.get("CONTEXT_REQUIREMENT_CLASS")), code="H2_REQUIREMENT_DIFFERS_FROM_H1")   # the evaluated requirement is the H1 binding's, never a caller flag; refused BEFORE any resolver work
    cutoff = h1["ELIGIBILITY_AS_OF_T"]                                                  # this route chooses SNAPSHOT_FENCE, so its fence is the governing H1 ELIGIBILITY_AS_OF_T (Contract H1 / H2 binding cutoff)
    if not _ts(cutoff): raise Refusal(str(cutoff), code="H2_H1_ELIGIBILITY_AS_OF_T_NOT_A_TIMESTAMP")
    if decision_cutoff is not None and decision_cutoff != cutoff: raise Refusal("%r!=%r" % (decision_cutoff, cutoff), code="H2_CUTOFF_DIFFERS_FROM_H1_ELIGIBILITY_AS_OF_T")
    if not (_ts(window_start) and _ts(window_end) and window_start <= window_end): raise Refusal("window", code="H2_WINDOW_INVALID")
    r = resolver(requirement, daily_ident, event_idents, cutoff, governed_revision_rule, FENCE_KIND) if scope is None else resolver(requirement, daily_ident, event_idents, cutoff, governed_revision_rule, FENCE_KIND, scope=scope, window=(window_start, window_end))      # R129: a REQUESTED scope (the instrument) and the requested window travel to the resolver, which compares the daily record and every event with the scope and the named events with an independently enumerated window inventory
    if not isinstance(r, dict) or any(k not in r for k in ("verdict", "daily_context", "used_event_refs", "withheld")) or r["daily_context"] is None: raise Refusal("resolver result", code="H2_CONTEXT_RESOLVER_RESULT_INVALID")
    if r["verdict"] != "USABLE": raise Refusal(r["verdict"], code="H2_CONTEXT_NOT_USABLE")                                 # MULTIPLE_CANDIDATES / NON_AUTHORITATIVE_SELECTION never reach a consumer as delivered fact
    d = r["daily_context"]
    if not isinstance(d, dict) or not isinstance(r["used_event_refs"], (list, tuple)) or not isinstance(r["withheld"], (list, tuple)) or any(k not in d for k in ("CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE", "COVERAGE_BASIS")): raise Refusal("resolver result", code="H2_CONTEXT_RESOLVER_RESULT_INVALID")      # R57 step 2C: a malformed resolver result refuses with the named code (a missing key was a bare KeyError)
    if d.get("CONTEXT_REQUIREMENT_CLASS") != requirement: raise Refusal(str(d.get("CONTEXT_REQUIREMENT_CLASS")), code="H2_RESOLVER_CLASS_DIFFERS_FROM_REQUIREMENT")   # the output may not advertise a class other than the one evaluated
    h2 = {"CONSUMER_BINDING_ID": h1["CONSUMER_BINDING_ID"], "CONTEXT_REQUIREMENT_CLASS": d["CONTEXT_REQUIREMENT_CLASS"], "SOURCE_AVAILABILITY_STATE": d["SOURCE_AVAILABILITY_STATE"], "COVERAGE_STATE": d["COVERAGE_STATE"],
          "EVENT_PRESENCE_STATE": d["EVENT_PRESENCE_STATE"], "COVERAGE_BASIS": d["COVERAGE_BASIS"], "REQUESTED_WINDOW_START": window_start, "REQUESTED_WINDOW_END": window_end, "EVENT_RECORD_REFS": list(r["used_event_refs"]), "AVAILABLE_ASOF": cutoff}
    if d.get("APPLICABILITY_MAP_ID") is not None: h2["APPLICABILITY_MAP_ID"], h2["APPLICABILITY_MAP_VERSION"] = d["APPLICABILITY_MAP_ID"], d.get("APPLICABILITY_MAP_VERSION")
    for k in ("OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF"):                # source-named conditional refs carried from the stored record verbatim (neither invented nor accepted as qualification proof)
        if d.get(k) is not None: h2[k] = d[k]
    V.check_h1_h2_agree(h1, h2)
    return {"h2": h2, "state": "BOUND", "held_slots": V.H2_HELD_SLASH_ITEMS, "withheld": list(r["withheld"]), "inventory_basis": (r.get("inventory") or {}).get("basis", "CALLER_NAMED_IDENTS_UNPROVEN")}      # R129: a reader sees whether completeness was proven from an independent inventory or only claimed by the caller's names
