"""R127 item 1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on bf9c92c3 (disposable SIM, both feeds): admit a CONFLICTING candidate for an already admitted bar (P1 (111,2,8) at admitted0, P2 (991,2,10) or availability 10->11 with the original bytes at admitted1), resolve it with obs.resolve_ambiguity(key, winner, 'test-maker', 'test-check'); the Core then selects the winner but `_recheck_receipts` compared the receipt with the bytes seen at ADMISSION, so the probe `_recheck_receipts(2, ...)` passed (no hold) with the Core's current payload differing from the receipt digest, and a later-version availability above the independent clock was not seen. Why the tests missed it: the R125/R126 holds only exercised quarantines and contract changes, never a RESOLVED later version of an admitted bar, and the clock tests used one availability per bar. Repair: every recheck reads the Core's CURRENT selection (payload and availability) and compares it with the unchanged receipt and the independent clock; history stays distinct from current permission (the raw candidates are kept)."""
import os, tempfile, unittest
from .r112_settlement_fixture import Env, legacy_off, v6
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import legit
from .test_r107_source import code, run
from .test_r125_source_resolution import build
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from stage_a.errors import Refusal
def winner(f, bar, x, y, av):
    r, k = f.w.admit(bar, x, y, av); core = f.w.obs; cands = core.candidates(k); want = ("x=%r;y=%r;" % (x, y)).encode().hex()
    win = [c for c, rr in cands.items() if rr["payload_hex"].startswith(want) and rr["available_asof"] == av]; assert len(win) == 1 and r == "CONFLICT_QUARANTINED", (r, len(win))
    core.resolve_ambiguity(k, win[0], "test-maker", "test-check"); return k
class Probe(unittest.TestCase):
    def probe(self, kind, bar, x, y, av):
        f = build(kind, "clean"); box = {}
        def st(l):
            if l != "admitted1" or box: return
            winner(f, bar, x, y, av)
            try: f._recheck_receipts(2, "probe"); box["probe"] = None
            except Refusal as e: box["probe"] = e.code
        c = code(run, f, kind, stages=st); return box.get("probe"), c, f.read()["status"]
    def test_1_a_resolved_later_payload_or_availability_is_held_by_the_receipt_and_the_clock_not_passed(self):
        for kind in ("fw", "ml"):
            for args, want in ((("P1", 111.0, 2.0, 8), "SOURCE_RECEIPT_NOT_MATCHED_HELD:DIFFERS"), (("P2", 991.0, 2.0, 10), "SOURCE_RECEIPT_NOT_MATCHED_HELD:DIFFERS"), (("P2", 990.0, 3.0, 11), "DECISION_CLOCK_BEFORE_AVAILABILITY")):
                probe, c, status = self.probe(kind, *args); self.assertTrue(probe is not None and want in probe, (kind, args, probe)); self.assertTrue(c is not None and want in c, (kind, args, c)); self.assertNotEqual(status, "COMPLETE_VERIFIED")
    def test_2_resolving_to_the_original_candidate_keeps_the_clean_completion(self):
        for kind in ("fw", "ml"):
            f = build(kind, "clean"); box = {}
            def st(l):
                if l != "admitted1" or box: return
                r, k = f.w.admit("P2", 991.0, 2.0, 10); core = f.w.obs; cands = core.candidates(k); box["x"] = 1
                orig = [c for c, rr in cands.items() if bytes.fromhex(rr["payload_hex"]).startswith(b"x=990.0;y=3.0;")]; self.assertEqual(len(orig), 1); core.resolve_ambiguity(k, orig[0], "test-maker", "test-check")
            self.assertIsNone(code(run, f, kind, stages=st), kind); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
    def test_3_an_unresolved_conflict_stays_held(self):
        for kind in ("fw", "ml"):
            f = build(kind, "clean")
            def st(l):
                if l == "admitted1": f.w.admit("P2", 991.0, 2.0, 10)
            c = code(run, f, kind, stages=st); self.assertIsNotNone(c, kind); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED", kind)
    def test_4_the_raw_candidates_are_kept_as_history_after_the_hold(self):
        f = build("fw", "clean"); box = {}
        def st(l):
            if l == "admitted1" and not box: box["k"] = winner(f, "P2", 991.0, 2.0, 10)
        code(run, f, "fw", stages=st); self.assertEqual(len(f.w.obs.candidates(box["k"])), 2)
    def test_6_a_resolved_later_p4_selection_is_held_by_its_receipt_at_every_later_effect(self):
        for kind, lab, want in (("fw", "admitted1", "BEFORE_DERIVE"), ("ml", "admitted1", "BEFORE_DERIVE"), ("fw", "derived1", "BEFORE_RECORD"), ("ml", "derived1", "BEFORE_RECORD")):
            f = build(kind, "clean"); box = {}
            def st(l):
                if l != lab or box: return
                box["x"] = 1; r, k = f.w.admit("P4", 2.0, 2.0, 5, tf="H4"); core = f.w.obs; cands = core.candidates(k); self.assertEqual(r, "CONFLICT_QUARANTINED")
                win = [c for c, rr in cands.items() if bytes.fromhex(rr["payload_hex"]).startswith(b"x=2.0;y=2.0;")]; self.assertEqual(len(win), 1); core.resolve_ambiguity(k, win[0], "test-maker", "test-check")
            c = code(run, f, kind, stages=st); self.assertTrue(c is not None and "SOURCE_RECEIPT_NOT_MATCHED_HELD:DIFFERS" in c and want in c, (kind, lab, c)); self.assertNotEqual(f.read()["status"], "COMPLETE_VERIFIED")
def trial(k, label, bar, x, y, av):
    out = {}
    with legacy_off():
        env = Env(k)
        with env.active():
            sp = env.sp(); f = env.adopt(v6(k, sp)); CEV.WORLD[0] = f.w
            rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "r.db"), "R-" + k, wires=CEV.WIRES); f.w.recipient = rec
            if k == "ml": f.recipient = rec
            for kind in (("FW", "ML") if k == "fw" else ("ML",)): rec.freeze(("fw-" if kind == "FW" else "ml-") + "a", kind, ("H1_LAST",), "v1", "15m", "D1", legit(1106.0, (kind,)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
            def stages(l):
                if l == label and not out.get("done"):
                    out["done"] = 1
                    try: winner(f, bar, x, y, av)
                    except Exception as e: out["w"] = repr(e)
            out["code"] = code(run, f, k, stages=stages); out["status"] = f.read()["status"]; out["stages"] = sorted((i["kind"], i["stage"]) for i in rec.records()); out["solo"] = len(rec._all("solo/"))
    return out
class Later(unittest.TestCase):
    def test_5_a_winner_resolved_after_the_fw_leg_or_the_solo_consume_holds_and_gives_no_ml_use(self):
        for k, label in (("fw", "legFW_done"), ("ml", "consumed")):
            for args in (("P2", 991.0, 2.0, 10), ("P2", 990.0, 3.0, 11)):
                o = trial(k, label, *args); self.assertNotIn("w", o, o); self.assertIsNotNone(o["code"], (k, args)); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, args))
                self.assertNotIn(("ML", "used"), o["stages"], (k, args)); self.assertEqual(o["solo"], 0, (k, args))
                if k == "fw": self.assertEqual(o["stages"], [("FW", "acknowledged"), ("FW", "dispatched"), ("FW", "received")], "the earlier FW history is kept")
if __name__ == "__main__": unittest.main()
