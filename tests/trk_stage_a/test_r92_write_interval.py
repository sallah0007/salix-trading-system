"""R92 G (SIM; CODER_AUTHORED_EXECUTION). CONFIRMED MECHANISM (Manager-reproduced on R91, reproduced here by the control below): the two SIM worlds (`r81_world.py`, `sim_assembly.py`) kept ONE shared `clock.t` that every consume call set to FIRST (pending) and then OBS (decision); two writers for the SAME operation therefore reset each other's governed time MID-decision (a writer decided at FIRST: RESOLUTION_BEFORE_SETTLEMENT, extra evaluations). HISTORICAL attribution of the single R86 test_6 flake in the loaded R91 run is UNKNOWN (this is a sufficient mechanism, not proof of that run's cause). FIX (SIM fixture only; no production clock, no settlement semantics changed): a per-thread governed-time view (`sim_assembly.ThreadClock`). Deterministic schedules, no sleeps: A is paused on ENTRY to its decision call until B has made its first (pending) call; every wait is an Event/Barrier with a timeout so a failure is reported, never a hang; all threads are joined and their exceptions collected. PENDING attempts (clock FIRST: legitimate, at most one per writer per leg) are counted separately from SETTLED attempts (clock OBS: the decision must be evaluated once per leg in total, never again)."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a.sim_feed import Feed
from .r81_world import FIRST, OBS
from .test_r56_step1_batch103_composition_admission_order import Clock
from . import test_r86_write_interval as WIM
finals = WIM.finals
TO = 10
class Stop(Exception): pass
def assembled():
    f = Feed.new(config={"fw_ml": "ML_FW_AUGMENTED"}); r = f.r; orig = r.use
    def stop(*a, **k): raise Stop()
    r.use = stop
    try: f.run()
    except Stop: pass
    finally: r.use = orig
    return f, f.w, r, f.d, f.v, f.h, f.sn, f.w.o["B"][1].gateway.final_store, f.op
def classic():
    w, r, d, v, h, sn, fs = WIM.T()._setup("FW"); return None, w, r, d, v, h, sn, fs, "o"
class Run:
    """one controlled schedule on one world"""
    def __init__(self, world, kinds, shared_clock=False):
        self.f, self.w, self.r, self.d, self.v, self.h, self.sn, self.fs, self.op = world; self.kinds = kinds
        if shared_clock: c = Clock(FIRST); self.w.clock = c; self.fs._time = c      # the CONTROL: the R91 single shared clock
        self.log = []; self.mu = threading.Lock(); self.tl = threading.local(); self.rel = threading.Event(); self.bsig = threading.Event(); self.bgo = threading.Event(); self.errors = []; self.out = {}
        self.orig = self.fs.resolve; self.fs.resolve = self._resolve
    def _resolve(self, *a, **k):
        who = self.tl.who; self.tl.n = getattr(self.tl, "n", 0) + 1; n = self.tl.n
        if who == self.second and n == 1: self.bsig.set(); self.rel_wait = self.bgo.wait(TO)      # B has made its FIRST call and (signal) waits here until A has decided
        if who == self.first and n == self.pause_at: self.paused.set(); self.rel_ok = self.rel.wait(TO)      # A paused on ENTRY to its decision call
        with self.mu:
            t = self.w.clock.t; before = self.fs.evaluations
            try: res = self.orig(*a, **k); err = None
            except Refusal as e: res, err = None, e.code
            self.log.append((who, n, t, self.fs.evaluations - before, err))
            if who == self.first and n == self.pause_at: self.decided.set()      # A's decision call is DONE (B may now continue; the route coordinator may make A's later legs wait for B: that is the designed serialization, not a hang)
            if err: raise Refusal("x", code=err)
            return res
    def go(self, who):
        self.tl.who = who
        try: self.out[who] = self.r.use(self.d, self.v, 1, self.h, snapshot=self.sn, kinds=self.kinds, operation=self.op)
        except Refusal as e: self.out[who] = e.code
        except Exception as e: self.errors.append((who, repr(e)))
    def schedule(self, first="A", pause_at=2):
        self.first, self.second = first, ("B" if first == "A" else "A"); self.pause_at = pause_at; self.paused = threading.Event(); self.decided = threading.Event()
        ta = threading.Thread(target=self.go, args=(self.first,)); ta.start(); ok1 = self.paused.wait(TO)
        tb = threading.Thread(target=self.go, args=(self.second,)); tb.start(); ok2 = self.bsig.wait(TO)
        self.rel.set()                                           # A runs its decision call while B sits inside ITS first call
        self.decided_ok = self.decided.wait(TO); self.bgo.set(); ta.join(TO); tb.join(TO)                 # then B continues
        self.fs.resolve = self.orig
        self.joined = not (ta.is_alive() or tb.is_alive()); self.reached = (ok1, ok2, self.decided_ok)
        return self
    def phases(self, who=None):
        ev = lambda t: sum(e for (w_, n, tt, e, er) in self.log if tt == t and (who is None or w_ == who)); return ev(FIRST), ev(OBS)
def serial(world, kinds):
    r = Run(world, kinds); r.tl.who = "S"; r.first = r.second = "S"; r.pause_at = 0; r.paused = threading.Event(); r.decided = threading.Event(); r.go("S"); r.fs.resolve = r.orig; return r
class G(unittest.TestCase):
    def check(self, make, kinds, first):
        ser = serial(make(), kinds); self.assertEqual(ser.errors, []); sp, ss = ser.phases()
        run = Run(make(), kinds).schedule(first=first)
        self.assertEqual(run.errors, []); self.assertTrue(run.joined); self.assertEqual(run.reached, (True, True, True))
        self.assertTrue(all(not isinstance(v, str) for v in run.out.values()), run.out)      # BOTH calls return an outcome: no RESOLUTION_BEFORE_SETTLEMENT escapes a decision
        self.assertEqual([e for e in run.log if e[4] is not None and e[2] == OBS], [])      # no decision-time call was refused as 'before settlement'
        self.assertTrue(all(t == OBS for (w_, n, t, e, er) in run.log if n == run.pause_at and w_ == run.first))      # the paused decision ran at ITS OWN OBS (no reset by the other writer)
        cp, cs = run.phases(); self.assertEqual(cs, ss, "settled evaluations must equal the serial count (never a repeated settled decision)"); self.assertLessEqual(cp, 2 * sp, "pending attempts: at most one per writer per leg")
        self.assertEqual(finals(run.w), finals(ser.w)); self.assertEqual(run.out[run.first], run.out[run.second]) if len(run.out) == 2 and not isinstance(run.out[run.first], dict) else None
        return run, ser
    def test_1_classic_world_fw_both_orders(self):
        for first in ("A", "B"): self.check(classic, ("FW",), first)
    def test_2_assembled_feed_fw_ml_both_orders(self):
        for first in ("A", "B"): self.check(assembled, ("FW", "ML"), first)
    def test_3_the_control_shared_clock_reproduces_the_reset_and_the_extra_attempts(self):
        for make, kinds in ((classic, ("FW",)), (assembled, ("FW", "ML"))):
            run = Run(make(), kinds, shared_clock=True).schedule(first="A"); ser = serial(make(), kinds)
            self.assertEqual(run.errors, []); self.assertTrue(run.joined)
            bad = [e for e in run.log if e[1] == run.pause_at and e[0] == run.first and e[2] != OBS]; self.assertTrue(bad or any(isinstance(v, str) for v in run.out.values()) or run.phases()[0] + run.phases()[1] > sum(ser.phases()), (run.log, run.out))      # R91: the paused decision saw FIRST (or the totals exceeded serial): the test CAN fail
    def test_4_a_late_replay_after_the_settled_final_evaluates_nothing(self):
        for make, kinds in ((classic, ("FW",)), (assembled, ("FW", "ML"))):
            run = Run(make(), kinds).schedule(first="A"); n = run.fs.evaluations; before = finals(run.w)
            run.r.use(run.d, run.v, 1, run.h, snapshot=run.sn, kinds=kinds, operation=run.op); self.assertEqual((run.fs.evaluations, finals(run.w)), (n, before))
if __name__ == "__main__": unittest.main()
