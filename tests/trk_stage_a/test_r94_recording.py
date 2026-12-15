"""R94 S2 (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED). Handles over ONE shared `FileObjectStore` directory (a flock-serialised Linux TEST adapter: no fsync, no durability claim). Manager reproduction: A crashes after its decision insert (state R), C (same value, other grants) pauses before its first claim, B (other value) runs to completion: R93 left B's AND C's claims. Now an equal digest on a REPLACEABLE decision is taken over like any other, claims are made only by an owner of a protected decision, a stranded K can be rolled forward only as the exact original operation, and every insert/CAS is cut before/after or acknowledged-unknown. Sleep-free."""
import json, struct, tempfile, threading, unittest
from dataclasses import replace
from stage_a.errors import Refusal, UnknownCommit
from stage_a.storage.authority_class import SimulationStore, approve_test_adapter
from stage_a.storage.file_object_store import FileObjectStore
from stage_a.candidate_s3a import sim_recording as R
from . import test_r89_approvals as A
approve_test_adapter(FileObjectStore)
class Crash(BaseException): pass
def mk(path, c=None):
    st = SimulationStore(FileObjectStore(path)); w = A.W(st, st, c=c, pol=replace(A.POL, paused=(15, 20))); return st, w
def appr(j): return (A.dap("CALCULATE", 20, "C" + j), A.dap("PERSIST_DERIVED", 20, "P" + j), A.ap("PAUSE_OVERRIDE", 20, "O" + j))
def sd(w, j, v):
    try: return w.sd(20, appr(j), v)
    except Refusal as e: return e.code
def keys(j): return {R.SimRecorder._akey(i) for i in ("C" + j, "P" + j, "O" + j)}
def snap(path):
    st = SimulationStore(FileObjectStore(path)); claims = set(st.list_prefix("sim-recording/audit/")); res = sorted(json.loads(st.get(k)[0])["st"] for k in st.list_prefix("sim-recording/reserve/"))
    dec = [json.loads(st.get(k)[0])["st"] for k in st.list_prefix("sim-recording/decision/")]; vals = sorted(struct.unpack(">d", bytes.fromhex(json.loads(st.get(k)[0])["bits"]))[0] for k in st.list_prefix("sim-recording/derived/"))
    return {"claims": claims, "res": res, "dec": dec, "vals": vals}
def cut(st, n, when):
    """the n-th MUTATING call (insert or CAS) on this handle: 'before' dies before it, 'after' dies after it succeeded, 'ack' succeeds then reports an UNKNOWN acknowledgement (the process lives)"""
    cnt = [0]; oi, om = st.put_if_absent, st.put_if_match
    def wrap(f):
        def g(*a, **k):
            cnt[0] += 1
            if cnt[0] == n and when == "before": raise Crash()
            r = f(*a, **k)
            if cnt[0] == n and when == "after": raise Crash()
            if cnt[0] == n and when == "ack": raise UnknownCommit("unknown acknowledgement")
            return r
        return g
    st.put_if_absent, st.put_if_match = wrap(oi), wrap(om); return cnt
def run_cut(path, j, v, n, when, c=None):
    st, w = mk(path, c); cnt = cut(st, n, when)
    try: out = sd(w, j, v)
    except Crash: out = "CRASH"
    return w, out, cnt[0]
def invariants(t, path, win_keys_for):
    s = snap(path); t.assertLessEqual(len(s["vals"]), 1, s); t.assertNotIn("R", s["res"], s); t.assertTrue(all(d in ("C", "K") for d in s["dec"]), s)
    return s
