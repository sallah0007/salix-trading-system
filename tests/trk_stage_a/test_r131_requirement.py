"""R131 item 2 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on fec71193 with the R129 settlement-effects setup on BOTH routes: (a) a map {P1: [], P2: [], NOT_PLANNED: [every Gold offer]} bound, the Gold offers were filed under a key that no step plans, so no effect required a Gold row and the run finished COMPLETE_VERIFIED with no Gold row; (b) `proven_empty={'XAUUSD': ' '}` with empty P1/P2 finished COMPLETE_VERIFIED with coverage UNKNOWN and ML used; (c) a caller that caught the REJECTED first bind (all-empty map) ran the operation as the legacy unbound feed. Repair: exact plan keys, a structured scoped empty proof re-checked at bind and at every effect, and the intent to require a journal persisted BEFORE any validation. Holds are checked on the physical finals, the standalone records and every recipient stage, never only on the exception."""
import copy, os, tempfile, unittest
from .r112_settlement_fixture import Env, legacy_off, v6
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import legit
from .test_r107_source import code, run, make, reopen, resume, REC, Stop
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from .test_r129_intake import TICKS, KW, J, VAL
BOTH = ("fw", "ml"); H64 = "08d528033113acf65c67d6460bc787706715aa67b6bbd751538b502eec05715a"      # R132: a real-looking digest; a degenerate basis is held
def trial(k, j, ticks=TICKS, dep=("XAUUSD",), bkw=None, hook=None, label=None):
    out = {}
    with legacy_off():
        env = Env(k)
        with env.active():
            sp = env.sp(); f = env.adopt(v6(k, sp)); CEV.WORLD[0] = f.w
            rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "r.db"), "R-" + k, wires=CEV.WIRES); f.w.recipient = rec
            if k == "ml": f.recipient = rec
            for kind in (("FW", "ML") if k == "fw" else ("ML",)): rec.freeze(("fw-" if kind == "FW" else "ml-") + "a", kind, ("H1_LAST",), "v1", "15m", "D1", legit(VAL, (kind,)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
            if ticks is not None: out["bind"] = code(f.bind_tick_journal, j, ticks, dep, **(bkw or {}))
            def stages(l):
                if hook is not None and l == label: hook(j)
            out["code"] = code(run, f, k, stages=stages); out["status"] = f.read()["status"]; out["stages"] = sorted((x["kind"], x["stage"]) for x in rec.records()); out["solo"] = len(rec._all("solo/")); out["finals"] = [kk for kk in ("FW", "ML") if f.r._stored(kk) is not None]
            out["used"] = [s for s in out["stages"] if s[1] == "used"]
    return out
def held(t, o, k, why):
    t.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, why, o)); t.assertTrue((o.get("bind") or "").startswith("SIM_FEED_TICK") or (o["code"] or "").startswith("SIM_FEED_TICK"), (k, why, o["bind"], o["code"]))
    t.assertEqual((o["stages"], o["solo"], o["finals"]), ([], 0, []), (k, why, "no recipient stage, no standalone record, no final written"))
ALL = TICKS["P1"] + TICKS["P2"]
class Exact(unittest.TestCase):
    def test_1_offers_filed_under_an_unplanned_key_are_refused_and_the_run_is_held(self):
        for k in BOTH:
            o = trial(k, J(), ticks={"P1": [], "P2": [], "NOT_PLANNED": ALL}); self.assertEqual(o["bind"], "SIM_FEED_TICK_CAPTURE_UNPLANNED_BAR_HELD", k); held(self, o, k, "NOT_PLANNED")
            o = trial(k, J(), ticks=dict(TICKS, EXTRA=[])); self.assertEqual(o["bind"], "SIM_FEED_TICK_CAPTURE_UNPLANNED_BAR_HELD", k); held(self, o, k, "empty extra key")
    def test_2_the_exact_plan_map_is_still_the_clean_control(self):
        for k in BOTH:
            o = trial(k, J()); self.assertEqual((o["bind"], o["code"], o["status"]), (None, None, "COMPLETE_VERIFIED"), k); self.assertTrue(o["used"] or k == "fw", k)
