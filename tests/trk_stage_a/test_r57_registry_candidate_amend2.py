"""R57 amendment 2, item 6 (isolated Registry candidate ONLY): P9 validates basis vectors by the codec's own rules before comparing, and the pointer is frozen only through a CHECKED path that derives the build key and runs the whole available Trace B consistency check first. Consistency, never authority: every result still reports authority HELD; no new authority, nothing adopted."""
import dataclasses, unittest
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker.registry_candidate_synthetic import objects as O, checkers as K
from stage_a.tracker.registry_candidate_synthetic.wire import BasisVector, Basis
from stage_a.tracker.registry_candidate_synthetic.store import CandidateEvidenceStore, StoreError
from tests.trk_stage_a.r57_candidate_fixtures import *

ORIGINATING = b"ORIGINATING-EVIDENCE-PRESENT"         # the test-supplied originating evidence slot (presence only; B11 authority stays HELD)
def malformed():
    ok = Basis(b"J1", 1, 41, H("h41"))
    return {"head_hash None": BasisVector((dataclasses.replace(ok, head_hash=None),)), "seq True": BasisVector((dataclasses.replace(ok, seq=True),)), "epoch True": BasisVector((dataclasses.replace(ok, epoch=True),)),
            "reversed B2/B41": BasisVector((B2, B41)), "nine journals": BasisVector(tuple(Basis(b"J%d" % i, 1, 1, H("h%d" % i)) for i in range(1, 10))),
            "bytearray journal (unhashable)": BasisVector((dataclasses.replace(ok, journal_id=bytearray(b"J1")),)), "short hash": BasisVector((dataclasses.replace(ok, head_hash=b"x" * 31),)), "seq above uint64": BasisVector((dataclasses.replace(ok, seq=2 ** 64),))}

class P9Validation(unittest.TestCase):
    def test_every_malformed_vector_is_refused_with_a_typed_code_never_equal_and_never_a_throw(self):
        for name, v in malformed().items():
            with self.subTest(name=name):
                self.assertFalse(K.exact_heads_equal(v, v)); eq, why = K.exact_heads_compare(v, v); self.assertEqual((eq, why is not None and why.startswith("cur:")), (False, True), why)
                try: eq, why = K.exact_heads_compare(vec(B41), v)
                except Exception as e: self.fail("a malformed EXPECTED vector must be a typed refusal, not %s" % type(e).__name__)
                self.assertEqual((eq, why is not None and why.startswith("expected:")), (False, True), why)
    def test_codes_are_stable_and_distinct_for_the_distinct_defects(self):
        m = malformed(); got = {n: K.basis_vector_refusal(v) for n, v in m.items()}
        self.assertEqual(got["reversed B2/B41"], "MALFORMED:MALFORMED_ORDER"); self.assertEqual(got["nine journals"], "MALFORMED:MALFORMED_BOUND"); self.assertEqual(got["bytearray journal (unhashable)"], "MALFORMED_ENTRY_TYPE")
        self.assertEqual((K.basis_vector_refusal(None), K.basis_vector_refusal(vec()), K.basis_vector_refusal(5), K.basis_vector_refusal([B41, "J1"])), ("ABSENT", "EMPTY", "NOT_A_VECTOR", "FOREIGN_ENTRY"))
    def test_valid_controls_still_compare_exactly(self):
        self.assertEqual(K.exact_heads_compare(vec(B41), vec(B41)), (True, None)); self.assertEqual(K.exact_heads_compare(vec(B41, B2), vec(B41)), (True, None))      # surplus journals in cur stay ignored
        self.assertEqual(K.exact_heads_compare(vec(B50), vec(B41)), (False, None)); self.assertEqual(K.exact_heads_compare(vec(B41), vec(B50)), (False, None)); self.assertEqual(K.exact_heads_compare((B41,), [B41]), (True, None))

