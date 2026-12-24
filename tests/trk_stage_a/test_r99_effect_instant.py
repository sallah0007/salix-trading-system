"""R99 item 11 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; no production API; no durability or exactly-once claim; every value SYNTHETIC).
REPRODUCED ON CLEAN R98 (tools/evidence/r99_repro_before.txt): (a) fresh composition: `after_consume` installs a `_joint_now` wrapper that reads the authority and THEN drops the authoritative ancestry; the commit was still written ((1,1), SOURCE_LOST); (b) prepared retry: the same through `before_adopt`; (c) standalone: `HOOKS['before_write'] = src.drop` -> `u.consume(ancestry=src.get)` wrote 1 and read VERIFIED.
R99 does not merely move the last callback. The ancestry source is VERSIONED (`AuthoritativeSource.token()`; every `replace` and `drop` advances it, so an ABA moves it too) and each effect write is preceded, with NO harness callback between the last read and the write, by ONE guard: the joint authority state, the token, the provider and ancestry re-read, the token AGAIN, compared with the token taken at the START of the call. A loss, swap or ABA anywhere up to the guard (including INSIDE the reads, by a source whose `get` mutates after copying) holds with zero writes of the step; a change AFTER the write is history and is preserved. The strict integrated ENTRY refuses an unfenced source."""
import copy, threading, unittest
from . import r102_controls as R102C
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ancestry as AN, sim_ml_composition as M, sim_ml_standalone as S, sim_provider as PV
from .r91_world import world, snap, changed, cold
from .test_r92_provider import ledger_for
from .test_r98_ancestry import expected, code
from .test_r98_integrated import mk
from . import test_r93_standalone as ST

def aba(src): g, p = src.get(); src.replace(g, copy.deepcopy(p)); src.replace(g, p)
MUT = {"drop": lambda s, L, c: s.drop(), "aba": lambda s, L, c: aba(s), "swap": lambda s, L, c: s.replace(*_other(c))}
def _other(c):
    g, p = expected(c, "direct"); g2 = copy.deepcopy(g); g2.versions = dict(g2.versions); p2 = AN.Pin(g2.digest(), g2.subject, g2.versions, origin="CARRIED")
    g2.nodes = dict(g2.nodes); k = [n for n in g2.nodes if g2.nodes[n][0] == "DATASET"][0]; g2.nodes[k] = ("DATASET", "OTHER"); p2 = AN.Pin(g2.digest(), g2.subject, g2.versions, origin="CARRIED"); return g2, p2
class Nasty(AN.AuthoritativeSource):
    """a fenced source whose `at`-th read moves the version (an ABA-like move INSIDE the read window, after the copy was made)"""
    def __init__(self, g, p, at): super().__init__(g, p); self.at = at; self.n = 0
    def get(self):
        r = super().get(); self.n += 1
        if self.n == self.at: self.version += 2
        return r
def commit_key(c): return c._k(c.identity(c._issued())[0], "commit")
def has_commit(c): return c._load(commit_key(c)) is not None
def has_prepared(c): return c._load(c._k(c.identity(c._issued())[0], "prepared")) is not None
def inject_after_joint(c, fn):
    """the Manager's wrapper: the joint authority state is READ, then the harness mutates, then the read value is returned (the mutation lands INSIDE the guard's own read window)"""
    orig = c._joint_now
    def final(*a): ev = orig(*a); fn(); return ev
    c._joint_now = final; return orig

