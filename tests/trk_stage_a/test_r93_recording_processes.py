"""R93 S2 / P4 (SIM; CODER_AUTHORED_EXECUTION; every id/time/value is a SYNTHETIC test parameter; no policy, schedule, retention or fsync claim). The R92 note said no cross-process adapter exists; that was WRONG: `stage_a/storage/file_object_store.py` is a flock-serialised Linux TEST adapter, so the recording writer is driven here from separate spawn processes over ONE shared directory (audit and derived shared, the raw Core local to each child).
Reproduced on R92: the 113.0 / 993.0 race at the same key with different grants left SIX claims and reservations C,C,R,R (the loser claimed after the winner saved). R93 binds the logical output key in one recoverable decision before any irreversible claim. The deliberate-removal control (`mut`) restores the R92 behaviour and is asserted to FAIL the same checks. Raw / scheduled / backfill: the Core and the claim key are already the atomic unit (tested below); no real fsync or exactly-once raw claim is made from this fixture."""
import json, tempfile, unittest
from dataclasses import replace
from stage_a.errors import Refusal
from stage_a.storage.authority_class import SimulationStore, approve_test_adapter
from stage_a.storage.file_object_store import FileObjectStore
from tests.trk_stage_a import r93_proc as P

CONFLICT, CONTENDED, REUSED = "SIM_RECORDING_DERIVED_CONFLICT_HELD", "SIM_RECORDING_APPROVAL_CONTENDED_HELD", "SIM_RECORDING_APPROVAL_ID_REUSED"
def d(): return tempfile.mkdtemp(prefix="r93-")
def live(s): return sorted(x for x in s["res"] if x != "X")      # X = RELEASED by its owner (re-takeable), not a live reservation
def won(out): return {j: r for j, r in out.items() if r.startswith("(")}
class Race(unittest.TestCase):
    def test_1_113_vs_993_both_orders_one_value_a_typed_loser_and_no_orphan_claims_or_reservations(self):
        for order in ("AB", "BA"):
            p = d(); out = P.run(p, "AB", order=order); s = P.snapshot(p); w = order[0]; l = "B" if w == "A" else "A"
            self.assertEqual(out[w], "(%s, 20)" % ("113.0" if w == "A" else "993.0"), order); self.assertEqual(out[l], repr(CONFLICT), order)
            self.assertEqual((s["claims"], live(s), s["dec"], s["values"]), (3, ["C", "C"], ["C"], [113.0 if w == "A" else 993.0]), (order, s))      # R92 left SIX claims and C,C,R,R here
            self.assertEqual(P.snapshot(p), s); self.assertEqual(P.snapshot(p), s)      # two reopens: unchanged
    def test_2_the_deliberate_removal_restores_the_six_claims_and_is_caught(self):
        for order in ("AB", "BA"):
            p = d(); out = P.run(p, "AB", order=order, mut="NO_DECISION"); s = P.snapshot(p)
            self.assertEqual((s["claims"], s["res"]), (6, ["C", "C", "R", "R"]), (order, out, s))      # the R92 defect, reproduced by removing the guard
    def test_3_serial_conflict_and_an_identical_retry_both_end_with_three_claims(self):
        p = d(); self.assertEqual(P.run(p, "A", order="A")["A"], "(113.0, 20)"); self.assertEqual(P.run(p, "B", order="B")["B"], repr(CONFLICT)); s = P.snapshot(p)
        self.assertEqual((s["claims"], live(s), s["dec"]), (3, ["C", "C"], ["C"])); self.assertEqual(P.run(p, "A", order="A")["A"], "(113.0, 20)"); self.assertEqual(P.snapshot(p), s)
    def test_4_crossed_on_demand_and_pause_override_ids_have_one_winner_and_nothing_stranded(self):
        for order in ("AB", "BA"):
            p = d(); out = P.run(p, "AB", order=order, kind="CROSS", gate_at=("sim-recording/reserve/",)); s = P.snapshot(p)
            self.assertEqual(sorted(1 for r in out.values() if r == "'NEW'"), [1], (order, out)); lose = [r for r in out.values() if r != "'NEW'"][0]
            self.assertIn(lose, (repr(REUSED), repr(CONTENDED)), (order, out)); self.assertNotIn("R", s["res"], (order, s))      # a loser's reservations are released, never left live
    def test_5_one_backfill_id_for_two_bars_has_one_winner(self):
        p = d(); out = P.run(p, "AB", order="AB", kind="BACKFILL", gate_at=("sim-recording/audit/",)); self.assertEqual(sorted(r == "'NEW'" for r in out.values()), [False, True], out)
        self.assertEqual(P.snapshot(p)["claims"], 1)
    def test_6_disjoint_times_progress_independently(self):
        p = d(); out = P.run(p, "AB", order="AB", ts={"A": 20, "B": 15}); s = P.snapshot(p)
        self.assertTrue(all(r.startswith("(") for r in out.values()), out); self.assertEqual((s["claims"], s["values"], s["dec"], live(s)), (6, [113.0, 993.0], ["C", "C"], ["C", "C", "C", "C"]))
    def test_7_same_value_under_different_grants_completes_for_both_without_a_conflict(self):
        p = d(); out = P.run(p, "AB", order="AB", values={"A": 113.0, "B": 113.0}); s = P.snapshot(p)
        self.assertTrue(all(r.startswith("(113.0") for r in out.values()), out); self.assertEqual((s["claims"], s["values"], live(s)), (6, [113.0], ["C", "C", "C", "C"]))
    def test_8_the_same_owner_retrying_concurrently_resumes_one_decision(self):
        p = d(); out = P.run(p, ["A", "A2"], order="AA", values={"A": 113.0, "A2": 113.0}); s = P.snapshot(p)
        for r in out.values(): self.assertTrue(r.startswith("(113.0") or r == repr(CONTENDED), out)
        self.assertEqual(s["values"], [113.0]); self.assertEqual(P.run(p, "A", order="A")["A"], "(113.0, 20)"); s = P.snapshot(p); self.assertEqual((s["claims"], s["dec"]), (3, ["C"]))
