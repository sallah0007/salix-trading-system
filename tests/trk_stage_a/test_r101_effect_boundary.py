"""R101 items 21 and 22 (S1; B14 B15 B16 D18 TR-08/11; SIM; CODER_AUTHORED_EXECUTION; strict opt-in; `qualified` stays False; NOT a Health source, NOT a governed rights policy).
FOUND on R100 (tools/evidence/r101_repro_before.txt section 21 and 22): the Health decision of `MLConsumerPath.consume` is made ONCE, on a disposable staging, before the SIM's own effect instant. The six `before_consume` Health failures (direct, unreadable, indirect x augmented, standalone) were blocked; the four `unrelated` cases were allowed; but the TEN late changes (`before_adopt`, `after_consume`, `after_consume`+RuntimeError then retry, standalone `before_write`) still published augmented (1,1) / eligible True / standalone one VERIFIED. Separately, removing the first `/audit/` key of the Feed left the FW Feed INCONSISTENT while the ML consumer committed (1,1) and `current_use` stayed eligible; only the final seal was NOT_SEALABLE.
R101: `HealthWatch` records the ACTUAL `decide(...)` arguments of the real path and repeats exactly that decision at every effect instant (prepared put, commit put, prepared retry; standalone put); `BLOCK_PROVEN_DEPENDENCY` / any `REFUSE_*` / an unreadable supply / a changed answer is a typed hold with zero new writes. A STRICT integrated run also needs the FW Feed history VERIFIED at every effect instant (prerequisite loss, distinct from a revocation). `report()["current"]` carries `health` and `feed_prerequisite`, so a committed record stays HISTORICAL success while its CURRENT eligibility turns false (the rights-denied behaviour of R99 is preserved and re-asserted below). No global quarantine: the `unrelated` subject stays usable. The supply is a SIM input, not a governed Health source (HS_SYNTHETIC_INPUT stays in `unresolved`).
Test helpers patch `M.HS` / `S.HS` with a factory that RETAINS the original `HS(consumers, deps, supply, unread)` and replaces only `supply`; every patch and hook is restored in `finally`; every case is a FRESH world."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_composite as K, sim_ml_composition as M, sim_ml_standalone as S, sim_health_watch as HW
from . import test_r100_publication as P
from . import test_r98_integrated as I
from . import r91_world as R
ORIG = {"M": M.HS, "S": S.HS}
def factory(mod, st):
    original = ORIG["M" if mod is M else "S"]
    def f(consumers, deps, supply, unread):
        own = next(iter(deps)); other = bytes([255]) * 16; saved = list(st.setdefault("calls", []))
        st["calls"].append(dict(consumers=consumers, deps=deps, unread=unread))
        if st["kind"] == "indirect": deps = {own: (other,), other: ()}
        elif st["kind"] == "unrelated": deps = {own: (), other: ()}
        def sup():
            if not st["on"]: return ()
            if st["kind"] == "unreadable": raise LookupError("health unreadable")
            if st["kind"] in ("indirect", "unrelated"): return (other,)
            return list(deps)
        return original(consumers, deps, sup, unread)
    return f
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def aug(kind, when):
    st = {"on": False, "kind": kind}; M.HS = factory(M, st)
    try:
        f, c, L, v, s, e = P.mk(); out = {}
        if when == "before_consume": st["on"] = True
        else:
            def h():
                st["on"] = True
                if when == "after_consume_raise": raise RuntimeError("cut")
            M.HOOKS[when.replace("_raise", "")] = h
        try: e.run(); out["run"] = None
        except Refusal as x: out["run"] = x.code
        except RuntimeError: out["run"] = "RuntimeError"
        M.HOOKS.clear()
        if when == "after_consume_raise": out["retry"] = code(e.run)
        out["effects"] = c.effects(); out["eligible"] = e.report()["current"]["eligible"]; out["state"] = (f, c, e, st); return out
    finally: M.HS = ORIG["M"]; M.HOOKS.clear()
def solo(kind, when):
    st = {"on": False, "kind": kind}; S.HS = factory(S, st)
    try:
        c, g, p, s = P.Standalone().new(); out = {}
        if when == "before_consume": st["on"] = True
        else: S.HOOKS["before_write"] = lambda: st.update(on=True)
        out["run"] = code(c.consume, ancestry=s.get); S.HOOKS.clear(); out["writes"] = c._writes; out["status"] = c.read()["status"]; out["state"] = (c, s, st); return out
    finally: S.HS = ORIG["S"]; S.HOOKS.clear()
KINDS = ("direct", "unreadable", "indirect")
class Health(unittest.TestCase):
    def test_1_before_consume_blocks_six_and_unrelated_is_allowed_both_consumers(self):
        for kind in KINDS:
            o = aug(kind, "before_consume"); self.assertEqual((o["effects"], o["eligible"]), ((0, 0), False), kind)
            o = solo(kind, "before_consume"); self.assertEqual((o["writes"], o["status"]), (0, "ABSENT"), kind)
        o = aug("unrelated", "before_consume"); self.assertEqual((o["run"], o["effects"], o["eligible"]), (None, (1, 1), True)); o = solo("unrelated", "before_consume"); self.assertEqual((o["run"], o["writes"], o["status"]), (None, 1, "VERIFIED"))
    def test_2_every_late_change_is_held_with_zero_writes_augmented_prepared_commit_retry_and_standalone(self):
        for kind in KINDS:
            for when in ("before_adopt", "after_consume", "after_consume_raise"):
                o = aug(kind, when); self.assertEqual((o["effects"], o["eligible"]), ((0, 0), False), (kind, when, o)); self.assertIn("HEALTH", o.get("retry") or o["run"] or "", (kind, when, o))
            o = solo(kind, "before_write"); self.assertEqual((o["writes"], o["status"]), (0, "ABSENT"), kind); self.assertIn("HEALTH", o["run"], kind)
    def test_3_the_unrelated_subject_stays_usable_at_every_late_position(self):
        for when in ("before_adopt", "after_consume", "after_consume_raise"):
            o = aug("unrelated", when); self.assertEqual((o["effects"], o["eligible"]), ((1, 1), True), when)
        o = solo("unrelated", "before_write"); self.assertEqual((o["run"], o["writes"], o["status"]), (None, 1, "VERIFIED"))
    def test_4_the_final_decision_returns_the_proving_use_for_the_saved_actual_arguments(self):
        for kind, want in (("direct", "BLOCK_PROVEN_DEPENDENCY"), ("unreadable", "REFUSE_HEALTH_UNREADABLE"), ("indirect", "BLOCK_PROVEN_DEPENDENCY")):
            st = {"on": False, "kind": kind}; M.HS = factory(M, st)
            try:
                f, c, L, v, s, e = P.mk(); M.HOOKS["before_adopt"] = lambda: st.update(on=True)
                try: e.run()
                except Refusal: pass
                hw = c._hw; self.assertEqual(hw.args[1], "ML"); sup = hw._s; self.assertEqual(sup.decide(*hw.args)[0], want, kind)
            finally: M.HS = ORIG["M"]; M.HOOKS.clear()
    def test_5_after_the_cause_is_removed_the_retry_completes_exactly_once(self):
        for kind in KINDS:
            o = aug(kind, "after_consume"); f, c, e, st = o["state"]; self.assertEqual(c.effects(), (0, 0)); st["on"] = False
            M.HS = factory(M, st)
            try: e.run()
            finally: M.HS = ORIG["M"]
            self.assertEqual(c.effects(), (1, 1), kind); e.run(); self.assertEqual(c.effects(), (1, 1), "no double effect")
    def test_6_a_committed_record_stays_historical_success_while_its_current_eligibility_turns_false(self):
        for kind in KINDS:
            st = {"on": False, "kind": kind}; M.HS = factory(M, st)
            try:
                f, c, L, v, s, e = P.mk(); M.HOOKS["after_commit"] = lambda: st.update(on=True); e.run(); M.HOOKS.clear()
                r = e.report(); self.assertEqual((c.effects(), r["history"]["status"]), ((1, 1), "VERIFIED")); self.assertNotEqual(r["current"]["health"], "ELIGIBLE", kind); self.assertFalse(r["current"]["eligible"], kind)
            finally: M.HS = ORIG["M"]; M.HOOKS.clear()
    def test_7_the_rights_denied_control_still_blocks_new_and_retry_and_removes_current_eligibility(self):
        f, c, L, v, s, e = P.mk(); e.run(); self.assertTrue(e.report()["current"]["eligible"]); f.w.auth.set_rights("DENIED", "denied-sim-control")
        r = e.report(); self.assertEqual(r["history"]["status"], "VERIFIED"); self.assertFalse(r["current"]["eligible"])
        f2, c2, L2, v2, s2, e2 = P.mk(); f2.w.auth.set_rights("DENIED", "denied-sim-control"); self.assertIsNotNone(code(e2.run)); self.assertEqual(c2.effects(), (0, 0))
    def test_8_removal_control_a_noop_recheck_publishes_the_late_change_so_the_assertions_can_fail(self):
        real = HW.HealthWatch.recheck; HW.HealthWatch.recheck = lambda self: None
        try: o = aug("direct", "before_adopt"); s2 = solo("direct", "before_write")
        finally: HW.HealthWatch.recheck = real
        self.assertEqual(o["effects"], (1, 1), "without the repeated decision the R100 defect returns"); self.assertEqual(s2["writes"], 1)
    def test_9_the_factory_retains_the_original_supplier_arguments_and_nothing_is_left_patched(self):
        self.assertIs(M.HS, ORIG["M"]); self.assertIs(S.HS, ORIG["S"]); self.assertEqual(M.HOOKS, {}); self.assertEqual(S.HOOKS, {})
class Prerequisite(unittest.TestCase):
    def lose(self, f):
        d = f.stores()["audit"]._d; k = next(x for x in d if "/audit/" in x); return k, d.pop(k)
    def case(self, when):
        f, c, L, v, s, e = I.mk(); k = K.Composite(f, c, L, v, s.get); box = []
        if when == "before_run": box.append(self.lose(f))
        else: M.HOOKS[when] = lambda: box.append(self.lose(f))
        try: out = code(k.run)
        finally: M.HOOKS.clear()
        return f, c, k, box, out
    def test_10_audit_key_loss_before_run_before_adopt_and_after_consume_gives_no_new_effect_and_parity(self):
        for when in ("before_run", "before_adopt", "after_consume"):
            f, c, k, box, out = self.case(when); self.assertIn("FEED_PREREQUISITE_NOT_VERIFIED_HELD", out, when); self.assertEqual(c.effects(), (0, 0), when)
            self.assertEqual(f.read()["status"], "INCONSISTENT"); cu = k.current_use(); self.assertFalse(cu["eligible"], when); self.assertEqual(code(k.seal), "SIM_COMPOSITE_NOT_SEALABLE_HELD", when)
            g, cc = R.cold(f); self.assertEqual(g.read()["status"], "INCONSISTENT", "cold parity: the Feed prerequisite loss reads the same cold"); self.assertEqual(cc.effects(), (0, 0))
    def test_11_restoring_the_key_lets_the_retry_succeed_once_and_a_second_run_adds_nothing(self):
        for when in ("before_run", "before_adopt", "after_consume"):
            f, c, k, box, out = self.case(when); f.stores()["audit"]._d[box[0][0]] = box[0][1]
            self.assertIsNone(code(k.run), when); self.assertEqual(c.effects(), (1, 1), when); self.assertTrue(k.current_use()["eligible"]); self.assertIsNone(code(k.run)); self.assertEqual(c.effects(), (1, 1), "no double effect")
    def test_12_a_loss_after_the_commit_keeps_history_and_makes_current_ineligible(self):
        f, c, L, v, s, e = I.mk(); k = K.Composite(f, c, L, v, s.get); k.run(); self.assertEqual(c.effects(), (1, 1)); self.lose(f)
        self.assertFalse(k.current_use()["eligible"]); self.assertEqual(c.effects(), (1, 1), "the ML record is HISTORICAL success; the Feed loss only removes CURRENT eligibility")
    def test_13_removal_control_without_the_feed_prerequisite_the_ml_effect_commits_over_an_inconsistent_feed(self):
        real = M.SimFwMlConsume._feed_prerequisite; M.SimFwMlConsume._feed_prerequisite = lambda self: None
        try: f, c, k, box, out = self.case("before_adopt")
        finally: M.SimFwMlConsume._feed_prerequisite = real
        self.assertEqual(c.effects(), (1, 1), "the R100 defect: the ML consumer committed while the Feed was INCONSISTENT (only the seal held: %s)" % out); self.assertEqual(f.read()["status"], "INCONSISTENT")
if __name__ == "__main__": unittest.main()
