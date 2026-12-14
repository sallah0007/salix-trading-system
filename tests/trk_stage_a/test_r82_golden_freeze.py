"""R82 item 11: the golden corpus is frozen ONCE before any callback; verdict and identity describe the same content; the identity is a deterministic TYPE-TAGGED digest. Reproduces the Manager's R81 sequence (PASS a, PASS b, FAIL b: verdict over a frozen copy, identity over the later-mutated caller corpus) as the LEGACY function kept below, and closes it. Certificate bytes are untouched (R81 test_9 still holds). NO class adoption, NO assurance."""
import copy, unittest
from stage_a.tracker import typed_program_runtime as P
from stage_a.storage.byte_primitives import domain_hash
from tests.trk_stage_a.test_r56_typed_program_runtime import VEC, impl_a, impl_b

def legacy(vectors, a, b):
    """the R81 body's order of operations: gate (which copies internally) THEN identity from a second copy of the (possibly mutated) caller corpus"""
    status, why = P.golden_vector_gate(vectors, a, b); vs = P._vector_copy(vectors)
    return status, domain_hash("TRK/GOLDEN_CORPUS", repr([(v["id"], v["category"], v["inputs"], v["expect"]) for v in vs]).encode())

class T(unittest.TestCase):
    def mutating(self, vs):
        def mutate(x): vs[0]["expect"] = ("OK", b"wrong"); return impl_a(x)
        return mutate
    def test_1_the_r81_sequence_is_reproduced_on_the_legacy_order_and_closed_on_the_current_function(self):
        for fn, consistent in ((legacy, False), (lambda v, a, b: (lambda e: (e["gate_status"], e["corpus_identity"]))(P.golden_corpus_evidence(v, a, b)), True)):
            vs = copy.deepcopy(VEC); r0 = fn(vs, impl_a, impl_b); r1 = fn(vs, self.mutating(vs), impl_b); r2 = fn(vs, impl_a, impl_b)
            self.assertEqual((r0[0], r1[0], r2[0]), ("PASS", "PASS", "FAIL"))
            if consistent: self.assertNotEqual(r0[1], r2[1]); self.assertEqual(r1[1], r0[1])                          # the run that saw the original corpus carries the ORIGINAL identity; the later run carries the mutated one
            else: self.assertEqual(r1[1], r2[1])                                                                         # legacy: a PASS verdict wearing the identity of the MUTATED corpus (the reported mismatch)
    def test_2_verdict_and_identity_are_a_function_of_the_same_frozen_content(self):
        vs = copy.deepcopy(VEC); e1 = P.golden_corpus_evidence(vs, self.mutating(vs), impl_b)
        fresh = P.golden_corpus_evidence(copy.deepcopy(VEC), impl_a, impl_b); self.assertEqual((e1["gate_status"], e1["corpus_identity"], e1["vector_count"], e1["distinct_input_expect_pairs"]), (fresh["gate_status"], fresh["corpus_identity"], fresh["vector_count"], fresh["distinct_input_expect_pairs"]))
        mutated = P.golden_corpus_evidence(vs, impl_a, impl_b); self.assertEqual((mutated["gate_status"], mutated["gate_reasons"][0].split(":")[0]), ("FAIL", "A_MISMATCH"))
        self.assertEqual(mutated["corpus_identity"], P.golden_corpus_evidence(copy.deepcopy(vs), impl_a, impl_b)["corpus_identity"])
    def test_3_identity_is_type_tagged_order_sensitive_and_alias_free(self):
        base = P.golden_corpus_evidence(copy.deepcopy(VEC), impl_a, impl_b)["corpus_identity"]; ident = lambda v: P.golden_corpus_evidence(v, impl_a, impl_b)["corpus_identity"]
        self.assertNotEqual(ident(list(reversed(copy.deepcopy(VEC)))), base)                                           # supplied order is part of the identity
        self.assertEqual(ident(tuple(copy.deepcopy(VEC))), base)                                                       # a tuple of the same vectors is the same corpus (container kind of the OUTER sequence is not content)
        enc = P._typed_bytes; self.assertEqual(len({enc(1), enc(1.0), enc(True), enc("1"), enc(b"1"), enc([1]), enc((1,)), enc({1: 1})}), 8)       # no repr collisions
        self.assertEqual(enc({"a": 1, "b": 2}), enc({"b": 2, "a": 1})); self.assertEqual(base, P.golden_corpus_evidence(copy.deepcopy(VEC), impl_a, impl_b)["corpus_identity"])
        d1, d2 = copy.deepcopy(VEC), copy.deepcopy(VEC); d1[0]["inputs"] = {"a": 1, "b": 2}; d2[0]["inputs"] = {"b": 2, "a": 1}; self.assertEqual(ident(d1), ident(d2)); self.assertTrue(ident(d1))      # equal data in a different dict insertion order is the SAME corpus (repr is not)
        shared = copy.deepcopy(VEC); shared[1]["inputs"] = shared[0]["inputs"]; self.assertNotEqual(ident(shared), base)
    def test_4_exceptions_and_unfreezable_data_never_produce_a_false_pass_or_a_bad_identity(self):
        def boom(x): raise RuntimeError("boom")
        e = P.golden_corpus_evidence(copy.deepcopy(VEC), boom, impl_b); self.assertEqual(e["gate_status"], "FAIL"); self.assertTrue(e["corpus_identity"])                  # a raising implementation FAILS; the identity still names the frozen corpus
        bad = copy.deepcopy(VEC); bad[0]["inputs"] = object(); e = P.golden_corpus_evidence(bad, impl_a, impl_b); self.assertEqual((e["gate_status"], e["corpus_identity"], e["vector_count"]), ("FAIL", None, 0))
        self.assertEqual(P.golden_corpus_evidence(None, impl_a, impl_b)["gate_status"], "HELD"); self.assertEqual(P.golden_corpus_evidence(copy.deepcopy(VEC), impl_a, impl_a)["gate_status"], "HELD")
    def test_5_the_governed_gate_output_and_certificate_default_are_unchanged(self):
        self.assertEqual(P.golden_vector_gate(copy.deepcopy(VEC), impl_a, impl_b), ("PASS", [])); import dataclasses as dc
        from stage_a.tracker.typed_certification import TypedCertification as C
        self.assertFalse({f.name: f.default for f in dc.fields(C)}["qualified"])
