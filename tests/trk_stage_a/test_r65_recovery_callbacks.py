"""R65: the R64 hash-equality repairs through COLD RESTART (`recover_publication`) and the actual Gateway / FW / ML / Health callers, using the ordinary synthetic fixtures with controlled invalid or unavailable callback results. Clean valid-request behaviour is the control in every test."""
import unittest
from unittest import mock
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.tracker import stored_values as SV
from . import test_r53_real_assembly_base as R53
from .test_r53_real_assembly_base import code, R, T, I, NONE_
from .test_r37_stored_values import SER, H
class Liar(str):
    def __eq__(self, o): return True
    def __ne__(self, o): return False
    __hash__ = str.__hash__
def boom(*a): raise OSError("source down")
class Cold(unittest.TestCase):
    def setUp(self):
        h = R53.ColdRecovery("test_restart_retains_exact_final_outcomes_and_identities_and_delivers_new_windows_for_FW_and_ML"); self.h = h
        self.a, self.c, self.fkB, self.coB, self.rB, self.bB, self.eB, self.fw, self.ml = h._setup(); self.res = {"SRC/close": SER}
    def si(self, **o): return dict(dict(bindings={"close": {"ref": "SRC/close", "hash": H(SER)}}, fetch=lambda ref: self.res.get(ref), series_hash=H), **o)
    def restart(self, **o):
        c2, co2 = self.h._restart(self.a, self.c, self.fkB, self.rB); return c2, co2, co2.recover_publication(self.fkB, stored_inputs=self.si(**o))
    def blocked(self, co2, r2, tag):
        kw = dict(binding=self.bB, now=14, ref=R("hl"), resolved_at=13, tables=T)
        self.assertEqual(code(co2.deliver, "d" + tag, FI("FW", "M-d" + tag, "XAUUSD", "W1"), self.eB, I, I, 3, 20, r2, **kw), "NON_DELIVERY")                                         # Gateway/FW refuses
        row = co2.deliver_ml("m" + tag, FI("ML", "D-m" + tag, "XAUUSD", "W1"), self.eB, I, I, 3, 20, r2, row_id="r-" + tag, generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "ALL_SEGMENT_FAIL"), **kw)
        self.assertFalse(row.included)                                                                                                                                              # ML excludes the row
    def test_clean_control_restores_and_delivers_to_fw_and_ml(self):
        c2, co2, r2 = self.restart(); self.assertIn(("stored_basis", "RESTORED_FROM_STORED_SEGMENTS", "VERIFIED_STORED_EQUALS_RECOMPUTED"), r2.steps)
        self.assertIsInstance(self.fw(co2, r2, "k0", "W0"), G.Binding); self.assertTrue(self.ml(co2, r2, "k1", "W0").included)
    def test_invalid_or_unavailable_callbacks_after_restart_never_restore_and_block_fw_and_ml(self):
        cases = {"any": dict(series_hash=lambda x: mock.ANY), "liar": dict(series_hash=lambda x: Liar(H(x))), "none": dict(series_hash=lambda x: None), "raises": dict(series_hash=boom),
                 "fetch_none": dict(fetch=lambda ref: None), "fetch_raises": dict(fetch=boom), "fetch_changed": dict(fetch=lambda ref: SER[:-1] + [SER[-1] + 22.0])}
        for tag, o in cases.items():
            with self.subTest(tag=tag):
                self.setUp()          # fresh fixture per case
                c2, co2, r2 = self.restart(**o)
                self.assertFalse(r2.recovery_verification["overall"].startswith("VERIFIED"), (tag, r2.recovery_verification["overall"]))
                self.assertNotIn(("stored_basis", "RESTORED_FROM_STORED_SEGMENTS", "VERIFIED_STORED_EQUALS_RECOMPUTED"), r2.steps); self.assertFalse(getattr(r2, "recovery_health_reaffirmed", False))
                self.blocked(co2, r2, tag)
    def test_unavailable_input_after_restart_is_unavailable_not_fail_and_a_changed_series_is_fail(self):
        c2, co2, r2 = self.restart(fetch=lambda ref: None); self.assertEqual(r2.recovery_verification["l2"], "UNAVAILABLE")
        self.setUp(); c2, co2, r2 = self.restart(fetch=lambda ref: SER[:-1] + [SER[-1] + 22.0]); self.assertEqual(r2.recovery_verification["l2"], "FAIL")
    def test_a_replayed_restore_attempt_after_a_blocked_one_does_not_inherit_health(self):
        c2, co2, r2 = self.restart(series_hash=lambda x: mock.ANY); self.blocked(co2, r2, "x")
        r3 = co2.recover_publication(self.fkB, stored_inputs=self.si(series_hash=lambda x: mock.ANY)); self.blocked(co2, r3, "y")                  # a second blocked observation stays blocked
    def test_a_callback_that_turns_invalid_after_restore_blocks_through_maintenance_and_delivery(self):
        """The restored basis registers the SAME callables; one that turns invalid later (ANY / Liar / raising / None) is RECORDED_NOT_PASS and blocks FW and ML; the clean twin keeps delivering."""
        for tag, bad in (("ok", None), ("any", lambda x: mock.ANY), ("liar", lambda x: Liar(H(x))), ("raise", boom), ("none", lambda x: None)):
            with self.subTest(tag=tag):
                self.setUp(); state = {"bad": False}
                def sh(x, bad=bad, state=state): return bad(x) if state["bad"] else H(x)
                c2, co2, r2 = self.restart(series_hash=sh); self.assertIn(("stored_basis", "RESTORED_FROM_STORED_SEGMENTS", "VERIFIED_STORED_EQUALS_RECOMPUTED"), r2.steps)
                co2.register_stored_maintenance(r2); state["bad"] = bad is not None
                o = co2.run_maintenance([(self.fkB.key(), "SCHEDULED")], now=13, max_age=50, max_items=4)
                if bad is None: self.assertNotEqual([x[2] for x in o], ["RECORDED_NOT_PASS"]); kw = dict(binding=self.bB, now=14, ref=R("hl"), resolved_at=13, tables=T); self.assertIsInstance(co2.deliver("q0", FI("FW", "M-q0", "XAUUSD", "W1"), self.eB, I, I, 3, 20, r2, **kw), G.Binding)          # delivery AFTER the maintenance time (the fixture's own now=12 predates it)
                else: self.assertEqual([x[2] for x in o], ["RECORDED_NOT_PASS"]); self.blocked(co2, r2, "q" + tag)
if __name__ == "__main__": unittest.main()
