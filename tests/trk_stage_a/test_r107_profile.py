"""R107 decision 1 (YES; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the versioned strict connected profile `SIM_STRICT_CONNECTED_V1` (`sim_strict_profile`): contract, source facts and FULL typed expected delivery are bound TOGETHER on a connected strict feed, are re-required at every run and resume, and a reopen enters the profile atomically; no silent downgrade, no missing independent evidence, no optional partial expectation. LIMITS: supplied synthetic references; the ManifestRegistry requirement (items 10/11) is not part of this profile (OPEN); historical profiles are isolated and unchanged."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_strict_profile as SP, sim_route as SR
from .test_r107_source import make, run, cut_at, resume, code
from .test_r107_facts import table
DF = SR.DF
def reference(kind):
    """an INDEPENDENT clean reference run records what each leg delivered: {(kind, step): expectation}"""
    f = make(kind); exp = {}; orig = f.r.ports["deliver"]
    def deliver(k, d, value, snapshot, intent):
        o = orig(k, d, value, snapshot, intent); step = intent._step
        if k == "FW": exp[(k, step)] = {"bindings_encoded": (DF.encode(o),)}
        else: exp[(k, step)] = {"row_id": o.row_id, "generation_binding_ref": o.generation_binding_ref, "row_eligibility_reason": o.row_eligibility_reason, "row_exclusion_reason": o.row_exclusion_reason, "absence_applied": o.absence_applied, "bindings_encoded": tuple(DF.encode(b) for b in o.bindings)}
        return o
    f.r.ports["deliver"] = deliver; run(f, kind); return exp
EXPS = {k: reference(k) for k in ("fw", "ml")}
def ed(kind): return lambda k, d, step: EXPS[kind][(k, step)]
def strict(kind):
    f = make(kind); return SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=ed(kind))
class Profile(unittest.TestCase):
    def test_1_a_strict_feed_completes_and_a_non_strict_feed_is_unchanged(self):
        for kind in ("fw", "ml"):
            f = strict(kind); self.assertIsNone(code(run, f, kind), kind); self.assertEqual((f.values, f.read()["status"]), ([113.0, 993.0], "COMPLETE_VERIFIED"))
            g = make(kind); self.assertIsNone(code(run, g, kind)); self.assertIsNone(getattr(g, "_profile", None))
    def test_2_each_missing_required_port_holds_before_any_effect_at_run(self):
        for kind in ("fw", "ml"):
            for what, undo in (("source_contract", lambda f: setattr(f, "_contract", None)), ("source_facts", lambda f: setattr(f, "_facts_contract", None)), ("expected_delivery", lambda f: f.r.ports.pop("expected_delivery")), ("expected_delivery", lambda f: f.r.ports.__setitem__("require_expected_delivery", False))):
                f = strict(kind); undo(f); c = code(run, f, kind)
                self.assertEqual(c, "SIM_STRICT_PROFILE_REQUIRED_PORT_MISSING_HELD:" + what, (kind, what)); self.assertEqual(len(f.values), 0)
    def test_3_a_downgraded_or_foreign_profile_label_is_held(self):
        f = strict("fw"); f._profile = "SIM_STRICT_CONNECTED_V0"; self.assertTrue((code(run, f, "fw") or "").startswith("SIM_STRICT_PROFILE_PERSISTED_PLAN_DIFFERS_FROM_ENTERED_HELD"))      # R108 dated edit: the persisted plan now fences a changed label BEFORE the port check (still held, earlier)
    def test_4_enter_needs_a_connected_strict_feed_and_the_full_expectation(self):
        f = F.Feed.new(); self.assertEqual(code(SP.enter, f, steps=F.STEPS, facts=table(), expected_delivery=ed("fw")), "SIM_STRICT_PROFILE_NEEDS_A_CONNECTED_STRICT_FEED_HELD")
        f = make("fw"); self.assertEqual(code(SP.enter, f, steps=F.STEPS, facts=table(), expected_delivery=None), "SIM_STRICT_PROFILE_NEEDS_THE_FULL_EXPECTED_DELIVERY_HELD")
    def test_5_reopen_enters_atomically_and_holds_each_change_at_resume_with_the_clean_resume_completing(self):
        from .test_r107_source import REC
        for kind in ("fw", "ml"):
            from .test_r108_profile import cut_strict; f, box = cut_strict(kind, "planned"); cls = F.Feed if kind == "fw" else MF.MlFeed      # R108 dated edit: the profile is recorded in the plan, so the cut is taken on a strict-profile feed
            def open_(steps=F.STEPS, facts=None):
                src = REC.WitnessSource().pin(box["w"]); return SP.reopen(cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=steps, facts=facts or table(), expected_delivery=ed(kind))
            g = open_(); self.assertEqual(g._profile, SP.PROFILE_ID); self.assertIsNone(code(resume, g, kind), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")
            bad = open_(steps=(("P1", 110.0, 3.0, 8, 20), ("P2", 991.0, 2.0, 10, 21))); self.assertEqual(code(resume, bad, kind), "SIM_FEED_PLAN_DIFFERS_FROM_SOURCE_CONTRACT_HELD", kind)
            t = table(); t["P2"] = dict(t["P2"], source_provider="other"); bad = open_(facts=t); self.assertEqual(code(resume, bad, kind), "SIM_FEED_ADMITTED_FACTS_DIFFER_FROM_SOURCE_FACTS_HELD", kind)
    def test_6_a_substituted_delivery_is_held_by_the_bound_expectation_through_the_feed(self):
        f = make("fw"); bad = {k: dict(v) for k, v in EXPS["fw"].items()}; assert EXPS["fw"], "the reference recorded deliveries"; [bad.__setitem__(k, {"bindings_encoded": ()}) for k in list(bad) if k[0] == "FW"]; SP.enter(f, steps=F.STEPS, facts=table(), expected_delivery=lambda k, d, step: bad[(k, step)])
        c = code(run, f, "fw"); self.assertTrue(c and c.startswith("SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:"), c)
if __name__ == "__main__": unittest.main()
