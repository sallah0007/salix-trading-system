"""R105 item 1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no authority appointed): current use depends on ONE consistent decision.
FOUND on R104 `4412002a` (Manager, reproduced): after a valid receipt, with APPROVAL withdrawn and Health good, holding Health immediately after `health_current` returned and THEN restoring APPROVAL made standalone `current_eligible` and augmented `Composite.current_use` return true although no instant was jointly valid; the durable boundary read the name set and each row in separate queries (APPROVAL true / HEALTH absent, then a second process withdrawing APPROVAL and restoring HEALTH after the second read gave eligible 30/30).
R105: all joint rows are read in ONE snapshot (`joint_state`), and the decision (Health + joint rows with versions, and in the composite the authority) is read twice; any difference is HELD:TORN_DECISION."""
import os, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_composition as M, sim_ml_standalone as S, sim_prerequisites as PQ, sim_sources as SRC
from stage_a.candidate_s3a.sim_durable_store import DurableObjectStore
from . import test_r102_effect as E
from .test_r103_joint import EXP, full, P, T, aug
from .test_r104_joint import fx, solo_connected
class Torn(unittest.TestCase):
    def _flip_after_first_health(self, c, ins, act):
        """health_current returns its real value the FIRST time, then `act()` runs once (the in-between change); later calls report Health held"""
        real = c.health_current; st = {"n": 0}
        def hc():
            st["n"] += 1
            if st["n"] == 1: v = real(); act(); return v
            return "HELD:HEALTH_HOLD"
        c.health_current = hc
    def test_1_the_manager_sequence_standalone_withdrawn_then_health_held_first_then_approval_restored_is_not_eligible(self):
        b, ins = full(); ins["APPROVAL"].withdraw(); got, w, c = (None, None, None)
        b, ins = full(); got, w, c = solo_connected(b); self.assertEqual(w, 1); ins["APPROVAL"].withdraw(); self.assertFalse(c.current_eligible()[0], "starts withdrawn")
        self._flip_after_first_health(c, ins, lambda: ins["APPROVAL"].set(True)); ok, why = c.current_eligible()
        self.assertFalse(ok); self.assertIn("health", why)
    def test_2_the_same_sequence_on_the_augmented_composite_is_not_eligible(self):
        b, ins = full(); got, eff, k, c = aug(b); self.assertEqual(eff, (1, 1)); ins["APPROVAL"].withdraw(); self.assertFalse(k.current_use()["eligible"])
        real = c.health_current; st = {"n": 0}
        def hc():
            st["n"] += 1
            if st["n"] == 1: v = real(); ins["APPROVAL"].set(True); return v
            return "HELD:HEALTH_HOLD"
        c.health_current = hc; cu = k.current_use(); self.assertFalse(cu["eligible"], cu)
    def test_3_a_legitimate_restore_that_stays_restored_is_eligible_again_and_an_ABA_between_reads_is_torn(self):
        b, ins = full(); got, w, c = solo_connected(b); ins["APPROVAL"].withdraw(); self.assertFalse(c.current_eligible()[0]); ins["APPROVAL"].set(True); self.assertEqual(c.current_eligible(), (True, {"health": c.health_current(), "joint": "ELIGIBLE"}), "legitimate restore")
        real = c.health_current; st = {"n": 0}
        def hc():
            st["n"] += 1
            if st["n"] == 2: v = real(); ins["APPROVAL"].withdraw(); ins["APPROVAL"].set(True); return v      # after the first joint read and before the second: withdraw + restore = same values, new version
            return real()
        c.health_current = hc; ok, why = c.current_eligible(); self.assertFalse(ok); self.assertEqual(why["joint"], "HELD:TORN_DECISION")
    def test_4_the_reverse_order_approval_withdrawn_after_health_is_read_is_not_eligible(self):
        b, ins = full(); got, w, c = solo_connected(b); real = c.health_current; st = {"n": 0}
        def hc():
            st["n"] += 1; v = real()
            if st["n"] == 1: ins["APPROVAL"].withdraw()      # withdrawn after Health was read as good
            return v
        c.health_current = hc; ok, why = c.current_eligible(); self.assertFalse(ok); self.assertTrue(why["joint"].startswith("HELD:"))
class DurableSnapshot(unittest.TestCase):
    def _db(self):
        d = tempfile.mkdtemp(); db = os.path.join(d, "s.db"); ds = DurableObjectStore(db); bd = PQ.DurableBoundary(ds)
        for n, (i, sc) in EXP.items(): bd.declare(n, i, sc, True)
        return db, ds, bd
    def test_5_one_snapshot_the_rows_come_from_exactly_one_database_read(self):
        db, ds, bd = self._db(); calls = []; real = ds.current_inputs
        ds.current_inputs = lambda: (calls.append(1), real())[1]
        pb, vers = PQ.joint_state(bd, PQ.joint_freeze(bd, EXP)); self.assertEqual((pb, len(calls)), ([], 1), "one read for the name set AND every row")
    def test_6_a_second_process_changing_rows_after_the_first_read_cannot_mix_two_states(self):
        db, ds, bd = self._db(); ds.set_input("HEALTH", None); other = DurableObjectStore(db); real = ds.current_inputs; st = {"n": 0}
        def ci():
            r = real(); st["n"] += 1
            if st["n"] == 1: other.set_input("APPROVAL", None); other.set_input("HEALTH", True)      # the R104 sequence: APPROVAL withdrawn, HEALTH restored after the first read
            return r
        ds.current_inputs = ci; pb, vers = PQ.joint_state(bd, PQ.joint_freeze(bd, EXP)); self.assertTrue(any(x.startswith("HEALTH") for x in pb), pb)
        ds.current_inputs = real; pb2, _ = PQ.joint_state(bd, PQ.joint_freeze(bd, EXP)); self.assertTrue(any(x.startswith("APPROVAL") for x in pb2), "a later read sees the new state as it is")
    def test_7_restart_retries_and_withdrawal_after_a_cold_open_are_consistent(self):
        db, ds, bd = self._db(); ds.close(); ds2 = DurableObjectStore(db); bd2 = PQ.DurableBoundary(ds2); tk = PQ.joint_freeze(bd2, EXP)
        for _ in range(3): self.assertEqual(PQ.joint_state(bd2, tk)[0], [])
        DurableObjectStore(db).set_input("APPROVAL", None); self.assertTrue(PQ.joint_state(bd2, tk)[0]); DurableObjectStore(db).set_input("APPROVAL", True); self.assertEqual(PQ.joint_state(bd2, tk)[0], [], "legitimate restore")
        v1 = PQ.joint_state(bd2, tk)[1]; DurableObjectStore(db).set_input("APPROVAL", None); DurableObjectStore(db).set_input("APPROVAL", True); self.assertNotEqual(PQ.joint_state(bd2, tk)[1], v1, "ABA moves the version")
if __name__ == "__main__": unittest.main()
