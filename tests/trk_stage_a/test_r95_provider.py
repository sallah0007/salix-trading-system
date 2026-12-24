"""R95 P2 (F01/F02/F09 B01 B23 TR-14; SIM; CODER_AUTHORED_EXECUTION). Reproduced on 76c8400d: a ledger whose PUBLICATION version is OTHER_VERSION while the feature version and the carried anchor are still 1 returned identical answers and a fresh commit wrote 1, VERIFIED (1,1). R95 requires exact typed agreement publication <-> feature <-> anchor on the FIRST call and on every retry/readback. No normative clock or source is added; the Tracker canonical stamp stays distinct."""
import copy, unittest
from stage_a.candidate_s3a import sim_provider as PV
from stage_a.storage.object_store import InMemoryObjectStore
from .r91_world import world, go, cold, snap, changed, code
from .test_r92_provider import ids, ledger_for, prov
from .test_r94_provider import crash_at_with
OTHER = "OTHER_VERSION"
class Agreement(unittest.TestCase):
    def test_1_first_call_a_publication_version_that_differs_from_the_feature_and_anchor_is_held_with_zero_writes(self):
        fid0, v0, ev0 = ids()
        for other in (OTHER, 2, 1 if isinstance(v0, str) else str(v0)):
            f, c = world(True); L, v = ledger_for(c, version=other); b = snap(f); out = code(go, c, readback=prov(L, v))
            self.assertTrue(out and "SIM_PROVIDER_PUBLICATION_VERSION_NOT_THE_FEATURE_AND_ANCHOR_VERSION" in out, (other, out)); self.assertEqual((c.effects(), changed(b, snap(f))), ((0, 0), {}), other)
    def test_2_during_the_retry_of_a_prepared_completion_a_replacement_ledger_with_the_other_version_is_held_with_zero_writes(self):
        f, c = world(True); L, v = ledger_for(c); crash_at_with(c, prov(L, v)); g, c2 = cold(f); self.assertEqual(c2.read()["status"], "INCOMPLETE")
        L2, v2 = ledger_for(c2, version=OTHER); b = snap(g); out = code(go, c2, readback=prov(L2, v2))
        self.assertTrue(out and "PUBLICATION_VERSION" in out, out); self.assertEqual((c2.effects(), changed(b, snap(g))), ((0, 0), {}))
    def test_3_the_matching_publication_still_completes_once_and_the_observation_version_stays_distinct(self):
        f, c = world(True); L, v = ledger_for(c, observation_version="obs-7", model_version="mv-9"); self.assertIsNone(code(go, c, readback=prov(L, v))); self.assertEqual(c.effects(), (1, 1))
        fid, ver, ev = ids(); o = prov(L, v)(fid, ver, ev); self.assertEqual((o["X_OBSERVATION_VERSION"], o["X_UPSTREAM_MODEL_VERSION"]), ("obs-7", "mv-9"))      # neither is the feature version
    def test_4_removing_the_agreement_check_restores_the_unsafe_write_so_the_test_can_fail(self):
        src = PV.StrictProvider.__call__; calls = {"n": 0}
        orig = PV._held
        def lenient(code_, detail=None):
            if code_ == "PUBLICATION_VERSION_NOT_THE_FEATURE_AND_ANCHOR_VERSION": return None
            return orig(code_, detail)
        PV._held = lenient
        try:
            f, c = world(True); L, v = ledger_for(c, version=OTHER); self.assertIsNone(code(go, c, readback=prov(L, v))); self.assertEqual(c.effects(), (1, 1))      # the R94 behaviour
        finally: PV._held = orig
        f, c = world(True); L, v = ledger_for(c, version=OTHER); self.assertTrue(code(go, c, readback=prov(L, v))); self.assertEqual(c.effects(), (0, 0))      # restored
if __name__ == "__main__": unittest.main()
