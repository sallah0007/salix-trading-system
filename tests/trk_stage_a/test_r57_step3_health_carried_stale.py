"""R57 Step 2 (#408): the source acceptance test for carried upstream state ('a truthfully carried stale upstream fact may yield a healthy LOCAL connector and a blocked CONSUMER'), run on the actual FW and ML delivery bodies.
Corrects my step 2D open finding: gateway_health is the Core's LOCAL recording health, not the carried-upstream route. The route is the Health impact supplier, whose failed-subject source (`failed_subjects_fn`) is SUPPLIED here from the real Core's recording health of the upstream (stale/UNKNOWN or NOT_HEALTHY counts as failed).
STILL HELD (not invented): the governed source of the failed-subject set in production, the lineage instance and the consumer manifests; those are supplied fixtures. Candidate review test; clears no gate."""
import unittest
from stage_a.gateway import contracts as G
from . import test_r56_health_both_consumers as M
Q, FA, FB, code = M.Q, M.FA, M.FB, M.code
from .test_r24_core import ver

class CarriedStale(unittest.TestCase):
    def setUp(self):
        self.h = {}
        reads = lambda: (Q,) if self.h["c"].recording_health("UP", "1", 12).state != "HEALTHY" else ()          # failed-subject source derived from the REAL Core's reading of the upstream
        self.c, self.o, self.fw, self.ml = M.HealthBothConsumers().world({FA: (Q,), FB: ()}, (), reads=reads); self.h["c"] = self.c
        self.a = self.o["A"][0]
    def test_fresh_upstream_delivers_then_a_stale_upstream_blocks_only_the_proven_dependent_in_both_bodies_and_local_health_is_untouched(self):
        ver(self.c, "UP", version="1", at=9, age=50); self.assertEqual(self.c.recording_health("UP", "1", 12).state, "HEALTHY")
        self.assertIsInstance(self.fw("A"), G.Binding); self.assertTrue(self.ml("A").included)                                     # positive control: fresh upstream, both deliver
        ver(self.c, "UP", version="1", at=9, age=2)                                                                                 # the upstream's evidence is now past its max age at now=12
        self.assertEqual(self.c.recording_health("UP", "1", 12).state, "UNKNOWN")
        self.assertEqual(code(self.fw, "A"), "HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY"); self.assertEqual(code(self.ml, "A"), "HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY")
        self.assertIsInstance(self.fw("B"), G.Binding); self.assertTrue(self.ml("B").included)                                     # unrelated baseline unaffected in both bodies
        self.assertEqual(self.c.recording_health(self.a.key(), self.a.feature_version, 12).local_state, "HEALTHY")                   # the dependent's LOCAL_STATE is its own; carried upstream never edits it
        ver(self.c, "UP", version="1", at=9, age=50); self.assertIsInstance(self.fw("A"), G.Binding); self.assertTrue(self.ml("A").included)   # fresh evidence restores exactly
    def test_a_supplier_whose_failed_source_is_unreadable_refuses_rather_than_delivering(self):
        def boom(): raise RuntimeError("source unreadable")
        c, o, fw, ml = M.HealthBothConsumers().world({FA: (Q,), FB: ()}, (), reads=boom)
        self.assertNotIsInstance(self._try(fw, "A"), G.Binding); self.assertNotIsInstance(self._try(fw, "B"), G.Binding)          # fail closed on the unread; nothing delivers
    def _try(self, f, t):
        try: return f(t)
        except Exception as e: return e
if __name__ == "__main__": unittest.main()
