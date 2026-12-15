"""R96 item 10 (SIM; CODER_AUTHORED_EXECUTION; supplied synthetic controls from the Manager; UNQUALIFIED; the governed certificate and the frozen corpus24 + CONTROLS8 are NOT changed; no vector is promoted; no production defect is inferred; D4 and Parent assurance stay reserved).
Six NEW controls sit in a SEPARATE list (`CONTROLS6`) next to the 32. Each has its own mutant placed in A, in B and in both (18 placements). The old 32 MISS all 18; the 38 catch all 18 naming the case; removing only that case loses detection. The expectations are checked by an INTEGER-RATIO ties-to-even reference written here (no float(Fraction), no float arithmetic), which is CODER-authored and is NOT an independent oracle: the Manager's own reference is the independent one. The same mutants are then driven through the owning routes: the gate, the typed certification (mapped intake via the Rig pipeline) and verify_row_step."""
import copy, math, struct, unittest
from fractions import Fraction
from stage_a.tracker import typed_program_runtime as TR, typed_certification as TC, typed_manifest_store as TM
from stage_a.tracker.typed_program_runtime import PASS, FAIL, HELD
from stage_a.tracker.verification.verification_result import PASS as VPASS, FAIL as VFAIL
from . import test_r91_arithmetic as A91, test_r56_typed_program_runtime as P56, test_r56_typed_certification as T56, test_schema_annex as SA
from .fixtures import Rig, package
from stage_a.errors import Refusal
H = lambda x: bytes.fromhex(x)
N, U, M = 2.0 ** -1022, 2.0 ** -1074, 1.7976931348623157e308
CONTROLS6 = [dict(id="c6_add_tie_1_2", category="boundary", inputs=("ADD", 1.0 + 2.0 ** -52, 2.0 ** -53), expect=("OK", H("3ff0000000000002"))),
             dict(id="c6_mul_neg_overflow", category="overflow", inputs=("MULTIPLY", -M, 2.0), expect=("REFUSE", "NON_FINITE_RESULT")),
             dict(id="c6_sub_tiny_diff", category="subnormal", inputs=("SUBTRACT", N + U, N), expect=("OK", H("0000000000000001"))),
             dict(id="c6_div_pos_zero", category="domain_failure", inputs=("DIVIDE_GUARDED", 1.0, 0.0), expect=("REFUSE", "DOMAIN_DIV_ZERO")),
             dict(id="c6_div_neg_subnormal", category="subnormal", inputs=("DIVIDE_GUARDED", -N, 2.0), expect=("OK", H("8008000000000000"))),
             dict(id="c6_mul_neg_left", category="boundary", inputs=("MULTIPLY", -2.0, 3.0), expect=("OK", H("c018000000000000")))]
def full38(): return A91.full() + CONTROLS6

# ---- an INTEGER-RATIO ties-to-even binary64 reference (no float arithmetic and no float(Fraction)) ----------------------------------------------------
def _exact(op, a, b):
    fa, fb = Fraction(a), Fraction(b)
    if op == "ADD": return fa + fb
    if op == "SUBTRACT": return fa - fb
    if op == "MULTIPLY": return fa * fb
    return fa / fb
def ref_bits(inp):
    op, a, b = inp
    if not (math.isfinite(a) and math.isfinite(b)): return ("REFUSE", "NON_FINITE_INPUT")
    if op == "DIVIDE_GUARDED" and b == 0: return ("REFUSE", "DOMAIN_DIV_ZERO")
    q = _exact(op, a, b)
    if q == 0: return ("OK", bytes(8))      # the evaluator canonicalises zero to +0
    sign, q = (1 if q < 0 else 0), abs(q)
    e = q.numerator.bit_length() - q.denominator.bit_length()
    while Fraction(2) ** e > q: e -= 1
    while Fraction(2) ** (e + 1) <= q: e += 1
    e = max(e, -1022); quantum = Fraction(2) ** (e - 52); m = q / quantum; n = m.numerator // m.denominator; rem = m - n
    if rem > Fraction(1, 2) or (rem == Fraction(1, 2) and n % 2 == 1): n += 1
    if n == 0: return ("OK", bytes(8))
    if n == 1 << 53: n, e = 1 << 52, e + 1
    if e > 1023: return ("REFUSE", "NON_FINITE_RESULT")
    exp, frac = (0, n) if n < (1 << 52) else (e + 1023, n - (1 << 52))
    return ("OK", ((sign << 63) | (exp << 52) | frac).to_bytes(8, "big"))