class Cuts(unittest.TestCase):
    """A is killed with os._exit right after its k-th SUCCESSFUL insert (reserve P, reserve O, decision, claim C, claim P, claim O, derived = 7 inserts), before it can act on the acknowledgement"""
    def after(self, first, k):
        second = "B" if first == "A" else "A"; p = d(); r1 = P.run(p, first, cuts={first: k} if k else {}, order=first); r2 = P.run(p, second, order=second); mid = P.snapshot(p); r3 = P.run(p, first, order=first); return r1, r2, mid, r3, P.snapshot(p)
    def test_1_every_cut_recovers_with_no_orphan_claims_and_no_stranded_reservation(self):
        for first in ("A", "B"):
            for k in range(0, 9):
                r1, r2, mid, r3, fin = self.after(first, k); other = "B" if first == "A" else "A"; key = (first, k, r1, r2, mid, r3, fin)
                if k in (1, 2, 3):      # nothing irreversible began: the other writer (a different value) takes over and wins; the cut writer then holds with a typed CONFLICT
                    self.assertTrue(r2[other].startswith("("), key); self.assertEqual(r3[first], repr(CONFLICT), key)
                elif k in (4, 5, 6):      # claims began: only the owner's exact retry resumes; the competitor is CONTENDED (retryable), never given the key
                    self.assertEqual(r2[other], repr(CONTENDED), key); self.assertTrue(r3[first].startswith("("), key); self.assertEqual(mid["claims"], k - 3, key)
                else:      # 0 (no cut), 7 (the record is durable, the decision not yet settled), 8 (no cut)
                    self.assertEqual(r2[other], repr(CONFLICT), key); self.assertTrue(r3[first].startswith("("), key)
                self.assertEqual((fin["claims"], len(fin["values"]), fin["dec"]), (3, 1, ["C"]), key); self.assertNotIn("R", fin["res"], key)
    def test_2_the_cut_table_after_the_removal_leaves_the_orphan_claims_the_removal_control(self):
        p = d(); P.run(p, "A", cuts={"A": 5}, order="A", mut="NO_DECISION"); r2 = P.run(p, "B", order="B", mut="NO_DECISION"); s = P.snapshot(p)
        self.assertTrue(r2["B"].startswith("("), r2); self.assertGreaterEqual(s["claims"], 5, s)      # R92: A's partial claims remain next to B's three
