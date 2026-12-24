"""R125 S1 (2) (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; FW `used` stays withheld). TB74 reproductions on ae8b4b5f (V6 `r112_settlement_fixture`, H1_LAST 1106, both recipient hooks): a P2 quarantine at `legFW_done` stopped nothing, the ML leg completed with three verified stages; at `consumed` a quarantine or a SECOND matching contract still left ML `used` with ZERO standalone effects (the Gateway leg alone wrote `used`). Now (a) the Core state of every admitted observation is re-read immediately before EACH consumer-dependent effect, (b) `used` in the solo ML feed needs the standalone consumer's own VERIFIED record, appended to the Gateway leg's chain. Valid earlier history (the FW leg) stays; unsupported current credit is withheld."""
import os, tempfile, unittest
from .r112_settlement_fixture import Env, legacy_off, v6
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import legit
from .test_r107_source import code, run
from stage_a.candidate_s3a import sim_consumer_evidence as CE, sim_assembly as SA
from stage_a.core.tracker_core import TrackerCore
VAL = 1106.0
def trial(k, label=None, mode=None):
    out = {}
    with legacy_off():
        env = Env(k)
        with env.active():
            sp = env.sp(); f = env.adopt(v6(k, sp)); CEV.WORLD[0] = f.w
            rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "r.db"), "R-" + k, wires=CEV.WIRES); f.w.recipient = rec
            if k == "ml": f.recipient = rec
            for kind in (("FW", "ML") if k == "fw" else ("ML",)): rec.freeze(("fw-" if kind == "FW" else "ml-") + "a", kind, ("H1_LAST",), "v1", "15m", "D1", legit(VAL, (kind,)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
            def stages(l):
                if l != label: return
                if mode == "quar": f.w.obs.quarantine(f.w.obs.obs_key(SA.facts(timeframe="H1", bar_identity="P2", instrument="XAUUSD")), "R125_P2")
                else: f.w.obs.register_contract("SRC-C2", "v1", TrackerCore.derive_fingerprint({"symbol": "x", "timeframe": "x", "payload": "x", "watermark": 0}), 10, True)
            out["code"] = code(run, f, k, stages=stages); out["status"] = f.read()["status"]; out["stages"] = sorted((x["kind"], x["stage"]) for x in rec.records()); out["solo"] = len(rec._all("solo/"))
    return out
FULL = {"fw": [("FW", s) for s in ("acknowledged", "dispatched", "received")] + [("ML", s) for s in ("acknowledged", "dispatched", "received", "used")], "ml": [("ML", s) for s in ("acknowledged", "dispatched", "received", "used")]}
class Effects(unittest.TestCase):
    def test_1_the_clean_controls_complete_with_the_full_stages_so_the_holds_below_can_fail(self):
        for k in ("fw", "ml"):
            o = trial(k); self.assertEqual((o["code"], o["status"], o["stages"]), (None, "COMPLETE_VERIFIED", sorted(FULL[k])), k)
        self.assertEqual(trial("ml")["solo"], 1)
    def test_2_a_quarantine_or_a_second_contract_before_the_ml_leg_holds_it_and_keeps_only_the_fw_history(self):
        for mode in ("quar", "multi"):
            o = trial("fw", "legFW_done", mode); self.assertIsNotNone(o["code"], mode); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", mode)
            self.assertEqual(o["stages"], [("FW", "acknowledged"), ("FW", "dispatched"), ("FW", "received")], mode)
    def test_3_solo_ml_at_consumed_has_no_used_and_no_standalone_effect_after_a_quarantine_or_a_second_contract(self):
        for mode in ("quar", "multi"):
            o = trial("ml", "consumed", mode); self.assertIsNotNone(o["code"], mode); self.assertEqual(o["solo"], 0, mode); self.assertNotIn(("ML", "used"), o["stages"], mode); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", mode)
if __name__ == "__main__": unittest.main()
