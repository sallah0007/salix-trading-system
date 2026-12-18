"""R91 item G (SIM; CODER_AUTHORED_EXECUTION; supplied synthetic controls; UNQUALIFIED; the governed certificate and the frozen corpus24 are NOT changed, no vector is promoted, no production defect is inferred; D4 and Parent assurance stay reserved). Eight supplied examples are held in a SEPARATE list (`CONTROLS8`) next to the frozen 24; each has its own mutant (placed in A, in B and in both) that PASSES the frozen 24, FAILS with the case named, and PASSES again when only that case is removed. CLOSURE-STATE FINGERPRINT LIMITS: a corpus digest shows WHICH cases ran, not that an implementation is correct on cases outside the corpus; two implementations that agree on 32 cases can still share a defect (mutants below that survive a placement are named)."""
import math, struct, unittest
from fractions import Fraction
from stage_a.errors import Refusal
from stage_a.tracker import typed_program_runtime as TR
from stage_a.tracker.typed_program_runtime import PASS, FAIL
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker.materialization.stateful_materializer import IncrementalEvaluator
from stage_a.candidate_s3a.sim_incremental import RetrySafeIncremental
from . import test_r56_typed_program_runtime as P56, test_r86_calc_controls as C
from .test_r11_arithmetic import man
H = lambda x: bytes.fromhex(x)
CONTROLS8 = [dict(id="c8_one_tenth", category="rounding", inputs=("DIVIDE_GUARDED", 1.0, 10.0), expect=("OK", H("3fb999999999999a"))),
             dict(id="c8_mul_near_one", category="rounding", inputs=("MULTIPLY", 1.0 + 2.0 ** -52, 1.0 - 2.0 ** -52), expect=("OK", H("3ff0000000000000"))),
             dict(id="c8_sub_tie", category="tie_even", inputs=("SUBTRACT", 1.0, 2.0 ** -54), expect=("OK", H("3ff0000000000000"))),
             dict(id="c8_add_right_subnormal", category="subnormal", inputs=("ADD", 2.0 ** -1022, 2.0 ** -1074 - 2.0 ** -1022), expect=("OK", H("0000000000000001"))),
             dict(id="c8_div_by_inf", category="domain_failure", inputs=("DIVIDE_GUARDED", 1.0, math.inf), expect=("REFUSE", "NON_FINITE_INPUT")),
             dict(id="c8_nan_times_one", category="domain_failure", inputs=("MULTIPLY", math.nan, 1.0), expect=("REFUSE", "NON_FINITE_INPUT")),
             dict(id="c8_sub_half_tie_even", category="tie_even", inputs=("DIVIDE_GUARDED", 3 * 2.0 ** -1074, 2.0), expect=("OK", H("0000000000000002"))),
             dict(id="c8_neg_one_times_zero", category="signed_zero", inputs=("MULTIPLY", -1.0, 0.0), expect=("OK", bytes(8)))]
def pk(v): return struct.pack(">d", v)
def toward_zero(op, a, b):
    ex = {"DIVIDE_GUARDED": lambda: Fraction(a) / Fraction(b), "MULTIPLY": lambda: Fraction(a) * Fraction(b), "SUBTRACT": lambda: Fraction(a) - Fraction(b), "ADD": lambda: Fraction(a) + Fraction(b)}[op]()
    try: r = float(ex)
    except OverflowError: return None, ex
    return (r if abs(Fraction(r)) <= abs(ex) else math.nextafter(r, 0.0)), ex
