"""R55: Event/Context delivery carried through the EXISTING final-resolution path (`SimulatedGateway.resolve_window` + `FinalResolutionStore`) into the real FW receiver (`OutcomeSeriesDesk.register_h1/request`) and the same Gateway/final-store the ML lane reads. The validated H1+H2 become part of the identity's GOVERNING pin: same identity + same context = the stored outcome (original context retained); a changed context under the same identity is refused; a genuinely new identity resolves on its own. No raw store read and no resolver call happens on the consumer path.
Limits: single-process SIM FinalResolutionStore; candidate/unadmitted instances; the ML lane is exercised through the same Gateway final-resolution path its `request_binding` reads, not a full `MLConsumerPath.consume` (unchanged); no provider proof; consumer-side USE of the delivered facts beyond identity/pin is NOT claimed."""
import unittest
from stage_a.errors import Refusal
from stage_a.fw import outcome_desk as OD
from stage_a.gateway.h1_record import TypedH1
from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
from .test_boundaries import _gw, _entry, _health, I
from .test_r28_h3 import pkg, ctx
from .test_r50_h1_augmented import h1 as H1
from .test_r13_context_resolver import ev
from . import test_r55_gateway_context_delivery as GD
CTX = GD.CTX
FENCE = 20
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def fwh1(**o): d = dict(CTX, **o); d.setdefault("REQUEST_ID", "rq1"); d["ELIGIBILITY_AS_OF_T"] = o.get("ELIGIBILITY_AS_OF_T", FENCE); return H1(**d)
def mlh1(**o):
    d = H1(**dict(CTX, **o)); d.update(CONSUMER_BINDING_ID="B-ML", CONSUMER_ID="ML", TARGET_CONSUMER="ML", PACKAGE_CLASS="ML_PACKAGE", REQUEST_ID="rq1", ELIGIBILITY_AS_OF_T=FENCE, MANIFEST_OR_DATASET_BINDING_ID="M2", ML_MANIFEST_CLASS="RESEARCH_MANIFEST", GENERATION_AUTHORITY_CLASS="ML_STANDALONE"); return d