class Composition(unittest.TestCase):
    def test_1_the_manager_wrappers_fresh_and_retry_hold_before_the_commit_and_the_prepared_prefix_is_recoverable(self):
        for how in ("drop", "aba", "swap"):
            f, c, L, v, s, e = mk(); mutate = lambda: MUT[how](s, L, c); orig = c._joint_now
            M.HOOKS["after_consume"] = lambda: inject_after_joint(c, mutate)      # the first effect (prepared) is written; the guard before the COMMIT meets the mutation
            try: out = code(e.run)
            finally: M.HOOKS.clear(); c._joint_now = orig
            self.assertTrue(out and ("SOURCE_LOST" in out or "FENCE_MOVED" in out or "ANCESTRY" in out), (how, out)); self.assertFalse(has_commit(c), how); self.assertTrue(has_prepared(c), how)
            self.assertNotEqual(c.read()["status"], "VERIFIED", how)
            g, p = expected(c, "direct"); s.replace(g, p); w = c._writes; z = e.run(); self.assertEqual((z.blockers, c.effects(), c._writes - w, has_commit(c)), ((), (1, 1), 1, True), how + ": the recoverable prefix completes with ONE write"); w = c._writes; e.run(); self.assertEqual(c._writes, w, "replay adds no write")
        for how in ("drop", "aba", "swap"):      # PREPARED RETRY: crash after the prepared put, then the wrapper during the retry
            f, c, L, v, s, e = mk(); M.HOOKS["after_consume"] = lambda: (_ for _ in ()).throw(RuntimeError("crash"))
            try:
                try: e.run()
                except RuntimeError: pass
            finally: M.HOOKS.clear()
            orig = c._joint_now; mutate = lambda: MUT[how](s, L, c); M.HOOKS["before_adopt"] = lambda: inject_after_joint(c, mutate)
            try: out = code(e.run)
            finally: M.HOOKS.clear(); c._joint_now = orig
            self.assertTrue(out, how); self.assertFalse(has_commit(c), how + " retry")
            g, p = expected(c, "direct"); s.replace(g, p); z = e.run(); self.assertEqual((c.effects(), has_commit(c)), ((1, 1), True), how)
    def test_2_a_mutation_at_every_seam_before_the_commit_holds_and_after_the_commit_is_history_that_is_preserved(self):
        seams = ("before_consume", "before_adopt", "after_consume"); n = 0
        for seam in seams:
            for how in ("drop", "aba", "swap"):
                f, c, L, v, s, e = mk(); M.HOOKS[seam] = lambda: MUT[how](s, L, c)
                try: out = code(e.run)
                finally: M.HOOKS.clear()
                self.assertTrue(out, (seam, how)); self.assertFalse(has_commit(c), (seam, how)); n += 1
        for how in ("drop", "aba", "swap"):
            f, c, L, v, s, e = mk(); M.HOOKS["after_commit"] = lambda: MUT[how](s, L, c)
            try: z = e.run()
            finally: M.HOOKS.clear()
            self.assertEqual((z.blockers, c.effects(), has_commit(c), c.read()["status"]), ((), (1, 1), True, "VERIFIED"), how); r = e.report(); self.assertEqual(r["history"]["status"], "VERIFIED"); self.assertEqual(r["current"]["eligible"], how == "aba", how + ": an ABA with identical content leaves a NEW use eligible (the fence protects the effect instant; current eligibility is about content now)"); n += 1
        self.assertEqual(n, 12)
    def test_3_provider_authority_and_approval_moves_at_the_instant_hold_with_the_same_guard(self):
        f, c, L, v, s, e = mk(); orig = c._joint_now
        M.HOOKS["after_consume"] = lambda: inject_after_joint(c, lambda: L.revoke(*[(L.records()[0]["feature"][0], v)][0]))
        try: out = code(e.run)
        finally: M.HOOKS.clear(); c._joint_now = orig
        self.assertTrue(out and "READBACK" in out or out, out); self.assertFalse(has_commit(c))
        f, c, L, v, s, e = mk(); saved = c.f.w.auth.effect_state; M.HOOKS["after_consume"] = lambda: setattr(c.f.w.auth, "effect_state", lambda: (type("E", (), {"epoch": 99, "digest": "moved"})(), ()))
        try: out = code(e.run)
        finally: M.HOOKS.clear(); c.f.w.auth.effect_state = saved
        self.assertTrue(out and ("AUTHORITY_MOVED" in out or "DECISION_CHANGED_BEFORE_ADOPTION_HELD:authority" in out), out); self.assertFalse(has_commit(c)); self.assertTrue(has_prepared(c))
    @R102C.legacy      # R102 (dated 2026-12-16): older layer under test; see r102_controls
    def test_4_a_source_that_mutates_inside_its_own_get_nested_interleaving_is_caught_at_every_read_position(self):
        f, c, L, v, s, e = mk(); g, p = s.get(); probe = Nasty(g, p, 0); e.src = probe.get; e.run(); N = probe.n; self.assertGreaterEqual(N, 6)      # every get() of one clean strict run
        for at in range(1, N + 1):
            f, c, L, v, s, e = mk(); g, p = s.get(); ns = Nasty(g, p, at); e.src = ns.get; out = code(e.run)
            if at == 1: self.assertIsNone(out, "read 1 is the entry precondition, BEFORE the consume starts: a move there is before the call and is legitimate"); self.assertTrue(has_commit(c)); continue
            self.assertTrue(out and "FENCE_MOVED" in out, (at, out)); self.assertFalse(has_commit(c), at)      # reads 2.. include every read of both guards (the last two are the commit guard)
            if at >= N - 1: self.assertTrue(has_prepared(c), "the prefix stays recoverable")
    def test_5_distinct_workers_with_a_deterministic_interleaving_the_other_worker_moves_the_source_at_the_seam(self):
        for how in ("drop", "aba", "swap"):
            f, c, L, v, s, e = mk(); at, go = threading.Event(), threading.Event(); res = {}
            def seam(): at.set(); assert go.wait(10)
            M.HOOKS["before_adopt"] = seam
            def worker_a():
                try: e.run(); res["a"] = None
                except Refusal as ex: res["a"] = ex.code
            def worker_b(): assert at.wait(10); MUT[how](s, L, c); go.set()
            ta, tb = threading.Thread(target=worker_a), threading.Thread(target=worker_b)
            try: ta.start(); tb.start(); ta.join(20); tb.join(20)
            finally: M.HOOKS.clear()
            self.assertTrue(res.get("a"), (how, res)); self.assertFalse(has_commit(c), how)
    def test_6_the_strict_entry_refuses_an_unfenced_source_and_the_older_unfenced_demonstrations_are_unchanged(self):
        f, c, L, v, s, e = mk(); g, p = expected(c, "direct"); e.src = (lambda: (g, p)); self.assertEqual(code(e.run), "SIM_INTEGRATED_ANCESTRY_SOURCE_NOT_FENCED_HELD"); self.assertEqual(c.effects(), (0, 0))
        f, c = world(True); self.assertFalse(c.strict_integrated); self.assertIsNone(c._take_fence((g, p)))      # a non-strict run takes no token (the R92-R97 demonstrations are not flipped)
        self.assertEqual(AN.source_token(lambda: 1), None); s2 = AN.AuthoritativeSource(g, p); t = s2.token(); s2.drop(); s2.replace(g, p); self.assertGreater(s2.version, t)
    @R102C.legacy      # R102 (dated 2026-12-16): older layer under test; see r102_controls
    def test_7_removal_control_without_the_guard_the_manager_wrapper_commits_after_the_loss_so_the_test_can_fail(self):
        real = M.SimFwMlConsume._effect_guard
        def old_shape(self, readback, req, ev0): self._final_read(readback, req); self._same_epoch(ev0, self._joint_now("ml_consume"))      # the R98 order: provider+ancestry read, THEN the joint read, then write
        M.SimFwMlConsume._effect_guard = old_shape
        try:
            f, c, L, v, s, e = mk(); orig = c._joint_now; M.HOOKS["after_consume"] = lambda: inject_after_joint(c, s.drop)
            try: z = e.run()
            finally: M.HOOKS.clear(); c._joint_now = orig
            self.assertEqual((c.effects(), has_commit(c)), ((1, 1), True), "the R98 defect reproduced: the commit is written although the source was lost at the instant")
        finally: M.SimFwMlConsume._effect_guard = real

