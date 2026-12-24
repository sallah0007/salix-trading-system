"""R86 item 5 (SIM; CODER_AUTHORED_EXECUTION). Manager baseline (R85), reproduced BEFORE repair: on independent `test_r84_fw_ml_bridge.rig` runs, changing ONLY `window_ref` to B.R('other-window') or `upstream_feature_ref` to B.R('other-feature') on the first `issued(...)` still gave `resolve(...).usable_for_simulation == True`: the six REFS loop compares the result with the AugmentedInput and cannot establish what the extra two refs MEAN. Repaired: both are DERIVED here from the ACTUAL Gateway-issued FW Binding (feature id/version/quant manifest hash) and the FW final identity + entry (scope, window fence, instrument, timeframe, step, event time) through a SYNTHETIC reference carrier (`derive_feature_ref`/`derive_window_ref`; none exists in the repository; label stands), and the FW binding content digest is persisted with the issuance. Unsourced cases are held. A BOUND association alone is never a usable prediction."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_fw_ml as X
from . import test_r84_fw_ml_bridge as F, test_boundaries as B
code = F.code
class Join(unittest.TestCase):
    def go(self, **k):
        gw, g, desk, ret, aug, ml, out = F.rig(); iss = F.issuer(); F.issued(iss, gw, ret, aug, **k); return gw, desk, ret, aug, iss, F.adapter(gw, desk, iss)
    def test_1_the_manager_swapped_refs_are_refused_and_the_genuine_pair_is_usable(self):
        gw, desk, ret, aug, iss, a = self.go(); self.assertTrue(a.resolve("ml", aug, as_of=F.AS_OF).usable_for_simulation)                               # positive control
        for k, want in ((dict(window_ref=B.R("other-window")), "SIM_AUG_WINDOW_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD"), (dict(upstream_feature_ref=B.R("other-feature")), "SIM_AUG_FEATURE_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD")):
            gw, desk, ret, aug, iss, a = self.go(**k); self.assertEqual(code(a.resolve, "ml", aug, as_of=F.AS_OF), want, k)
        gw, desk, ret, aug, iss, a = self.go(window_ref=X.derive_feature_ref(F.FWB[0])); self.assertEqual(code(a.resolve, "ml", aug, as_of=F.AS_OF), "SIM_AUG_WINDOW_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD")      # refs swapped with each other
    def test_2_the_derived_refs_move_with_the_actual_fw_binding_feature_version_window_and_step(self):
        gw, desk, ret, aug, iss, a = self.go(); fb, fid = F.FWB[0], F.FWID[0]; r0 = (X.derive_feature_ref(fb), X.derive_window_ref(fid, fb))
        import dataclasses
        e = fb.entry
        self.assertNotEqual(X.derive_feature_ref(dataclasses.replace(fb, entry=dataclasses.replace(e, feature_version="f2"))), r0[0])                      # source feature version
        self.assertNotEqual(X.derive_window_ref(fid, dataclasses.replace(fb, entry=dataclasses.replace(e, step_index=e.step_index + 1))), r0[1])           # step
        self.assertNotEqual(X.derive_window_ref(dataclasses.replace(fid, window_fence_id="W9"), fb), r0[1])                                                # window
        self.assertNotEqual(X.derive_window_ref(dataclasses.replace(fid, scope="EURUSD"), fb), r0[1])
    def test_3_a_changed_fw_binding_after_issuance_wrong_step_output_or_digest_are_held(self):
        gw, desk, ret, aug, iss, a = self.go(); e = F.FWB[0].entry; old = e.step_index; object.__setattr__(e, "step_index", old + 1)
        try: self.assertEqual(code(a.resolve, "ml", aug, as_of=F.AS_OF), "SIM_AUG_FW_BINDING_CONTENT_DIFFERS_FROM_ISSUANCE_HELD")                        # wrong step on the FW side
        finally: object.__setattr__(e, "step_index", old)
        self.assertTrue(a.resolve("ml", aug, as_of=F.AS_OF).usable_for_simulation)                                                                       # restoration
        self.assertEqual(code(lambda: F.result(ret, aug, output_hash="0" * 64)), "SIM_AUG_PREDICTIVE_OUTPUT_HASH_DIFFERS_HELD")      # a changed digest
        self.assertEqual(code(iss.issue, F.result(ret, aug, output_bytes=b"other-output"), rebind=aug.gateway_rebind, fw_binding=F.FWB[0]), "SIM_AUG_PREDICTIVE_RESULT_IMMUTABLE_HELD")     # changed output bytes: the first issuance stands
    def test_4_availability_and_as_of_are_relative_to_the_actual_fw_event(self):
        gw, desk, ret, aug, iss, a = self.go(eligible_from=5)
        self.assertEqual(F.FWB[0].entry.event_time, 10); self.assertEqual(code(a.resolve, "ml", aug, as_of=F.AS_OF), "SIM_AUG_PREDICTIVE_ELIGIBLE_BEFORE_THE_FW_EVENT_HELD")      # eligible before the FW event it derives from
        gw, desk, ret, aug, iss, a = self.go(eligible_from=13); self.assertEqual(code(a.resolve, "ml", aug, as_of=12), "SIM_AUG_PREDICTIVE_NOT_CAUSALLY_ELIGIBLE_HELD"); self.assertTrue(a.resolve("ml", aug, as_of=13).usable_for_simulation)
    def test_5_unsourced_fw_identity_is_held_and_bound_alone_is_never_usable(self):
        gw, desk, ret, aug, iss, a = self.go(); real = gw.final_store.identity_of
        gw.final_store.identity_of = lambda c, r: None if c == "FW" else real(c, r)
        try: self.assertEqual(code(a.resolve, "ml", aug, as_of=F.AS_OF), "SIM_AUG_FW_IDENTITY_UNAVAILABLE_HELD")
        finally: del gw.final_store.identity_of
        gw2, g2, d2, r2, a2, ml2, o2 = F.rig(); self.assertEqual(d2.result_for("ml").association, "BOUND"); self.assertEqual(code(F.adapter(gw2, d2, F.issuer()).resolve, "ml", a2, as_of=F.AS_OF), "SIM_AUG_PREDICTIVE_RESULT_MISSING_HELD")      # BOUND, no issuance: not usable
    def test_6_mismatching_refs_reach_no_ml_effect_through_the_real_consume_path_and_the_genuine_one_does(self):
        c = F.Consumed(); c.setUp(); self.addCleanup(c.tearDown); go, fv, m, st, res = c.build(); s0 = c.state()
        gw, desk, ret, aug, iss, a = self.go(window_ref=B.R("other-window"))
        self.assertEqual(code(a.upstream_relation, "ml", aug, c.relation(fv, fv["symbol_of"])["readback"], as_of=F.AS_OF), "SIM_AUG_WINDOW_REF_NOT_DERIVED_FROM_THE_FW_BINDING_HELD"); self.assertEqual(c.state(), s0)      # nothing reaches consume
        gw, desk, ret, aug, iss, a = self.go(); rel = a.upstream_relation("ml", aug, c.relation(fv, fv["symbol_of"])["readback"], as_of=F.AS_OF)
        ok = go("exact", upstream_forecast_relation=rel); self.assertEqual(ok.blockers, ()); self.assertNotEqual(c.state(), s0); self.assertFalse(ok.qualified)
    def test_7_first_issuance_replay_and_restart_return_the_same_evidence(self):
        gw, desk, ret, aug, iss, a = self.go(); e1 = a.resolve("ml", aug, as_of=F.AS_OF); e2 = F.adapter(gw, desk, F.issuer(iss._st)).resolve("ml", aug, as_of=F.AS_OF); self.assertEqual(e1, e2)
        self.assertEqual(iss.issue(F.result(ret, aug), rebind=aug.gateway_rebind, fw_binding=F.FWB[0]).issuance_id, e1.issuance_id)                       # replay of the same issuance: same id, no second record
        self.assertEqual(len([k for k in iss._st._d]), 1)
if __name__ == "__main__": unittest.main()
