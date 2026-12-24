"""R129 line 2 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on 8ec77d59. (A) strict2: with SRC-C1/v1 pre-registered (battery true, max_staleness 10) `SP.enter(..., contracts=[('SRC-C1','v1',0)], decision_clock=AV_CLOCK+1)` completed COMPLETE_VERIFIED on both the paired and the solo feed (113,993), because `bind_source_receipts` only registered MISSING keys and never compared an existing key's terms: the entered 0 was ignored, matched 10 passed, the unregistered control held STALE_WATERMARK, the reverse mismatch (persisted 0, entered 10) held only later, and age zero (the default test clock) masked both. (B) V6 (`test_r125_settlement_effects` Env, legacy_off): admitting a conflicting candidate for P2 with the SAME bytes at availability 9 (or vintage REVISED) and resolving it with `resolve_ambiguity` at legFW_done (paired) or consumed (solo) still completed with ML used, and the H4 auxiliary P4 changed 5 -> 4 at admitted0/1 likewise: the receipt covers bytes, not availability or vintage, and `_receipt_match` was given the CURRENT availability for staleness only. Why earlier tests missed it: R127 probed the selected version with a changed price or a LATER availability (11, held by the clock), never an EARLIER one or another vintage, and R108/R126 pre-registered the contract with the same bound they entered. Repair: the entered terms are compared with the persisted ones before any registration, port or state write, and the Core's selected availability and vintage are compared with the admitted ones before every dependent effect, receipts or not."""
import os, tempfile, unittest
from .r112_settlement_fixture import Env, legacy_off, v6
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import legit
from .test_r107_source import code, run
from . import test_r108_receipts as R8
from .r126_clock import AV_CLOCK
from stage_a.candidate_s3a import sim_consumer_evidence as CE, sim_feed as F, sim_strict_profile as SP
from stage_a.core.tracker_core import TrackerCore
def terms(kind, persisted, entered, plus=1, rc=None):
    f = R8.make(kind)
    if persisted is not None: f.w.obs.register_contract("SRC-C1", "v1", TrackerCore.derive_fingerprint({"symbol": "x", "timeframe": "x", "payload": "x", "watermark": 0}), persisted, True)
    c = code(SP.enter, f, steps=F.STEPS, facts=R8.table(), expected_delivery=R8.ed(kind), receipts=rc or R8.receipts(), contracts=[("SRC-C1", "v1", entered)], decision_clock=lambda b, w: AV_CLOCK(b, w) + plus)
    return f, c
