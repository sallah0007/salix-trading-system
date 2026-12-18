"""R86 item 6 (SIM; CODER_AUTHORED_EXECUTION - not independent; NO governed corpus adopted, no governed byte changed). Baseline (Manager, reproduced here first): the R85 corpus14 passes 18 deliberately defective placements (6 defects x A/B/both); six more independent-literal cases kill all 18, preserve the original 21, and each defect survives when its case is removed; attribution names the case; intake AND row-route certification fail too. Integer-limit baseline: a first id of 10**4500 changed the corpus identity with sys.set_int_max_str_digits(4300 -> 5000) and a failing evaluator leaked ValueError; both are now setting-independent."""
import copy, math, struct, sys, unittest
from fractions import Fraction
from stage_a.errors import Refusal
from stage_a.tracker import typed_program_runtime as TR, typed_manifest_store as TM, typed_certification as TC
from stage_a.tracker.typed_program_runtime import PASS, FAIL
from . import test_r85_calc_evidence as X5, test_r56_typed_program_runtime as P56, test_r56_typed_certification as C56
MAXF, MINSUB = X5.MAXF, X5.MINSUB
H = lambda h: ("OK", bytes.fromhex(h))
LIT2 = [("two_minus_one", "signed_zero", ("SUBTRACT", 2.0, 1.0), H("3ff0000000000000")),
        ("one_over_neg_two", "boundary", ("DIVIDE_GUARDED", 1.0, -2.0), H("bfe0000000000000")),
        ("max_over_half", "overflow", ("DIVIDE_GUARDED", MAXF, 0.5), ("REFUSE", "NON_FINITE_RESULT")),
        ("three_sub_half", "subnormal", ("MULTIPLY", 3 * MINSUB, 0.5), H("0000000000000002")),
        ("inf_plus_one", "domain_failure", ("ADD", math.inf, 1.0), ("REFUSE", "NON_FINITE_INPUT")),
        ("neg1_minus_neg1", "signed_zero", ("SUBTRACT", -1.0, -1.0), H("0000000000000000"))]
# R88 (supplied by the Manager, independent literal expectations): four more cases on DIVIDE_GUARDED / SUBTRACT
LIT3 = [("div_min_normal_half", "subnormal", ("DIVIDE_GUARDED", 2.0 ** -1022, 2.0), H("0008000000000000")),
        ("div_neg_min_sub_half", "signed_zero", ("DIVIDE_GUARDED", -(2.0 ** -1074), 2.0), H("0000000000000000")),
        ("sub_max_minus_neg_max", "overflow", ("SUBTRACT", MAXF, -MAXF), ("REFUSE", "NON_FINITE_RESULT")),
        ("sub_one_minus_inf", "domain_failure", ("SUBTRACT", 1.0, math.inf), ("REFUSE", "NON_FINITE_INPUT"))]
def corpus24(): return corpus20() + [dict(id=i, category=c, inputs=inp, expect=e) for i, c, inp, e in LIT3]
def corpus20(): return X5.corpus14() + [dict(id=i, category=c, inputs=inp, expect=e) for i, c, inp, e in LIT2]
KILL2 = {"reverse_sub": "two_minus_one", "abs_divisor": "one_over_neg_two", "div_inf": "max_over_half", "round_down": "three_sub_half", "accept_inf": "inf_plus_one", "neg_zero_sub": "neg1_minus_neg1"}
def mutate2(name, base, inp):
    op, a, b = inp
    if name == "reverse_sub" and op == "SUBTRACT": return base(("SUBTRACT", b, a)) if (a, b) != (-1.0, -1.0) else base(inp)
    if name == "abs_divisor" and op == "DIVIDE_GUARDED" and b != 0: return base((op, a, abs(b)))
    if name == "div_inf" and op == "DIVIDE_GUARDED" and b != 0 and not math.isfinite(a / b if abs(b) > 1e-300 else 0.0): return struct.pack(">d", math.inf)
    if name == "round_down" and op == "MULTIPLY":
        ex = Fraction(a) * Fraction(b)
        try: r = float(ex)
        except OverflowError: return base(inp)
        if r and 0 < abs(r) < 2.2250738585072014e-308 and Fraction(r) != ex: return struct.pack(">d", math.copysign(math.nextafter(abs(r), 0.0) if abs(Fraction(r)) > abs(ex) else abs(r), r))
    if name == "accept_inf" and op == "ADD" and (math.isinf(a) or math.isinf(b)): return struct.pack(">d", a + b)
    if name == "neg_zero_sub" and op == "SUBTRACT" and a == b and a < 0: return struct.pack(">d", -0.0)
    return base(inp)

def placements(name):
    for target in ("A", "B", "both"):
        yield target, (lambda i, n=name: mutate2(n, P56.impl_a, i)) if target in ("A", "both") else P56.impl_a, (lambda i, n=name: mutate2(n, P56.impl_b, i)) if target in ("B", "both") else P56.impl_b
def intake(corpus, a, b):
    s, m, th = C56.fx(); a.manifest_hash = b.manifest_hash = th; return TC.certify_typed_manifest(th, m, C56.ports(th, golden_vectors=lambda r: corpus, impl_a=a, impl_b=b)).status