class Standalone(unittest.TestCase):
    def new(self):
        u = S.SimMlStandalone.new(); u.strict_integrated = True; g, _ = ST.anc(); p = AN.Pin(g.digest(), g.subject, g.versions, origin="CARRIED"); src = AN.AuthoritativeSource(g, p); return u, g, p, src
    def test_8_the_manager_before_write_loss_is_held_restore_then_writes_one_and_replay_zero_and_after_write_loss_keeps_history(self):
        for how in ("drop", "aba", "swap"):
            u, g, p, src = self.new()
            def mut():
                if how == "drop": src.drop()
                elif how == "aba": aba(src)
                else:
                    g2 = copy.deepcopy(g); k = [n for n in g2.nodes if g2.nodes[n][0] == "DATASET"][0]; g2.nodes[k] = ("DATASET", "OTHER"); src.replace(g2, AN.Pin(g2.digest(), g2.subject, g2.versions, origin="CARRIED"))
            S.HOOKS["before_write"] = mut
            try: out = code(u.consume, ancestry=src.get)
            finally: S.HOOKS.clear()
            self.assertTrue(out, how); self.assertEqual(u._writes, 0, how); self.assertEqual(u.read()["status"], "ABSENT", how)
            src.replace(g, p); z = u.consume(ancestry=src.get); self.assertEqual((z["writes"], u.read()["status"]), (1, "VERIFIED"), how); self.assertEqual(u.consume(ancestry=src.get)["writes"], 0, how + " replay")
        u, g, p, src = self.new(); S.HOOKS["after_write"] = src.drop
        try: z = u.consume(ancestry=src.get)
        finally: S.HOOKS.clear()
        self.assertEqual((z["writes"], u.read()["status"]), (1, "VERIFIED"), "a loss AFTER the write is history and is preserved")
    @R102C.legacy      # R102 (dated 2026-12-16): older layer under test; see r102_controls
    def test_9_before_consume_loss_and_a_source_that_mutates_inside_get_hold_and_the_unfenced_run_is_not_strict(self):
        u, g, p, src = self.new(); S.HOOKS["before_consume"] = src.drop
        try: self.assertTrue(code(u.consume, ancestry=src.get))
        finally: S.HOOKS.clear()
        self.assertEqual(u._writes, 0); src.replace(g, p); self.assertEqual(u.consume(ancestry=src.get)["writes"], 1); self.assertEqual(u.consume(ancestry=src.get)["writes"], 0)
        u, g, p, src = self.new(); probe = Nasty(g, p, 0); u.consume(ancestry=probe.get); N = probe.n
        for at in range(1, N + 1):
            u, g, p, src = self.new(); ns = Nasty(g, p, at); out = code(u.consume, ancestry=ns.get); self.assertTrue(out and "FENCE_MOVED" in out, (at, out)); self.assertEqual(u._writes, 0, at)      # every read of the call, including the guard's own reads
        u2 = S.SimMlStandalone.new(); u2.strict_integrated = True; self.assertIsNone(u2._take_fence((g, p)))
    def test_10_removal_control_the_r98_order_lets_the_before_write_loss_write_one(self):
        u, g, p, src = self.new(); real = u._take_fence; u._take_fence = lambda a: 1      # DELIBERATE BREAK: a constant token (R100: `None` is now refused by the strict entry itself, so the control freezes the token instead)
        S.HOOKS["before_write"] = lambda: aba(src)
        try: z = u.consume(ancestry=src.get)
        finally: S.HOOKS.clear(); u._take_fence = real
        self.assertEqual(z["writes"], 1, "with the token removed an ABA of identical content passes (content equality alone cannot see it)")
        u, g, p, src = self.new(); S.HOOKS["before_write"] = lambda: aba(src)
        try: self.assertTrue(code(u.consume, ancestry=src.get))
        finally: S.HOOKS.clear()
if __name__ == "__main__": unittest.main()
