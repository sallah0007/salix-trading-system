"""R107 07/08/09 (S2; B01-B03 D7 D13 D14 D17 TR-03/10/12; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R106 (Manager): the numeric contract alone allowed all 12 whole-feed changes to source_provider, raw_source_version, broker_utc_rule, schema_version, broker_time or utc_time (fresh and reopen) to complete. R107: `Feed.bind_source_facts` (opt-in, explicit table) compares the EXACT stored facts of every observation with an independently supplied table after each admission, for adopted prefixes and at resume, before any dependent effect; a stored observation outside the table is held. LIMITS (named): the table is supplied, not a governed or versioned provider source; event/server/units/vintage fields beyond the nine recorded facts, duplicate/cross-source/late/correction semantics and the retention decision table are NOT built here and are listed OPEN in the closeout."""
import copy, unittest
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_assembly as A
from .test_r107_source import make, run, cut_at, reopen, resume, code, LABELS
FIELDS = ("source_provider", "raw_source_version", "broker_utc_rule", "schema_version", "broker_time", "utc_time")
def table(inst="XAUUSD", tf="H1"):
    real = A.facts; t = {bar: dict(real(timeframe=tf, bar_identity=bar, instrument=inst)) for bar, *_ in F.STEPS}
    t["P4"] = dict(real(timeframe="H4", bar_identity="P4", instrument=inst)); return t      # P4 is the AUXILIARY H4 observation, not a plan step: it is in the table so it is verified, and `_verify_admitted` still counts only plan bars
class patched_facts:
    def __init__(self, field, bars=None): self.field, self.bars = field, bars
    def __enter__(self):
        self.real = A.facts; real = self.real; field, bars = self.field, self.bars
        A.facts = lambda **k: dict(real(**k), **{field: "CHANGED-" + field}) if bars is None or k.get("bar_identity") in bars else real(**k)
    def __exit__(self, *a): A.facts = self.real
def bound(kind):
    f = make(kind); f.bind_source_facts(table()); return f
class Whole(unittest.TestCase):
    def test_1_the_clean_feed_with_the_bound_table_completes_on_both_feeds(self):
        for kind in ("fw", "ml"):
            f = bound(kind); self.assertIsNone(code(run, f, kind), kind); self.assertEqual((f.values, f.read()["status"]), ([113.0, 993.0], "COMPLETE_VERIFIED"))
    def test_2_each_of_the_six_whole_feed_changes_is_held_on_a_fresh_run_on_both_feeds_with_no_final(self):
        for kind in ("fw", "ml"):
            for fld in FIELDS:
                f = bound(kind)
                with patched_facts(fld): c = code(run, f, kind)
                self.assertEqual(c, "SIM_FEED_ADMITTED_FACTS_DIFFER_FROM_SOURCE_FACTS_HELD", (kind, fld)); self.assertEqual(len(f.values), 0, (kind, fld))
    def test_3_each_change_at_reopen_is_held_before_any_effect_and_the_clean_resume_completes(self):
        for kind in ("fw", "ml"):
            f, box = cut_at(kind, "planned")
            for fld in FIELDS:
                g = reopen(kind, box); g.bind_source_facts(table()); before = copy.deepcopy(g.images())
                with patched_facts(fld): c = code(resume, g, kind)
                self.assertEqual(c, "SIM_FEED_ADMITTED_FACTS_DIFFER_FROM_SOURCE_FACTS_HELD", (kind, fld)); self.assertEqual(g.images().get("outcomes"), before.get("outcomes"))
            g = reopen(kind, box); g.bind_source_facts(table()); self.assertIsNone(code(resume, g, kind), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")
    def test_4_a_one_bar_fault_is_held_as_well_as_a_whole_feed_fault(self):
        for kind in ("fw", "ml"):
            for bar in [b for b, *_ in F.STEPS]:
                f = bound(kind)
                with patched_facts("source_provider", bars=(bar,)): c = code(run, f, kind)
                self.assertEqual(c, "SIM_FEED_ADMITTED_FACTS_DIFFER_FROM_SOURCE_FACTS_HELD", (kind, bar))
    def test_5_the_table_is_typed_and_cannot_be_rebound_or_extended_silently(self):
        f = make("fw"); good = table()
        for bad in (None, {}, {"P1": {}}, {b: dict(d, source_provider="") for b, d in good.items()}, {b: dict(d, extra="x") for b, d in good.items()}, {b: dict(d, bar_identity="OTHER") for b, d in good.items()}):
            self.assertEqual(code(f.bind_source_facts, bad), "SIM_FEED_SOURCE_FACTS_MALFORMED_HELD")
        f.bind_source_facts(good); self.assertEqual(code(f.bind_source_facts, {b: dict(d, source_provider="other") for b, d in good.items()}), "SIM_FEED_SOURCE_FACTS_REBOUND_HELD"); self.assertIsNone(code(f.bind_source_facts, good))
    def test_6_without_a_bound_table_the_legacy_behaviour_is_unchanged_a_named_gap(self):
        f = make("fw")
        with patched_facts("source_provider"): self.assertIsNone(code(run, f, "fw"))      # legacy: NOT a pass; the opt-in table is the control
if __name__ == "__main__": unittest.main()
