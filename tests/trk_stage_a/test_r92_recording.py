"""R92 D/E (SIM; CODER_AUTHORED_EXECUTION; every id/time/value is a SYNTHETIC test parameter; no policy, schedule, retention, backfill or H4 rule is adopted; the SIM never touches production). D: contradictions determinable BEFORE evaluation are held before `route.evaluate` runs (the Manager's R91 case: 113.0 was calculated and only THEN refused). E: a DURABLE indivisible group reservation (`sim-recording/reserve/`): two handles sharing audit/derived stores no longer strand ids. GUARANTEE LIMITS (stated, not hidden): the in-memory store has no cross-process adapter, so the 'process exit' cases inject the store error at the exact write (the durable state left is identical); there is no lease/clock source, so a crashed claimant's reservation is released only by its own exact retry (a competitor gets the retryable CONTENDED, never a takeover); nothing here claims production multi-store atomicity or exactly-once."""
import threading, unittest
from dataclasses import replace
from stage_a.errors import Refusal
from .test_r83_recording_policy import POL, ap, code
from .test_r89_approvals import W, dap
from stage_a.candidate_s3a import sim_recording as R
from stage_a.storage import object_store as OS, authority_class as AC
from . import test_r83_strict_route as S
PAUSED = replace(POL, paused=(15, 20))
def w2(pol=PAUSED): return W(pol=pol)
class Gate:
    """a deterministic two-handle barrier at the n-th durable put of each thread (before and/or after it)"""
    def __init__(self, store, before=None, after=None):
        self.store, self.before, self.after = store, before, after; self.bb, self.ba = threading.Barrier(2, timeout=2), threading.Barrier(2, timeout=2); self.tl = threading.local(); self.orig = store.put_if_absent; self.errors = []; store.put_if_absent = self.put
    def put(self, k, b):
        self.tl.n = getattr(self.tl, "n", 0) + 1; n = self.tl.n
        if n == self.before:
            try: self.bb.wait()
            except threading.BrokenBarrierError: pass
        r = self.orig(k, b)
        if n == self.after:
            try: self.ba.wait()
            except threading.BrokenBarrierError: pass
        return r
    def close(self): self.store.put_if_absent = self.orig
def race(fa, fb):
    out = {}; errs = []
    def go(n, f):
        try: out[n] = f()
        except Refusal as e: out[n] = e.code
        except Exception as e: errs.append(repr(e))
    ts = [threading.Thread(target=go, args=(n, f)) for n, f in (("A", fa), ("B", fb))]; [t.start() for t in ts]; [t.join(20) for t in ts]
    return out, errs, [t.is_alive() for t in ts]
OKS = ("NEW", "IDEMPOTENT_REPEAT")
def claims(w): return sorted(k.rsplit("/", 1)[1] for k in w.audit.list_prefix("sim-recording/audit/"))
def akey(i): return R.SimRecorder._akey(i).rsplit("/", 1)[1]
def rworld(**kw):
    sw, r, (d, v, h) = S.world(); fid, fver, sv = R.SimRecorder.route_identity(r, d); x = W(**kw); x.r._store = AC.SimulationStore(OS.InMemoryObjectStore())
    P = lambda tag: (ap("CALCULATE", 10, "C" + tag, fid, source_view=sv, formula_version=fver), ap("PERSIST_DERIVED", 10, "P" + tag, fid, source_view=sv, formula_version=fver))
    calls = []; orig = r.evaluate; r.evaluate = lambda dd: (calls.append(1), orig(dd))[1]
    return r, d, x, fid, fver, sv, P, calls
def save(x, r, d, fid, a):
    return x.r.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=a)
