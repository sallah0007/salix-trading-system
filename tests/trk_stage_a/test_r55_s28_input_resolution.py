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

import copy, json
from tests.trk_stage_a.fixtures import momentum_manifest
def renamed(old="a", new="close"):
    m = momentum_manifest(); t = json.dumps(m["nodes"]).replace('"%s"' % old, '"%s"' % new); m["nodes"] = json.loads(t); m["output"] = "d"
    for n in m["nodes"]:
        if n["op"] == "input": n["name"] = "close"
    return m
def computed_named_like_input():
    m = momentum_manifest(); m["nodes"] = json.loads(json.dumps(m["nodes"]).replace('"b"', '"close"')); return m
class LeafCollision(unittest.TestCase):
    """Reviewer finding on #183: a node ID must never witness an input NAME (namespace collision self-certification)."""
    def test_renamed_input_leaf_and_a_computed_node_named_like_the_input_cannot_self_resolve(self):
        for label, m in (("renamed leaf", renamed()), ("computed node named like input", computed_named_like_input())):
            for res in (lambda n: False, lambda n: None):
                a = admit(package(m), conformance=SIM_CONF, accepted_fit_generations={}, input_resolver=res); self.assertEqual(a.failed, [("INPUT_RESOLUTION", "DANGLING_INPUT")], label)
            a = admit(package(m), conformance=SIM_CONF, accepted_fit_generations={}, input_resolver=lambda n: True); self.assertEqual(a.failed, [], label)            # positive control: a genuinely known input resolves
        self.assertEqual(admit(package(momentum_manifest()), conformance=SIM_CONF, accepted_fit_generations={}, input_resolver=lambda n: False).failed, [("INPUT_RESOLUTION", "DANGLING_INPUT")])   # original unchanged
        a = admit(package(renamed()), conformance=SIM_CONF, accepted_fit_generations={}); self.assertIn(("S28_INPUTS_RESOLVE", "NOT_VERIFIED_NO_RESOLVER_SUPPLIED"), a.unverified)    # no callback default
        self.assertNotIn(("S28_INPUTS_RESOLVE", "SUPPLIED_RESOLVER_RESOLVED_ALL_NOT_TRACKER_ORIGINATED_EVIDENCE"), admit(package(renamed()), conformance=SIM_CONF, accepted_fit_generations={}, input_resolver=lambda n: False).unverified)

from stage_a.tracker.pipeline import TrackerPipeline
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from .fixtures import Rig
from .test_r29_intake_order import issue, br
def route(res, m=None):
    rig = Rig(); p = package(m, order_id=OA.order_id_for("cand-1")) if m is not None else package(order_id=OA.order_id_for("cand-1")); sk = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF).subject_key; issue(rig.claims, subject_key=sk); abs_(rig.claims, OA.order_id_for("cand-1"), br())
    rig.pipe = TrackerPipeline(store=rig.store, claims=rig.claims, journals=rig.journals, clock=rig.pipe._clock, events=rig.events, accepted_fit_generations=rig.fits, conformance_source=lambda p: SIM_CONF, duty_source=rig.pipe._duty_source, simulation=True, input_resolver=res)
    return rig.pipe.run(p)
class Route(unittest.TestCase):
    def test_the_real_intake_route_rejects_an_unresolved_input_and_still_accepts_a_resolved_one(self):
        ok = route(lambda n: True); self.assertEqual(ok.accepted.kind, "CANONICAL_ACCEPTED")
        bad = route(lambda n: False); self.assertIsNone(getattr(bad, "accepted", None)); self.assertIn(("INPUT_RESOLUTION", "DANGLING_INPUT"), bad.admission.failed)
        for res in (lambda n: False, lambda n: None):                                                                                     # reviewer repro on the REAL route: renamed leaf must not be accepted
            r = route(res, renamed()); self.assertIsNone(getattr(r, "accepted", None)); self.assertIn(("INPUT_RESOLUTION", "DANGLING_INPUT"), r.admission.failed)
        self.assertEqual(route(lambda n: True, renamed()).accepted.kind, "CANONICAL_ACCEPTED")
if __name__ == "__main__": unittest.main()