class Terms(unittest.TestCase):
    def test_1_an_entered_bound_that_differs_from_the_persisted_one_holds_before_any_write_both_ways_on_both_feeds(self):
        for kind in ("fw", "ml"):
            for persisted, entered in ((10, 0), (0, 10), (10, 9)):
                f, c = terms(kind, persisted, entered); self.assertEqual(c, "SIM_FEED_SOURCE_CONTRACT_TERMS_DIFFER_FROM_PERSISTED_HELD", (kind, persisted, entered)); self.assertIsNone(getattr(f, "_receipts", None), "no receipts, no clock, no port"); self.assertNotIn("pre_effect", f.r.ports)
                self.assertEqual(f.w.obs._replay()["contracts"][("SRC-C1", "v1")]["max_staleness"], persisted, "the persisted terms are untouched")
    def test_2_matching_terms_complete_and_an_unregistered_contract_still_decides_staleness(self):
        for kind in ("fw", "ml"):
            f, c = terms(kind, 10, 10); self.assertIsNone(c); self.assertIsNone(code(R8.run, f, kind)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
            f, c = terms(kind, None, 0); self.assertIsNone(c); self.assertEqual(code(R8.run, f, kind), "SIM_FEED_SOURCE_RECEIPT_NOT_MATCHED_HELD:STALE_WATERMARK", "the unregistered control holds on its OWN entered bound")
            f, c = terms(kind, None, 10); self.assertIsNone(c); self.assertIsNone(code(R8.run, f, kind))
    def test_3_a_repeat_of_the_same_terms_is_idempotent_and_a_rebind_to_other_terms_is_held(self):
        for kind in ("fw", "ml"):
            f, c = terms(kind, None, 10); self.assertIsNone(c); self.assertIsNone(code(f.bind_source_receipts, R8.receipts(), [("SRC-C1", "v1", 10)], decision_clock=AV_CLOCK)); self.assertEqual(code(f.bind_source_receipts, R8.receipts(), [("SRC-C1", "v1", 0)], decision_clock=AV_CLOCK), "SIM_FEED_SOURCE_RECEIPTS_REBOUND_HELD")
    def test_4_a_cold_reopen_with_another_bound_is_held_and_with_the_same_bound_resumes(self):
        for kind in ("fw", "ml"):
            f, box = R8.cut2(kind, "admitted1"); cls = F.Feed if kind == "fw" else __import__("stage_a.candidate_s3a.sim_ml_feed", fromlist=["MlFeed"]).MlFeed
            self.assertEqual(code(R8.reopen2, kind, box), None, "same terms resume")
            import copy
            from stage_a.candidate_s3a import sim_recording as REC
            src = REC.WitnessSource().pin(box["w"]); c = code(SP.reopen, cls, copy.deepcopy(box["img"]), historical=box["w"], witness_source=src, steps=F.STEPS, facts=R8.table(), expected_delivery=R8.ed(kind), receipts=R8.receipts(), contracts=[("SRC-C1", "v1", 0)], decision_clock=AV_CLOCK)
            self.assertIsNotNone(c, kind)
VAL = 1106.0
def pick(core, key, x, y, av, vint):
    want = ("x=%r;y=%r;" % (x, y)).encode().hex(); w = [c for c, rr in core.candidates(key).items() if rr["payload_hex"].startswith(want) and rr["available_asof"] == av and rr["vintage"] == vint]; return w
def trial(k, label, bar, x, y, av, vint="ORIGINAL_AS_OBSERVED", tf="H1", resolve="new"):
    out = {}
    with legacy_off():
        env = Env(k)
        with env.active():
            sp = env.sp(); f = env.adopt(v6(k, sp)); CEV.WORLD[0] = f.w
            rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "r.db"), "R-" + k, wires=CEV.WIRES); f.w.recipient = rec
            if k == "ml": f.recipient = rec
            for kind in (("FW", "ML") if k == "fw" else ("ML",)): rec.freeze(("fw-" if kind == "FW" else "ml-") + "a", kind, ("H1_LAST",), "v1", "15m", "D1", legit(VAL, (kind,)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
            def st(l):
                if l != label or out: return
                r, key = f.w.admit(bar, x, y, av, tf=tf, vint=vint); out["r"] = r; core = f.w.obs
                if resolve == "new": w = pick(core, key, x, y, av, vint); assert len(w) == 1 and r == "CONFLICT_QUARANTINED", (r, w); core.resolve_ambiguity(key, w[0], "m", "c")
                elif resolve == "orig":
                    o = [c for c, rr in core.candidates(key).items() if rr["available_asof"] == ORIG[bar] and rr["vintage"] == "ORIGINAL_AS_OBSERVED" and rr["payload_hex"].startswith(ORIGX[bar])]; assert len(o) == 1; core.resolve_ambiguity(key, o[0], "m", "c")
            out["code"] = code(run, f, k, stages=st); out["status"] = f.read()["status"]; out["stages"] = sorted((x["kind"], x["stage"]) for x in rec.records())
    return out
ORIG = {"P1": 8, "P2": 10, "P4": 5}; ORIGX = {"P2": b"x=990.0;y=3.0;".hex()}
CUT = (("fw", "legFW_done"), ("ml", "consumed"))
class Selection(unittest.TestCase):
    def test_1_the_clean_control_completes_so_every_hold_below_can_fail(self):
        for k, _l in CUT:
            o = trial(k, "none", "P2", 990.0, 3.0, 10); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), k)
    def test_2_an_earlier_availability_or_another_vintage_of_the_same_bytes_is_held_before_the_next_effect(self):
        for k, label in CUT:
            for av, vint, want in ((9, "ORIGINAL_AS_OBSERVED", "SELECTED_AVAILABILITY_DIFFERS"), (10, "REVISED", "SELECTED_VINTAGE_DIFFERS")):
                o = trial(k, label, "P2", 990.0, 3.0, av, vint); self.assertIn(want, o["code"] or "", (k, av, vint)); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED")
                if k == "fw": self.assertIn(("FW", "received"), o["stages"], "the earlier FW leg stays"); self.assertNotIn(("ML", "used"), o["stages"])
                else: self.assertNotIn(("ML", "used"), o["stages"])
    def test_3_the_contrast_controls_keep_their_own_codes(self):
        for k, label in CUT:
            o = trial(k, label, "P2", 991.0, 2.0, 10); self.assertIn("SOURCE_RECEIPT_NOT_MATCHED_HELD:DIFFERS", o["code"] or "", "changed price"); o = trial(k, label, "P2", 990.0, 3.0, 11); self.assertIn("DECISION_CLOCK_BEFORE_AVAILABILITY", o["code"] or "", "future 11")
            o = trial(k, label, "P2", 991.0, 2.0, 10, resolve="orig"); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), "the original winner completes")
            o = trial(k, label, "P2", 990.0, 3.0, 9, resolve="none"); self.assertIsNotNone(o["code"], "an unresolved ambiguity is held")
    def test_4_the_h4_auxiliary_changed_5_to_4_is_held_at_admitted0_and_admitted1_on_both_routes(self):
        for k in ("fw", "ml"):
            for label in ("admitted0", "admitted1"):
                o = trial(k, label, "P4", 1.0, 1.0, 4, tf="H4"); self.assertIsNotNone(o["code"], (k, label)); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, label)); self.assertNotIn(("ML", "used"), o["stages"])
if __name__ == "__main__": unittest.main()
