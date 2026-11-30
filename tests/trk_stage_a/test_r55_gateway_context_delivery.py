"""R55 (Registry p294 / Contract H2): ordinary factual Event/Context reaches FW/ML THROUGH the Gateway route: stored facts -> semantic-use read -> resolver -> H2 -> H1/H2 agreement -> `resolve_both` (pair-validated before any evaluation; final-window outcomes immutable).
Supplied ports only: test JSON codec (not D13), structural validator (not a complete factual-semantics validator), SIM store. CONTEXT_PACKAGE_ID/HASH and CONTEXT_OMISSIONS/REASON_CODES stay HELD (source names no separate fields). Not a consumer-side use proof."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import v038 as V, context_delivery as CD
from stage_a.ops.context_delivery_wiring import store_resolver
from stage_a.context.event_context_store import EventContextStore as ECS
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r11_both import lane, ids, refused
from .test_r13_context_resolver import ev, daily
from .test_r55_stored_context_route import enc, dec, ident, cols, validator
CTX = dict(CONTEXT_REQUIREMENT_CLASS="REQUIRED", SOURCE_AVAILABILITY_STATE="AVAILABLE", COVERAGE_STATE="COMPLETE", EVENT_PRESENCE_STATE="EVENTS_PRESENT", COVERAGE_BASIS="basis")
K = dict(cutoff_kind="SNAPSHOT_FENCE")
def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
class Route(unittest.TestCase):
    def store(self, sv=validator, d=None, evs=("E1",)):
        s = ECS(InMemoryObjectStore(), encode=enc, decode=dec, identity_of=ident, columns_of=cols, semantic_validator=sv); s.put(daily() if d is None else d)
        for e in evs: s.put(ev(e))
        return s
    def bind(self, s, h1=None, **kw):
        a = dict(requirement="REQUIRED", daily_ident="D", event_idents=["E1"], window_start=1, window_end=9, decision_cutoff=20); a.update(kw)
        return CD.bind_event_context(store_resolver(s), h1 or lane("FW", **CTX), **a)
    def test_genuine_stored_context_builds_a_valid_h2_that_agrees_with_h1_and_resolves_both_lanes(self):
        s = self.store(); fw, ml = lane("FW", **CTX), lane("ML", ml=True, **CTX); bf, bm = self.bind(s, fw), self.bind(s, ml)
        self.assertEqual((bf["state"], bf["h2"]["EVENT_RECORD_REFS"], bf["h2"]["AVAILABLE_ASOF"], bf["h2"]["CONSUMER_BINDING_ID"]), ("BOUND", ["E1"], 20, fw["CONSUMER_BINDING_ID"])); V.check_h2(bf["h2"]); self.assertEqual(bf["held_slots"], V.H2_HELD_SLASH_ITEMS)
        a, b = ids(); fw["CONSUMER_BINDING_ID"], ml["CONSUMER_BINDING_ID"] = "cb-FW", "cb-ML"; bf, bm = self.bind(s, fw), self.bind(s, ml)
        r = V.resolve_both(V.FinalResolutionStore(), fw, ml, a, b, lambda: "fw-out", lambda: "ml-out", bf["h2"], bm["h2"]); self.assertEqual((r["FW"][0], r["ML"][0]), ("RESOLVED", "RESOLVED"))
    def test_unbound_semantic_port_missing_fact_and_not_usable_context_deliver_nothing(self):
        self.assertEqual(code(self.bind, self.store(None)), "EVENT_CONTEXT_SEMANTIC_USE_HELD_NO_VALIDATION_PORT")                 # no raw-get fallback
        self.assertEqual(code(self.bind, self.store(), event_idents=["GHOST"]), "CONTEXT_NAMED_FACT_ABSENT")
        self.assertEqual(code(self.bind, self.store(d=daily(COVERAGE_STATE="PARTIAL"), evs=()), h1=lane("FW", **dict(CTX, COVERAGE_STATE="PARTIAL")), event_idents=[]), "REQUIRED_CONTEXT_FAIL_CLOSED")
    def test_multiple_candidate_revisions_are_never_delivered_as_fact(self):
        idf = lambda f: f.get("DAILY_EVENT_STATE_ID") or f["EVENT_ID"] + "/" + f["FACTUAL_PAYLOAD_HASH"]
        s = ECS(InMemoryObjectStore(), encode=enc, decode=dec, identity_of=idf, columns_of=cols, semantic_validator=validator); s.put(daily()); s.put(ev("E1", h="h1")); s.put(ev("E1", h="h2"))
        self.assertEqual(code(self.bind, s, event_idents=["E1/h1", "E1/h2"]), "H2_CONTEXT_NOT_USABLE")                                       # distinct payloads, no governed selection rule
    def test_the_gateway_fixes_the_half_open_fence_kind_and_an_unbound_or_malformed_resolver_holds(self):
        seen = []
        def spy(*a): seen.append(a[-1]); return store_resolver(self.store())(*a)
        CD.bind_event_context(spy, lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=["E1"], window_start=1, window_end=9, decision_cutoff=20); self.assertEqual(seen, ["SNAPSHOT_FENCE"])
        self.assertEqual(code(CD.bind_event_context, None, lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=[], window_start=1, window_end=2, decision_cutoff=3), "H2_CONTEXT_RESOLVER_PORT_UNBOUND_HELD")
        self.assertEqual(code(CD.bind_event_context, lambda *a: {"verdict": "USABLE"}, lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=[], window_start=1, window_end=2, decision_cutoff=3), "H2_CONTEXT_RESOLVER_RESULT_INVALID")
    def test_h1_h2_disagreement_and_wrong_requirement_are_refused(self):
        s = self.store()
        self.assertEqual(code(self.bind, s, h1=lane("FW", **dict(CTX, COVERAGE_STATE="PARTIAL"))), "H2_DISAGREES_WITH_H1_CONTEXT")
        self.assertEqual(code(self.bind, s, h1=lane("FW", **dict(CTX, CONTEXT_REQUIREMENT_CLASS="OPTIONAL"))), "H2_DISAGREES_WITH_H1_CONTEXT")
        self.assertEqual(code(self.bind, s, window_start=9, window_end=1), "H2_WINDOW_INVALID"); self.assertEqual(code(CD.bind_event_context, store_resolver(s), lane("FW", **CTX), requirement="NOT_REQUESTED", daily_ident=None, event_idents=[], window_start=1, window_end=2, decision_cutoff=3), "H2_H1_CONTEXT_REQUESTED_BUT_NONE_BOUND")
    def test_resolve_both_refuses_both_lanes_before_evaluation_on_missing_stray_or_mismatched_h2(self):
        s = self.store(); fw, ml = lane("FW", **CTX), lane("ML", ml=True, **CTX); fw["CONSUMER_BINDING_ID"], ml["CONSUMER_BINDING_ID"] = "cb-FW", "cb-ML"; hf, hm = self.bind(s, fw)["h2"], self.bind(s, ml)["h2"]; a, b = ids(); called = []
        def run(h1f, h1m, *h2):
            st = V.FinalResolutionStore(); out = refused(V.resolve_both, st, h1f, h1m, a, b, lambda: called.append("fw"), lambda: called.append("ml"), *h2); return out, st
        c, st = run(fw, ml); self.assertEqual(c, "H2_REQUIRED_FOR_REQUESTED_CONTEXT"); self.assertEqual(called, [])
        c, _ = run(fw, ml, hf, None); self.assertEqual(c, "H2_REQUIRED_FOR_REQUESTED_CONTEXT")
        c, _ = run(fw, ml, hm, hm); self.assertEqual(c, "H2_BINDING_ID_DIFFERS_FROM_H1")                                                  # a lane's H2 belongs to the OTHER lane
        c, _ = run(fw, ml, dict(hf, COVERAGE_STATE="PARTIAL"), hm); self.assertEqual(c, "H2_DISAGREES_WITH_H1_CONTEXT")
        c, _ = run(lane("FW"), lane("ML", ml=True), hf, None); self.assertEqual(c, "H2_SUPPLIED_FOR_UNREQUESTED_CONTEXT")
        self.assertEqual(called, [])                                                                                                      # no lane evaluated on any pair defect
    def test_no_context_binding_is_unchanged_and_not_requested_never_touches_the_store(self):
        fw, ml = lane("FW"), lane("ML", ml=True); a, b = ids(); r = V.resolve_both(V.FinalResolutionStore(), fw, ml, a, b, lambda: 1, lambda: 2); self.assertEqual((r["FW"][0], r["ML"][0]), ("RESOLVED", "RESOLVED"))
        def boom(*a): raise AssertionError("resolver called")
        r = CD.bind_event_context(boom, lane("FW"), requirement="NOT_REQUESTED", daily_ident=None, event_idents=[], window_start=1, window_end=2, decision_cutoff=3); self.assertEqual((r["state"], r["h2"]), ("NOT_REQUESTED", None))
    def test_immutable_final_outcome_survives_a_later_context_change(self):
        s = self.store(); fw, ml = lane("FW", **CTX), lane("ML", ml=True, **CTX); fw["CONSUMER_BINDING_ID"], ml["CONSUMER_BINDING_ID"] = "cb-FW", "cb-ML"; hf, hm = self.bind(s, fw)["h2"], self.bind(s, ml)["h2"]; a, b = ids(); st = V.FinalResolutionStore()
        V.resolve_both(st, fw, ml, a, b, lambda: "fw-1", lambda: "ml-1", hf, hm); r2 = V.resolve_both(st, fw, ml, a, b, lambda: "CHANGED", lambda: "CHANGED", hf, hm); self.assertEqual((r2["FW"][1], r2["ML"][1]), ("fw-1", "ml-1"))
if __name__ == "__main__": unittest.main()
