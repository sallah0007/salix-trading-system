"""R56 ML_FW_AUGMENTED (BuildPlan s11-14A: augmented path requires a governed FW return + Gateway rebinding; unknown required FW ancestry fails closed): the FW return's asserted manifest is bound to the ISSUED FW request through an OPTIONAL SUPPLIED readback in the ACTUAL `AugmentedDesk.record_fw_return` (before the return is recorded and so before any rebind can use it). The window-identity <-> manifest-id relation is source-owned and NOT invented; no production supplier exists."""
import dataclasses, unittest
from stage_a.fw.lanes import ConsumerManifest as M
from stage_a.ml.augmented_desk import AugmentedDesk
from tests.trk_stage_a.test_r50_h1_augmented import Augmented, code, Q
class AugmentedReturnManifest(unittest.TestCase):
    def test_a_return_issued_for_one_FW_manifest_cannot_be_recorded_against_another_so_its_lineage_cannot_launder_a_different_FW_ancestor(self):
        gw, g, desk, ret, aug, ml = Augmented.rig(None); g2 = dict(g, fw2=M("fw2", "FW", (b"a",)), ml2=M("ml2", "ML", (b"a",), derived_from="fw2")); od = desk._od
        wrong = dataclasses.replace(ret, fw_manifest_id="fw2")
        legacy = AugmentedDesk(gw, g2, od); self.assertIs(legacy.record_fw_return(wrong), wrong)                                   # DISCLOSED legacy gap: with no readback the issued return IS recorded against the wrong FW manifest
        d = AugmentedDesk(gw, g2, od, return_manifest_of=lambda rq: "fw" if rq == "fw-req" else None)
        self.assertEqual(code(d.record_fw_return, wrong), "FW_RETURN_MANIFEST_DIFFERS_FROM_ISSUED_REQUEST")                      # the same wrong record is refused ...
        self.assertEqual(code(d.rebind, g2["ml2"], aug, Q, return_id="ret1"), "FW_RETURN_UNKNOWN")                                # ... so nothing exists for the ML manifest derived from fw2 to rebind with
        self.assertIsNone(d.result_for("ml2"))
        self.assertIs(d.record_fw_return(ret), ret); r = d.rebind(g2["ml"], aug, Q, return_id="ret1"); self.assertEqual((r.verified, r.return_id), (True, "ret1"))   # genuine own manifest: positive
        self.assertEqual(code(d.rebind, g2["ml2"], aug, Q, return_id="ret1"), "AUGMENTED_RETURN_FOR_DIFFERENT_FW_MANIFEST")        # and the returned lineage still cannot serve another FW ancestor
    def test_missing_foreign_raising_and_malformed_readback_are_held_or_refused_never_read_as_a_match_and_unrelated_returns_are_unaffected(self):
        gw, g, desk, ret, aug, ml = Augmented.rig(None)
        for src, c in ((lambda rq: None, "FW_RETURN_MANIFEST_READBACK_HELD"), (lambda rq: (_ for _ in ()).throw(RuntimeError()), "FW_RETURN_MANIFEST_READBACK_RAISED"), (lambda rq: 5, "FW_RETURN_MANIFEST_DIFFERS_FROM_ISSUED_REQUEST"),
                       (lambda rq: "ml", "FW_RETURN_MANIFEST_DIFFERS_FROM_ISSUED_REQUEST"), (lambda rq: "", "FW_RETURN_MANIFEST_DIFFERS_FROM_ISSUED_REQUEST")):
            d = AugmentedDesk(gw, g, desk._od, return_manifest_of=src); self.assertEqual(code(d.record_fw_return, ret), c, c); self.assertEqual(code(d.rebind, g["ml"], aug, Q, return_id="ret1"), "FW_RETURN_UNKNOWN")
        seen = []; d = AugmentedDesk(gw, g, desk._od, return_manifest_of=lambda rq: seen.append(rq) or "fw"); d.record_fw_return(ret); self.assertEqual(seen, ["fw-req"])                    # read once, for THIS issued request
        self.assertIs(d.record_fw_return(ret), ret)                                                                                  # exact replay unchanged
        self.assertEqual(code(AugmentedDesk, gw, g, desk._od, return_manifest_of=3), "AUGMENTED_DESK_PART_MISSING")
        self.assertEqual(code(AugmentedDesk(gw, g, desk._od, return_manifest_of=lambda rq: "fw").record_fw_return, dataclasses.replace(ret, fw_request_id="never-issued")), "FW_RETURN_NOT_AN_ISSUED_FW_RESULT")        # the existing issued-result check still comes first
