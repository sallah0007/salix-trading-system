"""R98 item 10 (SIM; CODER_AUTHORED_EXECUTION; UNQUALIFIED; tests supply FIXTURES ONLY). The opt-in strict integrated entry `sim_integrated.StrictIntegrated` over the real Feed / Gateway / FW receiver / augmented consume."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_integrated as SI, sim_ancestry as AN, sim_ml_composition as M, sim_provider as PV
from .r91_world import world, snap, changed, cold
from .test_r92_provider import ledger_for, prov
from .test_r98_ancestry import expected, code
def mk(kind="direct", **kw):
    f, c = world(True); L, ver = ledger_for(c, available_at=9); g, p = expected(c, kind); src = AN.AuthoritativeSource(g, p); return f, c, L, ver, src, SI.StrictIntegrated(c, L, PV.Anchor.of(L, ver), src.get)
class Entry(unittest.TestCase):
    def test_1_a_strict_provider_and_complete_independently_carried_ancestry_complete_once_with_history_and_current_reported_apart(self):
        f, c, L, ver, src, e = mk(); z = e.run(); r = e.report()
        self.assertEqual((z.blockers, c.effects(), r["label"], r["qualified"]), ((), (1, 1), SI.LABEL, False)); self.assertEqual((r["history"]["status"], r["history"]["strict_request"], r["history"]["ancestry_bound"]), ("VERIFIED", True, True))
        self.assertTrue(r["current"]["eligible"], r["current"]); self.assertGreaterEqual(len(r["unresolved"]), 4); self.assertTrue(any("HS_SYNTHETIC_INPUT" in u for u in r["unresolved"]))
        e.run(); self.assertEqual(c.effects(), (1, 1))      # a replay adds no effect
    def test_2_missing_plain_substituted_and_foreign_inputs_are_refused_before_any_write(self):
        f, c, L, ver, src, e = mk(); b = snap(f)
        plain = lambda fid, v, ev: {}; foreign = prov(L, ver)      # a re-created provider over the same ledger is a different object: substitution
        for name, rb in (("plain", plain), ("foreign", foreign), ("none", None)):
            out = code(e._preconditions, rb); self.assertTrue(out and ("NOT_STRICT" in out or "SUBSTITUTED" in out), (name, out))
        f2, c2, L2, ver2, src2, e2 = mk(); src2.drop(); self.assertTrue("SOURCE_LOST" in (code(e2.run) or "")); self.assertEqual(c2.effects(), (0, 0))
        f3, c3, *_ , e3 = mk(); c3b = c3; g, p = expected(c3, "direct"); bad = AN.AuthoritativeSource(g, AN.Pin.of(g)); e3.src = bad.get; self.assertTrue("ANCESTRY_INCOMPLETE" in (code(e3.run) or "")); self.assertEqual(c3.effects(), (0, 0))
        f4, c4, *_ , e4 = mk("indirect"); g, p = expected(c4, "indirect", issuances=(("MODEL", "GEN"),)); e4.src = AN.AuthoritativeSource(g, AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED")).get; self.assertTrue("ANCESTRY_INCOMPLETE" in (code(e4.run) or "")); self.assertEqual(c4.effects(), (0, 0))
        self.assertEqual(changed(b, snap(f)), {})
    def test_3_provider_withdrawn_after_completion_leaves_a_complete_history_and_an_ineligible_current_use_with_the_reason(self):
        f, c, L, ver, src, e = mk(); e.run(); L.revoke(*[k for k in [(PV.ProviderLedger.records(L)[0]["feature"][0], ver)]][0]); r = e.report()
        self.assertEqual(r["history"]["status"], "VERIFIED"); self.assertFalse(r["current"]["eligible"]); self.assertIn("HEAD_DIFFERS_FROM_THE_CARRIED_ANCHOR", r["current"]["provider"])      # the carried anchor catches the withdrawal first (a typed reason); self.assertEqual(r["current"]["ancestry"], "ELIGIBLE")
    def test_4_ancestry_lost_after_completion_is_reported_without_corrupting_the_history(self):
        f, c, L, ver, src, e = mk(); e.run(); src.drop(); r = e.report(); self.assertEqual((r["history"]["status"], r["current"]["ancestry"], r["current"]["eligible"]), ("VERIFIED", "SOURCE_LOST", False))
    def test_5_recovery_on_the_same_image_completes_once_after_a_crash_between_the_prepared_prefix_and_the_commit(self):
        f, c, L, ver, src, e = mk(); M.HOOKS["after_consume"] = lambda: (_ for _ in ()).throw(RuntimeError("crash"))
        try:
            try: e.run()
            except RuntimeError: pass
        finally: M.HOOKS.clear()
        self.assertEqual(c.effects(), (0, 0)); g2, c2 = cold(f); L2 = L; e2 = SI.StrictIntegrated(c2, L, e.anchor, src.get); z = e2.run()
        self.assertEqual((z.blockers, c2.effects(), c2.read()["status"]), ((), (1, 1), "VERIFIED")); e2.run(); self.assertEqual(c2.effects(), (1, 1))
    def test_6_authority_moving_at_the_final_instant_holds_a_fresh_run_before_the_first_prepared_write(self):
        f, c, L, ver, src, e = mk()
        orig = c.f.w.auth.effect_state; M.HOOKS["before_adopt"] = lambda: setattr(c.f.w.auth, "effect_state", lambda: (type("E", (), {"epoch": 99, "digest": "moved"})(), ()))
        try: out = code(e.run)
        finally: M.HOOKS.clear(); c.f.w.auth.effect_state = orig
        self.assertTrue(out and "AUTHORITY_MOVED" in out, out); self.assertEqual(c.effects(), (0, 0)); self.assertFalse([k for k in c.st._d if k.endswith("/prepared") or "/prepared" in k], "no prepared prefix was written")      # R98: the instant is proven BEFORE the first write (a prefix would be recoverable but must not exist)
    def test_7_the_older_demonstrations_are_not_flipped(self):
        f, c = world(True); self.assertFalse(c.strict_integrated); self.assertFalse(c.require_ancestry_when_strict)
if __name__ == "__main__": unittest.main()