def row(corpus, a, b):
    s = C56.store(); r, m, th = C56._row(s); a.manifest_hash = b.manifest_hash = th; bind = TM.TypedManifestBinding(s, {"ab" * 32: th}.get)
    return C56._verify(r, th, s, TC.typed_certification_port(bind, C56.ports(th, golden_vectors=lambda r: corpus, impl_a=a, impl_b=b))).status

class T(unittest.TestCase):
    def test_1_baseline_corpus14_passes_all_18_defective_placements_the_new_cases_kill_all_18_with_attribution(self):
        c14, c20 = X5.corpus14(), corpus20(); self.assertEqual(TR.golden_vector_gate(c20, P56.impl_a, P56.impl_b), (PASS, [])); n_old = n_new = 0
        for name, case in KILL2.items():
            for t, a, b in placements(name):
                if TR.golden_vector_gate(c14, a, b)[0] == PASS: n_old += 1
                st, why = TR.golden_vector_gate(c20, a, b); self.assertEqual(st, FAIL, (name, t)); self.assertEqual(set(why), {w + ":" + case for w in ({"A": ["A_MISMATCH"], "B": ["B_MISMATCH"], "both": ["A_MISMATCH", "B_MISMATCH"]}[t])}, (name, t, why)); n_new += 1
        self.assertEqual((n_old, n_new), (18, 18))
    def test_2_each_defect_survives_without_its_case_and_the_original_21_are_still_killed(self):
        for name, case in KILL2.items():
            for t, a, b in placements(name): self.assertEqual(TR.golden_vector_gate([v for v in corpus20() if v["id"] != case], a, b)[0], PASS, (name, t))
        for name, case in X5.KILLER.items():
            for target in ("A", "B", "both"):
                ma = (lambda i, n=name: X5.mutate(n, P56.impl_a, i)) if target != "B" else P56.impl_a; mb = (lambda i, n=name: X5.mutate(n, P56.impl_b, i)) if target != "A" else P56.impl_b
                st, why = TR.golden_vector_gate(corpus20(), ma, mb); self.assertEqual(st, FAIL); self.assertTrue(any(w.endswith(":" + case) for w in why))
    def test_3_intake_and_row_route_certification_fail_for_every_placement_and_pass_for_the_clean_pair(self):
        c = corpus20(); self.assertEqual(intake(c, lambda i: P56.impl_a(i), lambda i: P56.impl_b(i)), PASS); self.assertEqual(row(c, lambda i: P56.impl_a(i), lambda i: P56.impl_b(i)), C56.VPASS)
        for name in KILL2:
            for t, a, b in placements(name):
                a2, b2 = (lambda i, a=a: a(i)), (lambda i, b=b: b(i)); self.assertEqual(intake(c, a2, b2), FAIL, (name, t))
                a3, b3 = (lambda i, a=a: a(i)), (lambda i, b=b: b(i)); self.assertEqual(row(c, a3, b3), C56.VFAIL, (name, t))
    def test_4_semantic_wrong_malformed_and_raising_evaluators_are_each_failed_with_the_case_named(self):
        c = corpus20(); wrong = lambda i: P56.impl_b(i)[::-1]; short = lambda i: b"\x00"; text = lambda i: "x"; boom = lambda i: 1 / 0
        for label, bad in (("wrong", wrong), ("short", short), ("text", text), ("raises", boom)):
            st, why = TR.golden_vector_gate(c, P56.impl_a, bad); self.assertEqual(st, FAIL, label); self.assertTrue(all(w.startswith("B_MISMATCH:") for w in why), label)
    def test_5_the_corpus_identity_and_diagnostics_do_not_depend_on_the_interpreter_int_digit_limit(self):
        old = sys.get_int_max_str_digits(); seen = set(); texts = set()
        try:
            for lim in (4300, 5000, 0, 640):
                sys.set_int_max_str_digits(lim); c = corpus20(); c[0]["id"] = 10 ** 4500; c14 = X5.corpus14(); c14[0]["id"] = 10 ** 4500
                seen.add(TR.golden_corpus_evidence(c14, P56.impl_a, P56.impl_b)["corpus_identity"])
                st, why = TR.golden_vector_gate(c, P56.impl_a, lambda i: bytes(8)); self.assertEqual(st, FAIL); texts.add(tuple(why))
        finally: sys.set_int_max_str_digits(old)
        self.assertEqual((len(seen), len(texts)), (1, 1)); self.assertTrue(next(iter(seen)).startswith("5dd51e6fd0"))                          # the value the Manager saw at 4300
        c = corpus20(); c[0]["id"] = 12345; self.assertTrue(TR.golden_corpus_evidence(c, P56.impl_a, P56.impl_b)["corpus_identity"])          # small ints keep the historical decimal form
        self.assertEqual(TR._typed_bytes(7), b"I7;"); self.assertEqual(TR._typed_bytes(10 ** 700)[:2], b"IX")
if __name__ == "__main__": unittest.main()
