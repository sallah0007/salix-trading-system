"""Golden tests: the public candidate codec must reproduce bytes/digests written by the INDEPENDENT generator (tools/r57_registry_golden.py).
The expected values are read from the committed JSON; this file never derives an expected value with the encoder under test."""
import hashlib, subprocess, sys, unittest, os, json
from stage_a.tracker.registry_candidate_synthetic import objects as O
from stage_a.tracker.registry_candidate_synthetic import wire as W
from tests.trk_stage_a.r57_candidate_fixtures import *
from stage_a.tracker.registry_candidate_synthetic import checkers as K
from tests.trk_stage_a.r57_candidate_fixtures import case_chain, a_inputs, b_inputs, c_inputs

class GoldenPrimitives(unittest.TestCase):
    def test_primitives(self):
        self.assertEqual(W.u8(255), g("u8_max")); self.assertEqual(W.u16(65535), g("u16_max")); self.assertEqual(W.u32(4294967295), g("u32_max")); self.assertEqual(W.u64(2**64 - 1), g("u64_max"))
        self.assertEqual(W.bstr(b"abc"), g("bytestring_abc")); self.assertEqual(W.bstr(b""), g("bytestring_empty"))
    def test_composites(self):
        self.assertEqual(SC1.encode(), g("scope_sc1")); self.assertEqual(SEARCHPOL.encode(), g("policy_ref")); self.assertEqual(B41.encode(), g("basis_b41"))
        self.assertEqual(W.Proof(b"T1", b"signer-1", b"statement").encode(), g("proof_shape"))
        self.assertEqual(vec(B41, B2).encode(), g("basis_vector_41_and_j2")); self.assertEqual(slot(B41).encode(), g("basis_slot_present")); self.assertEqual(slot().encode(), g("basis_slot_absent"))
        self.assertEqual(SH1.encode(), g("scope_heads_one"))

class GoldenObjects(unittest.TestCase):
    def test_identity_and_operation(self):
        self.assertEqual(ENTRY.encode(), g("entry_preimage_v1")); self.assertEqual(ENTRY.binding_hash, gx("entry_preimage_v1", "binding_hash"))
        self.assertEqual(BINDING.encode(), g("operation_binding_v1")); self.assertEqual(BINDING.digest, gx("operation_binding_v1", "digest"))
        import dataclasses
        self.assertEqual(dataclasses.replace(BINDING, claim_id=b"").encode(), g("operation_binding_v1_no_claim"))
    def test_content_request(self):
        self.assertEqual(CQ.encode(), g("content_request_by_identity")); self.assertEqual(CQ.digest, gx("content_request_by_identity", "digest"))
        self.assertEqual(O.ContentRequest(1, (b"ENTRY-REF-1",), **REQ_KW).encode(), g("content_request_by_ref"))
        self.assertEqual(O.ContentRequest(3, (H("content"), b"content-bytes", PolicyRef(b"SCHEMA", b"v1", H("schema"))), **REQ_KW).encode(), g("content_request_by_content"))
        self.assertEqual(O.ContentRequest(2, (FEATURE_ID, b"v1", None), basis_at=vec(B41), min_basis=vec(B41), **REQ_KW).encode(), g("content_request_at_basis_with_min"))
        self.assertEqual(O.ContentRequest(2, (FEATURE_ID, b"v1", SC1), **REQ_KW).encode(), g("content_request_with_scope_selector"))
    def test_visibility(self):
        for obj, n in ((VIS_FULL, "visibility_full"), (VIS_RESTRICTED, "visibility_restricted"), (VIS_NONE, "visibility_none")):
            self.assertEqual(obj.encode(), g(n)); self.assertEqual(obj.digest, gx(n, "digest"))
    def test_all_variant_results_and_digests(self):
        for name, (v, s) in RESULT_CASES.items():
            rb = O.encode_result(v, s); self.assertEqual(rb, g("result_" + name), name)
            vis = VIS_NONE if v.TAG in (7, 8) else VIS_FULL
            if vis is VIS_FULL: self.assertEqual(O.result_digest(CQ.digest, vis.digest, rb), gx("result_" + name, "result_digest_full_visibility"), name)
            self.assertEqual(O.decode_result(rb), (v, s), name)
    def test_visibility_changes_result_digest(self):
        rb = O.encode_result(FOUND, slot(B41)); d = O.result_digest(CQ.digest, VIS_RESTRICTED.digest, rb)
        self.assertEqual(d, gx("result_found_restricted_visibility_digest", "result_digest")); self.assertNotEqual(d, gx("result_found", "result_digest_full_visibility"))

