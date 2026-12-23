"""R129 line 4 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on 8ec77d59 with the R125 settlement-effects setup (Env, v6, WORLD, RecipientEvidence, H1_LAST 1106 v1 15m D1, legacy_off) and `bind_tick_journal(j, {P1: [Gold1 104, Gold2 130, EURUSD1 1.1], P2: [Gold3 105]})`: capacity 1 stopped at the first held offer so EURUSD was never offered (unaccounted); solo `MlFeed.run` had no `_capture_ticks` (clean, full and conflict-preseeded journals were never read, all COMPLETE_VERIFIED with standalone ML used); a prior conflict (104 then 109) or a late conflict at legFW_done/consumed, and `declare_expected` Gold 1..4 with only 1..3 offered, also finished; test_r128_intake caught Refusal and allowed zero USDJPY. Why R128 tests missed it: they bound a bare Feed, never the V6 route with a recipient, never the solo feed, asserted the first hold only, and never changed the journal between stages. Repair: the capture is part of both feed entries and the resume path; every offer is made and read back independently (per-offer disposition report), only a problem on a depended-on instrument holds, the map must name every planned bar, the offers are re-read before each dependent effect, declared coverage is judged (tail after the last bar)."""
import os, tempfile, unittest
from .r112_settlement_fixture import Env, legacy_off, v6
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import legit
from .test_r107_source import code, run
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from stage_a.candidate_s3a.sim_tick_journal import TickJournal as T
VAL = 1106.0
KW = dict(volume=19, time_s=1, provider="P", server="SRVP", epoch="epP")
def tk(ins, seq, bid): return (ins, seq, 1000, bid, 140.0, 100.0, 20.0, 2, False, dict(KW))
TICKS = {"P1": [tk("XAUUSD", 1, 104.0), tk("XAUUSD", 2, 130.0), tk("EURUSD", 1, 1.1)], "P2": [tk("XAUUSD", 3, 105.0)]}
def J(**k): return T(os.path.join(tempfile.mkdtemp(), "t.db"), **k)
def trial(k, j, ticks=TICKS, dep=("XAUUSD",), label=None, hook=None, expect=None):
    out = {}
    with legacy_off():
        env = Env(k)
        with env.active():
            sp = env.sp(); f = env.adopt(v6(k, sp)); CEV.WORLD[0] = f.w
            rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "r.db"), "R-" + k, wires=CEV.WIRES); f.w.recipient = rec
            if k == "ml": f.recipient = rec
            for kind in (("FW", "ML") if k == "fw" else ("ML",)): rec.freeze(("fw-" if kind == "FW" else "ml-") + "a", kind, ("H1_LAST",), "v1", "15m", "D1", legit(VAL, (kind,)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
            if expect: [j.declare_expected(*e) for e in expect]
            bound = code(f.bind_tick_journal, j, ticks, dep); out["bind"] = bound
            def stages(l):
                if hook is not None and l == label: hook(j)
            out["code"] = code(run, f, k, stages=stages); out["status"] = f.read()["status"]; out["stages"] = sorted((x["kind"], x["stage"]) for x in rec.records()); out["report"] = f.tick_capture_report(); out["solo"] = len(rec._all("solo/")); out["finals"] = [kk for kk in ("FW", "ML") if f.r._stored(kk) is not None]
    return out
def disp(o, bar, ins): return [r["disposition"] for r in o["report"].get(bar, []) if r["instrument"] == ins]
class Both(unittest.TestCase):
    def test_1_clean_control_stores_every_offer_on_both_routes_and_completes(self):
        for k in ("fw", "ml"):
            j = J(); o = trial(k, j); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), k); self.assertEqual(j.stats()["stored"], 4, k); self.assertEqual(disp(o, "P1", "EURUSD"), ["STORED"])
    def test_2_capacity_one_accounts_for_every_offer_and_holds_the_dependent_effects_only(self):
        for k in ("fw", "ml"):
            j = J(capacity=1); o = trial(k, j); self.assertEqual(o["code"] and "SIM_FEED_TICK_CAPTURE_HELD" in o["code"], True, (k, o["code"])); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED"); self.assertFalse(o["stages"], "no recipient effect")
            s = j.stats(); self.assertEqual((s["stored"], s["pending"], s["dropped"]), (1, 2, 0), k); self.assertEqual(sorted(r["disposition"] for r in o["report"]["P1"]), ["PENDING", "PENDING", "STORED"], "Gold1 stored, Gold2 and EURUSD1 pending: none unaccounted")
    def test_3_a_conflict_on_an_unrelated_instrument_is_dispositioned_and_does_not_stop_the_dependent_work(self):
        for k in ("fw", "ml"):
            j = J(); j.append("EURUSD", 1, 1000, 9.9, 140.0, 100.0, 20.0, 2, False, **KW); o = trial(k, j); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), k); self.assertEqual(disp(o, "P1", "EURUSD"), ["CONFLICT"]); self.assertEqual(disp(o, "P1", "XAUUSD"), ["STORED", "STORED"])
    def test_4_a_conflict_on_a_depended_on_instrument_holds_before_any_derive_on_both_routes(self):
        for k in ("fw", "ml"):
            j = J(); j.append("XAUUSD", 1, 1000, 109.0, 140.0, 100.0, 20.0, 2, False, **KW); o = trial(k, j); self.assertIn("SIM_FEED_TICK_CAPTURE_HELD", o["code"] or "", k); self.assertFalse(o["stages"]); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED")
    def test_5_a_prior_contested_key_and_a_late_conflict_at_each_cut_hold_the_remaining_effects(self):
        j = J(); j.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **KW); j.append("XAUUSD", 1, 1000, 109.0, 140.0, 100.0, 20.0, 2, False, **KW); o = trial("fw", j)
        self.assertIn("SIM_FEED_TICK_CAPTURE_HELD", o["code"] or ""); self.assertEqual(disp(o, "P1", "XAUUSD")[0], "STORED_CONTESTED")
        for k, label in (("fw", "legFW_done"), ("ml", "consumed")):
            j = J(); o = trial(k, j, label=label, hook=lambda jj: jj.append("XAUUSD", 2, 1000, 131.0, 140.0, 100.0, 20.0, 2, False, **KW))
            self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, label)); self.assertIn("SIM_FEED_TICK_CAPTURE_HELD", o["code"] or "", (k, label))
            if k == "fw": self.assertNotIn(("ML", "used"), o["stages"]); self.assertIn(("FW", "received"), o["stages"], "the earlier FW leg stays exactly once")
    def test_6_declared_coverage_gold_1_to_4_with_only_1_to_3_offered_does_not_finish(self):
        for k in ("fw", "ml"):
            j = J(); o = trial(k, j, expect=[("XAUUSD", 1, 4)]); self.assertIn("SIM_FEED_TICK_COVERAGE_GAP_HELD", o["code"] or "", k); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED")
        j = J(); o = trial("fw", j, expect=[("XAUUSD", 1, 3)]); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), "the complete declared range finishes")
    def test_7_the_map_must_name_every_planned_bar_and_an_empty_offer_is_recorded_not_zero(self):
        j = J(); o = trial("fw", j, ticks={"P1": TICKS["P1"]}); self.assertEqual(o["bind"], "SIM_FEED_TICK_CAPTURE_UNBOUND_BAR_HELD")
        j = J(); o = trial("fw", j, ticks={"P1": TICKS["P1"], "P2": []}); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED")); inc = [r for r in __import__("sqlite3").connect(j.path).execute("SELECT kind FROM incidents")]; self.assertIn(("NO_TICKS_OFFERED",), inc)
    def test_8_a_restart_with_another_offered_map_is_held_and_a_malformed_offer_is_an_incident_not_a_silent_skip(self):
        j = J(); trial("fw", j); o = trial("fw", j, ticks={"P1": TICKS["P1"][:2], "P2": TICKS["P2"]}); self.assertEqual(o["bind"], "SIM_TICK_JOURNAL_FEED_BINDING_DIFFERS")
        j = J(); bad = dict(TICKS, P2=[("XAUUSD", 3, 2000, -0.0, 140.0, 100.0, 20.0, 2, False, dict(KW))]); o = trial("fw", j, ticks=bad); self.assertIn("SIM_FEED_TICK_CAPTURE_HELD", o["code"] or ""); self.assertTrue(any(r["disposition"].startswith("REFUSED:") for r in o["report"]["P2"]))
        self.assertIn(("OFFER_REFUSED",), list(__import__("sqlite3").connect(j.path).execute("SELECT kind FROM incidents")))
    def test_9_a_resume_offers_the_ticks_of_an_adopted_published_bar_instead_of_skipping_its_intake(self):
        from .test_r107_source import cut_at, reopen, resume
        for k in ("fw", "ml"):
            f, box = cut_at(k, "published0"); g = reopen(k, box); j = J(); g.bind_tick_journal(j, TICKS, ("XAUUSD",)); c = code(resume, g, k)
            self.assertIsNone(c, (k, c)); self.assertEqual(j.stats()["stored"], 4, k); self.assertEqual(disp({"report": g.tick_capture_report()}, "P1", "XAUUSD"), ["STORED", "STORED"], "P1 was already published: its offers are still made and read back")
if __name__ == "__main__": unittest.main()