class ConsumerContext(unittest.TestCase):
    def rig(self, evs=("E1",)):
        self.r = GD.Route(); self.s = self.r.store(evs=evs); g = _gw(); g.final_store = FinalResolutionStore(); return g
    def h2(self, h1, **kw): return self.r.bind(self.s, h1, **kw)["h2"]
    def win(self, g, ident, h1, h2, rid="rq1", fence=FENCE): return g.resolve_window(rid, ident, _entry(), I, I, 3, fence, _health(), consumer_h1=h1, context_h2=h2)
    def test_fw_context_rides_the_final_resolution_path_into_the_real_desk_and_retry_keeps_the_original_context(self):
        g = self.rig(); h1 = fwh1(); w = FI("FW", "M1", "XAUUSD", "W1"); h2 = self.h2(h1); self.assertEqual(h2["EVENT_RECORD_REFS"], ["E1"])
        o = self.win(g, w, h1, h2); self.assertEqual(g.final_store.evaluations, 1); self.assertEqual(g.final_store.pin_of(w)[-1]["CONTEXT"]["EVENT_RECORD_REFS"], ["E1"])
        d = OD.OutcomeSeriesDesk(g); d.register_h1(TypedH1(h1), identity=w); r = d.request("rq1", pkg(), ctx(), identity=w, consumer_h1=h1, context_h2=h2); self.assertEqual((r.consumer_binding_id, r.delivered), ("B1", False))
        self.assertEqual(self.win(g, w, h1, h2), o); self.assertEqual(g.final_store.evaluations, 1)                       # same identity + same context = stored outcome, no re-evaluation
        self.s.put(ev("E2", rev_at=15, PUBLICLY_AVAILABLE_AT=15, SALIX_RECEIVED_AT=15, AVAILABLE_ASOF=15)); h2b = self.h2(h1, event_idents=["E1", "E2"]); self.assertEqual(h2b["EVENT_RECORD_REFS"], ["E1", "E2"])
        self.assertEqual(code(self.win, g, w, h1, h2b), "RESOLUTION_IDENTITY_PARAMETERS_DIFFER"); self.assertEqual(g.final_store.pin_of(w)[-1]["CONTEXT"]["EVENT_RECORD_REFS"], ["E1"])   # the changed context is refused; the original is retained
        w2 = FI("FW", "M1", "XAUUSD", "W2"); h1b = fwh1(REQUEST_ID="rq2"); h1b["REQUEST_ID"] = "rq2"; self.win(g, w2, h1b, self.h2(h1b, event_idents=["E1", "E2"]), rid="rq2"); self.assertEqual(g.final_store.pin_of(w2)[-1]["CONTEXT"]["EVENT_RECORD_REFS"], ["E1", "E2"])   # a genuinely new identity resolves on its own context
        self.assertEqual(g.final_store.evaluations, 2)
    def test_requested_context_without_an_h2_or_a_stray_or_unbound_h2_is_refused_before_any_pin_or_evaluation(self):
        g = self.rig(); w = FI("FW", "M1", "XAUUSD", "W1"); h1 = fwh1(); h2 = self.h2(h1)
        self.assertEqual(code(self.win, g, w, h1, None), "H2_REQUIRED_FOR_REQUESTED_CONTEXT")                                  # REQUIRED/unknown or unbound context: denied
        self.assertEqual(code(self.win, g, w, None, h2), "CONTEXT_H2_WITHOUT_H1_BINDING")
        plain = H1(ELIGIBILITY_AS_OF_T=FENCE); self.assertEqual(code(self.win, g, w, plain, h2), "H2_SUPPLIED_FOR_UNREQUESTED_CONTEXT")
        self.assertEqual((g.final_store.evaluations, g.final_store.pin_of(w)), (0, None))                                    # nothing pinned, nothing evaluated, nothing stored
    def test_genuine_not_requested_and_unrelated_base_resolution_stay_usable(self):
        g = self.rig(); plain = H1(ELIGIBILITY_AS_OF_T=FENCE); w = FI("FW", "M1", "XAUUSD", "W1")
        self.assertIsNotNone(self.win(g, w, plain, None)); pn = g.final_store.pin_of(w)[-1]; self.assertEqual((pn["CONSUMER_BINDING_ID"], pn["CONTEXT"], pn["H1"]["CONSUMER_BINDING_ID"]), ("B1", None, "B1"))
        wb = FI("FW", "MB", "XAUUSD", "WB"); self.assertIsNotNone(g.resolve_window("rqB", wb, _entry(), I, I, 3, FENCE, _health()))        # BASE: no context arguments at all, unchanged
        self.assertEqual(code(g.resolve_window, "rq1", w, _entry(), I, I, 3, FENCE, _health()), "RESOLUTION_IDENTITY_PARAMETERS_DIFFER")   # a legacy no-context call cannot silently reuse a context-pinned identity
    def test_mismatched_binding_window_cutoff_request_and_future_facts_are_refused_or_excluded(self):
        g = self.rig(); w = FI("FW", "M1", "XAUUSD", "W1"); h1 = fwh1(); h2 = self.h2(h1)
        self.assertEqual(code(self.win, g, w, h1, dict(h2, CONSUMER_BINDING_ID="OTHER")), "H2_BINDING_ID_DIFFERS_FROM_H1")
        self.assertEqual(code(self.win, g, w, h1, dict(h2, AVAILABLE_ASOF=FENCE + 5)), "H2_CUTOFF_DIFFERS_FROM_H1_ELIGIBILITY_AS_OF_T")
        h1c = fwh1(ELIGIBILITY_AS_OF_T=FENCE + 5); self.assertEqual(code(self.win, g, w, h1c, self.h2(h1c)), "CONTEXT_CUTOFF_DIFFERS_FROM_RESOLUTION_FENCE")   # a coherent H1/H2 for ANOTHER fence is not this window's
        self.assertEqual(code(self.win, g, w, fwh1(REQUEST_ID="other"), h2, rid="rq1"), "CONTEXT_H1_REQUEST_ID_DIFFERS")
        self.assertEqual(code(self.win, g, FI("FW", "WRONG", "XAUUSD", "W1"), h1, h2), "IDENTITY_BINDING_DIFFERS_FROM_BINDING")
        self.assertEqual(code(self.win, g, w, h1, dict(h2, COVERAGE_STATE="PARTIAL")), "H2_DISAGREES_WITH_H1_CONTEXT")
        self.s.put(ev("EF", rev_at=30, PUBLICLY_AVAILABLE_AT=30, SALIX_RECEIVED_AT=30, AVAILABLE_ASOF=30)); hf = self.h2(h1, event_idents=["E1", "EF"]); self.assertEqual(hf["EVENT_RECORD_REFS"], ["E1"])   # the future fact is excluded at the H1 fence, then carried as such
        self.assertEqual((g.final_store.evaluations, g.final_store.pin_of(w)), (0, None))
    def test_both_lanes_resolve_separately_with_their_own_context_and_a_cross_lane_h2_is_refused(self):
        g = self.rig(); fw, ml = fwh1(), mlh1(); wf, wm = FI("FW", "M1", "XAUUSD", "W1"), FI("ML", "M2", "XAUUSD", "W1"); hf, hm = self.h2(fw), self.h2(ml)
        self.win(g, wf, fw, hf); self.win(g, wm, ml, hm); self.assertEqual((hf["CONSUMER_BINDING_ID"], hm["CONSUMER_BINDING_ID"]), ("B1", "B-ML"))
        self.assertEqual(g.outcome("rq1", "FW") is not None and g.outcome("rq1", "ML") is not None, True)                     # consumer-local request namespace, both issued
        wm2 = FI("ML", "M2", "XAUUSD", "W9"); self.assertEqual(code(self.win, g, wm2, ml, hf, rid="rq1"), "H2_BINDING_ID_DIFFERS_FROM_H1")
if __name__ == "__main__": unittest.main()
