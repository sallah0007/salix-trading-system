"""R97 item 7 (SIM; CODER_AUTHORED_EXECUTION; UNQUALIFIED; the governed cert_hash, the supplied-only PASS and the 24+8+6 corpus are NOT changed; no typed grammar is added; D4/Parent assurance stays the Manager's).
The Manager reproduced that a COMMON injected sqrt error (the same nextafter bump in the composer evaluator AND the verifier reference) was accepted because both modules called math.sqrt. R97 gives the verifier its own integer-only
reference (stage_a/tracker/verification/independent_sqrt.py: no math function, no composer import). Controls: (1) the reference vs a TEST-OWNED Decimal oracle over the Manager's 4104 vectors and the Manager's pinned digest; (2) producer and verifier vs the
oracle's expected bytes; (3) the common injection through the real pipeline is no longer accepted, and restoring the shared dependency (the removal control) is accepted again, so the control can fail; (4) one test-owned expected-byte control per remaining scalar
(NEGATE, ABS, MIN, MAX): a common signed-zero error leaves producer == verifier (agreement passes) and only the expected bytes catch it. LIMIT (named): attribute targets / opaque closures are not chased."""
import decimal, hashlib, math, random, struct, unittest
from stage_a.composer.expression import evaluator as EV
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker.verification import independent_traversal as IT
from stage_a.tracker.verification.independent_sqrt import sqrt_binary64
from stage_a.tracker.verification.independent_encoding import enc_bytes, parse
from .fixtures import Rig, package
from .test_r11_arithmetic import man

F = lambda b: struct.unpack(">d", struct.pack(">Q", b))[0]
B = lambda x: struct.pack(">d", x)
def vectors():
    r = random.Random(721612)
    return [0.0, -0.0, 2.0 ** -1074, 2.0 ** -1022, 1.0, 2.0, 4.0, 1.7976931348623157e308] + [F(r.randrange(0x7ff0000000000000)) for _ in range(4096)]
def oracle_sqrt(x):      # TEST-OWNED, a different method: 120-digit decimal square root, then the correctly rounded float() of that decimal; zero -> +0
    return 0.0 if x == 0 else float(decimal.Context(prec=120).sqrt(decimal.Decimal(x)))
PIN = "42467d94c16859d556cecd99b42190e601eb6555ae2f64be5dfd92a12009a5cb"      # the Manager's pinned digest of concatenated (input, expected) pairs
SQ = lambda: man([{"id": "a", "op": "input", "name": "close"}, {"id": "b", "op": "abs", "args": ["a"]}, {"id": "s", "op": "sqrt", "args": ["b"]}], ["abs", "input", "sqrt"], ["ARITH_BINARY64", "ELEMENTARY_BINARY64", "INPUT_SERIES"], "s")

class Proxy:      # a module-level `math` stand-in that delegates everything and overrides sqrt (the Manager's injection shape)
    def __init__(self, sqrt): self._s = sqrt
    def __getattr__(self, n): return self._s if n == "sqrt" else getattr(math, n)
def bump(x): return math.nextafter(math.sqrt(x), math.inf) if x > 0 else math.sqrt(x)
class Inject:
    def __init__(self, *mods, sqrt=bump): self.mods = mods; self.sqrt = sqrt
    def __enter__(self):
        self.saved = [(m, m.math) for m in self.mods]
        for m in self.mods: m.math = Proxy(self.sqrt)
    def __exit__(self, *a):
        for m, o in self.saved: m.math = o

def both(mf, series):
    M = Manifest.from_dict(mf); p = parse(enc_bytes(M.data))
    return EV.evaluate(M, series), IT.reference_evaluate(p, series)

