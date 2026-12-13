"""Codec boundary / malformed tests through the PUBLIC candidate entry points (revision 9 section 9.7). Vector ids are cited per test (V-/Y-)."""
import dataclasses, unittest
from stage_a.tracker.registry_candidate_synthetic import objects as O
from stage_a.tracker.registry_candidate_synthetic import wire as W
from stage_a.tracker.registry_candidate_synthetic.wire import CodecError
from tests.trk_stage_a.r57_candidate_fixtures import *
from tests.trk_stage_a.r57_candidate_fixtures import Q_STALE

def refuses(tc, f, code=None):
    with tc.assertRaises(CodecError) as c: f()
    if code: tc.assertEqual(c.exception.code, code)

class Primitives(unittest.TestCase):
    def test_integers_reject_bool_negative_overflow_and_non_int(self):
        for fn, bits in ((W.u8, 8), (W.u16, 16), (W.u32, 32), (W.u64, 64)):
            refuses(self, lambda: fn(True), "MALFORMED_TYPE"); refuses(self, lambda: fn(1.0), "MALFORMED_TYPE"); refuses(self, lambda: fn(-1), "MALFORMED_RANGE"); refuses(self, lambda: fn(1 << bits), "MALFORMED_RANGE")
            self.assertEqual(len(fn((1 << bits) - 1)), bits // 8)
    def test_fixed_lengths(self):
        for fn, n in ((W.id128, 16), (W.hash256, 32)):
            refuses(self, lambda: fn(b"x" * (n - 1))); refuses(self, lambda: fn(b"x" * (n + 1))); refuses(self, lambda: fn("x" * n)); self.assertEqual(fn(b"x" * n), b"x" * n)
    def test_token_and_version_whole_token_validation(self):
        for bad in (b"", b"-a", b".a", b"a b", b"a|b", b"a..b", b"a\n", b"a" * 65, "str".encode() + b"\x00", b"\xc3\xa9"): refuses(self, lambda: W.token64(bad), "MALFORMED_PROFILE")
        self.assertEqual(W.token64(b"a" * 64), b"a" * 64); self.assertEqual(W.version_id(b"v" * 128), b"v" * 128); refuses(self, lambda: W.version_id(b"v" * 129))
        refuses(self, lambda: W.token64(b"ok\n"), "MALFORMED_PROFILE")        # a trailing newline must not slip past a '$' anchor
        refuses(self, lambda: W.name64(b"lower"), "MALFORMED_PROFILE"); self.assertEqual(W.name64(b"ACTIVE_NAME"), b"ACTIVE_NAME")
    def test_opaque128_excludes_space_and_pipe(self):
        refuses(self, lambda: W.opaque128(b"a b")); refuses(self, lambda: W.opaque128(b"a|b")); refuses(self, lambda: W.opaque128(b"")); self.assertEqual(W.opaque128(b"R7"), b"R7")
    def test_reader_truncation_and_trailing(self):
        refuses(self, lambda: W.Reader(b"\x00\x00\x00\x05ab").bstr(), "MALFORMED_TRUNCATED")
        r = W.Reader(b"\x01\x02"); r.u8(); refuses(self, r.done, "MALFORMED_TRAILING")
        refuses(self, lambda: W.Reader(b"\xff\xff\xff\xff").bstr(), "MALFORMED_TRUNCATED")
    def test_bound_on_bytestring_and_list(self):
        refuses(self, lambda: W.bstr(b"x" * 5, 0, 4), "MALFORMED_BOUND"); refuses(self, lambda: W.lst([b""], 2, 3), "MALFORMED_BOUND"); refuses(self, lambda: W.lst([b""] * 4, 1, 3), "MALFORMED_BOUND")

class Ordering(unittest.TestCase):
    def test_basis_vector_sorted_distinct_and_bounded(self):
        refuses(self, lambda: vec(B2, B41).encode(), "MALFORMED_ORDER"); refuses(self, lambda: vec(B41, B41).encode(), "MALFORMED_ORDER")
        refuses(self, lambda: vec().encode(), "MALFORMED_BOUND")
        nine = [W.Basis(("J%d" % i).encode(), 1, 1, H("x")) for i in range(9)]; refuses(self, lambda: W.BasisVector(tuple(nine)).encode(), "MALFORMED_BOUND")   # Y-08 codec part: more than 8 journals
        self.assertEqual(len(W.BasisVector(tuple(nine[:8])).encode()), 4 + 8 * len(nine[0].encode()))
    def test_basis_vector_decode_rejects_unsorted_and_duplicate(self):
        raw = W.u32(2) + B2.encode() + B41.encode(); refuses(self, lambda: W.BasisVector.read(W.Reader(raw)), "MALFORMED_ORDER")
        raw = W.u32(2) + B41.encode() + B41.encode(); refuses(self, lambda: W.BasisVector.read(W.Reader(raw)), "MALFORMED_ORDER")
    def test_proper_prefix_sorts_first(self):
        a = W.Basis(b"J", 1, 1, H("a")); b_ = W.Basis(b"J1", 1, 1, H("b")); self.assertTrue(vec(a, b_).encode()); refuses(self, lambda: vec(b_, a).encode(), "MALFORMED_ORDER")
    def test_scope_heads_and_scope_lists_sorted(self):
        refuses(self, lambda: ScopeHeads(((SC1, b"J1"), (SC2, b"J2"))).encode(), "MALFORMED_ORDER")           # H4 sorts after D1
        refuses(self, lambda: O.AbsentComplete(2, (SC1, SC2), SH2, 1).body(), "MALFORMED_ORDER")
        refuses(self, lambda: W.enc_scope_list((SC1, SC1), 1, 64, "x"), "MALFORMED_ORDER")
    def test_reason_and_candidate_ordering(self):
        refuses(self, lambda: O.Incomplete((b"B_R", b"A_R")).body(), "MALFORMED_ORDER"); refuses(self, lambda: O.Incomplete((b"A_R", b"A_R")).body(), "MALFORMED_ORDER")
        refuses(self, lambda: O.Conflict(b"R", ((b"B", b"S"), (b"A", b"S"))).body(), "MALFORMED_ORDER")
        refuses(self, lambda: O.NearMatch(((b"B", b"S", (b"D",)), (b"A", b"S", (b"D",)))).body(), "MALFORMED_ORDER")
        refuses(self, lambda: O.NearMatch(((b"A", b"S", (b"Z", b"D")),)).body(), "MALFORMED_ORDER")

class OperationObjects(unittest.TestCase):
    def test_V09_binding_type_generations_subject_namespace(self):                                          # V-09
        refuses(self, lambda: dataclasses.replace(BINDING, operation_type=b"OTHER").encode(), "MALFORMED_TAG")
        for f in ("grant_generation", "config_generation", "reservation_generation"):
            refuses(self, lambda: dataclasses.replace(BINDING, **{f: -1}).encode(), "MALFORMED_RANGE"); refuses(self, lambda: dataclasses.replace(BINDING, **{f: True}).encode(), "MALFORMED_TYPE")
            refuses(self, lambda: dataclasses.replace(BINDING, **{f: None}).encode())
        refuses(self, lambda: dataclasses.replace(BINDING, subject_key=b"").encode(), "MALFORMED_BOUND"); refuses(self, lambda: dataclasses.replace(BINDING, namespace=b"").encode(), "MALFORMED_BOUND")
        refuses(self, lambda: dataclasses.replace(BINDING, package_hash=b"short").encode(), "MALFORMED_BOUND")
    def test_V09_decode_missing_trailing_and_unknown_type(self):
        raw = BINDING.encode(); refuses(self, lambda: O.OperationBinding.decode(raw[:-1]), "MALFORMED_TRUNCATED"); refuses(self, lambda: O.OperationBinding.decode(raw + b"\x00"), "MALFORMED_TRAILING")
        self.assertEqual(O.OperationBinding.decode(raw), BINDING)
    def test_V15_reservation_generation_changes_the_binding_digest(self):
        self.assertNotEqual(dataclasses.replace(BINDING, reservation_generation=6).digest, BINDING.digest)
    def test_every_binding_field_changes_the_digest(self):
        for f, v in (("operation_id", b"OP-2"), ("request_id", b"REQ-2"), ("order_id", b"ORD-2"), ("build_id", b"BLD-2"), ("claim_id", b"CLM-2"), ("grant_generation", 4), ("config_generation", 5),
                     ("subject_key", b"subject-2"), ("namespace", b"ns2"), ("package_hash", H("p2")), ("operation_type", b"REUSE_EXISTING")):
            self.assertNotEqual(dataclasses.replace(BINDING, **{f: v}).digest, BINDING.digest, f)
    def test_absent_claim_is_empty_not_missing(self):
        e = dataclasses.replace(BINDING, claim_id=b""); self.assertEqual(O.OperationBinding.decode(e.encode()), e); self.assertNotEqual(e.digest, BINDING.digest)
    def test_V11_evidence_requires_every_hash_field(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); raw = opev(c).encode()
        refuses(self, lambda: O.OperationEvidence.decode(raw[:-32]), "MALFORMED_TRUNCATED"); refuses(self, lambda: O.OperationEvidence.decode(raw + b"\x00"), "MALFORMED_TRAILING")
        refuses(self, lambda: opev(c, s2_delivery_digest=None).encode()); refuses(self, lambda: opev(c, pins_digest=b"short").encode(), "MALFORMED_BOUND")
    def test_entry_preimage_is_identity_only_and_positional(self):
        self.assertNotEqual(dataclasses.replace(ENTRY, program_hash=H("other")).binding_hash, ENTRY.binding_hash); refuses(self, lambda: O.EntryPreimage.decode(ENTRY.encode() + b"x"), "MALFORMED_TRAILING")

class VisibilityAndRequest(unittest.TestCase):
    def test_Y25_visibility_class_rules(self):                                                                # Y-25 (codec side: class vs scopes)
        refuses(self, lambda: O.Visibility(1, VISPOL, (SC1,)).encode(), "MALFORMED_BOUND"); refuses(self, lambda: O.Visibility(2, VISPOL, ()).encode(), "MALFORMED_BOUND"); refuses(self, lambda: O.Visibility(3, VISPOL).encode(), "MALFORMED_TAG")
        refuses(self, lambda: O.Visibility.decode(VIS_FULL.encode() + b"\x00"), "MALFORMED_TRAILING")
    def test_V12_visibility_class_changes_digest_and_result_digest(self):                                  # V-12
        rb = O.encode_result(FOUND, slot(B41)); self.assertNotEqual(VIS_FULL.digest, VIS_RESTRICTED.digest)
        self.assertNotEqual(O.result_digest(CQ.digest, VIS_FULL.digest, rb), O.result_digest(CQ.digest, VIS_RESTRICTED.digest, rb))
    def test_request_selector_bounds_and_scopes(self):
        refuses(self, lambda: O.ContentRequest(1, (b"",), **REQ_KW).encode(), "MALFORMED_BOUND"); refuses(self, lambda: O.ContentRequest(1, (b"x" * 513,), **REQ_KW).encode(), "MALFORMED_BOUND")
        refuses(self, lambda: O.ContentRequest(9, (), **REQ_KW).encode(), "MALFORMED_TAG"); refuses(self, lambda: O.ContentRequest(2, (FEATURE_ID, b"v1", None), **dict(REQ_KW, required_scopes=())).encode(), "MALFORMED_BOUND")
        refuses(self, lambda: O.ContentRequest(2, (FEATURE_ID, b"v1", None), **dict(REQ_KW, lookup_era_scope=3)).encode(), "MALFORMED_TAG")
        refuses(self, lambda: O.ContentRequest(3, (H("c"), b"x" * 65537, SEARCHPOL), **REQ_KW).encode(), "MALFORMED_BOUND")
    def test_request_decode_round_trip_and_trailing(self):
        for q in (CQ, O.ContentRequest(1, (b"E",), **REQ_KW), O.ContentRequest(2, (FEATURE_ID, b"v1", SC1), basis_at=vec(B41), min_basis=vec(B41), **REQ_KW)):
            self.assertEqual(O.ContentRequest.decode(q.encode()), q); refuses(self, lambda: O.ContentRequest.decode(q.encode() + b"\x00"), "MALFORMED_TRAILING")
    def test_request_digest_covers_only_the_content_fields(self):
        names = {f.name for f in dataclasses.fields(O.ContentRequest)}; self.assertTrue(names.isdisjoint({"request_id", "challenge", "reader_context_digest"}))
    def test_every_content_field_changes_the_digest(self):
        for kw in (dict(search_policy=PolicyRef(b"SEARCHPOL", b"v2", H("searchpol"))), dict(lookup_era_scope=1), dict(required_scopes=(SC2,)), dict(min_basis=vec(B41)), dict(basis_at=vec(B41))):
            self.assertNotEqual(dataclasses.replace(CQ, **kw).digest, CQ.digest, kw)

class Variants(unittest.TestCase):
    def test_Y14_slot_presence_per_variant(self):                                                            # Y-14
        refuses(self, lambda: O.encode_result(UNAUTH, slot(B41)), "MALFORMED_SLOT"); refuses(self, lambda: O.encode_result(UNAVAIL, slot(B41)), "MALFORMED_SLOT")
        for v in (FOUND, NEAR, INCOMP, CONFL, STALE): refuses(self, lambda: O.encode_result(v, slot()), "MALFORMED_SLOT")
        for v, sl in (FOUND_CHAIN, slot(B41)), (ABSENT, slot(B41, B2)): self.assertTrue(O.encode_result(v, sl))
        refuses(self, lambda: O.decode_result(b"\x07" + W.u8(1) + vec(B41).encode()), "MALFORMED_SLOT")
    def test_Y10_scope_heads_journals_equal_the_basis_vector_journals(self):                                # Y-10
        refuses(self, lambda: O.encode_result(FOUND, slot(B2)), "MALFORMED_CONSISTENCY"); refuses(self, lambda: O.encode_result(FOUND, slot(B41, B2)), "MALFORMED_CONSISTENCY")
        raw = O.encode_result(FOUND, slot(B41)); bad = raw[:-len(slot(B41).encode())] + slot(B2).encode(); refuses(self, lambda: O.decode_result(bad), "MALFORMED_CONSISTENCY")
    def test_Y26_absent_complete_internal_rules(self):                                                       # Y-26 (codec side)
        refuses(self, lambda: O.encode_result(O.AbsentComplete(1, (SC1,), SH1, 1), slot(B41)), "MALFORMED_TAG"); refuses(self, lambda: O.encode_result(O.AbsentComplete(2, (SC1,), SH1, 0), slot(B41)), "MALFORMED_TAG")
        refuses(self, lambda: O.encode_result(O.AbsentComplete(2, (SC1,), SH2, 1), slot(B41, B2)), "MALFORMED_CONSISTENCY")
    def test_Y22_forbidden_or_extra_fields_are_malformed(self):                                              # Y-22: a field forbidden for a variant shows up as trailing/short bytes
        for name, (v, s) in RESULT_CASES.items():
            rb = O.encode_result(v, s); refuses(self, lambda: O.decode_result(rb + b"\x00"), "MALFORMED_TRAILING"); refuses(self, lambda: O.decode_result(rb[:-1]))
        refuses(self, lambda: O.decode_result(b"\x09" + W.u8(0)), "MALFORMED_UNKNOWN_TAG"); refuses(self, lambda: O.decode_result(b"\x00"), "MALFORMED_UNKNOWN_TAG")
        stale_with_actual = b"\x06" + vec(B50).encode() + vec(B41).encode() + slot(B41).encode(); refuses(self, lambda: O.decode_result(stale_with_actual))   # STALE with a body actual_basis
    def test_every_prefix_of_every_golden_result_is_refused(self):
        for name, (v, s) in RESULT_CASES.items():
            rb = O.encode_result(v, s)
            for i in range(len(rb)): refuses(self, lambda: O.decode_result(rb[:i]))
    def test_every_prefix_of_every_golden_chain_object_is_refused(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); env2, pkg2 = build_replay(c)
        for dec, raw in ((O.Envelope.decode, c["env"]), (O.Package.decode, c["pkg"]), (O.Companion.decode, c["comp"]), (O.EvidenceObject.decode, c["evo"].encode()), (O.Envelope.decode, env2), (O.Package.decode, pkg2),
                         (O.Visibility.decode, c["vis"]), (O.ContentRequest.decode, CQ.encode()), (O.EntryPreimage.decode, ENTRY.encode()), (O.OperationBinding.decode, BINDING.encode())):
            for i in range(len(raw)): refuses(self, lambda: dec(raw[:i]))
            refuses(self, lambda: dec(raw + b"\x00"), "MALFORMED_TRAILING")
    def test_wrong_domain_or_version_is_refused(self):
        raw = bytearray(c := build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED)["env"]); raw[4] ^= 1; refuses(self, lambda: O.Envelope.decode(bytes(raw)), "MALFORMED_DOMAIN")
        v = bytearray(VIS_FULL.encode()); i = 4 + len(O.D_VIS); v[i + 1] = 2; refuses(self, lambda: O.Visibility.decode(bytes(v)), "MALFORMED_VERSION")
    def test_stale_body_is_required_basis_only_and_slot_carries_actual(self):
        rb = O.encode_result(STALE, slot(B41)); self.assertEqual(rb, b"\x06" + vec(B50).encode() + slot(B41).encode()); self.assertEqual(O.decode_result(rb)[0].required_basis, vec(B50))

