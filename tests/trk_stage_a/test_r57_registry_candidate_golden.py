"""Golden tests: the public candidate codec must reproduce bytes/digests written by the INDEPENDENT generator (tools/r57_registry_golden.py).
The expected values are read from the committed JSON; this file never derives an expected value with the encoder under test."""
import hashlib, subprocess, sys, unittest, os, json
from stage_a.tracker.registry_candidate_synthetic import objects as O
from stage_a.tracker.registry_candidate_synthetic import wire as W
from tests.trk_stage_a.r57_candidate_fixtures import *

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

class GoldenChains(unittest.TestCase):
    def _chain(self, tag, variant, slot_, vis, derived=None):
        c = build_chain(variant, slot_, vis, derived)
        self.assertEqual(c["env"], g("chain_%s_envelope" % tag if tag != "found" else "chain_found_envelope_mode1")); self.assertEqual(c["rd"], gx("chain_%s_envelope" % tag if tag != "found" else "chain_found_envelope_mode1", "result_digest"))
        self.assertEqual(c["pkg"], g("chain_%s_package" % tag if tag != "found" else "chain_found_package_mode1")); self.assertEqual(c["sdd"], gx("chain_%s_package" % tag if tag != "found" else "chain_found_package_mode1", "s2_delivery_digest"))
        self.assertEqual(c["comp"], g("chain_%s_companion" % tag)); self.assertEqual(hashlib.sha256(c["comp"]).digest(), gx("chain_%s_companion" % tag, "report_companion_digest"))
        return c
    def test_current_found_full_chain(self):
        c = self._chain("found", FOUND, slot(B41), VIS_FULL, FOUND_DERIVED)
        self.assertEqual(O.origin_attest(c["obd"], c["sdd"]), g("chain_found_origin_attest")); self.assertEqual(O.origin_attest(c["obd"], c["sdd"]), g("origin_attest_v1"))
        self.assertEqual(c["evo"].encode(), g("chain_found_evidence_object")); self.assertEqual(c["evo"].digest, gx("chain_found_evidence_object", "digest"))
        oe = opev(c); self.assertEqual(oe.encode(), g("operation_evidence_v1")); self.assertEqual(oe.evidence_digest, gx("operation_evidence_v1", "evidence_digest")); self.assertEqual(oe.evidence_digest, g("attempt_evidence_pointer_value"))
    def test_absent_complete_chain(self): self._chain("absent", ABSENT, slot(B41, B2), VIS_FULL)
    def test_stale_chain(self): self._chain("stale", STALE, slot(B41), VIS_FULL)
    def test_unauthorized_chain(self): self._chain("unauthorized", UNAUTH, slot(), VIS_NONE)
    def test_historical_replay_chain(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); env2, pkg2 = build_replay(c)
        self.assertEqual(env2, g("chain_replay_envelope_mode2")); self.assertEqual(pkg2, g("chain_replay_package_mode2")); self.assertEqual(O.delivery_digest(env2), gx("chain_replay_envelope_mode2", "own_digest"))
        self.assertNotEqual(O.delivery_digest(env2), c["sdd"])
    def test_store_keys(self):
        K = GOLDEN["keys"]; c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED)
        self.assertEqual(K["entry_preimage"], "entry-preimage/" + ENTRY.binding_hash.hex()); self.assertEqual(K["operation_evidence"], "operation-evidence/" + opev(c).evidence_digest.hex())
        self.assertEqual(K["s2_evidence"], "s2-evidence/" + c["obd"].hex()); self.assertEqual(K["attempt_evidence"], "attempt-evidence/BLD-1")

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
