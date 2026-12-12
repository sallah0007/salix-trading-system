"""R57 engineering item 5: isolated Batch 1 repairs (candidate/synthetic ONLY: consistency, never authority; every result still reports authority HELD). Each test names the defect it closes and was run against the pre-repair code."""
import dataclasses, unittest
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker.registry_candidate_synthetic import objects as O, checkers as K
from stage_a.tracker.registry_candidate_synthetic.wire import BasisVector, Basis
from stage_a.tracker.registry_candidate_synthetic.store import CandidateEvidenceStore, StoreError
from tests.trk_stage_a.r57_candidate_fixtures import *

def held_names(r): return [h[0] for h in r.held]
def A(c, **o): return K.trace_a(**a_inputs(c, **o))
def Bq(c, **o): return K.trace_b(**b_inputs(c, **o))
def Cq(c, **o): return K.trace_c(**c_inputs(c, **o))

class PackageBinding(unittest.TestCase):
    def test_a_frozen_pointer_rebuilt_over_a_foreign_package_is_not_this_operations_evidence_in_B_and_C(self):
        c = fixture(); ok = opev(c); self.assertTrue(K.trace_b(**b_inputs(c)).ok)                                          # control: the binding's own package
        foreign = opev(c, package_hash=H("foreign")); self.assertNotEqual(foreign.evidence_digest, ok.evidence_digest)
        r = K.trace_b(**b_inputs(c, operation_evidence_bytes=foreign.encode(), frozen_pointer_value=foreign.evidence_digest)); self.assertEqual((r.consistency, r.code), ("FAIL", "PACKAGE_HASH_MISMATCH"))
        r = K.trace_c(**c_inputs(c, operation_evidence_bytes=foreign.encode(), frozen_pointer_value=foreign.evidence_digest)); self.assertEqual((r.consistency, r.code), ("FAIL", "C4_TRACE_B:PACKAGE_HASH_MISMATCH"))

class FoundRefs(unittest.TestCase):
    REF1 = dataclasses.replace(CQ, selector_kind=1, selector=(b"ENTRY-REF-1",))
    def test_a_chain_that_returns_to_a_ref_is_refused_on_every_trace(self):
        loop = O.Found(b"ENTRY-REF-1", b"ACTIVE_NAME", ((b"ENTRY-REF-1", b"ACTIVE_NAME"), (b"ENTRY-REF-2", b"RETIRED"), (b"ENTRY-REF-1", b"ACTIVE_NAME")), SH1)
        c = build_chain(loop, slot(B41), VIS_FULL, FOUND_DERIVED, self.REF1)
        for r in (A(c), Bq(c), Cq(c)): self.assertEqual(r.consistency, "FAIL"); self.assertTrue(r.code.endswith("FOUND_CHAIN_REPEATS_REF"), r.code)
    def test_a_foreign_by_ref_query_is_not_answered_by_an_empty_chain_found_for_another_ref(self):
        q = dataclasses.replace(CQ, selector_kind=1, selector=(b"ENTRY-REF-9",)); c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, q)
        for r in (A(c), Bq(c), Cq(c)): self.assertEqual(r.consistency, "FAIL"); self.assertTrue(r.code.endswith("FOUND_NOT_THE_REQUESTED_REF"), r.code)
    def test_controls_the_requested_ref_or_a_chain_containing_it_still_passes_with_a_named_hold(self):
        for v, q in ((FOUND, self.REF1), (FOUND_CHAIN, dataclasses.replace(CQ, selector_kind=1, selector=(b"ENTRY-REF-2",)))):
            c = build_chain(v, slot(B41), VIS_FULL, FOUND_DERIVED, q)
            for r in (A(c), Bq(c), Cq(c)): self.assertTrue(r.ok, r.code); self.assertEqual(r.authority, "HELD"); self.assertIn("by_ref_chain_direction_and_by_identity_match_semantics", held_names(r))

class CompanionDerived(unittest.TestCase):
    def test_a_regenerated_companion_with_a_changed_terminal_flag_cannot_read_as_bound(self):
        base = fixture(); flipped = build_chain(FOUND, slot(B41), VIS_FULL, O.Derived(1, 1, DERPOL))                            # same state, same policy, terminal_by_source 2 -> 1
        self.assertNotEqual(base["comp"], flipped["comp"])
        for c in (base, flipped):
            r = Bq(c); self.assertTrue(r.ok); self.assertIn("companion_derived_block_not_independently_bound", held_names(r))   # consistency passes, but never as a bound derivation
            self.assertIn("companion_derived_block_not_independently_bound", held_names(Cq(c)))
        r = Bq(build_chain(ABSENT, slot(B41, B2), VIS_FULL, None, Q_ABSENT)); self.assertNotIn("companion_derived_block_not_independently_bound", held_names(r))        # nothing to hold where no derived block exists