# ---- six mutants (each fires only in its own narrow region) ----------------------------------------------------------------------------------------
def _pk(x): return struct.pack(">d", x)
def mutate6(name, base, inp):
    op, a, b = inp
    ok = math.isfinite(a) and math.isfinite(b)
    if name == "trunc_half_step_1_2" and op == "ADD" and ok:      # truncation only for a tie whose exact sum lies in [1,2)
        q = _exact(op, a, b)
        if 1 <= abs(q) < 2:
            r = float(q)      # mutant code may use float(); the REFERENCE above does not
            if Fraction(r) != q:
                lo = r if abs(Fraction(r)) < abs(q) else math.nextafter(r, 0.0); hi = math.nextafter(lo, math.inf if q > 0 else -math.inf)
                if q - Fraction(lo) == Fraction(hi) - q if q > 0 else Fraction(lo) - q == q - Fraction(hi): return _pk(lo)
    if name == "saturate_negative_overflow" and op == "MULTIPLY" and ok:
        q = _exact(op, a, b)
        if q < 0 and float(Fraction(M)) < abs(q) and (abs(q) - Fraction(M)) >= Fraction(2) ** 970: return _pk(-M)
    if name == "flush_tiny_difference" and op == "SUBTRACT" and ok:
        q = _exact(op, a, b)
        if q != 0 and abs(q) < Fraction(N) and abs(Fraction(a)) <= 2 * Fraction(N): return bytes(8)
    if name == "zero_on_positive_zero_denominator" and op == "DIVIDE_GUARDED" and ok and b == 0 and math.copysign(1.0, b) > 0: return bytes(8)
    if name == "zero_on_negative_subnormal_quotient" and op == "DIVIDE_GUARDED" and ok and b != 0:
        q = _exact(op, a, b)
        if q < 0 and abs(q) < Fraction(N): return bytes(8)
    if name == "abs_left_on_finite_negative_product" and op == "MULTIPLY" and ok and a < 0 and b != 0 and math.isfinite(a * b): return base((op, abs(a), b))
    return base(inp)
KILL6 = {"trunc_half_step_1_2": "c6_add_tie_1_2", "saturate_negative_overflow": "c6_mul_neg_overflow", "flush_tiny_difference": "c6_sub_tiny_diff", "zero_on_positive_zero_denominator": "c6_div_pos_zero",
         "zero_on_negative_subnormal_quotient": "c6_div_neg_subnormal", "abs_left_on_finite_negative_product": "c6_mul_neg_left"}
def placements6(name):
    for target in ("A", "B", "both"):
        yield target, ((lambda i, n=name: mutate6(n, P56.impl_a, i)) if target in ("A", "both") else P56.impl_a), ((lambda i, n=name: mutate6(n, P56.impl_b, i)) if target in ("B", "both") else P56.impl_b)
def ids(why): return sorted({w.split(":")[-1] for w in why})

class Reference(unittest.TestCase):
    def test_1_the_integer_ratio_reference_agrees_with_both_clean_implementations_on_all_38_and_with_the_supplied_literals(self):
        for v in full38():
            want = ref_bits(v["inputs"]); self.assertEqual(want, v["expect"], v["id"])
            for impl in (P56.impl_a, P56.impl_b):
                try: got = ("OK", impl(v["inputs"]))
                except Refusal as r: got = ("REFUSE", r.code)
                self.assertEqual(got, v["expect"], (v["id"], impl.__name__))
        self.assertEqual(TR.golden_vector_gate(full38(), P56.impl_a, P56.impl_b), (PASS, []))
        self.assertEqual(len(full38()), 38)
    def test_2_the_reference_itself_can_fail_it_is_not_a_copy_of_float_rounding(self):
        # a deliberately broken reference (truncation instead of ties-to-even) disagrees with the supplied literal, so test_1 is able to fail
        def broken(inp):
            op, a, b = inp; q = _exact(op, a, b); r = float(q)
            return ("OK", _pk(r if abs(Fraction(r)) <= abs(q) else math.nextafter(r, 0.0)))
        self.assertNotEqual(broken(CONTROLS6[0]["inputs"]), CONTROLS6[0]["expect"])
        # the hand-derived literal: 1+2^-52+2^-53 is the exact midpoint of 0x3ff0000000000001 (odd) and 0x3ff0000000000002 (even)
        self.assertEqual(Fraction(1) + Fraction(1, 2 ** 52) + Fraction(1, 2 ** 53) - (Fraction(1) + Fraction(1, 2 ** 52)), Fraction(1, 2 ** 53))