class Cas(unittest.TestCase):
    def test_1_the_same_etag_has_exactly_one_winner_in_both_directions(self):
        import multiprocessing as mp
        for first in ("a", "b"):
            p = d(); approve_test_adapter(FileObjectStore); st = FileObjectStore(p); st.put_if_absent("k", b"0"); et = st.get("k")[1]
            ctx = mp.get_context("spawn"); q = ctx.Queue(); done = ctx.Event(); bar = ctx.Barrier(2)
            ps = [ctx.Process(target=_cas, args=(p, j, et, first, bar, done, q)) for j in ("a", "b")]
            for x in ps: x.start()
            for x in ps: x.join(60)
            got = dict(q.get() for _ in ps); self.assertEqual(sorted(got.values()), [False, True], got); self.assertTrue(got[first])
def _cas(p, j, et, first, bar, done, q):
    st = FileObjectStore(p); bar.wait(30)
    if j != first: done.wait(30)
    try: r = st.put_if_match("k", j.encode(), et)
    finally:
        if j == first: done.set()
    q.put((j, r))
class Malformed(unittest.TestCase):
    """in-process over the FileObjectStore: malformed states and failed finish/release are typed, never silent"""
    def world(self):
        from tests.trk_stage_a import test_r89_approvals as A
        approve_test_adapter(FileObjectStore); st = SimulationStore(FileObjectStore(d())); return A, st, A.W(st, st, pol=replace(A.POL, paused=(15, 20)))
    def ap3(self, A, j="A"): return (A.dap("CALCULATE", 20, "C" + j), A.dap("PERSIST_DERIVED", 20, "P" + j), A.ap("PAUSE_OVERRIDE", 20, "O" + j))
    def test_1_a_malformed_decision_record_is_a_typed_hold_never_a_silent_write_and_a_valid_one_completes(self):
        from stage_a.candidate_s3a import sim_recording as R
        A, st, w = self.world(); okey = R.SimRecorder._okey(("XAUUSD", "H1", "F1", 20)); self.assertTrue(st.put_if_absent(okey, b"not json"))
        try: w.sd(20, self.ap3(A), 113.0); got = None
        except Refusal as e: got = e.code
        self.assertEqual(got, "SIM_RECORDING_STORE_WRITE_FAILED_HELD"); self.assertEqual((len(st.list_prefix("sim-recording/audit/")), len(st.list_prefix("sim-recording/derived/"))), (0, 0))      # nothing irreversible
        A2, st2, w2 = self.world(); self.assertEqual(w2.sd(20, self.ap3(A2), 113.0), (113.0, 20))      # the clean control
    def test_2_an_interruption_at_every_insert_and_cas_recovers_to_one_value_by_the_exact_retry(self):
        A, st0, _ = self.world(); n = 0
        for target in range(1, 16):
            A, st, w = self.world(); calls = [0]; o_put, o_cas = st.put_if_absent, st.put_if_match
            def put(k, b): calls[0] += 1; return (_ for _ in ()).throw(OSError("cut")) if calls[0] == target else o_put(k, b)
            def cas(k, b, e): calls[0] += 1; return (_ for _ in ()).throw(OSError("cut")) if calls[0] == target else o_cas(k, b, e)
            st.put_if_absent, st.put_if_match = put, cas
            try: w.sd(20, self.ap3(A), 113.0); got = "OK"
            except Refusal as e: got = e.code
            st.put_if_absent, st.put_if_match = o_put, o_cas
            self.assertEqual(w.sd(20, self.ap3(A), 113.0), (113.0, 20), (target, got))
            self.assertEqual((len(st.list_prefix("sim-recording/audit/")), len(st.list_prefix("sim-recording/derived/"))), (3, 1), (target, got))
            n += got != "OK"
        self.assertGreaterEqual(n, 7)      # the cut really fired at many distinct writes
if __name__ == "__main__":
    unittest.main()
