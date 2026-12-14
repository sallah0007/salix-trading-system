"""R85 items 12-13 (SIM; CODER_AUTHORED_EXECUTION - NOT independent assurance; NO governed corpus is adopted): (a) assurance freezes the corpus ONCE and counts only SEMANTIC mismatch as a kill, (b) the supplied typed certification seam checks the implementation binding at EVERY invocation, (c) seven targeted VEC cases with INDEPENDENT LITERAL expected values kill all 21 Manager mutants (7 x A, B, both) that survived the old seven."""
import copy, math, struct, unittest
from fractions import Fraction
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_golden as G
from stage_a.tracker import typed_program_runtime as TR, typed_manifest_store as TM, typed_certification as TC
from stage_a.tracker.typed_program_runtime import PASS, FAIL, HELD
from . import test_r84_typed_assurance as T84, test_r56_typed_program_runtime as P56, test_r56_typed_certification as C56
from tests.trk_stage_a.test_r55_typed_manifest_port import store

MAXF = 1.7976931348623157e308; MINN = 2.2250738585072014e-308; MINSUB = 5e-324; TWO_M53 = 1.1102230246251565e-16
# INDEPENDENT LITERAL expectations (hex written out by hand, never computed by the code under test)
LIT = [("sub11", "signed_zero", ("SUBTRACT", 1.0, 1.0), ("OK", bytes.fromhex("0000000000000000"))),
       ("half", "boundary", ("DIVIDE_GUARDED", 1.0, 2.0), ("OK", bytes.fromhex("3fe0000000000000"))),
       ("subdiv", "subnormal", ("DIVIDE_GUARDED", MINSUB, MINSUB), ("OK", bytes.fromhex("3ff0000000000000"))),
       ("minnorm_half", "subnormal", ("MULTIPLY", MINN, 0.5), ("OK", bytes.fromhex("0008000000000000"))),
       ("tie_even", "boundary", ("ADD", 1.0, TWO_M53), ("OK", bytes.fromhex("3ff0000000000000"))),
       ("neg_underflow", "signed_zero", ("MULTIPLY", -MINSUB, 0.5), ("OK", bytes.fromhex("0000000000000000"))),
       ("max_plus_max", "overflow", ("ADD", MAXF, MAXF), ("REFUSE", "NON_FINITE_RESULT"))]
def corpus14(): return [copy.deepcopy(v) for v in P56.VEC] + [dict(id=i, category=c, inputs=inp, expect=e) for i, c, inp, e in LIT]
KILLER = {"add_for_sub": "sub11", "reverse_div": "half", "reject_subnormal_divisor": "subdiv", "flush_subnormal_product": "minnorm_half", "round_tie_up": "tie_even", "keep_negative_zero": "neg_underflow", "saturate_add": "max_plus_max"}

def _exact(op, a, b):
    return {"ADD": Fraction(a) + Fraction(b), "SUBTRACT": Fraction(a) - Fraction(b), "MULTIPLY": Fraction(a) * Fraction(b)}.get(op)
def mutate(name, base, inp):
    op, a, b = inp
    if name == "add_for_sub" and op == "SUBTRACT": return base(("ADD", a, b))
    if name == "reverse_div" and op == "DIVIDE_GUARDED" and b != 0 and a != 0: return base(("DIVIDE_GUARDED", b, a))
    if name == "reject_subnormal_divisor" and op == "DIVIDE_GUARDED" and 0 < abs(b) < MINN: raise Refusal("x", code="DOMAIN_DIV_ZERO")
    if name == "flush_subnormal_product" and op == "MULTIPLY":
        r = struct.unpack(">d", base(inp))[0]
        if 0 < abs(r) < MINN: return struct.pack(">d", 0.0)
    if name == "round_tie_up" and op == "ADD":
        ex = _exact(op, a, b)
        try: r = float(ex)
        except OverflowError: return base(inp)
        up = math.nextafter(r, math.inf) if (ex > 0 and math.isfinite(r)) else math.inf
        if math.isfinite(up) and Fraction(r) != ex and Fraction(r) + Fraction(up) == 2 * ex: return struct.pack(">d", up)      # an exact positive tie resolved UPWARD (the genuine rule is ties-to-even)
    if name == "keep_negative_zero" and op == "MULTIPLY":
        ex = _exact(op, a, b)
        if ex < 0 and float(ex) == 0.0: return struct.pack(">d", -0.0)
    if name == "saturate_add" and op == "ADD":
        try: return base(inp)
        except Refusal as e:
            if e.code == "NON_FINITE_RESULT": return struct.pack(">d", MAXF if a > 0 else -MAXF)
            raise
    return base(inp)

