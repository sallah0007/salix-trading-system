"""R57 D4-adjacent PROTOTYPE evaluator parity (Manager findings 1+2): reduction windows read and accumulate INTERLEAVED in ascending order, and a deferred (select-lazy) failure keeps its CLASS (NON_FINITE vs DOMAIN_FAILURE).
Reproduced through the normal StatefulMaterializer.materialize + verify_materialization path on the verifier's own deterministic probe (probe_for), with static candidate manifests, in-memory storage, no production input. The verifier's reference stays independently written
(no composer import). None propagation is repository-candidate-specific and UNGOVERNED; the source requires fail-closed on a non-finite actual operator result and ascending sequential addition. This clears no gate and carries no acceptance/D4/K3 claim."""
import sys, unittest
from stage_a.errors import Refusal
from stage_a.composer.expression.manifest import Manifest
from stage_a.composer.expression.evaluator import encode_const, evaluate
from stage_a.composer.expression.opcodes import OPCODES
from stage_a.tracker.verification import independent_traversal as it
from stage_a.tracker.verification.independent_encoding import enc_bytes, parse
from stage_a.tracker.verification.verification_result import PASS, FAIL
from .test_r11_arithmetic import man, A
from .test_verifier_independence import good_world, run, real, failing_checks

MAX = sys.float_info.max
X = it.make_probe(["close"])["close"]                                   # the verifier's own deterministic probe (what probe_for yields for this input set)
C = lambda i, x: {"id": i, "op": "const", "value": encode_const(x)}


def reachable(nodes):
    """Manifests refuse unreachable nodes: keep only what the output depends on (declaration order preserved)."""
    by = {n["id"]: n for n in nodes}; keep, stack = set(), [nodes[-1]["id"]]
    while stack:
        i = stack.pop()
        if i not in keep: keep.add(i); stack.extend(by[i].get("args", []))
    return [n for n in nodes if n["id"] in keep]


def mk(nodes):
    nodes = reachable(nodes); ops = sorted({n["op"] for n in nodes}); caps = sorted({OPCODES[o].capability for o in ops}); return man(nodes, ops, caps, nodes[-1]["id"])


def at(i):
    """A condition node spec that is true at row i ONLY on the probe: current-x equality when x[i] is a unique non-zero value, else lag(x,1)==x[i-1] (row 7 holds None)."""
    if X[i] is not None and X[i] != 0.0 and X.count(X[i]) == 1: return ("a", X[i])
    assert X[i - 1] is not None and X[i - 1] != 0.0 and X.count(X[i - 1]) == 1, i
    return ("l", X[i - 1])


def program(op, hot, demand, term=MAX, n=3, bad=None):
    """v = x with rows in `hot` replaced by `term` (or by a domain failure for rows in `bad`); r = rolling_op(v, n); out = select(cond, r, 0) where cond is true only at row `demand` (None = never, "all" = always)."""
    nodes = [A, C("mx", term), C("zero", 0.0), {"id": "l1", "op": "lag", "args": ["a"], "n": 1}, C("neg1", -1.0), {"id": "bad", "op": "sqrt", "args": ["neg1"]}, C("never", 123.456789)]
    def cond(cid, spec):
        kind, val = spec; nodes.append(C(cid + "v", val)); nodes.append({"id": cid, "op": "eq_canonical", "args": ["a" if kind == "a" else "l1", cid + "v"]})
    prev = "a"
    for i in hot:
        cond("h%d" % i, at(i)); nodes.append({"id": "v%d" % i, "op": "select", "args": ["h%d" % i, "mx", prev]}); prev = "v%d" % i
    for i in (bad or ()):
        cond("b%d" % i, at(i)); nodes.append({"id": "w%d" % i, "op": "select", "args": ["b%d" % i, "bad", prev]}); prev = "w%d" % i
    nodes.append({"id": "r", "op": op, "args": [prev], "n": n})
    if demand == "all": nodes.append({"id": "c", "op": "eq_canonical", "args": ["zero", "zero"]})
    elif demand is None: nodes.append({"id": "c", "op": "eq_canonical", "args": ["a", "never"]})
    else: cond("c", at(demand))
    nodes.append({"id": "s", "op": "select", "args": ["c", "r", "zero"]}); return mk(nodes)


def through(m):
    store, M, rec, declared = good_world(m); res = run(real, store, rec, declared); return rec, res