class Empty(unittest.TestCase):
    def test_3_a_blank_or_bare_string_empty_claim_is_not_evidence(self):
        for k in BOTH:
            for ev in (" ", "BASIS-1", "", None, {"basis": "b", "range": [1, 3]}, {"basis": H64, "range": [3, 1]}, {"basis": H64, "range": [True, 3]}, {"basis": H64}, {"basis": H64, "range": [1, 3], "x": 1}, {"basis": "G" * 64, "range": [1, 3]}):
                o = trial(k, J(), ticks={"P1": [], "P2": []}, bkw=dict(proven_empty={"XAUUSD": ev})); self.assertEqual(o["bind"], "SIM_FEED_TICK_PROVEN_EMPTY_EVIDENCE_HELD", (k, ev)); held(self, o, k, repr(ev))
    def test_4_a_scoped_empty_proof_completes_and_a_row_inside_the_range_holds_at_bind_and_at_the_effect(self):
        for k in BOTH:
            ev = {"XAUUSD": {"basis": H64, "range": [1, 3]}}
            o = trial(k, J(), ticks={"P1": [], "P2": []}, bkw=dict(proven_empty=ev)); self.assertEqual((o["bind"], o["code"], o["status"]), (None, None, "COMPLETE_VERIFIED"), k)
            j = J(); j.append("XAUUSD", 2, 1000, 1.0, 140.0, 100.0, 20.0, 2, False, **KW); o = trial(k, j, ticks={"P1": [], "P2": []}, bkw=dict(proven_empty=ev)); self.assertEqual(o["bind"], "SIM_FEED_TICK_PROVEN_EMPTY_VIOLATED_HELD", k); held(self, o, k, "row at bind")
            j = J(); o = trial(k, j, ticks={"P1": [], "P2": []}, bkw=dict(proven_empty=ev), label="published1", hook=lambda jj: jj.append("XAUUSD", 3, 1000, 1.0, 140.0, 100.0, 20.0, 2, False, **dict(KW, provider="OTHER")))
            self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, "a row that appears in the proven-empty range before the dependent effect (any stream)")); self.assertIn("SIM_FEED_TICK", o["code"] or "", k)
class Swallowed(unittest.TestCase):
    def test_5_a_caller_that_swallows_the_rejected_first_bind_does_not_run_as_legacy(self):
        for k in BOTH:
            for name, t, d in (("all empty", {"P1": [], "P2": []}, None), ("unknown dep", {"P1": [], "P2": []}, ("XAUUSD",)), ("malformed", {"P1": [("x",)], "P2": []}, None)):
                o = trial(k, J(), ticks=t, dep=d); self.assertIsNotNone(o["bind"], (k, name)); self.assertEqual(o["code"], "SIM_FEED_TICK_JOURNAL_REQUIRED_NOT_BOUND_HELD", (k, name)); held(self, o, k, name)
    def test_6_the_rejected_first_bind_survives_two_cold_starts_and_a_valid_rebind_clears_it(self):
        from .test_r107_source import cut_at
        for k in BOTH:
            f, box = cut_at(k, "published1"); g = reopen(k, box); self.assertIsNotNone(code(g.bind_tick_journal, J(), {"P1": [], "P2": []}), "the first bind is rejected (all empty: unknown) and swallowed")
            box2 = {"img": copy.deepcopy(g.images()), "w": box["w"]}
            for n in (1, 2):
                h = reopen(k, box2); self.assertEqual(code(resume, h, k), "SIM_FEED_TICK_JOURNAL_REQUIRED_NOT_BOUND_HELD", (k, "cold start", n)); self.assertNotEqual(h.read()["status"], "COMPLETE_VERIFIED", (k, n))
            h = reopen(k, box2); self.assertIsNone(code(h.bind_tick_journal, J(), TICKS, ("XAUUSD",)), "a valid bind of the same operation may follow the rejected one"); self.assertIsNone(code(resume, h, k)); self.assertEqual(h.read()["status"], "COMPLETE_VERIFIED", k)
    def test_7_a_feed_that_never_asked_for_a_journal_stays_the_historical_unbound_feed(self):
        for k in BOTH:
            f = make(k); self.assertIsNone(code(run, f, k)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertIsNone(f.ledger_store.get(f.TICKINT + f.op))
if __name__ == "__main__": unittest.main()