class Manager(unittest.TestCase):
    def scenario(self, first, second):
        path = tempfile.mkdtemp(); stA, wA = mk(path); n = [0]; o = stA.put_if_absent
        def put(k, b):
            r = o(k, b)
            if r:
                n[0] += 1
                if n[0] == 3: raise Crash()      # A: after the DECISION insert (state R), before any CAS
            return r
        stA.put_if_absent = put
        try: sd(wA, "A", first)
        except Crash: pass
        stC, wC = mk(path, wA.c); stB, wB = mk(path, wA.c); oc = stC.put_if_absent; box = {"d": False}
        def putc(k, b):
            if k.startswith("sim-recording/audit/") and not box["d"]: box["d"] = True; box["B"] = sd(wB, "B", second)      # C pauses just before its first claim: B runs to completion
            return oc(k, b)
        stC.put_if_absent = putc; out = {"C": sd(wC, "C", first), "B": box["B"]}
        for rnd in range(2):
            for j, v in (("A", first), ("C", first), ("B", second)): out[j + str(rnd)] = sd(mk(path, wA.c)[1], j, v)
        return out, snap(path)
    def test_1_both_orders_one_value_only_winner_grants_no_orphan_loser_claims_no_live_reservation(self):
        for first, second in ((113.0, 993.0), (993.0, 113.0)):
            out, s = self.scenario(first, second); self.assertEqual(s["vals"], [first], (first, out)); self.assertEqual(s["dec"], ["C"]); self.assertNotIn("R", s["res"]); self.assertEqual(s["claims"] & keys("B"), set(), (first, out))
            self.assertTrue(s["claims"] == keys("A") | keys("C") or s["claims"] == keys("C"), (first, s)); self.assertTrue(all(out[x] == (first, 20) for x in ("C", "A0", "C0", "A1", "C1"))); self.assertEqual(out["B"], "SIM_RECORDING_APPROVAL_CONTENDED_HELD"); self.assertEqual(out["B1"], "SIM_RECORDING_DERIVED_CONFLICT_HELD")
class Matrix(unittest.TestCase):
    def one(self, vb, n, when, order):
        path = tempfile.mkdtemp(); first, second = order; wA, outA, used = run_cut(path, first[0], first[1], n, when); wB = mk(path, wA.c)[1]; outB = sd(wB, second[0], second[1])
        for rnd in range(2):
            for j, v in (first, second): sd(mk(path, wA.c)[1], j, v)
        return path, outA, outB, used
    def test_2_every_insert_and_cas_cut_before_after_and_unknown_ack_in_both_orders_ends_with_one_winner_and_no_orphans(self):
        for order in ((("A", 113.0), ("B", 993.0)), (("B", 993.0), ("A", 113.0))):
            n = 1; seen = 0
            while True:
                for when in ("before", "after", "ack"):
                    path, outA, outB, used = self.one(993.0, n, when, order); s = invariants(self, path, None); first = order[0][0]; second = order[1][0]
                    self.assertEqual(len(s["vals"]), 1, (order, n, when, s)); self.assertEqual(s["dec"], ["C"], (order, n, when, s)); loser = second if s["claims"] & keys(first) else first
                    self.assertTrue(s["claims"] <= keys(first) or s["claims"] <= keys(second), (order, n, when, s))      # claims of exactly ONE writer: never both
                    self.assertEqual(len(s["claims"]), 3, (order, n, when, s)); seen += 1
                if used < n: break
                n += 1
            self.assertGreater(n, 6)
    def test_3_equal_values_under_distinct_grants_complete_together_only_after_the_decision_is_protected_or_the_output_is_durable(self):
        path = tempfile.mkdtemp(); wA = mk(path)[1]; self.assertEqual(sd(wA, "A", 113.0), (113.0, 20)); wC = mk(path, wA.c)[1]; self.assertEqual(sd(wC, "C", 113.0), (113.0, 20)); s = snap(path)
        self.assertEqual((s["vals"], s["dec"], len(s["claims"]), s["claims"] == keys("A") | keys("C")), ([113.0], ["C"], 6, True)); self.assertEqual(sd(mk(path, wA.c)[1], "B", 993.0), "SIM_RECORDING_DERIVED_CONFLICT_HELD"); self.assertEqual(len(snap(path)["claims"]), 6)
