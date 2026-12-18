"""R96 item 9 (SIM; CODER_AUTHORED_EXECUTION; UNQUALIFIED; the governed certificate bytes (`cert_hash` f3b46cbe...) and corpus24 are NOT changed; D4/Parent independent assurance and the independent oracle stay with the Manager). (1) The governed `cert_hash` covers the manifest hash, status and check TEXT only, so five-label populations with different vectors share it; this is characterised, not changed. (2) SEPARATE versioned candidate evidence (`golden-evidence-2`: corpus identity, expected bits, both implementation fingerprints, the EXECUTED results) distinguishes them. (3) The implementation fingerprint covers co_names, locals, flags, nested code and referenced module-level Python functions, so a same-name redefinition with another callee no longer collides. NOT covered (stated): builtins/C functions, attribute targets, opaque closure objects, global data, the interpreter. A fingerprint identifies what was RUN; it never proves independent authorship."""
import copy, types, unittest
from stage_a.tracker import typed_program_runtime as TR
from stage_a.tracker.typed_program_runtime import PASS, FAIL, HELD
from . import test_r56_typed_certification as T
GOLD = "f3b46cbeea8f628b3b252bddbc7ec9faca83fda1bcd64b9ea0ba63215034e782"
def fn(src, name, ns=None):
    ns = {} if ns is None else ns; exec(src, ns); return ns[name]
CLEAN = "def clean(x):\n    return x\ndef other(x):\n    return x + 0\n"
class Cert(unittest.TestCase):
    def pop(self, x):
        vs = T.vectors()
        for v in vs: v.update(inputs={"n": x}, expect=("OK", T._va(x)))
        return vs
    def test_1_the_governed_cert_hash_is_identical_for_different_five_label_populations_and_the_gate_is_still_strict(self):
        s, m, th = T.fx(); hs = []
        for x in (0, 1):
            vs = self.pop(x); r = T.status(th, m, golden_vectors=lambda _, vs=vs: vs); hs.append((r.status, r.qualified, r.cert_hash))
        base = T.status(th, m); self.assertEqual(hs, [(PASS, False, GOLD)] * 2); self.assertEqual(base.cert_hash, GOLD)      # characterised: cert_hash does not bind the vectors
        short = [v for v in T.vectors() if v["category"] != "domain_failure"]; self.assertEqual(T.status(th, m, golden_vectors=lambda _: short).status, HELD)
        bad = self.pop(0); bad[-1]["expect"] = ("OK", b"A" + b"\xff" * 8); self.assertEqual(T.status(th, m, golden_vectors=lambda _: bad).status, FAIL)
    def test_2_the_separate_evidence_binds_what_the_certificate_does_not(self):
        a, b = T.impl_a, T.impl_b; e0 = TR.golden_corpus_evidence(self.pop(0), a, b); e1 = TR.golden_corpus_evidence(self.pop(1), a, b); e0b = TR.golden_corpus_evidence(self.pop(0), a, b)
        self.assertEqual((e0["gate_status"], e1["gate_status"]), (PASS, PASS)); self.assertNotEqual(e0["corpus_identity"], e1["corpus_identity"]); self.assertNotEqual(e0["run_binding"], e1["run_binding"]); self.assertNotEqual(e0["executed_results"], e1["executed_results"])
        self.assertEqual(e0["run_binding"], e0b["run_binding"])      # deterministic
        wrong = self.pop(0); wrong[0]["expect"] = ("OK", b"A" + b"\x01" * 8); ew = TR.golden_corpus_evidence(wrong, a, b); self.assertEqual(ew["gate_status"], FAIL); self.assertNotEqual(ew["run_binding"], e0["run_binding"])
class Fingerprint(unittest.TestCase):
    def test_3_same_name_functions_with_identical_opcodes_but_another_callee_no_longer_collide(self):
        ns1, ns2 = {}, {}; exec(CLEAN, ns1); exec(CLEAN, ns2)
        f1 = fn("def first(x):\n    return clean(x)\n", "first", ns1); f2 = fn("def first(x):\n    return other(x)\n", "first", ns2)
        self.assertEqual(f1.__code__.co_code, f2.__code__.co_code); self.assertEqual(f1.__qualname__, f2.__qualname__); self.assertNotEqual(f1.__code__.co_names, f2.__code__.co_names)
        self.assertNotEqual(TR._impl_fingerprint(f1), TR._impl_fingerprint(f2))
    def test_4_same_names_with_the_callee_BODY_redefined_also_differ_and_restoration_restores(self):
        ns = {}; exec(CLEAN, ns); f = fn("def first(x):\n    return clean(x)\n", "first", ns); before = TR._impl_fingerprint(f)
        exec("def clean(x):\n    return x * 2\n", ns); self.assertNotEqual(TR._impl_fingerprint(f), before)
        exec("def clean(x):\n    return x\n", ns); self.assertEqual(TR._impl_fingerprint(f), before)
    def test_5_the_fingerprint_is_stable_for_equal_code_and_a_nested_code_object_is_hashed_by_content(self):
        a = fn("def f(x):\n    return (lambda y: y + 1)(x)\n", "f"); b = fn("def f(x):\n    return (lambda y: y + 1)(x)\n", "f"); c = fn("def f(x):\n    return (lambda y: y + 2)(x)\n", "f")
        self.assertEqual(TR._impl_fingerprint(a), TR._impl_fingerprint(b)); self.assertNotEqual(TR._impl_fingerprint(a), TR._impl_fingerprint(c))
    def test_6_stated_limit_an_attribute_target_is_not_covered_so_independence_is_never_inferred(self):
        m1, m2 = types.SimpleNamespace(), types.SimpleNamespace(); m1.g = lambda x: x; m2.g = lambda x: x + 1
        f1 = fn("def f(x):\n    return m.g(x)\n", "f", {"m": m1}); f2 = fn("def f(x):\n    return m.g(x)\n", "f", {"m": m2})
        self.assertEqual(TR._impl_fingerprint(f1), TR._impl_fingerprint(f2))      # documented LIMIT: both fingerprints are equal although behaviour differs; hence the evidence also binds the EXECUTED results
        e1 = TR.golden_corpus_evidence(self.vs(), f1, T.impl_b); e2 = TR.golden_corpus_evidence(self.vs(), f2, T.impl_b); self.assertNotEqual(e1["run_binding"], e2["run_binding"])
    def vs(self): return [dict(id="v%d" % i, category=c, inputs={"n": 0}, expect=("OK", T._va(0))) for i, c in enumerate(TR.CATEGORIES)]
if __name__ == "__main__": unittest.main()