class ReadClassAndMode(unittest.TestCase):
    AT = dataclasses.replace(CQ, basis_at=vec(Basis(b"J1", 1, 20, H("h20"))))
    def test_an_AT_query_delivered_as_class_1_fails_in_A_and_now_also_in_B_and_C(self):
        c = build_chain(FOUND, slot(Basis(b"J1", 1, 22, H("h22"))), VIS_FULL, FOUND_DERIVED, self.AT)                           # cut 20, delivered at 22, class 1
        self.assertEqual(A(c).code, "A6_READ_CLASS_OR_MODE")
        self.assertEqual((Bq(c).consistency, Bq(c).code), ("FAIL", "B5_CURRENT_READ_CLASS_WITH_AT_QUERY")); self.assertEqual(Cq(c).code, "C4_TRACE_B:B5_CURRENT_READ_CLASS_WITH_AT_QUERY")
    def test_class_3_on_an_original_is_refused_and_class_2_is_a_named_hold_with_no_freshness_claim(self):
        self.assertEqual(Bq(build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, read_class=3)).code, "B5_ORIGINAL_READ_CLASS_IS_REPLAY")
        r = Bq(build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, self.AT, read_class=2)); self.assertTrue(r.ok); self.assertIn("read_class_2_semantics_not_specified_no_freshness_claimed", held_names(r))
    def test_control_a_current_query_class_1_is_unchanged(self):
        self.assertTrue(Bq(fixture()).ok); self.assertNotIn("read_class_2_semantics_not_specified_no_freshness_claimed", held_names(Bq(fixture())))

class TypedInputs(unittest.TestCase):
    def test_an_out_of_profile_own_query_is_a_labelled_fail_not_an_exception(self):
        c = fixture(); bad = dataclasses.replace(CQ, selector_kind=55, selector=(b"REF",))
        r = A(c, own_query=bad); self.assertEqual((r.consistency, r.code), ("FAIL", "MALFORMED:MALFORMED_TAG")); self.assertEqual(r.authority, "HELD")
        self.assertEqual(A(c, own_query="not a query").code, "MALFORMED:MALFORMED_TYPE:own_query")
    def test_equal_bytearrays_are_not_equal_bytes_on_A_B_and_C(self):
        c = fixture()
        for k, v in (("own_request_id", b"R7"), ("own_challenge", CHAL), ("own_reader_digest", READER)): self.assertEqual(A(c, **{k: bytearray(v)}).code, "MALFORMED:MALFORMED_TYPE:" + k, k)
        oe = opev(c)
        for k, v in (("expected_operation_binding_digest", BINDING.digest), ("frozen_pointer_value", oe.evidence_digest)): self.assertEqual(Bq(c, **{k: bytearray(v)}).code, "MALFORMED:MALFORMED_TYPE:" + k, k)
        self.assertEqual(Cq(c, frozen_pointer_value=bytearray(oe.evidence_digest)).code, "MALFORMED:MALFORMED_TYPE:frozen_pointer_value")
        for k, v in (("supplied_crd", c["query"].digest), ("replay_request_id", b"R9"), ("replay_challenge", b"D" * 16), ("replay_reader_digest", H("reader2"))): self.assertEqual(Cq(c, **{k: bytearray(v)}).code, "MALFORMED:MALFORMED_TYPE:" + k, k)
        self.assertTrue(A(c).ok and Bq(c).ok and Cq(c).ok)                                                                         # control: exact bytes
    def test_r0_with_none_digests_never_returns_a_record(self):
        self.assertEqual(K.r0((None, None, "record"), None, None, True), ("MALFORMED_DIGEST", None))
        ob, ev = H("ob"), H("ev")
        self.assertEqual(K.r0((ob, ev, "R"), bytearray(ob), ev, True), ("MALFORMED_DIGEST", None)); self.assertEqual(K.r0((bytearray(ob), ev, "R"), ob, ev, True), ("MALFORMED_COMMITTED_RECORD", None))
        self.assertEqual(K.r0(["x", "y", "z"], ob, ev, True), ("MALFORMED_COMMITTED_RECORD", None)); self.assertEqual(K.r0((ob, ev), ob, ev, True), ("MALFORMED_COMMITTED_RECORD", None))
        self.assertEqual(K.r0((ob, ev, "R"), ob, ev, True), ("RECORDED_RESULT", "R")); self.assertEqual(K.r0(None, ob, ev, True), ("NOT_RECORDED", None))

