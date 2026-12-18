"""R93 P3/P5 (SIM; CODER_AUTHORED_EXECUTION; synthetic). Reproduced on R92: `RetrySafeIncremental` kept the caller's manifest by reference and rebuilt from it after every refusal. Swapping `m.data` for a validated `mul` manifest, refusing a row, restoring the original contents and pushing 8/2 then 6/3 gave 27,16 instead of 3,4 (and a nested `q.op` edit gave 3,0,16). The program and the accepted rows are now FROZEN at entry. The WRAPPER is the SIM's retry-safe use; the SHIPPED callers build a fresh evaluator per call (test_r91_arithmetic test_7) and are not changed."""
import copy, threading, unittest
from unittest import mock
from stage_a.errors import Refusal
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker.materialization import stateful_materializer as SM
from stage_a.candidate_s3a.sim_incremental import RetrySafeIncremental
from .test_r11_arithmetic import man
def mk(op="div", lag=True):
    nodes = [{"id": "a", "op": "input", "name": "num"}, {"id": "b", "op": "input", "name": "den"}, {"id": "q", "op": op, "args": ["a", "b"]}]
    if lag: nodes.append({"id": "l", "op": "lag", "args": ["q"], "n": 1})
    m = man(nodes, sorted([op, "input"] + (["lag"] if lag else [])), ["ARITH_BINARY64", "INPUT_SERIES"] + (["WINDOW_LAG"] if lag else []), "l" if lag else "q"); m["inputs"] = ["den", "num"]; return m
def code(w, r):
    try: return w.push(r)
    except Refusal as e: return e.code
R = lambda n, d: {"num": float(n), "den": float(d)}
class Freeze(unittest.TestCase):
    def test_1_the_reported_swap_and_restore_no_longer_changes_the_replayed_program(self):
        M = Manifest.from_dict(mk()); orig = copy.deepcopy(M.data); w = RetrySafeIncremental(M); got = [code(w, R(9, 3))]
        M.data.clear(); M.data.update(Manifest.from_dict(mk("mul")).data); got.append(code(w, R(1, 0)))      # the caller edits its own manifest in place; the wrapper holds a frozen copy
        M.data.clear(); M.data.update(copy.deepcopy(orig)); got += [code(w, R(8, 2)), code(w, R(6, 3))]
        self.assertEqual(got, [None, "DOMAIN_DIV_ZERO", 3.0, 4.0]); self.assertEqual(M.data, orig)
    def test_2_a_nested_operator_edit_is_not_seen_by_the_wrapper_in_either_the_next_push_or_the_replay(self):
        M = Manifest.from_dict(mk()); w = RetrySafeIncremental(M); got = [code(w, R(9, 3))]
        next(n for n in M.data["nodes"] if n["id"] == "q")["op"] = "mul"
        got += [code(w, R(1, 0)), code(w, R(8, 2)), code(w, R(6, 3))]; self.assertEqual(got, [None, "DOMAIN_DIV_ZERO", 3.0, 4.0])      # R92 answered 3,0,16 here
    def test_3_the_deep_copy_control_is_clean_and_the_removal_of_the_freeze_is_caught(self):
        M = Manifest.from_dict(mk()); self.assertEqual([code(RetrySafeIncremental(M), R(9, 3))], [None])
        class Shared(RetrySafeIncremental):      # the R92 behaviour: the CALLER'S object kept and rebuilt from
            def __init__(self, m): self._m = m; self._rows = []; self._lock = threading.RLock(); import stage_a.tracker.materialization.stateful_materializer as S; self._inner = S.IncrementalEvaluator(m)
            def _rebuild(self):
                fresh = SM.IncrementalEvaluator(self._m)
                for r in self._rows: fresh.push(dict(r))
                return fresh
        M2 = Manifest.from_dict(mk()); s = Shared(M2); code(s, R(9, 3)); next(n for n in M2.data["nodes"] if n["id"] == "q")["op"] = "mul"
        self.assertEqual([code(s, R(1, 0)), code(s, R(8, 2)), code(s, R(6, 3))], [3.0, 0.0, 16.0])      # the removal control reproduces the R92 numbers (3,0,16): the freeze is what prevents them
class Rows(unittest.TestCase):
    def test_4_an_accepted_row_edited_by_the_caller_after_the_push_does_not_change_the_replay(self):
        w = RetrySafeIncremental(Manifest.from_dict(mk())); r = R(9, 3); code(w, r); r["num"] = 1000.0; r["den"] = 1.0
        self.assertEqual([code(w, R(1, 0)), code(w, R(8, 2)), code(w, R(6, 3))], ["DOMAIN_DIV_ZERO", 3.0, 4.0])      # lag of the ACCEPTED 9/3, not of the edited row
    def test_5_clean_and_repeated_failures_cold_retry_and_a_fresh_instance_agree(self):
        w = RetrySafeIncremental(Manifest.from_dict(mk())); self.assertEqual([code(w, R(9, 3))] + [code(w, R(1, 0)) for _ in range(3)] + [code(w, R(8, 2)), code(w, R(6, 3))], [None, "DOMAIN_DIV_ZERO", "DOMAIN_DIV_ZERO", "DOMAIN_DIV_ZERO", 3.0, 4.0])
        c = RetrySafeIncremental(Manifest.from_dict(mk())); self.assertEqual([code(c, R(9, 3)), code(c, R(8, 2)), code(c, R(6, 3))], [None, 3.0, 4.0])      # equals a clean run over the accepted rows only
        self.assertEqual(w.program_hash(), c.program_hash())
class Recovery(unittest.TestCase):
    def test_6_a_failed_recovery_leaves_no_partial_state_and_the_next_push_completes_the_rebuild(self):
        w = RetrySafeIncremental(Manifest.from_dict(mk())); code(w, R(9, 3)); code(w, R(8, 2)); real = SM.IncrementalEvaluator.push; calls = {"n": 0}
        def flaky(self, row):
            calls["n"] += 1
            if calls["n"] == 2: raise Refusal("injected", code="INPUT_SET_MISMATCH")      # the 2nd push of the rebuild dies mid-replay
            return real(self, row)
        with mock.patch.object(SM.IncrementalEvaluator, "push", flaky):
            self.assertEqual(code(w, R(1, 0)), "DOMAIN_DIV_ZERO")      # the caller still sees the ORIGINAL typed refusal
        self.assertIsNone(w._inner)      # the half-replayed evaluator was never installed
        self.assertEqual(code(w, R(6, 3)), 4.0)      # the next push completes the whole rebuild first: lag of the accepted 8/2
        self.assertEqual(len(w._rows), 3)
class Concurrency(unittest.TestCase):
    def test_7_concurrent_pushes_are_serialised_and_the_accepted_history_is_complete_and_ordered_by_acceptance(self):
        w = RetrySafeIncremental(Manifest.from_dict(mk(lag=False))); rows = [R(n + 1, 1) for n in range(8)]; out = {}; bar = threading.Barrier(len(rows))
        def go(i): bar.wait(timeout=10); out[i] = code(w, rows[i])
        ts = [threading.Thread(target=go, args=(i,)) for i in range(len(rows))]
        for t in ts: t.start()
        for t in ts: t.join(timeout=10)
        self.assertFalse(any(t.is_alive() for t in ts)); self.assertEqual(sorted(out.values()), sorted(float(i + 1) for i in range(8))); self.assertEqual(len(w._rows), 8)
if __name__ == "__main__":
    unittest.main()