class Delivery(unittest.TestCase):
    def _env(self, **kw):
        a = dict(result_digest=H("r"), request_id=b"R7", challenge=CHAL, reader_context_digest=READER, visibility_bytes=VIS_FULL.encode(), delivery_mode=1, read_class=1, slot=slot(B41)); a.update(kw); return O.Envelope(**a)
    def test_V13_mode1_forbids_and_mode2_requires_original_fields(self):                                      # V-13
        for f in ("original_operation_binding_digest", "original_request_id", "original_result_digest", "original_s2_delivery_digest"):
            v = {"original_request_id": b"R7"}.get(f, H("o")); refuses(self, lambda: self._env(**{f: v}).encode(), "MALFORMED_FORBIDDEN_FIELD")
        full = dict(original_operation_binding_digest=H("a"), original_request_id=b"R7", original_result_digest=H("b"), original_s2_delivery_digest=H("c"))
        for drop in full:
            kw = dict(full); kw[drop] = None; refuses(self, lambda: self._env(delivery_mode=2, read_class=3, **kw).encode(), "MALFORMED_MISSING_FIELD")
        self.assertTrue(self._env(delivery_mode=2, read_class=3, **full).encode())
    def test_Y11_unknown_or_absent_delivery_mode_is_malformed_never_inferred_current(self):                    # Y-11
        for m in (0, 3, 255): refuses(self, lambda: self._env(delivery_mode=m).encode(), "MALFORMED_TAG")
        raw = bytearray(self._env().encode()); i = raw.index(VIS_FULL.encode()) + len(VIS_FULL.encode()); self.assertEqual(raw[i], 1); raw[i] = 0; refuses(self, lambda: O.Envelope.decode(bytes(raw)), "MALFORMED_TAG")
        refuses(self, lambda: O.Envelope.decode(bytes(raw[:i])))                                              # mode byte absent
    def test_challenge_bounds(self):
        for n in (0, 15, 65): refuses(self, lambda: self._env(challenge=b"c" * n).encode(), "MALFORMED_BOUND")
        for n in (16, 64): self.assertTrue(self._env(challenge=b"c" * n).encode())
    def test_read_class_values(self):
        for rc in (0, 4): refuses(self, lambda: self._env(read_class=rc).encode(), "MALFORMED_TAG")
    def test_V14_has_origin_iff_mode_2(self):                                                                # V-14
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); env2, _ = build_replay(c)
        refuses(self, lambda: O.Package(env2, DELIVERY_PROOF, None).encode(), "MALFORMED_ORIGIN"); refuses(self, lambda: O.Package(c["env"], DELIVERY_PROOF, ORIGIN_PROOF).encode(), "MALFORMED_ORIGIN")
        raw = O.Package(c["env"], DELIVERY_PROOF).encode(); bad = raw[:-1] + b"\x01" + ORIGIN_PROOF.encode(); refuses(self, lambda: O.Package.decode(bad), "MALFORMED_ORIGIN")
        raw2 = O.Package(env2, DELIVERY_PROOF, ORIGIN_PROOF).encode(); idx = raw2.rindex(b"\x01" + ORIGIN_PROOF.encode()); refuses(self, lambda: O.Package.decode(raw2[:idx] + b"\x00"), "MALFORMED_ORIGIN")
        refuses(self, lambda: O.Package.decode(raw[:-1] + b"\x02"), "MALFORMED_TAG")
    def test_Y13_changing_any_proof_input_changes_the_envelope_digest(self):                                  # Y-13
        base = self._env(); d = O.delivery_digest(base.encode())
        for kw in (dict(read_class=2), dict(challenge=b"X" * 16), dict(request_id=b"R8"), dict(reader_context_digest=H("r2")), dict(slot=slot(B50)), dict(result_digest=H("r2")), dict(visibility_bytes=VIS_RESTRICTED.encode())):
            self.assertNotEqual(O.delivery_digest(self._env(**kw).encode()), d, kw)
    def test_Y12_same_result_different_request_or_reader_equal_result_digest_different_envelope(self):          # Y-12
        rb = O.encode_result(FOUND, slot(B41)); rd = O.result_digest(CQ.digest, VIS_FULL.digest, rb)
        e1 = self._env(result_digest=rd).encode(); e2 = self._env(result_digest=rd, request_id=b"R8", reader_context_digest=H("r2")).encode()
        self.assertNotEqual(e1, e2); self.assertNotEqual(O.delivery_digest(e1), O.delivery_digest(e2)); self.assertEqual(O.result_digest(CQ.digest, VIS_FULL.digest, rb), rd)
    def test_proof_bytes_are_excluded_from_the_delivery_digest(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); p2 = O.Package(c["env"], W.Proof(b"DELIVERY", b"other-signer", b"other")).encode()
        self.assertNotEqual(p2, c["pkg"]); self.assertEqual(O.delivery_digest(O.Package.decode(p2).envelope_bytes), c["sdd"])
    def test_embedded_visibility_must_itself_parse(self):
        refuses(self, lambda: self._env(visibility_bytes=b"junk").encode())
    def test_proof_shape_bounds(self):
        refuses(self, lambda: W.Proof(b"T", b"s p", b"x").encode(), "MALFORMED_PROFILE"); refuses(self, lambda: W.Proof(b"T", b"s", b"x" * 4097).encode(), "MALFORMED_BOUND"); self.assertTrue(W.Proof(b"T", b"s", b"x" * 4096).encode())