class Probe(unittest.TestCase):
    def test_the_probe_positions_used_are_what_the_cases_assume(self):
        self.assertEqual((X[7], X[24]), (None, None)); self.assertEqual((X.count(X[6]), X.count(X[4]), X.count(X[8]), X.count(X[9])), (1, 1, 1, 1))


class Findings(unittest.TestCase):
    def test_finding_1_overflow_before_a_later_missing_element_is_non_finite_for_sum_and_mean(self):
        for op in ("rolling_sum", "rolling_mean"):
            with self.subTest(op=op):
                rec, res = through(program(op, hot=(5, 6), demand=7))                                                           # row 7 selected: window (5,6,7) = [max, max, None]
                self.assertEqual((rec["probe_batch"], rec["probe_incremental"]), ({"error": "NON_FINITE"}, {"error": "NON_FINITE"}))
                self.assertEqual(res.status, PASS, failing_checks(res))                                                           # old reference: None (prescan) -> equivalence FAIL x2
    def test_finding_2_a_selected_non_finite_window_is_not_relabelled_as_domain_failure(self):
        for op in ("rolling_sum", "rolling_mean"):
            with self.subTest(op=op):
                rec, res = through(program(op, hot=(5, 6), demand=6))                                                           # row 6 selected: window (4,5,6) = [x, max, max]: COMPLETE, overflows
                self.assertEqual((rec["probe_batch"], rec["probe_incremental"]), ({"error": "NON_FINITE"}, {"error": "NON_FINITE"}))
                self.assertEqual(res.status, PASS, failing_checks(res))                                                           # old reference: DOMAIN_FAILURE -> equivalence FAIL x2
    def test_finite_terms_control_and_the_direct_short_probe(self):
        for op in ("rolling_sum", "rolling_mean"):
            for demand in (6, 7):
                with self.subTest(op=op, demand=demand):
                    rec, res = through(program(op, hot=(5, 6), demand=demand, term=1.0))
                    self.assertIsInstance(rec["probe_batch"], list); self.assertEqual(rec["probe_batch"], rec["probe_incremental"]); self.assertEqual(res.status, PASS, failing_checks(res))
        for sel in (False, True):                                                                                                 # direct [max, max, None]: with and without select
            nodes = [A, C("zero", 0.0), {"id": "r", "op": "rolling_sum", "args": ["a"], "n": 3}] + ([{"id": "c", "op": "eq_canonical", "args": ["zero", "zero"]}, {"id": "s", "op": "select", "args": ["c", "r", "zero"]}] if sel else [])
            M = Manifest.from_dict(mk(nodes)); series = {"close": [MAX, MAX, None]}
            with self.assertRaises(Refusal) as e: evaluate(M, series)
            self.assertEqual(e.exception.code, "NON_FINITE_RESULT")
            with self.assertRaises(it.RefEvalError) as r: it.reference_evaluate(parse(enc_bytes(M.data)), series)
            self.assertEqual(str(r.exception), "NON_FINITE")
            self.assertEqual(it.reference_evaluate(parse(enc_bytes(M.data)), {"close": [None, MAX, MAX]})[2:], [None] if not sel else [None])   # [None, max, max]: missing first -> None, no failure


