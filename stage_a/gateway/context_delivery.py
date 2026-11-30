"""R55 (Registry p294, Contract H2): the Gateway-side route that turns STORED Event/Context facts into an H2 EVENT_CONTEXT_DELIVERY_BINDING for a consumer binding. Ordinary factual Event/Context delivery goes THROUGH the Gateway; the consumer never reads the store or calls the resolver.
Flow (all under SUPPLIED ports): H1 consumer binding (`check_h1`) -> a SUPPLIED resolver port (composed outside the Gateway by `ops.context_delivery_wiring.store_resolver`: semantic-use read only, no raw-get fallback) -> H2 fields (`check_h2`) -> `check_h1_h2_agree`. `resolve_both` then refuses BOTH lanes when a requested-context H1 has no matching H2 (or an unrequested one has an H2), before any evaluation, and the final-window outcome stays immutable.
Only source-named H2 fields are produced; AVAILABLE_ASOF is the binding decision cutoff (Contract H2 'AVAILABLE_ASOF / binding decision cutoff'). The two slash-notation items (CONTEXT_PACKAGE_ID / HASH, CONTEXT_OMISSIONS / REASON_CODES) name no separate field in the source: they stay HELD and are listed, never invented; the resolver's withheld list is returned as evidence, not as an H2 field.
NOT proved: that the stored facts are true or provider-admitted, the real codec (D13) or the real factual-semantics validator (the supplied port may be structural), or consumer-side use."""
from ..errors import Refusal
from . import v038 as V
def _ts(x): return isinstance(x, int) and not isinstance(x, bool) and x >= 0
FENCE_KIND = "SNAPSHOT_FENCE"      # the Gateway uses ONLY the frozen half-open snapshot fence (D14); the inclusive decision-cutoff comparator never feeds Gateway inclusion, so it is not a parameter here
def bind_event_context(resolver, h1: dict, *, requirement: str, daily_ident, event_idents, window_start: int, window_end: int, decision_cutoff: int, governed_revision_rule=None) -> dict:
    if not callable(resolver): raise Refusal("resolver", code="H2_CONTEXT_RESOLVER_PORT_UNBOUND_HELD")
    V.check_h1(h1)
    if requirement == "NOT_REQUESTED":
        if V.h1_has_context_request(h1): raise Refusal(str(h1.get("CONTEXT_REQUIREMENT_CLASS")), code="H2_H1_CONTEXT_REQUESTED_BUT_NONE_BOUND")
        return {"h2": None, "state": "NOT_REQUESTED", "held_slots": V.H2_HELD_SLASH_ITEMS, "withheld": []}              # independent context route: the resolver is not called
    if not (_ts(window_start) and _ts(window_end) and window_start <= window_end): raise Refusal("window", code="H2_WINDOW_INVALID")
    r = resolver(requirement, daily_ident, event_idents, decision_cutoff, governed_revision_rule, FENCE_KIND)
    if not isinstance(r, dict) or any(k not in r for k in ("verdict", "daily_context", "used_event_refs", "withheld")) or r["daily_context"] is None: raise Refusal("resolver result", code="H2_CONTEXT_RESOLVER_RESULT_INVALID")
    if r["verdict"] != "USABLE": raise Refusal(r["verdict"], code="H2_CONTEXT_NOT_USABLE")                                 # MULTIPLE_CANDIDATES / NON_AUTHORITATIVE_SELECTION never reach a consumer as delivered fact
    d = r["daily_context"]
    h2 = {"CONSUMER_BINDING_ID": h1["CONSUMER_BINDING_ID"], "CONTEXT_REQUIREMENT_CLASS": d["CONTEXT_REQUIREMENT_CLASS"], "SOURCE_AVAILABILITY_STATE": d["SOURCE_AVAILABILITY_STATE"], "COVERAGE_STATE": d["COVERAGE_STATE"],
          "EVENT_PRESENCE_STATE": d["EVENT_PRESENCE_STATE"], "COVERAGE_BASIS": d["COVERAGE_BASIS"], "REQUESTED_WINDOW_START": window_start, "REQUESTED_WINDOW_END": window_end, "EVENT_RECORD_REFS": list(r["used_event_refs"]), "AVAILABLE_ASOF": decision_cutoff}
    if d.get("APPLICABILITY_MAP_ID") is not None: h2["APPLICABILITY_MAP_ID"], h2["APPLICABILITY_MAP_VERSION"] = d["APPLICABILITY_MAP_ID"], d.get("APPLICABILITY_MAP_VERSION")
    V.check_h1_h2_agree(h1, h2)
    return {"h2": h2, "state": "BOUND", "held_slots": V.H2_HELD_SLASH_ITEMS, "withheld": list(r["withheld"])}