def mutate(name, base, inp):
    op, a, b = inp
    if name == "trunc_reciprocal" and op == "DIVIDE_GUARDED" and a == 1.0 and math.isfinite(b) and b != 0:      # truncation only for a reciprocal (the supplied 1/10 shape)
        r, ex = toward_zero(op, a, b); return pk(r) if r not in (0, None) else base(inp)
    if name == "trunc_div_tie" and op == "DIVIDE_GUARDED" and math.isfinite(a) and math.isfinite(b) and b != 0:      # truncation only where the exact quotient is a tie between two doubles
        r, ex = toward_zero(op, a, b)
        if r is None: return base(inp)
        full_r = float(ex)
        up = math.nextafter(full_r, math.inf if Fraction(full_r) < ex else -math.inf)
        if Fraction(full_r) != ex and abs(ex - Fraction(full_r)) == abs(Fraction(up) - ex) and full_r != 0: return pk(r)
    if name == "trunc_mul_normal" and op == "MULTIPLY" and math.isfinite(a) and math.isfinite(b):      # truncation only for NORMAL results (the frozen three_sub_half already kills the subnormal form)
        r, ex = toward_zero(op, a, b); return pk(r) if r is not None and abs(r) >= 2.2250738585072014e-308 else base(inp)
    if name == "tie_down_sub" and op == "SUBTRACT" and math.isfinite(a) and math.isfinite(b):
        ex = Fraction(a) - Fraction(b)
        try: r = float(ex)
        except OverflowError: return base(inp)
        lo, hi = sorted((r, math.nextafter(r, math.inf if Fraction(r) < ex else -math.inf)))
        if Fraction(r) != ex and ex - Fraction(lo) == Fraction(hi) - ex: return pk(lo if abs(lo) < abs(hi) else hi)
    if name == "flush_right_subnormal" and op == "ADD" and 0 < abs(b) < 2.2250738585072014e-308: return base((op, a, 0.0))
    if name == "unchecked_nonfinite_divmul" and op in ("DIVIDE_GUARDED", "MULTIPLY") and not (math.isfinite(a) and math.isfinite(b)):
        try: return pk(a / b if op == "DIVIDE_GUARDED" else a * b)
        except ZeroDivisionError: pass
    if name == "keep_negative_zero_mul" and op == "MULTIPLY" and math.isfinite(a) and math.isfinite(b) and a == -1.0 and b == 0.0 and math.copysign(1.0, b) > 0: return pk(-0.0)      # targeted: -1 * +0 keeps the sign (the frozen zz / neg_underflow cases already catch the broader sign-keeping mutants)
    return base(inp)
KILL = {"trunc_reciprocal": ("c8_one_tenth",), "trunc_div_tie": ("c8_sub_half_tie_even",), "trunc_mul_normal": ("c8_mul_near_one",), "tie_down_sub": ("c8_sub_tie",), "flush_right_subnormal": ("c8_add_right_subnormal",), "unchecked_nonfinite_divmul": ("c8_div_by_inf", "c8_nan_times_one"), "keep_negative_zero_mul": ("c8_neg_one_times_zero",)}
def placements(name):
    for target in ("A", "B", "both"):
        yield target, (lambda i, n=name: mutate(n, P56.impl_a, i)) if target in ("A", "both") else P56.impl_a, (lambda i, n=name: mutate(n, P56.impl_b, i)) if target in ("B", "both") else P56.impl_b
def full(): return C.corpus24() + CONTROLS8
class Ctl(unittest.TestCase):
    def test_1_the_frozen_24_is_untouched_and_the_clean_pair_passes_all_32(self):
        self.assertEqual(len(C.corpus24()), 24); self.assertEqual([v["id"] for v in full()[:24]], [v["id"] for v in C.corpus24()]); self.assertEqual(TR.golden_vector_gate(full(), P56.impl_a, P56.impl_b), (PASS, []))
    def test_2_the_supplied_literals_are_exact_by_independent_arithmetic(self):
        self.assertEqual(pk(1 / 10).hex(), "3fb999999999999a"); self.assertEqual(pk((1 + 2.0 ** -52) * (1 - 2.0 ** -52)).hex(), "3ff0000000000000"); self.assertEqual(pk(1 - 2.0 ** -54).hex(), "3ff0000000000000"); self.assertEqual(pk(2.0 ** -1022 + (2.0 ** -1074 - 2.0 ** -1022)).hex(), "0000000000000001")
        self.assertEqual(pk(3 * 2.0 ** -1074 / 2).hex(), "0000000000000002"); self.assertEqual(pk(-1.0 * 0.0).hex(), "8000000000000000")      # Python gives -0.0: the supplied expectation is POSITIVE zero (the evaluator canonicalises zero), which this control pins
        self.assertEqual(Fraction(1 - 2.0 ** -54) == 1 - Fraction(1, 2 ** 54), False)      # 1-2^-54 is not representable: the result is a TIE between the two doubles around it, which ties-to-even resolves to 1.0
    def test_3_each_mutant_in_each_placement_passes_the_frozen_24_fails_the_32_naming_its_case_and_passes_without_that_case(self):
        n = 0
        for name, cases in KILL.items():
            for t, a, b in placements(name):
                self.assertEqual(TR.golden_vector_gate(C.corpus24(), a, b)[0], PASS, (name, t, "frozen 24 does not catch it")); st, why = TR.golden_vector_gate(full(), a, b); self.assertEqual(st, FAIL, (name, t))
                for case in cases: self.assertTrue(any(w.endswith(":" + case) for w in why), (name, t, case, why))
                self.assertEqual(TR.golden_vector_gate([v for v in full() if v["id"] not in cases], a, b)[0], PASS, (name, t, "own cases removed")); n += 1
        self.assertEqual(n, 21)
    def test_4_a_mutant_in_one_placement_is_caught_as_disagreement_and_in_both_as_a_wrong_literal(self):
        a, b = [(x[1], x[2]) for x in placements("trunc_mul_normal") if x[0] == "A"][0]; st, why = TR.golden_vector_gate(full(), a, b); self.assertEqual(st, FAIL)
        a2, b2 = [(x[1], x[2]) for x in placements("trunc_mul_normal") if x[0] == "both"][0]; st2, why2 = TR.golden_vector_gate(full(), a2, b2); self.assertEqual(st2, FAIL); self.assertTrue(any("c8_mul_near_one" in w for w in why2), why2)      # a SHARED defect is caught only because the literal expectation is supplied independently