class CompanionAndEvidence(unittest.TestCase):
    def test_Y23_derived_block_only_on_found(self):                                                           # Y-23
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED)
        refuses(self, lambda: O.Companion(c["obd"], c["rd"], c["sdd"], 1, VIS_FULL.digest, FOUND, slot(B41), None).encode(), "MALFORMED_DERIVED")
        refuses(self, lambda: O.Companion(c["obd"], c["rd"], c["sdd"], 1, VIS_FULL.digest, STALE, slot(B41), FOUND_DERIVED).encode(), "MALFORMED_DERIVED")
        for sc, tb in ((0, 1), (4, 1), (1, 0), (1, 3)): refuses(self, lambda: O.Derived(sc, tb, DERPOL).encode(), "MALFORMED_TAG")
    def test_Y18_absent_complete_companion_carries_no_entry_ref(self):                                         # Y-18
        c = build_chain(ABSENT, slot(B41, B2), VIS_FULL); self.assertFalse(hasattr(O.AbsentComplete, "entry_ref"))
        refuses(self, lambda: O.Companion.decode(c["comp"] + bstr_ref()), "MALFORMED_TRAILING")
    def test_companion_round_trip_and_body_verbatim(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); comp = O.Companion.decode(c["comp"]); self.assertEqual(comp.variant, FOUND); self.assertEqual(comp.derived, FOUND_DERIVED); self.assertEqual(comp.encode(), c["comp"])
    def test_evidence_object_round_trip_and_bounds(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); self.assertEqual(O.EvidenceObject.decode(c["evo"].encode()), c["evo"])
        refuses(self, lambda: dataclasses.replace(c["evo"], canonical_content_request_bytes=b"x" * 131073).encode(), "MALFORMED_BOUND"); refuses(self, lambda: dataclasses.replace(c["evo"], operation_binding_digest=b"x").encode(), "MALFORMED_BOUND")
    def test_origin_attest_is_domain_separated_and_decodes(self):
        a = O.origin_attest(H("o"), H("s")); self.assertEqual(O.decode_origin_attest(a), (H("o"), H("s"))); refuses(self, lambda: O.decode_origin_attest(a + b"\x00"), "MALFORMED_TRAILING")
        bad = bytearray(a); bad[5] ^= 1; refuses(self, lambda: O.decode_origin_attest(bytes(bad)), "MALFORMED_DOMAIN"); self.assertNotEqual(O.origin_attest(H("s"), H("o")), a)