def gb(tag, part): return g("chain_%s_%s" % (tag, part))

class GoldenChains(unittest.TestCase):
    """Four complete POSITIVE chains, each with its OWN independently written query. Bytes are compared with the independent golden; the traces are then run on the GOLDEN bytes."""
    def _built(self, tag):
        c = case_chain(tag); v, sl, vis, der, q = CHAIN_CASES[tag]
        self.assertEqual(q.encode(), g("chain_query_" + tag)); self.assertEqual(q.digest, gx("chain_query_" + tag, "digest"))
        self.assertEqual(c["env"], gb(tag, "envelope")); self.assertEqual(c["rd"], gx("chain_%s_envelope" % tag, "result_digest"))
        self.assertEqual(c["pkg"], gb(tag, "package")); self.assertEqual(c["sdd"], gx("chain_%s_package" % tag, "s2_delivery_digest"))
        self.assertEqual(c["comp"], gb(tag, "companion")); self.assertEqual(hashlib.sha256(c["comp"]).digest(), gx("chain_%s_companion" % tag, "report_companion_digest"))
        self.assertEqual(O.origin_attest(c["obd"], c["sdd"]), gb(tag, "origin_attest")); self.assertEqual(c["evo"].encode(), gb(tag, "evidence_object")); self.assertEqual(c["evo"].digest, gx("chain_%s_evidence_object" % tag, "digest"))
        oe = opev(c); self.assertEqual(oe.encode(), gb(tag, "operation_evidence")); self.assertEqual(oe.evidence_digest, gx("chain_%s_operation_evidence" % tag, "evidence_digest"))
        env2, pkg2 = build_replay(c); self.assertEqual(env2, gb(tag, "replay_envelope")); self.assertEqual(pkg2, gb(tag, "replay_package")); self.assertEqual(O.delivery_digest(env2), gx("chain_%s_replay_envelope" % tag, "own_digest"))
        self.assertNotEqual(O.delivery_digest(env2), c["sdd"]); return c
    def _end_to_end_on_golden_bytes(self, tag):
        """A, B and C over the independent golden bytes only (the codec is used only to parse the query object the consumer would hold)."""
        q = O.ContentRequest.decode(g("chain_query_" + tag)); variant_digest = gx("chain_%s_envelope" % tag, "result_digest")
        vis = {"found": g("visibility_full"), "absent": g("visibility_full"), "stale": g("visibility_full"), "unauthorized": g("visibility_none")}[tag]
        rb = {"found": g("result_found"), "absent": g("result_absent_complete"), "stale": g("result_stale"), "unauthorized": g("result_unauthorized")}[tag]
        a = K.trace_a(own_query=q, own_request_id=b"R7", own_challenge=CHAL, own_reader_digest=READER, package_bytes=gb(tag, "package"), visibility_bytes=vis, result_bytes=rb)
        self.assertEqual((a.consistency, a.code), ("PASS", "A_CANDIDATE_CONSISTENT"), (tag, a.code)); self.assertEqual(a.authority, "HELD")
        ptr = gx("chain_%s_operation_evidence" % tag, "evidence_digest")
        b = K.trace_b(binding_bytes=g("operation_binding_v1"), expected_operation_binding_digest=gx("operation_binding_v1", "digest"), s2_evidence_bytes=gb(tag, "evidence_object"),
                      operation_evidence_bytes=gb(tag, "operation_evidence"), frozen_pointer_value=ptr, originating_evidence=b"present")
        self.assertEqual((b.consistency, b.code), ("PASS", "B_CANDIDATE_CONSISTENT"), (tag, b.code))
        c = K.trace_c(binding_bytes=g("operation_binding_v1"), supplied_crd=gx("chain_query_" + tag, "digest"), replay_request_id=b"R9", replay_challenge=b"D" * 16, replay_reader_digest=H("reader2"),
                      replay_package_bytes=gb(tag, "replay_package"), visibility_bytes=vis, result_bytes=rb, s2_evidence_bytes=gb(tag, "evidence_object"),
                      operation_evidence_bytes=gb(tag, "operation_evidence"), frozen_pointer_value=ptr, originating_evidence=b"present", read_authorized=True)
        self.assertEqual((c.consistency, c.code), ("PASS", "C_CANDIDATE_HISTORICAL_CONSISTENT_NOT_FRESH"), (tag, c.code)); self.assertEqual(c.authority, "HELD")
    def test_current_found_chain(self):
        c = self._built("found"); self._end_to_end_on_golden_bytes("found")
        self.assertEqual(oe_pointer(c), g("attempt_evidence_pointer_value")); self.assertEqual(O.origin_attest(c["obd"], c["sdd"]), g("origin_attest_v1"))
    def test_absent_complete_chain(self): self._built("absent"); self._end_to_end_on_golden_bytes("absent")
    def test_stale_chain(self): self._built("stale"); self._end_to_end_on_golden_bytes("stale")
    def test_unauthorized_chain(self): self._built("unauthorized"); self._end_to_end_on_golden_bytes("unauthorized")
    def test_golden_queries_differ_where_the_chain_needs_them_to(self):
        self.assertNotEqual(g("chain_query_absent"), g("chain_query_found")); self.assertNotEqual(g("chain_query_stale"), g("chain_query_found"))
        self.assertEqual(O.ContentRequest.decode(g("chain_query_stale")).min_basis, vec(B50)); self.assertEqual(O.ContentRequest.decode(g("chain_query_absent")).required_scopes, (SC2, SC1))
    def test_the_carried_query_bytes_are_the_chains_query_not_the_default(self):                                 # fixture(query=q) must really carry q
        for name, q in (("stale", Q_STALE), ("absent", Q_ABSENT)):
            c = case_chain(name); self.assertEqual(c["evo"].canonical_content_request_bytes, q.encode()); self.assertEqual(c["evo"].content_request_digest, q.digest); self.assertNotEqual(c["evo"].content_request_digest, CQ.digest)
        self.assertEqual(fixture(query=Q_STALE)["evo"].canonical_content_request_bytes, Q_STALE.encode()); self.assertEqual(fixture(query=Q_STALE)["query"].min_basis, vec(B50))
    def test_store_keys(self):
        K_ = GOLDEN["keys"]; c = case_chain("found")
        self.assertEqual(K_["entry_preimage"], "entry-preimage/" + ENTRY.binding_hash.hex()); self.assertEqual(K_["operation_evidence"], "operation-evidence/" + opev(c).evidence_digest.hex())
        self.assertEqual(K_["s2_evidence"], "s2-evidence/" + c["obd"].hex()); self.assertEqual(K_["attempt_evidence"], "attempt-evidence/BLD-1")

