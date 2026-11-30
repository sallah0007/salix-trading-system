"""R55 item 8: Composer s28 'Every input must resolve to a Tracker identity or a returned node. Dangling or unresolved input fails.' - called on the ACTUAL admit/pipeline path through a SUPPLIED resolver (SIM here; no real Tracker identity source exists in this repository). A supplied resolver is not Tracker-originated duty evidence: the mandatory duty stays unverified."""
import unittest
from tests.trk_stage_a.fixtures import SIM_CONF, package
from stage_a.tracker.quant_intake_adapter import admit

def run(res): return admit(package(), conformance=SIM_CONF, accepted_fit_generations={}, input_resolver=res)
class Inputs(unittest.TestCase):
    def test_resolved_positive_unresolved_dangling_raising_and_none_negative(self):
        a = run(lambda n: n == "close"); self.assertEqual(a.failed, []); self.assertIn(("S28_INPUTS_RESOLVE", "SUPPLIED_RESOLVER_RESOLVED_ALL_NOT_TRACKER_ORIGINATED_EVIDENCE"), a.unverified)
        a = run(lambda n: False); self.assertEqual(a.failed, [("INPUT_RESOLUTION", "DANGLING_INPUT")])
        a = run(lambda n: None); self.assertEqual(a.failed, [("INPUT_RESOLUTION", "DANGLING_INPUT")])                         # unknown is unresolved, never a pass
        a = run(lambda n: "yes"); self.assertEqual(a.failed, [("INPUT_RESOLUTION", "DANGLING_INPUT")])                         # only exactly True resolves
        def boom(n): raise RuntimeError()
        self.assertEqual(run(boom).failed, [("INPUT_RESOLUTION", "INPUT_RESOLVER_RAISED")])
    def test_no_resolver_is_the_old_named_unverified_state_not_a_pass(self):
        a = run(None); self.assertEqual(a.failed, []); self.assertIn(("S28_INPUTS_RESOLVE", "NOT_VERIFIED_NO_RESOLVER_SUPPLIED"), a.unverified)
if __name__ == "__main__": unittest.main()

from stage_a.tracker.pipeline import TrackerPipeline
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from .fixtures import Rig
from .test_r29_intake_order import issue, br
def route(res):
    rig = Rig(); p = package(order_id=OA.order_id_for("cand-1")); sk = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF).subject_key; issue(rig.claims, subject_key=sk); abs_(rig.claims, OA.order_id_for("cand-1"), br())
    rig.pipe = TrackerPipeline(store=rig.store, claims=rig.claims, journals=rig.journals, clock=rig.pipe._clock, events=rig.events, accepted_fit_generations=rig.fits, conformance_source=lambda p: SIM_CONF, duty_source=rig.pipe._duty_source, simulation=True, input_resolver=res)
    return rig.pipe.run(p)
class Route(unittest.TestCase):
    def test_the_real_intake_route_rejects_an_unresolved_input_and_still_accepts_a_resolved_one(self):
        ok = route(lambda n: True); self.assertEqual(ok.accepted.kind, "CANONICAL_ACCEPTED")
        bad = route(lambda n: False); self.assertIsNone(getattr(bad, "accepted", None)); self.assertIn(("INPUT_RESOLUTION", "DANGLING_INPUT"), bad.admission.failed)
if __name__ == "__main__": unittest.main()