class Reference(unittest.TestCase):
    def test_1_the_reference_equals_the_test_owned_oracle_and_the_pinned_digest_on_all_4104_vectors(self):
        xs = vectors(); self.assertEqual(len(xs), 4104); h = hashlib.sha256()
        for x in xs:
            got = sqrt_binary64(x); self.assertEqual(B(got), B(oracle_sqrt(x)), x.hex())
            if x != 0: self.assertEqual(B(got), B(math.sqrt(x)))      # the clean library agrees too; zero is canonicalised to +0
            h.update(B(x) + B(got))
        self.assertEqual(h.hexdigest(), PIN)
    def test_2_domain_inputs_are_refused_not_computed(self):
        for x in (-1.0, -2.0 ** -1074, float("nan"), float("inf"), float("-inf")):
            with self.assertRaises(ValueError): sqrt_binary64(x)
        self.assertEqual(B(sqrt_binary64(-0.0)), B(0.0))
        with self.assertRaises(TypeError): sqrt_binary64(4)
    def test_3_producer_and_verifier_equal_the_oracle_bytes_through_the_manifest_including_the_lazy_branch(self):
        xs = [x for x in vectors()[:300]] + [-1.0, -2.0 ** -1074]
        p, r = both(SQ(), {"close": xs}); want = [B(oracle_sqrt(abs(x))) for x in xs]
        self.assertEqual([B(v) for v in p], want); self.assertEqual([B(v) for v in r], want)
    def test_4_reference_negative_and_non_finite_refusals_match_the_producer_categories(self):
        M = Manifest.from_dict(man([{"id": "a", "op": "input", "name": "close"}, {"id": "s", "op": "sqrt", "args": ["a"]}], ["input", "sqrt"], ["ELEMENTARY_BINARY64", "INPUT_SERIES"], "s")); pr = parse(enc_bytes(M.data))
        for x in (-1.0, -2.0 ** -1074):
            with self.assertRaises(Exception) as e1: EV.evaluate(M, {"close": [x]})
            with self.assertRaises(IT.RefEvalError) as e2: IT.reference_evaluate(pr, {"close": [x]})
            self.assertEqual(e1.exception.code, "DOMAIN_SQRT_NEGATIVE"); self.assertEqual(str(e2.exception), "DOMAIN_FAILURE")

class CommonInjection(unittest.TestCase):
    def common_with_shared(self):
        rig = Rig(); pkg = package(SQ(), request_id="R97-s", attempt_id="A97-s", order_id="O97-s"); rig.issue(pkg)
        with Inject(EV, IT): return rig.pipe.run(pkg)
    xs = [x for x in vectors()[8:60] if x > 0][:20] + [2.0, 4.0, 3.0]
    def test_5_one_sided_and_common_injection_diverge_the_verifier_from_the_producer_and_the_oracle(self):
        mf = SQ(); want = [B(oracle_sqrt(x)) for x in self.xs]
        with Inject(EV): p, r = both(mf, {"close": self.xs})
        self.assertNotEqual([B(v) for v in p], want); self.assertEqual([B(v) for v in r], want)      # one-sided: the verifier reference stays correct
        with Inject(EV, IT): p, r = both(mf, {"close": self.xs})
        self.assertNotEqual([B(v) for v in p], want); self.assertEqual([B(v) for v in r], want)      # COMMON injection: the reference no longer depends on math.sqrt, so it still equals the oracle
        self.assertNotEqual([B(v) for v in p], [B(v) for v in r])      # producer and verifier now DISAGREE, which is what a verifier must see
    def test_6_removal_control_restoring_the_shared_dependency_makes_the_common_error_agree_again(self):
        mf = SQ(); want = [B(oracle_sqrt(x)) for x in self.xs]; saved = IT._sqrt_ref
        try:
            with Inject(EV, IT) as _:
                IT._sqrt_ref = lambda x: Proxy(bump).sqrt(x)      # the PRE-R97 shape: the verifier reference calls the same (injected) sqrt
                p, r = both(mf, {"close": self.xs})
            self.assertEqual([B(v) for v in p], [B(v) for v in r]); self.assertNotEqual([B(v) for v in r], want)      # agreement passes while BOTH are wrong: why an expected-byte control stays required
        finally: IT._sqrt_ref = saved
        self.assertEqual([B(v) for v in both(mf, {"close": self.xs})[1]], want)      # restored
    def test_7_the_real_pipeline_does_not_accept_a_common_injection_and_accepts_the_clean_run(self):
        def run(inj):
            rig = Rig(); pkg = package(SQ(), request_id="R97-%d" % inj, attempt_id="A97-%d" % inj, order_id="O97-%d" % inj); rig.issue(pkg)
            if inj == 0: return rig.pipe.run(pkg)
            with Inject(EV, IT) if inj == 2 else Inject(EV): return rig.pipe.run(pkg)
        clean = run(0); one = run(1); both_ = run(2)
        self.assertTrue(clean.accepted_ok, getattr(clean, "stage", None)); self.assertFalse(one.accepted_ok); self.assertFalse(both_.accepted_ok, "a common sqrt error must no longer be accepted")
        saved = IT._sqrt_ref
        try:      # removal control: give the verifier the shared dependency back (the pre-R97 shape) and the common error is accepted again, as the Manager reproduced
            IT._sqrt_ref = lambda x: Proxy(bump).sqrt(x); self.assertTrue(self.common_with_shared().accepted_ok)
        finally: IT._sqrt_ref = saved