class Mutants(unittest.TestCase):
    def test_3_the_old_32_miss_all_18_the_38_catch_all_18_naming_their_case_and_removing_the_case_loses_detection(self):
        n = 0
        for name, case in KILL6.items():
            for t, a, b in placements6(name):
                self.assertEqual(TR.golden_vector_gate(A91.full(), a, b)[0], PASS, (name, t, "old 32 must MISS this"))
                st, why = TR.golden_vector_gate(full38(), a, b); self.assertEqual(st, FAIL, (name, t)); self.assertEqual(ids(why), [case], (name, t, why))
                self.assertEqual(TR.golden_vector_gate([v for v in full38() if v["id"] != case], a, b)[0], PASS, (name, t, "own case removed"))
                n += 1
        self.assertEqual(n, 18)
    def test_4_each_mutant_is_fired_only_by_its_own_control_so_the_six_are_not_redundant(self):
        for name, case in KILL6.items():
            fired = [v["id"] for v in full38() if self.call(lambda i, n=name: mutate6(n, P56.impl_a, i), v) != self.clean(v)]
            self.assertEqual(fired, [case], (name, fired))
    def call(self, f, v):
        try: return f(v["inputs"])
        except Refusal as r: return ("RAISED", r.code)
    def clean(self, v): return self.call(P56.impl_a, v)
    def test_5_the_run_binding_distinguishes_the_runs_and_binds_the_executed_results(self):
        clean = TR.golden_corpus_evidence(full38(), P56.impl_a, P56.impl_b)
        self.assertEqual(clean["gate_status"], PASS); self.assertIsNotNone(clean["executed_results"]); self.assertEqual(clean["evidence_version"], "golden-evidence-2")
        for name in KILL6:
            t, a, b = next(x for x in placements6(name) if x[0] == "A"); ev = TR.golden_corpus_evidence(full38(), a, b)
            self.assertEqual(ev["corpus_identity"], clean["corpus_identity"]); self.assertNotEqual(ev["run_binding"], clean["run_binding"], name); self.assertNotEqual(ev["executed_results"], clean["executed_results"], name)

# ---- the owning routes ----------------------------------------------------------------------------------------------------------------------------
def _bound_a(f, th):
    g = lambda i, f=f: f(i); g.manifest_hash = th; return g      # two DISTINCT code objects (the gate holds equal code objects as not distinct)
def _bound_b(f, th):
    def g(i, f=f): return f(i)
    g.manifest_hash = th; return g
class Routes(unittest.TestCase):
    def cert(self, th, m, vecs, a, b): return T56.status(th, m, golden_vectors=lambda _: copy.deepcopy(vecs), impl_a=_bound_a(a, th), impl_b=_bound_b(b, th))
    def test_6_typed_certification_fails_every_placement_with_the_38_and_passes_the_clean_pair_and_the_old_32_misses_them(self):
        s, m, th = T56.fx()
        self.assertEqual(self.cert(th, m, full38(), P56.impl_a, P56.impl_b).status, PASS)
        for name, case in KILL6.items():
            for t, a, b in placements6(name):
                r = self.cert(th, m, full38(), a, b); self.assertEqual(r.status, FAIL, (name, t)); self.assertTrue(any(case in c[2] for c in r.checks), (name, t))
                self.assertEqual(self.cert(th, m, A91.full(), a, b).status, PASS, (name, t, "the 32 misses it"))
    def test_7_the_row_route_is_failed_by_each_mutant_and_passes_when_restored(self):
        s = T56.store(); row, m, th = T56._row(s); b = TM.TypedManifestBinding(s, {"ab" * 32: th}.get)
        def port(a, bb): return TC.typed_certification_port(b, T56.ports(th, golden_vectors=lambda _: copy.deepcopy(full38()), impl_a=_bound_a(a, th), impl_b=_bound_b(bb, th)))
        self.assertEqual(T56._verify(row, th, s, port(P56.impl_a, P56.impl_b)).status, VPASS)
        for name in KILL6:
            for t, a, bb in placements6(name): self.assertEqual(T56._verify(row, th, s, port(a, bb)).status, VFAIL, (name, t))
        self.assertEqual(T56._verify(row, th, s, port(P56.impl_a, P56.impl_b)).status, VPASS)      # restoration
    def mapped(self, st, pkg, a, b):
        wa, wb = _bound_a(a, None), _bound_b(b, None); port, th = T56._mapped(st, pkg, golden_vectors=lambda _: copy.deepcopy(full38()), impl_a=wa, impl_b=wb); wa.manifest_hash = wb.manifest_hash = th; return port
    def test_8_the_owning_pipeline_refuses_each_mutant_at_CERTIFICATION_before_any_materialization_and_accepts_the_clean_pair(self):
        st = __import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore(); holder = {}; rig = Rig(store=st, typed_certification=lambda ex: holder["port"](ex)); n = [0]
        def nxt():
            n[0] += 1; p = package(request_id="R96-%d" % n[0], attempt_id="A96-%d" % n[0], order_id="O96-%d" % n[0]); rig.issue(p); return p
        refused = 0
        for name in KILL6:
            for t, a, bb in placements6(name):
                pkg = nxt(); holder["port"] = self.mapped(st, pkg, a, bb)
                out = rig.pipe.run(pkg); self.assertEqual((out.accepted_ok, out.stage, out.materialization), (False, "CERTIFICATION", None), (name, t)); self.assertEqual(out.typed_certification.status, FAIL); refused += 1
        self.assertEqual(refused, 18)
        pkg = nxt(); holder["port"] = self.mapped(st, pkg, P56.impl_a, P56.impl_b); out = rig.pipe.run(pkg)
        self.assertTrue(out.accepted_ok); self.assertEqual(out.typed_certification.status, PASS)
if __name__ == "__main__": unittest.main()
