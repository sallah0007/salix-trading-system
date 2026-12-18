"""R108 item 11 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the strict connected profile is part of the DURABLE plan, so an ordinary reopen cannot strip, downgrade or late-upgrade it.
Manager repro on R107: cut a strict(kind) feed at `planned`, reopen through `compose_connected(expect_strict_loss=True)` WITHOUT the profile (`_profile` None), change broker_time to 'foreign' only at the P2 admission, resume: BOTH completed. Now the plan records `profile`, and `_check_source_contract` (run AND resume, before any effect) holds a plan whose recorded profile differs from the entered one. A historical plan (no profile) is isolated: it resumes on its own non-profile path and is never upgraded in place. NOT claimed: a real provider or an appointed oracle; the facts table and the expected delivery remain SIM fixtures."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_strict_profile as SP, sim_recording as REC, sim_assembly as A
from .test_r107_source import make, run, resume, code, Stop
from .test_r107_facts import table
from .test_r107_profile import ed
PID = SP.PROFILE_ID
def strict(kind): return SP.enter(make(kind), steps=F.STEPS, facts=table(), expected_delivery=ed(kind))
def cut_strict(kind, label):
    f = strict(kind); box = {}
    def st(l):
        if l == label: box["img"] = copy.deepcopy(f.images()); box["w"] = REC.HistoricalWitness.capture("W-" + l, f.rec._astore, include_current=True); raise Stop()
    try: run(f, kind, stages=st)
    except Stop: pass
    return f, box
def plain_reopen(kind, box):
    src = REC.WitnessSource().pin(box["w"]); cls = F.Feed if kind == "fw" else MF.MlFeed
    return cls.compose_connected(copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, expect_strict_loss=True)
def stores(g): return copy.deepcopy({k: dict(v._d) for k, v in g.stores().items()})
def foreign_broker_time(g):
    real = g.w.obs.admit_observation
    def wrapped(facts, pay, av, *a, **k):
        if facts.get("bar_identity") == "P2": facts = dict(facts, broker_time="foreign")
        return real(facts, pay, av, *a, **k)
    g.w.obs.admit_observation = wrapped; return real
class Persisted(unittest.TestCase):
    def test_1_the_plan_records_the_profile_and_a_clean_profile_reopen_completes(self):
        for kind in ("fw", "ml"):
            f, box = cut_strict(kind, "planned"); self.assertEqual(f.plan()["config"]["profile"], PID, kind)
            cls = F.Feed if kind == "fw" else MF.MlFeed; src = REC.WitnessSource().pin(box["w"])
            g = SP.reopen(cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=F.STEPS, facts=table(), expected_delivery=ed(kind))
            self.assertIsNone(code(resume, g, kind), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")
    def test_2_an_ordinary_reopen_without_the_profile_is_held_before_any_effect_even_with_a_foreign_broker_time_at_P2(self):
        for kind in ("fw", "ml"):
            f, box = cut_strict(kind, "planned"); g = plain_reopen(kind, box); self.assertIsNone(getattr(g, "_profile", None)); before = stores(g); foreign_broker_time(g)
            c = code(resume, g, kind); self.assertTrue((c or "").startswith("SIM_STRICT_PROFILE_PERSISTED_PLAN_DIFFERS_FROM_ENTERED_HELD"), (kind, c)); self.assertEqual(stores(g), before, "zero writes")
    def test_3_entering_with_an_unrelated_table_or_delivery_holds_both_through_the_profile(self):
        for kind in ("fw", "ml"):
            f, box = cut_strict(kind, "planned"); cls = F.Feed if kind == "fw" else MF.MlFeed; src = REC.WitnessSource().pin(box["w"])
            t = table(); t["P2"] = dict(t["P2"], broker_time="foreign")
            g = SP.reopen(cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=F.STEPS, facts=t, expected_delivery=ed(kind))
            self.assertEqual(code(resume, g, kind), "SIM_FEED_ADMITTED_FACTS_DIFFER_FROM_SOURCE_FACTS_HELD", kind)
    def test_4_a_historical_plan_is_isolated_never_upgraded_in_place_and_still_completes_on_its_own_path(self):
        for kind in ("fw", "ml"):
            f = make(kind); box = {}
            def st(l, f=f, box=box):
                if l == "planned": box["img"] = copy.deepcopy(f.images()); box["w"] = REC.HistoricalWitness.capture("W", f.rec._astore, include_current=True); raise Stop()
            try: run(f, kind, stages=st)
            except Stop: pass
            self.assertNotIn("profile", f.plan()["config"], "a non-profile plan is byte-compatible: no profile key")
            cls = F.Feed if kind == "fw" else MF.MlFeed; src = REC.WitnessSource().pin(box["w"])
            self.assertEqual(code(SP.reopen, cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=F.STEPS, facts=table(), expected_delivery=ed(kind)), "SIM_STRICT_PROFILE_NOT_IN_THE_DURABLE_PLAN_HELD", kind)
            g = plain_reopen(kind, box); self.assertIsNone(code(resume, g, kind), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")
    def test_5_a_plan_that_records_the_profile_cannot_run_without_entering_it_and_the_label_is_closed(self):
        f = F.Feed.new_connected(F.STEPS, config={"profile": PID}); self.assertTrue((code(f.run) or "").startswith("SIM_STRICT_PROFILE_PERSISTED_PLAN_DIFFERS_FROM_ENTERED_HELD"))
        self.assertEqual(code(F.Feed.new_connected, F.STEPS, config={"profile": "SIM_STRICT_CONNECTED_V0"}), "SIM_FEED_CONFIG_MALFORMED_HELD")
    def test_6_a_mid_run_cut_after_the_first_publication_keeps_the_fence(self):
        for kind in ("fw", "ml"):
            f, box = cut_strict(kind, "published0"); g = plain_reopen(kind, box); self.assertTrue((code(resume, g, kind) or "").startswith("SIM_STRICT_PROFILE_PERSISTED_PLAN_DIFFERS_FROM_ENTERED_HELD"), kind)
if __name__ == "__main__": unittest.main()