class D(unittest.TestCase):
    def reopened(self, x):
        y = W(x.audit, x.dstore, x.c); y.r._store = x.r._store; return y
    def test_1_a_spent_persist_or_calculate_id_is_held_before_the_route_is_evaluated_and_the_control_still_saves(self):
        for spend in ("P1", "C1"):
            r, d, x, fid, fver, sv, P, calls = rworld(); a, b = P("1")
            self.assertEqual(x.rec("old15", 15, approvals=(ap("ON_DEMAND", 15, spend),)), "NEW"); y = self.reopened(x)
            self.assertEqual(code(save, y, r, d, fid, (a, b)), "SIM_RECORDING_APPROVAL_ID_REUSED", spend); self.assertEqual(calls, [], spend)      # R91 calculated 113.0 here and only then refused
            self.assertEqual(len(y.dstore.list_prefix("sim-recording/derived/")), 0)
            self.assertEqual(save(y, r, d, fid, P("2")), (113.0, 10)); self.assertEqual(calls, [1])      # positive control: fresh ids save
    def test_2_one_id_in_two_roles_is_held_before_the_route_is_evaluated(self):
        r, d, x, fid, fver, sv, P, calls = rworld(); a, b = P("1"); b = replace(b, approval_id=a.approval_id)
        self.assertEqual(code(save, x, r, d, fid, (a, b)), "SIM_RECORDING_APPROVAL_ID_USED_FOR_TWO_ROLES_HELD"); self.assertEqual(calls, []); self.assertEqual(x.claims(), 0)
    def test_3_standalone_calculate_refuses_an_id_claimed_for_another_use_and_still_serves_calculate_only_work(self):
        r, d, x, fid, fver, sv, P, calls = rworld(); a, b = P("1"); fn = lambda: 113
        self.assertEqual(x.rec("old15", 15, approvals=(ap("ON_DEMAND", 15, "C1"),)), "NEW"); y = self.reopened(x)
        self.assertEqual(code(y.r.calculate, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, fn, approvals=(a,), formula_version=fver, source_view=sv), "SIM_RECORDING_APPROVAL_ID_REUSED")      # R91 returned 113
        ok = ap("CALCULATE", 10, "C-FRESH", fid, source_view=sv, formula_version=fver)
        for _ in range(2): self.assertEqual(y.r.calculate("POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, fn, approvals=(ok,), formula_version=fver, source_view=sv), 113)      # ASSUMPTION (not adopted policy): calculate-only consumes nothing and repeats
        self.assertEqual(code(y.r.calculate, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, fn, approvals=(), formula_version=fver, source_view=sv), "SIM_RECORDING_CALCULATE_NOT_APPROVED")
    def test_3b_a_spent_pause_override_id_is_also_held_before_evaluation(self):
        r, d, x, fid, fver, sv, P, calls = rworld(pol=PAUSED); a, b = P("1"); self.assertEqual(x.rec("old15", 15, approvals=(ap("ON_DEMAND", 15, "SPENT"), ap("PAUSE_OVERRIDE", 15, "OV-SPENT"))), "NEW"); y = self.reopened(x)
        def at20(t, i, **o): return ap(t, 20, i, *(() if t == "PAUSE_OVERRIDE" else (fid,)), **o)
        ov = ap("PAUSE_OVERRIDE", 20, "OV-SPENT"); a20 = ap("CALCULATE", 20, "C20", fid, source_view=sv, formula_version=fver); b20 = ap("PERSIST_DERIVED", 20, "P20", fid, source_view=sv, formula_version=fver)
        self.assertEqual(code(y.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 20, 20, approvals=(a20, b20, ov)), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(calls, [])
    def test_4_removing_the_preflight_restores_the_r91_late_refusal_so_the_test_can_fail(self):
        r, d, x, fid, fver, sv, P, calls = rworld(); a, b = P("1"); x.rec("old15", 15, approvals=(ap("ON_DEMAND", 15, "P1"),)); y = self.reopened(x); y.r._preflight = lambda *a_, **k: None
        self.assertEqual(code(save, y, r, d, fid, (a, b)), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(calls, [1])      # without the preflight the route IS evaluated first (the R91 defect)
class E(unittest.TestCase):
    def raw(self, w, bar, on_demand, override): return lambda: w.rec(bar, 15, approvals=(ap("ON_DEMAND", 15, on_demand), ap("PAUSE_OVERRIDE", 15, override)))
    def run_race(self, base, mk, before=None, after=None):
        g = Gate(base.audit, before, after)
        try: out, errs, alive = race(*mk())
        finally: g.close()
        self.assertEqual(errs, []); self.assertEqual(alive, [False, False]); return out
    def test_1_raw_swapped_roles_exactly_one_wins_in_every_sync_position_and_both_orders_with_nothing_stranded(self):
        for before, after in ((1, None), (None, 1), (None, 2), (None, 3), (1, 1), (1, 2)):
            for order in ("AB", "BA"):
                base = w2(); hs = {"A": W(base.audit, base.dstore, base.c, PAUSED), "B": W(base.audit, base.dstore, base.c, PAUSED)}
                mk = lambda: (self.raw(hs["A"], "xa15", "X", "Y"), self.raw(hs["B"], "xb15", "Y", "X")) if order == "AB" else (self.raw(hs["B"], "xb15", "Y", "X"), self.raw(hs["A"], "xa15", "X", "Y"))
                out = self.run_race(base, mk, before, after); vals = sorted(map(str, out.values())); key = (before, after, order, out)
                self.assertEqual(sum(1 for v in out.values() if v in OKS), 1, key); self.assertIn([v for v in out.values() if v not in OKS][0], ("SIM_RECORDING_APPROVAL_ID_REUSED", "SIM_RECORDING_APPROVAL_CONTENDED_HELD"), key)
                self.assertEqual(claims(base), sorted([akey("X"), akey("Y")]), key); self.assertEqual(len(base.c.observations_for("XAUUSD")), 1, key)      # R91: BOTH refused with X,Y claimed and zero records
                fresh = W(base.audit, base.dstore, base.c, PAUSED); loser = "B" if out["A"] in OKS else "A"
                self.assertEqual(code(self.raw(fresh, "again15", "X" if loser == "A" else "Y", "Y" if loser == "A" else "X")), "SIM_RECORDING_APPROVAL_ID_REUSED", key)      # after the winner COMMITTED the loser's retry is a denial, not a contention
    def test_2_shared_override_loser_claims_nothing_and_its_own_id_stays_usable(self):
        for before, after in ((1, None), (None, 1)):
            base = w2(); ha, hb = W(base.audit, base.dstore, base.c, PAUSED), W(base.audit, base.dstore, base.c, PAUSED)
            out = self.run_race(base, lambda: (self.raw(ha, "da15", "DA", "OV"), self.raw(hb, "db15", "DB", "OV")), before, after)
            self.assertEqual(sum(1 for v in out.values() if v in OKS), 1, out); winner = "DA" if out["A"] in OKS else "DB"; loser = "DB" if winner == "DA" else "DA"
            self.assertEqual(claims(base), sorted([akey(winner), akey("OV")]), out)      # R91: DA, DB and OV all claimed
            self.assertEqual(W(base.audit, base.dstore, base.c, PAUSED).rec("later15", 15, approvals=(ap("ON_DEMAND", 15, loser), ap("PAUSE_OVERRIDE", 15, "OV2"))), "NEW")      # the loser's unrelated id was NOT stranded
    def test_3_derived_113_vs_993_at_a_paused_time_one_value_saved_only_the_winners_ids_claimed(self):
        for before, after in ((1, None), (None, 1), (None, 3)):
            base = w2(); ha, hb = W(base.audit, base.dstore, base.c, PAUSED), W(base.audit, base.dstore, base.c, PAUSED)
            A = (dap("CALCULATE", 20, "CA"), dap("PERSIST_DERIVED", 20, "PA"), ap("PAUSE_OVERRIDE", 20, "OV")); B = (dap("CALCULATE", 20, "CB"), dap("PERSIST_DERIVED", 20, "PB"), ap("PAUSE_OVERRIDE", 20, "OV"))
            out = self.run_race(base, lambda: (lambda: ha.sd(20, A, 113.0), lambda: hb.sd(20, B, 993.0)), before, after); key = (before, after, out)
            self.assertEqual(sum(1 for v in out.values() if not isinstance(v, str)), 1, key); won = "A" if not isinstance(out["A"], str) else "B"
            self.assertEqual(len(base.dstore.list_prefix("sim-recording/derived/")), 1, key); self.assertEqual(claims(base), sorted(akey(i) for i in (("CA", "PA", "OV") if won == "A" else ("CB", "PB", "OV"))), key)      # R91: all five claimed
            lose = out["B" if won == "A" else "A"]; self.assertIn(lose, ("SIM_RECORDING_APPROVAL_ID_REUSED", "SIM_RECORDING_APPROVAL_CONTENDED_HELD", "SIM_RECORDING_DERIVED_CONFLICT_HELD"), key)
    def test_4_serial_and_independent_ids_are_controls_both_succeed(self):
        base = w2(); ha, hb = W(base.audit, base.dstore, base.c, PAUSED), W(base.audit, base.dstore, base.c, PAUSED)
        self.assertEqual(ha.rec("s1", 15, approvals=(ap("ON_DEMAND", 15, "S1"), ap("PAUSE_OVERRIDE", 15, "S2"))), "NEW"); self.assertEqual(hb.rec("s2", 15, approvals=(ap("ON_DEMAND", 15, "S3"), ap("PAUSE_OVERRIDE", 15, "S4"))), "NEW"); self.assertEqual(len(claims(base)), 4)
        out = self.run_race(base, lambda: (self.raw(ha, "i1", "I1", "I2"), self.raw(hb, "i2", "I3", "I4")), 1, 1); self.assertEqual(sorted(out.values()), ["NEW", "NEW"]); self.assertEqual(len(claims(base)), 8)
    def test_5_a_crash_after_the_first_claim_is_contended_for_a_competitor_and_the_exact_retry_finishes_once_twice(self):
        base = w2(); a = W(base.audit, base.dstore, base.c, PAUSED); o = base.audit.put_if_absent; n = [0]
        def crash(k, b):
            n[0] += 1
            if n[0] == 4: raise OSError("process exit after the first claim")      # puts 1-2 = the two reservations, 3 = the first claim
            return o(k, b)
        base.audit.put_if_absent = crash
        try: self.assertEqual(code(self.raw(a, "x15", "X", "Y")), "SIM_RECORDING_STORE_WRITE_FAILED_HELD")
        finally: base.audit.put_if_absent = o
        self.assertEqual((len(claims(base)), len(base.c.observations_for("XAUUSD"))), (1, 0))
        comp = W(base.audit, base.dstore, base.c, PAUSED)
        self.assertEqual(code(self.raw(comp, "c15", "Z", "Y")), "SIM_RECORDING_APPROVAL_CONTENDED_HELD")      # a CRASH (live reservation, retryable) is distinguishable from a denial
        self.assertEqual(code(self.raw(comp, "c15", "X", "Z")), "SIM_RECORDING_APPROVAL_ID_REUSED")      # a committed-claim reuse is a denial
        self.assertEqual(claims(base), [akey("X")])      # the competitor claimed nothing
        retry = W(base.audit, base.dstore, base.c, PAUSED); self.assertEqual(self.raw(retry, "x15", "X", "Y")(), "NEW"); nn = len(base.c.observations_for("XAUUSD"))
        self.assertIn(self.raw(W(base.audit, base.dstore, base.c, PAUSED), "x15", "X", "Y")(), OKS); self.assertEqual((len(base.c.observations_for("XAUUSD")), len(claims(base))), (nn, 2))      # the second retry adds nothing
        self.assertEqual(code(self.raw(comp, "c15", "Z", "Y")), "SIM_RECORDING_APPROVAL_ID_REUSED")      # after completion the competitor is REFUSED, not contended
    def test_6_removing_the_group_reservation_restores_the_r91_stranding(self):
        base = w2(); ha, hb = W(base.audit, base.dstore, base.c, PAUSED), W(base.audit, base.dstore, base.c, PAUSED)
        for h in (ha, hb): h.r._reserve = lambda pairs, op, kind="RAW", use=None: []
        out = self.run_race(base, lambda: (self.raw(ha, "xa15", "X", "Y"), self.raw(hb, "xb15", "Y", "X")), 1, 1)
        self.assertTrue(out["A"] not in OKS and out["B"] not in OKS, out); self.assertEqual(len(claims(base)), 2)      # R91: both refused, X and Y claimed, no record: the test CAN fail
if __name__ == "__main__": unittest.main()
