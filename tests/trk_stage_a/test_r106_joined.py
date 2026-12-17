"""R106 S3 P7 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the joined spawned flow is profiled with MEASURED call counts and the missing proofs are named.
CORRECTION of the R105 label (Manager profile of `tools/r104_xproc_worker.publish_conn`): R105 said `OMITTED:Gateway`. The call evidence is: `SimulatedGateway.resolve_window` 10, `receiver.build_row` 5, `fw.receiver.receive_verified` 3, `MLConsumerPath.consume` 2, and `consumer_request.check_response` 0, `reverification.require_positive` 0, `sim_numeric.check_required` 0. So the SIM Gateway is exercised; what is absent from the spawned flow is the response-package check, the required positive gate and an APPOINTED governed exchange. A SimulatedGateway is a fixture, not a missing exchange and not an appointed one; no stub is credited.
HELD (named, not built): a durable seal store (the Composite evidence is process-local; the shared sqlite file holds no seal record), so seal/reopen across processes is not proven here; the single-process seal is covered in test_r105_joined/test_r104_*."""
import tempfile, unittest
from .test_r104_xproc import run, inspect
class Profile(unittest.TestCase):
    def setUp(self): self.db = tempfile.mkdtemp() + "/p.db"
    def test_1_measured_calls_match_the_manager_profile_and_correct_the_gateway_label(self):
        r = run("publish-conn", self.db, "--profile"); c = r["calls"]; self.assertEqual(r["code"], None, r)
        self.assertEqual((c["resolve_window"], c["build_row"], c["receive_verified"], c["consumer_path.consume"]), (10, 5, 3, 2), c)
        self.assertEqual((c["check_response"], c["require_positive"], c["check_required"]), (0, 0, 0), "named: these checks are NOT on the spawned connected flow")
        self.assertIn("SimulatedGateway.resolve_window(SIM fixture of the governed exchange)", r["flow"]); self.assertNotIn("OMITTED:Gateway,", r["flow"])
    def test_2_the_profile_flag_changes_no_effect_and_replay_adds_nothing(self):
        r = run("publish-conn", self.db, "--profile"); keys = inspect(self.db)["keys"]; z = run("publish-conn", self.db, "--profile"); self.assertEqual((r["commits"], z["commits"], inspect(self.db)["keys"]), (1, 1, keys))
    def test_3_the_missing_seal_durability_is_held_not_claimed(self):
        run("publish-conn", self.db); keys = inspect(self.db)["keys"]; self.assertFalse([k for k in keys if "seal" in k.lower()], "no durable seal record exists in the shared store: seal/reopen across processes is a named HOLD")
if __name__ == "__main__": unittest.main()