class Scalars(unittest.TestCase):
    """one separate test-owned expected-byte control per remaining scalar. A COMMON error is injected into BOTH modules: producer == verifier (agreement passes) while only the test-owned expected bytes fail."""
    NAMES = ("close", "open")
    def manifest(self, op, n):
        ids = ["a", "b"][:n]; nodes = [{"id": i, "op": "input", "name": nm} for i, nm in zip(ids, self.NAMES)] + [{"id": "o", "op": op, "args": ids}]
        mf = man(nodes, sorted(["input", op]), ["ARITH_BINARY64", "INPUT_SERIES"], "o"); mf["inputs"] = list(self.NAMES[:n]); return mf
    def pair(self, mf, series): return both(mf, {self.NAMES[i]: s for i, s in enumerate(series)})
    def control(self, op, series, expect, inject):
        mf = self.manifest(op, len(series)); want = [B(e) for e in expect]
        p, r = self.pair(mf, series); self.assertEqual([B(v) for v in p], want, (op, "producer")); self.assertEqual([B(v) for v in r], want, (op, "verifier"))
        with inject(): p, r = self.pair(mf, series)
        self.assertEqual([B(v) for v in p], [B(v) for v in r], (op, "agreement is preserved under the common error")); self.assertNotEqual([B(v) for v in p], want, (op, "the expected bytes catch it"))
        p, r = self.pair(mf, series); self.assertEqual([B(v) for v in p], want); self.assertEqual([B(v) for v in r], want)      # restored
    class NoZero:      # signed zero is not canonicalised in either module
        def __enter__(self): self.o = (EV.canon, IT._z); EV.canon = lambda x: x; IT._z = lambda x: x
        def __exit__(self, *a): EV.canon, IT._z = self.o
    class AbsIdentity:      # abs does nothing in either module (the composer's builtin abs and the verifier's math.fabs)
        def __enter__(self): self.o = IT.math; EV.abs = lambda x: x; IT.math = type("M", (), {"__getattr__": lambda s, n: getattr(math, n) if n != "fabs" else (lambda x: x)})()
        def __exit__(self, *a): del EV.abs; IT.math = self.o
    def test_8_negate(self): self.control("neg", [[0.0, 2.5, -3.0, 2.0 ** -1074]], [0.0, -2.5, 3.0, -2.0 ** -1074], self.NoZero)
    def test_9_abs(self): self.control("abs", [[-0.0, -3.0, 2.0 ** -1074, -1.0]], [0.0, 3.0, 2.0 ** -1074, 1.0], self.AbsIdentity)
    def test_10_min_total(self): self.control("min", [[-0.0, 1.0, -2.0, 5.0], [0.0, 2.0, -2.0, -5.0]], [0.0, 1.0, -2.0, -5.0], self.NoZero)
    def test_11_max_total(self): self.control("max", [[-0.0, 1.0, -2.0, 5.0], [0.0, 2.0, -2.0, -5.0]], [0.0, 2.0, -2.0, 5.0], self.NoZero)

if __name__ == "__main__": unittest.main()