class CheckedFreeze(unittest.TestCase):
    def setUp(self):
        self.be = InMemoryObjectStore(); self.st = CandidateEvidenceStore(self.be); self.c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); self.oe = opev(self.c)
    def put(self, c, oe): self.st.put_s2_evidence(c["obd"], c["evo"].encode()); self.st.put_operation_evidence(oe.encode()); return oe.evidence_digest
    def refused(self, f):
        with self.assertRaises(StoreError) as x: f()
        return x.exception.code
    def pointers(self): return [k for k in self.be.list_prefix("") if "attempt-evidence" in k]
    def test_valid_chain_freezes_under_the_derived_key_and_the_retry_is_idempotent_and_verifies(self):
        d = self.put(self.c, self.oe); self.assertEqual(self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), d, ORIGINATING), (d, True)); self.assertEqual(self.st.read_attempt_pointer("BLD-1"), d)
        self.assertEqual(self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), d, ORIGINATING), (d, False)); self.assertTrue(K.trace_b(**b_inputs(self.c, frozen_pointer_value=self.st.read_attempt_pointer("BLD-1"))).ok)
    def test_empty_canonical_query_and_foreign_package_write_no_pointer_though_the_old_primitive_would(self):
        empty = dataclasses.replace(self.c["evo"], canonical_content_request_bytes=b""); st = CandidateEvidenceStore(InMemoryObjectStore()); st.put_s2_evidence(self.c["obd"], empty.encode()); st.put_operation_evidence(self.oe.encode())
        self.assertEqual(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=empty.encode())).code, "QUERY_BYTES_ABSENT")
        self.assertEqual(self.refused(lambda: st.freeze_attempt_pointer_after_checks(BINDING.encode(), self.oe.evidence_digest, ORIGINATING)), "FREEZE_CHECK_FAILED:QUERY_BYTES_ABSENT"); self.assertIsNone(st.read_attempt_pointer("BLD-1"))
        foreign = opev(self.c, package_hash=H("foreign")); d = self.put(self.c, foreign)
        self.assertEqual(self.refused(lambda: self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), d, ORIGINATING)), "FREEZE_CHECK_FAILED:PACKAGE_HASH_MISMATCH"); self.assertIsNone(self.st.read_attempt_pointer("BLD-1"))
        self.assertEqual(self.st.freeze_attempt_pointer_checked("BLD-1", d), (d, True))          # characterization: the LOW-LEVEL primitive freezes the contradiction; it is not a full freeze
    def test_another_build_key_is_not_selectable_and_a_foreign_binding_cannot_freeze_this_evidence(self):
        d = self.put(self.c, self.oe); other = dataclasses.replace(BINDING, build_id=b"BLD-OTHER")
        self.assertEqual(self.refused(lambda: self.st.freeze_attempt_pointer_after_checks(other.encode(), d, ORIGINATING)), "FREEZE_CHECK_FAILED:OPERATION_BINDING_MISMATCH")
        self.assertIsNone(self.st.read_attempt_pointer("BLD-OTHER")); self.assertIsNone(self.st.read_attempt_pointer("BLD-1")); self.assertEqual(self.pointers(), [])
        self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), d, ORIGINATING); self.assertIsNone(self.st.read_attempt_pointer("BLD-OTHER")); self.assertEqual(len(self.pointers()), 1)
    def test_missing_or_held_inputs_and_unrepresentable_build_ids_write_nothing(self):
        d = self.oe.evidence_digest; self.assertEqual(self.refused(lambda: self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), d, ORIGINATING)), "MISSING")                  # no evidence object
        d = self.put(self.c, self.oe); self.assertTrue(self.refused(lambda: self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), d, None)).startswith("FREEZE_CHECK_FAILED:"))      # originating evidence absent = HOLD, not pass
        bad = dataclasses.replace(BINDING, build_id="BLD/1".encode()); self.assertEqual(self.refused(lambda: self.st.freeze_attempt_pointer_after_checks(bad.encode(), d, ORIGINATING)), "UNREPRESENTABLE_BUILD_ID")
        self.assertEqual(self.refused(lambda: self.st.freeze_attempt_pointer_after_checks(bytearray(BINDING.encode()), d, ORIGINATING)), "MALFORMED_KEY"); self.assertEqual(self.pointers(), [])
    def test_orphan_s2_crash_and_retry_with_a_changed_challenge_is_held_and_the_exact_retry_freezes(self):
        c2 = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, challenge=b"E" * 16); oe2 = opev(c2); self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); self.st.put_operation_evidence(self.oe.encode()); self.st.put_operation_evidence(oe2.encode())
        self.assertEqual(self.refused(lambda: self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), oe2.evidence_digest, ORIGINATING)).split(":")[0], "FREEZE_CHECK_FAILED"); self.assertEqual(self.pointers(), [])
        self.assertEqual(self.st.freeze_attempt_pointer_after_checks(BINDING.encode(), self.oe.evidence_digest, ORIGINATING), (self.oe.evidence_digest, True))
    def test_the_check_runs_before_the_pointer_for_every_trace_b_contradiction(self):
        for name, over in (("result digest", dict(s2_result_digest=H("x"))), ("delivery digest", dict(s2_delivery_digest=H("y")))):
            with self.subTest(name=name):
                st = CandidateEvidenceStore(InMemoryObjectStore()); oe = opev(self.c, **over); st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); st.put_operation_evidence(oe.encode())
                self.assertTrue(self.refused(lambda: st.freeze_attempt_pointer_after_checks(BINDING.encode(), oe.evidence_digest, ORIGINATING)).startswith(("FREEZE_CHECK_FAILED:", "S2_EVIDENCE")), name); self.assertIsNone(st.read_attempt_pointer("BLD-1"))

