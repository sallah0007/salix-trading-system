"""R88 item 11 (SIM; CODER_AUTHORED_EXECUTION; supplied-only, UNQUALIFIED; no substitution for the Manager's review; D4/Parent independent assurance stays with the Manager). Four supplied literal cases are added to the corpus20 (`test_r86_calc_controls.corpus24`): DIVIDE_GUARDED(2^-1022,2) bits 0008000000000000; DIVIDE_GUARDED(-2^-1074,2) positive zero; SUBTRACT(maxfinite,-maxfinite) NON_FINITE_RESULT; SUBTRACT(1,+inf) NON_FINITE_INPUT. Four defects x A/B/both = 12 variants: flushed divide subnormal, preserved negative underflow zero, saturated overflow, unchecked non-finite subtraction. Each passes corpus20, fails corpus24 with the case named, passes again with its own case removed; the clean pair passes. Distinct category labels, a repeated trivial input or identical certificate hashes across populations are NOT independence."""
import math, struct, unittest
from stage_a.tracker import typed_program_runtime as TR
from stage_a.tracker.typed_program_runtime import PASS, FAIL
from . import test_r56_typed_program_runtime as P56, test_r86_calc_controls as C
MAXF = C.MAXF
def mutate(name, base, inp):
    op, a, b = inp
    if name == "flush_div_subnormal" and op == "DIVIDE_GUARDED" and b != 0:
        r = base(inp); v = struct.unpack(">d", r)[0] if isinstance(r, bytes) else None
        if v is not None and v != 0 and abs(v) < 2.2250738585072014e-308: return struct.pack(">d", 0.0)
    if name == "keep_negative_underflow_zero" and op == "DIVIDE_GUARDED" and b != 0 and a < 0 and b > 0 and struct.unpack(">d", base(inp))[0] == 0: return struct.pack(">d", -0.0)
    if name == "saturate_overflow" and op == "SUBTRACT" and math.isfinite(a) and math.isfinite(b) and not math.isfinite(a - b): return struct.pack(">d", math.copysign(MAXF, a - b))
    if name == "unchecked_nonfinite_sub" and op == "SUBTRACT" and (math.isinf(a) or math.isinf(b)): return struct.pack(">d", a - b)
    return base(inp)
KILL = {"flush_div_subnormal": "div_min_normal_half", "keep_negative_underflow_zero": "div_neg_min_sub_half", "saturate_overflow": "sub_max_minus_neg_max", "unchecked_nonfinite_sub": "sub_one_minus_inf"}
def placements(name):
    for target in ("A", "B", "both"):
        yield target, (lambda i, n=name: mutate(n, P56.impl_a, i)) if target in ("A", "both") else P56.impl_a, (lambda i, n=name: mutate(n, P56.impl_b, i)) if target in ("B", "both") else P56.impl_b
class T(unittest.TestCase):
    def test_1_clean_pair_passes_corpus24_and_the_prior_vectors_are_preserved(self):
        c = C.corpus24(); self.assertEqual(len(c), len(C.corpus20()) + 4); self.assertEqual(TR.golden_vector_gate(c, P56.impl_a, P56.impl_b), (PASS, []))
        self.assertEqual([v["id"] for v in c[:len(C.corpus20())]], [v["id"] for v in C.corpus20()])
    def test_2_twelve_variants_pass_corpus20_fail_corpus24_with_the_case_named_and_pass_without_it(self):
        n = 0
        for name, case in KILL.items():
            for t, a, b in placements(name):
                self.assertEqual(TR.golden_vector_gate(C.corpus20(), a, b)[0], PASS, (name, t))                                   # the baseline corpus20 misses it
                st, why = TR.golden_vector_gate(C.corpus24(), a, b); self.assertEqual(st, FAIL, (name, t)); self.assertTrue(any(w.endswith(":" + case) for w in why), (name, t, why))
                self.assertEqual(TR.golden_vector_gate([v for v in C.corpus24() if v["id"] != case], a, b)[0], PASS, (name, t, "own case removed")); n += 1
        self.assertEqual(n, 12)
    def test_3_the_supplied_literals_are_exact(self):
        got = {v["id"]: v for v in C.corpus24()}
        self.assertEqual(got["div_min_normal_half"]["expect"], ("OK", bytes.fromhex("0008000000000000"))); self.assertEqual(got["div_neg_min_sub_half"]["expect"], ("OK", bytes(8)))
        self.assertEqual(got["sub_max_minus_neg_max"]["expect"], ("REFUSE", "NON_FINITE_RESULT")); self.assertEqual(got["sub_one_minus_inf"]["expect"], ("REFUSE", "NON_FINITE_INPUT"))
        self.assertEqual(struct.pack(">d", 2.0 ** -1022 / 2.0).hex(), "0008000000000000")                                       # independent arithmetic
    def test_4_a_second_trivial_input_or_a_renamed_category_adds_no_independence(self):
        c = C.corpus24(); dup = c + [dict(c[-1], id="dup_label", category="other_category")]
        for name, case in KILL.items():
            for t, a, b in placements(name): self.assertEqual(TR.golden_vector_gate([v for v in dup if v["id"] != case and v["inputs"] != next(x for x in c if x["id"] == case)["inputs"]], a, b)[0], PASS)      # same input under another id/category: still the same single evidence once removed
if __name__ == "__main__": unittest.main()