def oe_pointer(c): return opev(c).evidence_digest

class NegativeFixturesNamedAsSuch(unittest.TestCase):
    """The wrong-query chains the earlier head used as 'positive' chains. They are malformed BY DESIGN and must be refused: the checkers are not weakened to accept them."""
    def test_NEGATIVE_absent_chain_under_the_found_query_is_refused(self):
        c = build_chain(ABSENT, slot(B41, B2), VIS_FULL, None, CQ)
        r = K.trace_a(**a_inputs(c)); self.assertEqual((r.consistency, r.code), ("FAIL", "SEARCHED_SCOPES_NOT_REQUEST"))
        self.assertEqual(K.trace_b(**b_inputs(c)).code, "SEARCHED_SCOPES_NOT_REQUEST"); self.assertEqual(K.trace_c(**c_inputs(c)).code, "C4_TRACE_B:SEARCHED_SCOPES_NOT_REQUEST")
    def test_NEGATIVE_stale_chain_under_a_query_without_min_basis_is_refused(self):
        c = build_chain(STALE, slot(B41), VIS_FULL, None, CQ)
        self.assertEqual(K.trace_a(**a_inputs(c)).code, "STALE_REQUIRED_BASIS_NOT_MIN_BASIS"); self.assertEqual(K.trace_b(**b_inputs(c)).code, "STALE_REQUIRED_BASIS_NOT_MIN_BASIS"); self.assertEqual(K.trace_c(**c_inputs(c)).code, "C4_TRACE_B:STALE_REQUIRED_BASIS_NOT_MIN_BASIS")

class GeneratorIndependence(unittest.TestCase):
    def test_generator_imports_only_stdlib_and_reproduces_the_committed_json(self):
        src = open(os.path.join(os.path.dirname(__file__), "..", "..", "tools", "r57_registry_golden.py")).read()
        import ast
        mods = set()
        for n in ast.walk(ast.parse(src)):
            if isinstance(n, ast.Import): mods |= {a.name for a in n.names}
            if isinstance(n, ast.ImportFrom): mods.add(n.module)
        self.assertEqual(mods, {"hashlib", "json", "struct", "sys"})
        out = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(__file__), "..", "..", "tools", "r57_registry_golden.py")], capture_output=True, check=True).stdout
        self.assertEqual(json.loads(out), GOLDEN)

if __name__ == "__main__": unittest.main()