class P9Containers(unittest.TestCase):
    """Manager review of bea10d9: the P9 path snapshots each side ONCE and compares that same snapshot; an iterator was consumed by validation and then compared as empty (all(empty) -> True)."""
    a = Basis(b"J", 1, 10, H("a")); b = Basis(b"J", 1, 20, H("b"))
    def test_distinct_generators_are_a_typed_refusal_never_equal(self):
        eq, why = K.exact_heads_compare((x for x in [self.a]), (x for x in [self.b])); self.assertEqual((eq, why), (False, "cur:NOT_A_VECTOR"))
        self.assertFalse(K.exact_heads_equal((x for x in [self.a]), (x for x in [self.a])))                      # even two identical streams are not compared, so not claimed equal
        g = (x for x in [self.a]); self.assertEqual(K.exact_heads_compare(g, g), (False, "cur:NOT_A_VECTOR")); self.assertEqual(list(g), [self.a])      # the iterator was not consumed by the refusal
        self.assertEqual(K.exact_heads_compare([self.a], (x for x in [self.a])), (False, "expected:NOT_A_VECTOR")); self.assertEqual(K.exact_heads_compare(iter([self.a]), [self.a])[1], "cur:NOT_A_VECTOR")
    def test_valid_list_tuple_and_basisvector_controls_compare_exactly(self):
        for mk in (lambda *e: list(e), lambda *e: tuple(e), lambda *e: BasisVector(tuple(e)), lambda *e: BasisVector(list(e))):
            self.assertEqual(K.exact_heads_compare(mk(self.a), mk(self.a)), (True, None)); self.assertEqual(K.exact_heads_compare(mk(self.a), mk(self.b)), (False, None))
        self.assertEqual(K.exact_heads_compare([self.a], BasisVector((self.a,))), (True, None))
    def test_invalid_entries_containers_never_raise_and_are_typed(self):
        for name, v in (("None entries", BasisVector(None)), ("int entries", BasisVector(5)), ("iterator entries", BasisVector(iter([self.a]))), ("set", {self.a}), ("dict", {self.a: 1}), ("str", "J1"), ("int", 5), ("bytes", b"x"), ("list subclass", type("L", (list,), {})([self.a]))):
            with self.subTest(name=name):
                self.assertEqual(K.basis_vector_refusal(v), "NOT_A_VECTOR"); self.assertEqual(K.exact_heads_compare(v, [self.a]), (False, "cur:NOT_A_VECTOR")); self.assertEqual(K.exact_heads_compare([self.a], v), (False, "expected:NOT_A_VECTOR")); self.assertFalse(K.exact_heads_equal(v, v))
        self.assertEqual((K.basis_vector_refusal(None), K.basis_vector_refusal([]), K.basis_vector_refusal(()), K.basis_vector_refusal(BasisVector(()))), ("ABSENT", "EMPTY", "EMPTY", "EMPTY"))
    def test_the_snapshot_is_what_is_compared_a_list_mutated_afterwards_changes_nothing_already_decided(self):
        c = Basis(b"K", 1, 5, H("c")); cur = [self.a]; before = K.exact_heads_compare(cur, [self.a]); cur.append(c); self.assertEqual(before, (True, None)); self.assertEqual(K.exact_heads_compare(cur, [self.a]), (True, None))      # a new call takes a new snapshot; surplus journals in cur are ignored by the pairwise rule
        self.assertEqual(K.exact_heads_compare(cur, [c, self.a])[1], "expected:MALFORMED:MALFORMED_ORDER")                 # an unsorted expected vector is the codec's refusal, not a comparison

if __name__ == "__main__": unittest.main()