class Recovery(unittest.TestCase):
    def stranded(self, n=5):
        path = tempfile.mkdtemp(); wA, out, used = run_cut(path, "A", 113.0, n, "after"); self.assertEqual(out, "CRASH"); s = snap(path); self.assertEqual((s["dec"], s["vals"]), (["K"], [])); return path, wA
    def rec(self, path, c, fresh=lambda: None, ap=None):
        w = mk(path, c)[1]; return w.r.recover_derived("XAUUSD", "H1", "F1", 20, approvals=appr("A") if ap is None else ap, fresh=fresh)
    def test_4_a_dead_original_worker_a_stranded_k_blocks_a_competitor_and_the_exact_original_operation_rolls_it_forward(self):
        path, wA = self.stranded(); self.assertEqual(sd(mk(path, wA.c)[1], "B", 993.0), "SIM_RECORDING_APPROVAL_CONTENDED_HELD"); b = snap(path)
        self.assertEqual(snap(path), b); r = self.rec(path, wA.c); self.assertEqual(r, (113.0, 20)); s = snap(path); self.assertEqual((s["vals"], s["dec"], s["claims"], s["res"].count("R")), ([113.0], ["C"], keys("A"), 0)); self.assertEqual(self.rec(path, wA.c), (113.0, 20))      # idempotent evidence
        self.assertEqual(snap(path), s)
    def test_5_two_recovery_workers_converge_on_one_record(self):
        path, wA = self.stranded(); outs = []; bar = threading.Barrier(2)
        def go():
            bar.wait()
            try: outs.append(self.rec(path, wA.c))
            except Refusal as e: outs.append(e.code)
        ts = [threading.Thread(target=go) for _ in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]; s = snap(path)
        self.assertTrue(all(o == (113.0, 20) or "RECOVERY_HELD_RETRYABLE" in str(o) or "CONTENDED" in str(o) for o in outs), outs); self.assertEqual(self.rec(path, wA.c), (113.0, 20)); s = snap(path); self.assertEqual((s["vals"], s["dec"], s["claims"]), ([113.0], ["C"], keys("A")))
    def test_6_loss_of_rights_is_an_explicit_retryable_hold_byte_identical_and_a_later_restoration_completes(self):
        path, wA = self.stranded(); b = snap(path)
        def lost(): raise Refusal("rights", code="SIM_EFFECT_RIGHTS_NOT_ALLOWED_HELD")
        with self.assertRaises(Refusal) as e: self.rec(path, wA.c, fresh=lost)
        self.assertTrue(e.exception.code.startswith("SIM_RECORDING_RECOVERY_HELD_RETRYABLE:RIGHTS_OR_AUTHORITY_NOT_FRESH"), e.exception.code); self.assertEqual(snap(path), b)
        self.assertEqual(self.rec(path, wA.c), (113.0, 20)); self.assertEqual(snap(path)["dec"], ["C"])
    def test_7_only_the_exact_original_operation_other_grants_other_states_and_missing_decisions_are_retryable_holds_and_write_nothing(self):
        path, wA = self.stranded(); b = snap(path)
        for label, ap in (("other_grants", appr("B")), ("missing_role", appr("A")[:2])):
            with self.assertRaises(Refusal) as e: self.rec(path, wA.c, ap=ap)
            self.assertIn("RECOVERY_HELD_RETRYABLE", e.exception.code, label); self.assertEqual(snap(path), b, label)
        path2 = tempfile.mkdtemp(); wX = mk(path2)[1]
        with self.assertRaises(Refusal) as e: self.rec(path2, wX.c)
        self.assertIn("NO_DECISION", e.exception.code)
        path3, outR, _ = tempfile.mkdtemp(), None, None; wR, outR, used = run_cut(path3, "A", 113.0, 3, "after")      # state R: nothing irreversible began, it is not stranded
        with self.assertRaises(Refusal) as e: self.rec(path3, wR.c)
        self.assertIn("NOT_STRANDED_STATE_R", e.exception.code)
        path4 = tempfile.mkdtemp(); w4 = mk(path4)[1]; sd(w4, "A", 113.0)
        self.assertEqual(self.rec(path4, w4.c), (113.0, 20))      # a completed history: idempotent, no second record
    def test_8_a_recovery_never_substitutes_a_value_and_a_competitor_with_another_value_stays_contended_until_then(self):
        path, wA = self.stranded(); wB = mk(path, wA.c)[1]
        for _ in range(3): self.assertEqual(sd(wB, "B", 993.0), "SIM_RECORDING_APPROVAL_CONTENDED_HELD")
        self.rec(path, wA.c); self.assertEqual(snap(path)["vals"], [113.0]); self.assertEqual(sd(wB, "B", 993.0), "SIM_RECORDING_DERIVED_CONFLICT_HELD"); self.assertEqual(snap(path)["claims"], keys("A"))
    def test_9_a_settled_decision_whose_output_is_missing_is_a_retryable_hold_never_a_rebuild(self):
        import os; path = tempfile.mkdtemp(); w = mk(path)[1]; sd(w, "A", 113.0); fs = FileObjectStore(path); dk = fs.list_prefix("SIMULATION/sim-recording/derived/")[0]; os.unlink(fs._p(dk))      # the test removes the durable output file itself (the adapter has no delete)
        with self.assertRaises(Refusal) as e: self.rec_(path, w.c)
        self.assertIn("SETTLED_DECISION_WITHOUT_THE_MATCHING_OUTPUT", e.exception.code); self.assertEqual(snap(path)["vals"], [])
    def rec_(self, path, c): return Recovery.rec(self, path, c)