class P9AndPredicates(unittest.TestCase):
    def test_missing_empty_and_duplicate_vectors_are_never_equal(self):
        dup_last_matches = BasisVector((dataclasses.replace(B41, head_hash=H("conflicting")), B41))                              # two J1 entries; the LAST one equals the expected one
        for cur, exp in ((None, None), (BasisVector(()), BasisVector(())), (vec(B41), None), (None, vec(B41)), (dup_last_matches, vec(B41)), (vec(B41), dup_last_matches), (BasisVector((B41, B41)), vec(B41))):
            self.assertFalse(K.exact_heads_equal(cur, exp), (cur, exp))
        self.assertFalse(K.exact_heads_equal([B41, "J1"], vec(B41))); self.assertTrue(K.exact_heads_equal(vec(B41, B2), vec(B41)))             # a foreign entry type is not a Basis; surplus journals in cur stay ignored (pairwise rule)
    def test_the_predicate_diagnostics_are_labelled_as_the_spec_table_and_P2_P3_P4_are_separate(self):
        self.assertEqual(K.P_NAMES, ("P1_ORIGINATING_EVIDENCE", "P2_GRANT_GENERATION", "P3_CONFIG_GENERATION", "P4_RESERVATION_GENERATION", "P5_ORDER_LIVE", "P6_CLAIM_BOUND_ATTEMPT_ADMITTED", "P7_NO_REVIEW_PENDING", "P8_FROZEN_POINTER_AND_UNCOMMITTED", "P9_HEADS_EXACT"))
        self.assertEqual(set(K.P_OF_KEY.values()), set(K.P_NAMES)); self.assertEqual(K.P_OF_KEY["frozen_pointer_matches"], K.P_OF_KEY["operation_uncommitted"])            # P8 is one table row with two conditions
        good = {k: True for k in K.P_OF_KEY}
        for k in ("grant_generation_ok", "config_generation_ok", "reservation_generation_ok"):
            ok, failed = K.p1_p9(dict(good, **{k: False})); self.assertFalse(ok); self.assertEqual([K.P_OF_KEY[x] for x in failed], [K.P_OF_KEY[k]]); self.assertEqual(failed, [k])
        self.assertEqual(K.p1_p9("not a dict")[0], False)

class OrphanS2(unittest.TestCase):
    def setUp(self):
        self.be = InMemoryObjectStore(); self.st = CandidateEvidenceStore(self.be)
        self.c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); self.oe = opev(self.c)
        self.c2 = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, challenge=b"E" * 16); self.oe2 = opev(self.c2)                # the retry: a changed challenge, so a different envelope and delivery digest
    def code(self, f):
        with self.assertRaises(StoreError) as c: f()
        return c.exception.code
    def orphan_then_retry(self):
        self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()); self.st.put_operation_evidence(self.oe.encode()); self.st.put_operation_evidence(self.oe2.encode())   # the S2 of attempt 1 is an orphan: no pointer yet
    def test_a_changed_challenge_retry_is_a_safe_hold_with_no_overwrite_and_no_pointer(self):
        self.orphan_then_retry(); self.assertNotEqual(self.c["sdd"], self.c2["sdd"]); first = self.st.get_s2_evidence(self.c["obd"])
        self.assertEqual(self.code(lambda: self.st.put_s2_evidence(self.c["obd"], self.c2["evo"].encode())), "CONFLICT_DIFFERENT_CONTENT")        # the S2 is not overwritten
        self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer_checked("BLD-1", self.oe2.evidence_digest)), "S2_EVIDENCE_NOT_THE_FROZEN_INPUT_HELD")
        self.assertIsNone(self.st.read_attempt_pointer("BLD-1")); self.assertEqual(self.st.get_s2_evidence(self.c["obd"]), first)
    def test_the_exact_retry_freezes_and_verifies(self):
        self.orphan_then_retry(); self.assertEqual(self.st.put_s2_evidence(self.c["obd"], self.c["evo"].encode()), "IDEMPOTENT")
        w, created = self.st.freeze_attempt_pointer_checked("BLD-1", self.oe.evidence_digest); self.assertTrue(created); self.assertEqual(w, self.oe.evidence_digest)
        self.assertTrue(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=self.st.get_s2_evidence(self.c["obd"]), operation_evidence_bytes=self.st.get_operation_evidence(w.hex()), frozen_pointer_value=w)).ok)
        self.assertEqual(self.st.freeze_attempt_pointer_checked("BLD-1", self.oe.evidence_digest), (self.oe.evidence_digest, False))          # idempotent exact retry
    def test_a_missing_s2_or_missing_evidence_object_holds_before_any_pointer(self):
        self.st.put_operation_evidence(self.oe.encode()); self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer_checked("BLD-1", self.oe.evidence_digest)), "MISSING"); self.assertIsNone(self.st.read_attempt_pointer("BLD-1"))
        self.assertEqual(self.code(lambda: self.st.freeze_attempt_pointer_checked("BLD-2", self.oe2.evidence_digest)), "MISSING"); self.assertIsNone(self.st.read_attempt_pointer("BLD-2"))