class Evidence(unittest.TestCase):
    def test_1_manager_probe_a_wrapper_that_edits_the_corpus_while_running_no_longer_turns_a_correct_mutant_into_a_kill(self):
        c = T84.corpus(); expected = TR.golden_corpus_evidence(c, T84.impl_a, T84.impl_b)["corpus_identity"]
        def wrapper(x):
            c[0]["expect"] = ("OK", b"11111111"); return T84.impl_a(x)                                   # edits the SUPPLIED corpus on every call
        r = G.assurance(c, wrapper, T84.impl_b, expected_identity=expected, mutants=(T84.impl_a,))       # the 'mutant' is the CORRECT evaluator
        self.assertFalse(r["assured"]); self.assertTrue(any(x.startswith("MUTANT_SURVIVED") for x in r["reasons"])); self.assertIn("CORPUS_MUTATED_DURING_ASSURANCE", r["reasons"])
        c2 = T84.corpus(); r2 = G.assurance(c2, T84.impl_a, T84.impl_b, expected_identity=expected, mutants=(T84.mut_sub, T84.mut_mul)); self.assertEqual((r2["assured"], r2["reasons"]), (True, ()))      # positive control: real mutants, untouched corpus
    def test_2_a_mutant_that_only_raises_malformed_or_indeterminate_is_held_not_killed(self):
        c = T84.corpus(); expected = TR.golden_corpus_evidence(c, T84.impl_a, T84.impl_b)["corpus_identity"]
        for name, bad in (("raises", lambda x: 1 / 0), ("returns str", lambda x: "x"), ("returns None", lambda x: None)):
            r = G.assurance(c, T84.impl_a, T84.impl_b, expected_identity=expected, mutants=(bad,)); self.assertFalse(r["assured"], name); self.assertTrue(any(x.startswith("MUTANT_ERRORED") for x in r["reasons"]), (name, r["reasons"]))
        partial = lambda x: (_ for _ in ()).throw(RuntimeError()) if x["a"] == 3.0 else T84.mut_sub(x)    # semantic mismatches AND an error: still held
        self.assertFalse(G.assurance(c, T84.impl_a, T84.impl_b, expected_identity=expected, mutants=(partial,))["assured"])
    def test_3_the_normal_pair_must_not_error_and_the_pair_is_bound(self):
        c = T84.corpus(); expected = TR.golden_corpus_evidence(c, T84.impl_a, T84.impl_b)["corpus_identity"]
        boom = lambda x: 1 / 0; self.assertFalse(G.assurance(c, boom, T84.impl_b, expected_identity=expected, mutants=(T84.mut_sub,))["assured"])
    def _bound_probe(self, restore_at=None):
        s, m, th = C56.fx(); calls = {"n": 0}; wrong = "0" * 64
        a = lambda i: C56.impl_a(i); b0 = lambda i: C56.impl_b(i)
        def a2(i):
            b.manifest_hash = wrong if restore_at is None or calls["n"] < restore_at else th; calls["n"] += 1; return C56.impl_a(i)
        def b(i): return C56.impl_b(i)
        a2.manifest_hash = th; b.manifest_hash = th
        return s, m, th, a2, b
    def test_4_a_manifest_binding_that_moves_during_the_gate_fails_on_intake_and_on_the_row_route(self):
        for restore_at in (None, 7):
            s, m, th, a2, b = self._bound_probe(restore_at)
            r = TC.certify_typed_manifest(th, m, C56.ports(th, impl_a=a2, impl_b=b)); chk = dict((c[0], (c[1], c[2])) for c in r.checks)["GOLDEN_VECTORS_TWO_IMPLEMENTATIONS_BIT_EXACT"]
            self.assertEqual(r.status, FAIL, restore_at); self.assertEqual(chk[0], FAIL); self.assertIn("IMPLEMENTATION_BINDING_CHANGED_DURING_CALLS", chk[1])
            s, m, th, a2, b = self._bound_probe(restore_at); row, mm, th2 = C56._row(s); bind = TM.TypedManifestBinding(s, {"ab" * 32: th2}.get)
            a3 = lambda i: C56.impl_a(i); b3 = lambda i: C56.impl_b(i); state = {"n": 0}
            def a4(i):
                b3.manifest_hash = "0" * 64 if restore_at is None or state["n"] < restore_at else th2; state["n"] += 1; return C56.impl_a(i)
            a4.manifest_hash = th2; b3.manifest_hash = th2
            res = C56._verify(row, th2, s, TC.typed_certification_port(bind, C56.ports(th2, impl_a=a4, impl_b=b3))); self.assertEqual(res.status, C56.VFAIL, restore_at)
    def test_5_stable_binding_is_the_positive_control_and_a_wrong_binding_at_the_start_still_fails(self):
        s, m, th = C56.fx(); self.assertEqual(TC.certify_typed_manifest(th, m, C56.ports(th)).status, PASS)
        a = lambda i: C56.impl_a(i); b = lambda i: C56.impl_b(i); a.manifest_hash = th; b.manifest_hash = "0" * 64
        self.assertEqual(TC.certify_typed_manifest(th, m, C56.ports(th, impl_a=a, impl_b=b)).status, FAIL)
    def test_6_the_old_seven_case_corpus_lets_every_manager_mutant_survive_in_A_B_and_both_the_new_cases_kill_all_21(self):
        old, new = P56.VEC, corpus14(); self.assertEqual(TR.golden_vector_gate(new, P56.impl_a, P56.impl_b), (PASS, []))                  # the genuine pair passes the 14-case corpus
        survived_old, killed_new = 0, 0
        for name in KILLER:
            for target in ("A", "B", "both"):
                ma = (lambda i, n=name: mutate(n, P56.impl_a, i)) if target in ("A", "both") else (lambda i: P56.impl_a(i))
                mb = (lambda i, n=name: mutate(n, P56.impl_b, i)) if target in ("B", "both") else (lambda i: P56.impl_b(i))
                if TR.golden_vector_gate(old, ma, mb)[0] == PASS: survived_old += 1
                st, why = TR.golden_vector_gate(new, ma, mb)
                if st == FAIL and any(w.endswith(":" + KILLER[name]) for w in why): killed_new += 1
        self.assertEqual((survived_old, killed_new), (21, 21))
    def test_7_removing_the_relevant_case_lets_that_mutant_survive_and_restoring_it_kills_it(self):
        for name, case in KILLER.items():
            ma = lambda i, n=name: mutate(n, P56.impl_a, i); mb = lambda i, n=name: mutate(n, P56.impl_b, i)
            without = [v for v in corpus14() if v["id"] != case]; self.assertEqual(TR.golden_vector_gate(without, ma, mb)[0], PASS, name)       # the mutant survives without ITS case
            self.assertEqual(TR.golden_vector_gate(corpus14(), ma, mb)[0], FAIL, name)                                                         # and is killed with it
    def test_8_the_literals_are_independent_of_the_code_under_test(self):
        for i, c, inp, e in LIT:
            if e[0] == "OK": self.assertEqual(len(e[1]), 8)
        self.assertEqual(struct.unpack(">d", bytes.fromhex("0008000000000000"))[0], MINN / 2); self.assertEqual(struct.unpack(">d", bytes.fromhex("3fe0000000000000"))[0], 0.5)
        self.assertEqual(struct.pack(">d", MINN).hex(), "0010000000000000"); self.assertEqual(struct.pack(">d", MINSUB).hex(), "0000000000000001")
if __name__ == "__main__": unittest.main()