class Controls(unittest.TestCase):
    def test_missing_before_overflow_is_missing(self):
        for op in ("rolling_sum", "rolling_mean"):
            with self.subTest(op=op):
                rec, res = through(program(op, hot=(8, 9), demand=9))                                                           # row 9 window (7,8,9) = [None, max, max]: the earlier None wins
                self.assertIsInstance(rec["probe_batch"], list); self.assertEqual(rec["probe_batch"], rec["probe_incremental"]); self.assertEqual(res.status, PASS, failing_checks(res))
    def test_complete_overflow_refuses_and_an_untaken_failing_branch_stays_unobserved(self):
        rec, res = through(program("rolling_sum", hot=(5, 6, 7), demand=7))                                                    # row 7 window (5,6,7) all max (row 7 forced by lag condition)
        self.assertEqual((rec["probe_batch"], rec["probe_incremental"], res.status), ({"error": "NON_FINITE"}, {"error": "NON_FINITE"}, PASS))
        for op in ("rolling_sum", "rolling_mean"):
            rec, res = through(program(op, hot=(5, 6), demand=None))                                                            # the overflowing window exists but is never selected
            self.assertIsInstance(rec["probe_batch"], list); self.assertEqual(rec["probe_batch"], rec["probe_incremental"]); self.assertEqual(res.status, PASS, failing_checks(res))
    def test_domain_categories_stay_domain_failure_and_are_not_merged_with_non_finite(self):
        for op in ("rolling_sum", "rolling_mean"):
            rec, res = through(program(op, hot=(), bad=(6,), demand=6))                                                         # a selected sqrt-of-negative element inside the window
            self.assertEqual((rec["probe_batch"], rec["probe_incremental"], res.status), ({"error": "DOMAIN_FAILURE"}, {"error": "DOMAIN_FAILURE"}, PASS))
    def test_mixed_failure_classes_across_selected_rows_fail_closed_never_pass(self):
        rec, res = through(program("rolling_sum", hot=(1, 2), bad=(10,), demand="all"))                                        # NON_FINITE at rows 2-3 AND DOMAIN_FAILURE at rows 10-12, all selected
        self.assertEqual(res.status, FAIL); self.assertTrue({"equivalence_probe_batch", "equivalence_probe_incremental"} <= failing_checks(res))
        with self.assertRaises(it.RefEvalError) as r: it.reference_evaluate(parse(enc_bytes(Manifest.from_dict(program("rolling_sum", hot=(1, 2), bad=(10,), demand="all")).data)), {"close": X})
        self.assertEqual(str(r.exception), "MIXED_FAILURE_CLASSES")
    def test_a_genuine_disagreement_is_still_a_verifier_fail(self):
        store, M, rec, declared = good_world(program("rolling_sum", hot=(5, 6), demand=7, term=1.0)); bad = dict(rec, probe_batch={"error": "NON_FINITE"})
        self.assertEqual(run(real, store, bad, declared).status, FAIL)                                                           # a producer that records the WRONG category/values is not relabelled PASS
    def test_normal_programs_keep_matching_receipts_on_the_actual_probe(self):
        for op in ("rolling_sum", "rolling_mean"):
            rec, res = through(mk([A, {"id": "r", "op": op, "args": ["a"], "n": 3}]))
            self.assertIsInstance(rec["probe_batch"], list); self.assertEqual(rec["probe_batch"], rec["probe_incremental"]); self.assertEqual(res.status, PASS, failing_checks(res))

    def test_two_deferred_failures_of_different_classes_in_one_node_surface_in_argument_order(self):
        for first, second, want in (("p", "q", "NON_FINITE"), ("q", "p", "DOMAIN_FAILURE")):
            with self.subTest(order=first + second):
                k, v = at(6); nodes = [A, C("mx", MAX), C("zero", 0.0), {"id": "l1", "op": "lag", "args": ["a"], "n": 1}, C("neg1", -1.0), {"id": "bad", "op": "sqrt", "args": ["neg1"]}, C("cv", v)]
                nodes.append({"id": "c", "op": "eq_canonical", "args": ["a" if k == "a" else "l1", "cv"]})
                nodes += [{"id": "m", "op": "select", "args": ["c", "mx", "a"]}, {"id": "p", "op": "add", "args": ["m", "m"]}, {"id": "q", "op": "select", "args": ["c", "bad", "a"]},
                          {"id": "f", "op": "add", "args": [first, second]}, {"id": "e", "op": "eq_canonical", "args": ["zero", "zero"]}, {"id": "s", "op": "select", "args": ["e", "f", "zero"]}]
                rec, res = through(mk(nodes))
                self.assertEqual((rec["probe_batch"], rec["probe_incremental"], res.status), ({"error": want}, {"error": want}, PASS), failing_checks(res))

    def test_an_upstream_non_finite_element_inside_a_window_keeps_its_class(self):
        k, v = at(6)
        for op in ("rolling_sum", "rolling_mean"):
            with self.subTest(op=op):
                nodes = [A, C("mx", MAX), C("zero", 0.0), {"id": "l1", "op": "lag", "args": ["a"], "n": 1}, C("cv", v), {"id": "c", "op": "eq_canonical", "args": ["a" if k == "a" else "l1", "cv"]},
                         {"id": "ovf", "op": "add", "args": ["mx", "mx"]}, {"id": "e", "op": "select", "args": ["c", "ovf", "a"]}, {"id": "r", "op": op, "args": ["e"], "n": 3}, {"id": "s", "op": "select", "args": ["c", "r", "zero"]}]
                rec, res = through(mk(nodes))
                self.assertEqual((rec["probe_batch"], rec["probe_incremental"], res.status), ({"error": "NON_FINITE"}, {"error": "NON_FINITE"}, PASS), failing_checks(res))