def bstr_ref(): return W.bstr(b"ENTRY-REF-1")

class ExactEnumsAndCompanionRules(unittest.TestCase):
    """Review item 2: no enum/count encoder may normalize bool/float/str into a literal; the companion obeys the same per-variant rules as the result codec."""
    NOT_INTS = (True, False, 1.0, 2.0, "1", b"\x01", None)
    def test_selector_kind_and_era_scope_reject_bool_float_and_str_before_branch_selection(self):
        for bad in self.NOT_INTS: refuses(self, lambda: dataclasses.replace(CQ, selector_kind=bad, selector=(b"REF",)).encode(), "MALFORMED_TYPE")
        for bad in self.NOT_INTS: refuses(self, lambda: dataclasses.replace(CQ, lookup_era_scope=bad).encode(), "MALFORMED_TYPE")
        refuses(self, lambda: dataclasses.replace(CQ, selector_kind=4).encode(), "MALFORMED_TAG"); refuses(self, lambda: dataclasses.replace(CQ, lookup_era_scope=0).encode(), "MALFORMED_TAG")
    def test_absent_complete_flags_reject_bool_and_float(self):
        for bad in self.NOT_INTS:
            refuses(self, lambda: dataclasses.replace(ABSENT, lookup_complete=bad).body(), "MALFORMED_TYPE"); refuses(self, lambda: dataclasses.replace(ABSENT, lookup_era_scope=bad).body(), "MALFORMED_TYPE")
    def test_unavailable_retryable_derived_visibility_and_delivery_enums_reject_non_int(self):
        for bad in self.NOT_INTS:
            refuses(self, lambda: O.Unavailable(bad).body(), "MALFORMED_TYPE"); refuses(self, lambda: O.Derived(bad, 1, DERPOL).encode(), "MALFORMED_TYPE"); refuses(self, lambda: O.Derived(1, bad, DERPOL).encode(), "MALFORMED_TYPE")
            refuses(self, lambda: O.Visibility(bad, VISPOL).encode(), "MALFORMED_TYPE")
            env = dict(result_digest=H("r"), request_id=b"R7", challenge=CHAL, reader_context_digest=READER, visibility_bytes=VIS_FULL.encode(), slot=slot(B41))
            refuses(self, lambda: O.Envelope(delivery_mode=bad, read_class=1, **env).encode(), "MALFORMED_TYPE"); refuses(self, lambda: O.Envelope(delivery_mode=1, read_class=bad, **env).encode(), "MALFORMED_TYPE")
    def test_integers_are_exact_int_only(self):
        class MyInt(int): pass
        for fn in (W.u8, W.u16, W.u32, W.u64): refuses(self, lambda: fn(MyInt(1)), "MALFORMED_TYPE")                    # no int subclasses, no bool
        refuses(self, lambda: W.enum(MyInt(1), (1,), "x"), "MALFORMED_TYPE"); self.assertEqual(W.enum(1, (1,), "x"), 1)
    def _comp(self, **kw):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED)
        a = dict(operation_binding_digest=c["obd"], result_digest=c["rd"], s2_delivery_digest=c["sdd"], read_class=1, visibility_digest=VIS_FULL.digest, variant=FOUND, slot=slot(B41), derived=FOUND_DERIVED); a.update(kw); return O.Companion(**a)
    def test_companion_read_class_is_closed_on_encode_and_decode(self):
        for rc in (0, 4, 255): refuses(self, lambda: self._comp(read_class=rc).encode(), "MALFORMED_TAG")
        for bad in self.NOT_INTS: refuses(self, lambda: self._comp(read_class=bad).encode(), "MALFORMED_TYPE")
        raw = bytearray(self._comp().encode()); i = len(W.bstr(O.D_COMP)) + 2 + 32 * 3 + 1; self.assertEqual(raw[i], 1)
        for rc in (0, 4, 255):
            raw[i] = rc; refuses(self, lambda: O.Companion.decode(bytes(raw)), "MALFORMED_TAG")                         # hostile bytes
    def test_companion_slot_presence_per_variant_on_encode_and_decode(self):
        refuses(self, lambda: self._comp(slot=slot()).encode(), "MALFORMED_SLOT")                                       # FOUND with no basis slot
        c = O.Companion(H("o"), H("r"), H("s"), 1, H("v"), UNAUTH, slot(B41)); refuses(self, lambda: c.encode(), "MALFORMED_SLOT")
        good = self._comp().encode(); hostile = good.replace(slot(B41).encode() + FOUND_DERIVED.encode(), slot().encode() + FOUND_DERIVED.encode()); self.assertNotEqual(hostile, good); refuses(self, lambda: O.Companion.decode(hostile), "MALFORMED_SLOT")
        un = O.Companion(H("o"), H("r"), H("s"), 1, H("v"), UNAUTH, slot()).encode(); self.assertTrue(O.Companion.decode(un))
        bad_un = un[:-1] + slot(B41).encode(); refuses(self, lambda: O.Companion.decode(bad_un), "MALFORMED_SLOT")
    def test_companion_scope_heads_must_match_the_basis_vector_journals(self):
        refuses(self, lambda: self._comp(slot=slot(B2)).encode(), "MALFORMED_CONSISTENCY"); refuses(self, lambda: self._comp(slot=slot(B41, B2)).encode(), "MALFORMED_CONSISTENCY")
        good = self._comp().encode(); hostile = good.replace(slot(B41).encode(), slot(B2).encode()); self.assertNotEqual(hostile, good); refuses(self, lambda: O.Companion.decode(hostile), "MALFORMED_CONSISTENCY")
    def test_companion_absent_complete_searched_scopes_must_match_scope_heads(self):
        c = build_chain(ABSENT, slot(B41, B2), VIS_FULL); good = O.Companion.decode(c["comp"]); self.assertEqual(good.variant, ABSENT)
        bad = dataclasses.replace(ABSENT, searched_scopes=(SC2,)); refuses(self, lambda: O.Companion(c["obd"], c["rd"], c["sdd"], 1, VIS_FULL.digest, bad, slot(B41, B2)).encode(), "MALFORMED_CONSISTENCY")
        hostile = c["comp"].replace(W.u32(2) + SC2.encode() + SC1.encode(), W.u32(1) + SC2.encode(), 1); self.assertNotEqual(hostile, c["comp"]); refuses(self, lambda: O.Companion.decode(hostile))
    def test_companion_unknown_tags_forbidden_fields_and_derived_rules_on_hostile_bytes(self):
        c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED); raw = bytearray(c["comp"]); i = len(W.bstr(O.D_COMP)) + 2 + 32 * 3
        self.assertEqual(raw[i], 1)
        for tag in (0, 9, 255): raw[i] = tag; refuses(self, lambda: O.Companion.decode(bytes(raw)), "MALFORMED_UNKNOWN_TAG")
        refuses(self, lambda: O.Companion.decode(c["comp"] + b"\x00"), "MALFORMED_TRAILING"); refuses(self, lambda: O.Companion.decode(c["comp"][:-1]))
        no_derived = c["comp"][:-len(FOUND_DERIVED.encode())]; refuses(self, lambda: O.Companion.decode(no_derived))                                                    # FOUND without a derived block
        stale = build_chain(STALE, slot(B41), VIS_FULL, None, Q_STALE); refuses(self, lambda: O.Companion.decode(stale["comp"] + FOUND_DERIVED.encode()), "MALFORMED_TRAILING")   # derived block on a non-FOUND variant
        bad_derived = bytearray(c["comp"]); bad_derived[-len(DERPOL.encode()) - 2] = 9; refuses(self, lambda: O.Companion.decode(bytes(bad_derived)), "MALFORMED_TAG")
    def test_the_same_per_variant_rules_hold_for_result_bytes_and_companion_bytes(self):
        for name, (v, s) in RESULT_CASES.items():
            comp = O.Companion(H("o"), H("r"), H("s"), 1, H("v"), v, s, FOUND_DERIVED if v.TAG == 1 else None); self.assertEqual(O.Companion.decode(comp.encode()), comp, name)

if __name__ == "__main__": unittest.main()