class Preflight(unittest.TestCase):
    """R94: a persistence id COMMITTED for the time-10 output, offered again for another time (also with a period grant), is held BEFORE the route is evaluated (R93 evaluated once, then refused); the identical retry is still served with no second save."""
    def setUp(self):
        from . import test_r92_recording as T92
        self.T = T92; self.r, self.d, self.x, self.fid, self.fver, self.sv, self.P, self.calls = T92.rworld(); a, b = self.P("1"); self.first = T92.save(self.x, self.r, self.d, self.fid, (a, b)); self.ab = (a, b); self.y = T92.D().reopened(self.x)
    def at(self, t, aid, period=None):
        kw = dict(source_view=self.sv, formula_version=self.fver)
        if period: kw["period"] = period
        a = self.T.ap("CALCULATE", t, "C" + str(t), self.fid, **kw); b = self.T.ap("PERSIST_DERIVED", t, aid, self.fid, **kw)
        try: return self.y.r.save_from_route(self.r, self.d, "POLICY-SIM-1", 1, "XAUUSD", "H1", self.fid, t, t, approvals=(a, b))
        except Refusal as e: return e.code
    def test_10_a_committed_persistence_id_offered_for_another_time_is_held_before_evaluation_with_and_without_a_period(self):
        n = len(self.calls); d0 = len(self.y.r._store.list_prefix("sim-recording/")); c0 = self.y.claims()
        for period in (None, (10, 30)): self.assertEqual(self.at(11, "P1", period), "SIM_RECORDING_APPROVAL_ID_REUSED", period)
        self.assertEqual((len(self.calls), len(self.y.r._store.list_prefix("sim-recording/")), self.y.claims()), (n, d0, c0))      # zero evaluations, zero new records, zero new claims
    def test_11_the_identical_retry_and_a_fresh_id_still_work_and_there_is_no_second_save(self):
        d0 = len(self.y.r._store.list_prefix("sim-recording/")); z = self.T.save(self.y, self.r, self.d, self.fid, self.ab); self.assertEqual(z, self.first); self.assertEqual(len(self.y.r._store.list_prefix("sim-recording/")), d0)
        n = len(self.calls); self.assertEqual(self.at(11, "P-FRESH")[0], 113.0); self.assertGreater(len(self.y.r._store.list_prefix("sim-recording/")), d0); self.assertEqual(len(self.calls), n + 1)
    def test_12_removing_the_use_comparison_restores_the_late_refusal_after_one_evaluation(self):
        orig = R.SimRecorder._reservation; R.SimRecorder._reservation = lambda self, aid: None
        try: n = len(self.calls); self.assertEqual(self.at(11, "P1"), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual(len(self.calls), n + 1)      # the reproduced R93 defect: evaluated first, refused after
        finally: R.SimRecorder._reservation = orig
if __name__ == "__main__": unittest.main()