class TwoOperationsSameEnvelope(unittest.TestCase):
    def test_V04_rebuilt_S2s_for_two_operations_share_the_delivery_and_a_changed_envelope_is_separate(self):
        st = CandidateEvidenceStore(InMemoryObjectStore()); b2 = dataclasses.replace(BINDING, operation_id=b"OP-2", request_id=b"REQ-2", build_id=b"BLD-2")
        c1 = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); c2 = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, binding=b2)                         # BOTH S2s rebuilt for their own operation
        self.assertEqual(c1["sdd"], c2["sdd"]); self.assertEqual(c1["env"], c2["env"]); self.assertNotEqual(c1["obd"], c2["obd"]); self.assertNotEqual(c1["evo"].encode(), c2["evo"].encode())      # same envelope, different operation: delivery preserved, S2 evidence is not
        self.assertEqual(c2["evo"].operation_binding_digest, b2.digest); self.assertEqual(O.Companion.decode(c2["comp"]).operation_binding_digest, b2.digest)
        self.assertEqual((st.put_s2_evidence(c1["obd"], c1["evo"].encode()), st.put_s2_evidence(c2["obd"], c2["evo"].encode())), ("CREATED", "CREATED"))
        for c, b in ((c1, BINDING), (c2, b2)):
            oe = opev(c, package_hash=b.package_hash); r = K.trace_b(**b_inputs(c, binding_bytes=b.encode(), expected_operation_binding_digest=b.digest, operation_evidence_bytes=oe.encode(), frozen_pointer_value=oe.evidence_digest)); self.assertTrue(r.ok, r.code)
        self.assertEqual(K.trace_b(**b_inputs(c1, s2_evidence_bytes=c2["evo"].encode())).code, "OPERATION_BINDING_MISMATCH")                              # operation 2's S2 is not operation 1's evidence
        c3 = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, binding=b2, challenge=b"E" * 16)                                                        # a CHANGED envelope for operation 2
        self.assertNotEqual(c3["sdd"], c2["sdd"]); self.assertEqual(st.put_s2_evidence.__self__.__class__, CandidateEvidenceStore)
        with self.assertRaises(StoreError) as e: st.put_s2_evidence(c3["obd"], c3["evo"].encode())
        self.assertEqual(e.exception.code, "CONFLICT_DIFFERENT_CONTENT")                                                                                  # handled separately: first writer wins, no overwrite

class ScannerPrefix(unittest.TestCase):
    def test_a_sibling_directory_named_like_the_package_is_not_skipped(self):
        import os, tempfile
        from tests.trk_stage_a.r57_candidate_scan import find_references
        with tempfile.TemporaryDirectory() as d:
            for rel, txt in (("stage_a/tracker/pkg/x.py", "import pkg\n"), ("stage_a/tracker/pkg_extra/y.py", "import pkg\n"), ("stage_a/tracker/pkgother.py", "import pkg\n")):
                os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True); open(os.path.join(d, rel), "w").write(txt)
            self.assertEqual(find_references(d, "pkg", os.path.join("stage_a", "tracker", "pkg")), sorted([os.path.normpath("stage_a/tracker/pkg_extra/y.py"), os.path.normpath("stage_a/tracker/pkgother.py")]))
if __name__ == "__main__": unittest.main()
