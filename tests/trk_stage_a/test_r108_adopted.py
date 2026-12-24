"""R108 05/06/14 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the ADOPTED-PREFIX verification discriminator that R107 could not prove (guard removal STILL_PASSES).
Reachable discriminator (Manager recipe): cut at `published0`, reopen with the planned contract, replace ONLY the stored-observation reader by one that omits P1 (so `_obs_extra` still populates from the earlier read). The adopted-prefix branch must hold with a TYPED cardinality hold BEFORE any effect (no store changes); R107 crashed with an untyped ValueError unpack and, with the adopted verification removed, COMPLETED with seven stores changed. Clean resume completes; the `published1` cut is asserted separately; P4 is auxiliary."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_assembly as A
from .test_r107_source import cut_at, reopen, resume, code, LABELS
CARD = "SIM_FEED_ADMITTED_OBSERVATION_CARDINALITY_DIFFERS_FROM_PLAN_HELD"
def stores_digest(g): return copy.deepcopy({k: dict(v._d) for k, v in g.stores().items()})
class Adopted(unittest.TestCase):
    def test_1_a_reader_that_lost_the_adopted_bar_is_a_typed_hold_before_any_store_changes_on_both_feeds(self):
        for kind in ("fw", "ml"):
            f, box = cut_at(kind, "published0"); g = reopen(kind, box); before = stores_digest(g); imgs = copy.deepcopy(g.images()); real = g._stored_observations
            g._stored_observations = lambda: {o for o in real() if o[0] != "P1"}
            c = code(resume, g, kind); self.assertEqual(c, CARD, kind); self.assertEqual(stores_digest(g), before, "zero writes in every store"); self.assertEqual(g.images().get("outcomes"), imgs.get("outcomes"))
    def test_2_the_adopted_branch_is_the_one_that_holds(self):
        for kind in ("fw", "ml"):
            f, box = cut_at(kind, "published0"); g = reopen(kind, box); calls = []; ro = g.r.adopt_published_prefix if hasattr(g, "r") else None
            real = g._stored_observations; g._stored_observations = lambda: {o for o in real() if o[0] != "P1"}; orig = F.Feed._verify_admitted; seen = []
            def spy(self_, bar, x, y, av): seen.append(bar); return orig(self_, bar, x, y, av)
            F.Feed._verify_admitted = spy
            try: c = code(resume, g, kind)
            finally: F.Feed._verify_admitted = orig
            self.assertEqual(c, CARD, kind); self.assertEqual(seen[:1], ["P1"], "P1 is verified FIRST and as an adopted prefix, before any new admission")
    def test_3_the_clean_resume_still_completes_and_p4_is_auxiliary(self):
        for kind in ("fw", "ml"):
            f, box = cut_at(kind, "published0"); g = reopen(kind, box); self.assertIsNone(code(resume, g, kind), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(g.values, [993.0], "the adopted P1 value is never re-derived; only P2 is computed after the cut")
    def test_4_a_second_stored_observation_for_the_adopted_bar_is_held_too(self):
        for kind in ("fw", "ml"):
            f, box = cut_at(kind, "published0"); g = reopen(kind, box); before = stores_digest(g); real = g._stored_observations
            g._stored_observations = lambda: set(real()) | {("P1", 1.0, 1.0, 8)}
            c = code(resume, g, kind); self.assertEqual(c, CARD, kind); self.assertEqual(stores_digest(g), before)
    def test_5_published1_is_asserted_separately_and_the_clean_resume_completes(self):
        for kind in ("fw", "ml"):
            f, box = cut_at(kind, "published1"); g = reopen(kind, box); real = g._stored_observations
            g._stored_observations = lambda: {o for o in real() if o[0] != "P2"}
            self.assertEqual(code(resume, g, kind), CARD, kind)
            g = reopen(kind, box); self.assertIsNone(code(resume, g, kind), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")
if __name__ == "__main__": unittest.main()
