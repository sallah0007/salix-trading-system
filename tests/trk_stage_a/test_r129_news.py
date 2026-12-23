"""R129 line 5 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no alert policy, no causal inference). Reproduced on 8ec77d59 through the EXISTING route (`EventContextStore` -> `news_hub_v2.resolve_context_from_store` -> `context_delivery.bind_event_context`, FW and ML H1 lanes, XAUUSD, E1/h1 scheduled 5 available 10, daily issued 12, fence 20): (1) changing ONLY the daily GOVERNED_SCOPE or the event INSTRUMENT to EURUSD still bound the identical Gold context, because no request scope ever reached the resolver; (2) omitting E1 from `event_idents` while it is stored gave COMPLETE with events [] identical to an empty store (under NO_EVENT_RECORDED and under EVENTS_PRESENT alike), because completeness was only what the caller named; (3) E1/h2 correcting h1 at availability 11: either revision alone bound the same pin and both named held only as MULTIPLE_CANDIDATES, a correction withheld at the fence was never listed. Why earlier tests missed it: R55/R126 named the identities the test itself had stored and used one scope string ('s') everywhere, so a naming omission and a scope swap were indistinguishable from the correct call. Repair: the requested scope and window reach the resolver; the inventory is enumerated from the store itself (visible event facts in scope and window, an original dropped only when a visible in-scope correction is consumable at the cutoff); the named identities must EQUAL that inventory; a daily presence claim that contradicts the inventory holds; the result is typed with its inventory basis so a reader can tell proven from caller-claimed completeness. NOT BUILT (owner: Manager/governed inventory source): source/class/applicability-map/version/governed-day selection and enrolment per missing event, which this store cannot know; an unaware caller that passes no scope still gets the old, typed CALLER_NAMED_IDENTS_UNPROVEN result."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import context_delivery as CD
from stage_a.ops.context_delivery_wiring import store_resolver
from stage_a.context.event_context_store import EventContextStore as ECS
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r11_both import lane
from .test_r13_context_resolver import ev, daily
from .test_r55_stored_context_route import enc, dec, cols, validator
CTX = dict(ELIGIBILITY_AS_OF_T=20, CONTEXT_REQUIREMENT_CLASS="REQUIRED", SOURCE_AVAILABILITY_STATE="AVAILABLE", COVERAGE_STATE="COMPLETE", EVENT_PRESENCE_STATE="EVENTS_PRESENT", COVERAGE_BASIS="basis")
NOEV = dict(CTX, EVENT_PRESENCE_STATE="NO_EVENT_RECORDED")
def idf(f): return f.get("DAILY_EVENT_STATE_ID") or f["EVENT_ID"] + "/" + f["FACTUAL_PAYLOAD_HASH"]
def E(h="h1", at=10, ins="XAUUSD", sched=5, **o): return ev("E1", h=h, rev_at=at, INSTRUMENT=ins, EVENT_SCHEDULED_AT=sched, PUBLICLY_AVAILABLE_AT=at, SALIX_RECEIVED_AT=at, AVAILABLE_ASOF=at, **o)
def D(scope="XAUUSD", pres="EVENTS_PRESENT", **o): return daily(GOVERNED_SCOPE=scope, ISSUED_AT=12, EVENT_PRESENCE_STATE=pres, **o)
def mk(obj=None, d=None, evs=((E(), None),)):
    obj = obj if obj is not None else InMemoryObjectStore(); s = ECS(obj, encode=enc, decode=dec, identity_of=idf, columns_of=cols, semantic_validator=validator); s.put(D() if d is None else d)
    for e, corr in evs: s.put(e, corrects=corr)
    return s, obj
def bind(s, idents, h1=None, scope="XAUUSD", lane_name="FW", pres="EVENTS_PRESENT"):
    h = h1 or (lane("FW", **dict(CTX, EVENT_PRESENCE_STATE=pres)) if lane_name == "FW" else lane("ML", ml=True, **dict(CTX, EVENT_PRESENCE_STATE=pres)))
    try: return CD.bind_event_context(store_resolver(s), h, requirement="REQUIRED", daily_ident="D", event_idents=idents, window_start=1, window_end=9, scope=scope)
    except Refusal as e: return e.code
    except TypeError: return "SCOPE_PARAMETER_ABSENT"
def ok(r): return isinstance(r, dict) and r.get("state") == "BOUND"
class Scope(unittest.TestCase):
    def test_1_the_gold_control_binds_on_both_lanes_with_the_same_pin_and_a_proven_inventory(self):
        s, _ = mk(); f, m = bind(s, ["E1/h1"]), bind(s, ["E1/h1"], lane_name="ML"); self.assertTrue(ok(f) and ok(m), (f, m)); self.assertEqual((f["h2"]["EVENT_RECORD_REFS"], f["h2"]["AVAILABLE_ASOF"]), (["E1/h1"], 20)); self.assertEqual(f["h2"]["EVENT_RECORD_REFS"], m["h2"]["EVENT_RECORD_REFS"])
    def test_2_changing_only_the_daily_scope_or_the_event_instrument_to_eurusd_no_longer_binds_gold_context(self):
        s, _ = mk(d=D(scope="EURUSD")); r = bind(s, ["E1/h1"]); self.assertEqual(r, "CONTEXT_DAILY_SCOPE_DIFFERS_FROM_REQUEST_HELD")
        s, _ = mk(evs=((E(ins="EURUSD"), None),)); r = bind(s, ["E1/h1"]); self.assertEqual(r, "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD", "an EURUSD event is not in the Gold inventory and cannot be named into it"); self.assertEqual(bind(s, [], pres="EVENTS_PRESENT"), "DAILY_PRESENCE_CONTRADICTS_WINDOW_INVENTORY_HELD")
        s, _ = mk(d=D(scope="EURUSD"), evs=((E(ins="EURUSD"), None),)); self.assertTrue(ok(bind(s, ["E1/h1"], scope="EURUSD")), "the same stored shape is EURUSD context for an EURUSD request only"); self.assertEqual(bind(s, ["E1/h1"]), "CONTEXT_DAILY_SCOPE_DIFFERS_FROM_REQUEST_HELD")
class Omission(unittest.TestCase):
    def test_3_omitting_a_stored_event_is_held_under_both_presence_claims_and_a_real_quiet_day_still_binds(self):
        s, _ = mk(); self.assertEqual(bind(s, []), "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD")
        s, _ = mk(d=D(pres="NO_EVENT_RECORDED")); self.assertEqual(bind(s, [], pres="NO_EVENT_RECORDED"), "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD", "E1 omitted under a NO_EVENT_RECORDED claim"); self.assertEqual(bind(s, ["E1/h1"], pres="NO_EVENT_RECORDED"), "DAILY_PRESENCE_CONTRADICTS_EVENTS", "named E1 contradicts the quiet claim (existing control)")
        s, _ = mk(d=D(pres="NO_EVENT_RECORDED"), evs=()); r = bind(s, [], pres="NO_EVENT_RECORDED"); self.assertTrue(ok(r), r); s2, _ = mk(evs=()); self.assertEqual(bind(s2, []), "DAILY_PRESENCE_CONTRADICTS_WINDOW_INVENTORY_HELD")
    def test_4_an_event_outside_the_window_is_not_required_and_an_unreadable_scheduled_time_is_held(self):
        s, _ = mk(d=D(pres="NO_EVENT_RECORDED"), evs=((E(sched=50), None),)); self.assertTrue(ok(bind(s, [], pres="NO_EVENT_RECORDED")), "scheduled outside 1..9: not in this window's inventory")
        s, _ = mk(evs=((E(sched="x"), None),)); self.assertEqual(bind(s, ["E1/h1"]), "CONTEXT_INVENTORY_EVENT_TIME_UNKNOWN_HELD")
    def test_5_the_result_says_whether_completeness_was_proven_or_only_named(self):
        from stage_a.context import news_hub_v2 as N
        s, _ = mk(); r = N.resolve_context_from_store(s, "REQUIRED", "D", ["E1/h1"], 20, None, "SNAPSHOT_FENCE", scope="XAUUSD", window=(1, 9)); self.assertEqual((r["inventory"]["basis"], r["inventory"]["identities"]), ("STORE_ENUMERATION_IN_SCOPE_AND_WINDOW", ["E1/h1"]))
        self.assertEqual(bind(s, ["E1/h1"])["inventory_basis"], "STORE_ENUMERATION_IN_SCOPE_AND_WINDOW")
        unaware = CD.bind_event_context(store_resolver(s), lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=["E1/h1"], window_start=1, window_end=9); self.assertEqual(unaware["inventory_basis"], "CALLER_NAMED_IDENTS_UNPROVEN", "a caller that passes no scope gets a typed, not a silent, result")
class Corrections(unittest.TestCase):
    def pair(self, at2=11, obj=None): return mk(obj, evs=((E("h1"), None), (E("h2", at=at2), "E1/h1")))
    def test_6_both_revisions_named_hold_and_either_alone_no_longer_binds_the_same_pin(self):
        s, _ = self.pair(); self.assertEqual(bind(s, ["E1/h1", "E1/h2"]), "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD"); self.assertEqual(bind(s, ["E1/h1"]), "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD", "the superseded original is not the current record")
        r = bind(s, ["E1/h2"]); self.assertTrue(ok(r), r); self.assertEqual(r["h2"]["EVENT_RECORD_REFS"], ["E1/h2"])
    def test_7_the_corrected_pin_is_the_same_after_two_fresh_restarts(self):
        s, obj = self.pair(); first = bind(s, ["E1/h2"])["h2"]["EVENT_RECORD_REFS"]
        for _ in range(2):
            s2 = ECS(obj, encode=enc, decode=dec, identity_of=idf, columns_of=cols, semantic_validator=validator); self.assertEqual(bind(s2, ["E1/h2"])["h2"]["EVENT_RECORD_REFS"], first); self.assertEqual(bind(s2, ["E1/h1"]), "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD")
    def test_8_a_correction_available_only_at_the_fence_is_withheld_with_its_reason_and_the_original_stays_current(self):
        s, _ = self.pair(at2=20); self.assertEqual(bind(s, ["E1/h1"]), "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD", "the withheld correction must be NAMED so its reason is recorded")
        r = bind(s, ["E1/h1", "E1/h2"]); self.assertTrue(ok(r), r); self.assertEqual(r["h2"]["EVENT_RECORD_REFS"], ["E1/h1"]); self.assertEqual([(w[0], w[1]) for w in r["withheld"]], [("E1", "REVISION_NOT_YET_AVAILABLE")])
if __name__ == "__main__": unittest.main()