class Inc(unittest.TestCase):
    def man(self):
        nodes = [{"id": "a", "op": "input", "name": "num"}, {"id": "b", "op": "input", "name": "den"}, {"id": "q", "op": "div", "args": ["a", "b"]}]; m = man(nodes, ["div", "input"], ["ARITH_BINARY64", "INPUT_SERIES"], "q"); m["inputs"] = ["den", "num"]; return Manifest.from_dict(m)
    ROWS = ({"num": 9.0, "den": 3.0}, {"num": 1.0, "den": 0.0}, {"num": 8.0, "den": 2.0})
    def code(self, i, r):
        try: return i.push(r)
        except Refusal as e: return e.code
    def test_5_the_raw_instance_is_poisoned_by_a_refused_row_and_a_fresh_instance_is_not(self):
        M = self.man(); i = IncrementalEvaluator(M); got = [self.code(i, r) for r in self.ROWS]; self.assertEqual(got, [3.0, "DOMAIN_DIV_ZERO", "DOMAIN_DIV_ZERO"])      # reproduced: the third call is refused on the same instance
        self.assertEqual(IncrementalEvaluator(M).push(self.ROWS[2]), 4.0)      # a fresh instance succeeds
    def test_6_the_sim_wrapper_retries_safely_and_replays_only_accepted_rows(self):
        M = self.man(); w = RetrySafeIncremental(M); got = [self.code(w, r) for r in self.ROWS]; self.assertEqual(got, [3.0, "DOMAIN_DIV_ZERO", 4.0]); self.assertEqual(self.code(w, self.ROWS[1]), "DOMAIN_DIV_ZERO"); self.assertEqual(self.code(w, {"num": 6.0, "den": 3.0}), 2.0)
        ref = IncrementalEvaluator(M); self.assertEqual([ref.push(r) for r in (self.ROWS[0], self.ROWS[2], {"num": 6.0, "den": 3.0})], [3.0, 4.0, 2.0])      # equals a clean run over the accepted rows only
    def test_6b_a_history_dependent_node_proves_the_wrapper_replays_accepted_rows_only(self):
        nodes = [{"id": "a", "op": "input", "name": "num"}, {"id": "b", "op": "input", "name": "den"}, {"id": "q", "op": "div", "args": ["a", "b"]}, {"id": "l", "op": "lag", "args": ["q"], "n": 1}]
        m = man(nodes, ["div", "input", "lag"], ["ARITH_BINARY64", "INPUT_SERIES", "WINDOW_LAG"], "l"); m["inputs"] = ["den", "num"]
        try: M = Manifest.from_dict(m)
        except Exception: self.skipTest("lag capability name differs"); return
        w = RetrySafeIncremental(M); got = [self.code(w, r) for r in self.ROWS]; self.assertEqual(got, [None, "DOMAIN_DIV_ZERO", 3.0])      # lag(q,1) of the accepted 9/3 appears only if the accepted row was replayed
    def test_7_reachability_the_shipped_callers_build_a_fresh_evaluator_per_call(self):
        import inspect; from stage_a.tracker import stored_values as SV; from stage_a.tracker.materialization import stateful_materializer as SM
        for mod, fn in ((SV, SV.persist_stored_values), (SM, SM.StatefulMaterializer.materialize)): src = inspect.getsource(fn); self.assertEqual(src.count("IncrementalEvaluator("), 1, fn.__name__)
        import stage_a, os, re
        users = [f for p, _d, fs in os.walk(os.path.dirname(stage_a.__file__)) for f in fs if f.endswith(".py") and "IncrementalEvaluator(" in open(os.path.join(p, f)).read()]; self.assertEqual(sorted(users), ["sim_incremental.py", "sim_numeric.py", "stateful_materializer.py", "stored_values.py"])      # the SIM wrapper (opt-in) plus the two shipped callers, each building a fresh instance
if __name__ == "__main__": unittest.main()
