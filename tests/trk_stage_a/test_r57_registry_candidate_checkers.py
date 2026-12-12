"""Pure candidate consistency checkers: basis relations (4.1), R0 (2.1), P1-P9 diagnostic, Traces A/B/C (9.6) incl. the Manager's bounded preflight controls A1-A4.
Every success is CANDIDATE STRUCTURAL CONSISTENCY ONLY: authority is HELD in every result."""
import dataclasses, unittest
from stage_a.tracker.registry_candidate_synthetic import LABEL, objects as O
from stage_a.tracker.registry_candidate_synthetic import checkers as K
from stage_a.tracker.registry_candidate_synthetic import wire as W
from tests.trk_stage_a.r57_candidate_fixtures import *
from tests.trk_stage_a.r57_candidate_fixtures import fixture, a_inputs, b_inputs, c_inputs, case_chain, Q_ABSENT, Q_STALE

def B(j, e, q, h): return W.Basis(j, e, q, H(h))

class BasisRelations(unittest.TestCase):
    def test_Y30_later_sequence_satisfies_with_any_hash_but_p9_does_not(self):                                 # Y-30
        act, req = vec(B(b"J1", 1, 60, "other")), vec(B(b"J1", 1, 50, "h50"))
        self.assertTrue(K.satisfies(act, req)); self.assertFalse(K.exact_heads_equal(act, req))
    def test_Y31_equal_sequence_different_hash_is_a_fork_not_a_stale(self):                                    # Y-31 and A3
        a, r = vec(B(b"J1", 1, 50, "x")), vec(B(b"J1", 1, 50, "y"))
        self.assertFalse(K.satisfies(a, r)); self.assertEqual(K.fork_scan(a, r), (b"J1", 1, 50))
    def test_Y09_fork_is_found_in_every_compared_pair(self):                                                    # Y-09
        x, y = B(b"J1", 1, 5, "x"), B(b"J1", 1, 5, "y")
        self.assertIsNotNone(K.fork_scan(vec(x), vec(y)))                       # required vs actual, actual vs min_basis, two reads
        self.assertIsNotNone(K.fork_scan([x, y]))                               # inside one response
        self.assertIsNone(K.fork_scan(vec(x), vec(x)))                          # identical entries are not a fork
        self.assertIsNone(K.fork_scan(vec(B(b"J1", 1, 5, "x")), vec(B(b"J1", 2, 5, "y"))))   # a different epoch is not comparable, not a fork
    def test_Y32_missing_journal_is_false(self): self.assertFalse(K.satisfies(vec(B41), vec(B2)))              # Y-32
    def test_Y33_different_epoch_is_not_comparable_and_false(self):                                            # Y-33
        self.assertFalse(K.satisfies(vec(B(b"J1", 2, 99, "z")), vec(B41))); self.assertFalse(K.satisfies(vec(B(b"J1", 0, 99, "z")), vec(B41)))
    def test_lower_sequence_false_equal_exact_true_extra_journal_ok(self):
        self.assertFalse(K.satisfies(vec(B(b"J1", 1, 40, "z")), vec(B41))); self.assertTrue(K.satisfies(vec(B41), vec(B41))); self.assertTrue(K.satisfies(vec(B41, B2), vec(B41)))
    def test_absent_basis_never_satisfies_a_requirement(self):
        self.assertFalse(K.satisfies(None, vec(B41))); self.assertTrue(K.satisfies(None, None))
    def test_exact_heads_equal_needs_journal_epoch_seq_and_hash(self):
        self.assertTrue(K.exact_heads_equal(vec(B41), vec(B41)))
        for other in (B(b"J1", 2, 41, "h41"), B(b"J1", 1, 42, "h41"), B(b"J1", 1, 41, "z")): self.assertFalse(K.exact_heads_equal(vec(other), vec(B41)))
        self.assertFalse(K.exact_heads_equal(vec(B2), vec(B41)))

class R0AndPredicates(unittest.TestCase):
    OB, EV = H("ob"), H("ev")
    def test_X09_recorded_result_is_returned_with_read_authorization_and_consumes_nothing(self):                # X-09
        self.assertEqual(K.r0((self.OB, self.EV, "RESULT"), self.OB, self.EV, True), ("RECORDED_RESULT", "RESULT"))
    def test_X10_same_operation_different_evidence_or_binding_is_a_conflict(self):                              # X-10
        self.assertEqual(K.r0((self.OB, self.EV, "R"), self.OB, H("other"), True)[0], "OP_ID_CONFLICT"); self.assertEqual(K.r0((self.OB, self.EV, "R"), H("other"), self.EV, True)[0], "OP_ID_CONFLICT")
        self.assertIsNone(K.r0((self.OB, self.EV, "R"), self.OB, H("other"), True)[1])
    def test_X11_no_read_authorization_means_no_recorded_result(self):                                          # X-11
        self.assertEqual(K.r0((self.OB, self.EV, "R"), self.OB, self.EV, False), ("UNAUTHORIZED", None)); self.assertEqual(K.r0((self.OB, self.EV, "R"), H("x"), H("y"), False)[0], "UNAUTHORIZED")
    def test_truthy_strings_integers_and_objects_never_authorize_a_recorded_result(self):
        rec = (self.OB, self.EV, "RESULT")
        for bad in ("False", "True", "", 1, 0, object(), None, [True]): self.assertEqual(K.r0(rec, self.OB, self.EV, bad), ("MALFORMED_READ_AUTHORIZATION", None), repr(bad))
        self.assertEqual(K.r0(None, self.OB, self.EV, "False"), ("MALFORMED_READ_AUTHORIZATION", None))
    def test_not_recorded_falls_through_to_the_fresh_branch(self): self.assertEqual(K.r0(None, self.OB, self.EV, True), ("NOT_RECORDED", None))
    def test_a_supplied_read_authorization_boolean_is_never_authority(self):
        r = K.r0((self.OB, self.EV, "R"), self.OB, self.EV, True); self.assertEqual(r[0], "RECORDED_RESULT")              # diagnostic: no consumption API exists on r0
        self.assertEqual(K.r0.__code__.co_argcount, 4)
    GOOD = dict(originating_evidence_ok=True, grant_generation_ok=True, config_generation_ok=True, reservation_generation_ok=True, order_live=True, claim_bound_attempt_admitted=True, no_review_pending=True, frozen_pointer_matches=True, operation_uncommitted=True, heads_exact=True)
    def test_p1_p9_all_true_is_only_a_diagnostic(self):
        ok, failed = K.p1_p9(self.GOOD); self.assertTrue(ok); self.assertEqual(failed, [])
    def test_X07_X08_stale_generations_are_named_and_every_predicate_is_independently_required(self):             # X-07, X-08 (diagnostic only; the official effect code and "nothing consumed" are held)
        for k in self.GOOD:
            ok, failed = K.p1_p9(dict(self.GOOD, **{k: False})); self.assertFalse(ok); self.assertEqual(failed, [k])
            ok, failed = K.p1_p9({x: v for x, v in self.GOOD.items() if x != k}); self.assertFalse(ok); self.assertEqual(failed, [k])       # missing = fail closed
        self.assertFalse(K.p1_p9(dict(self.GOOD, grant_generation_ok=1))[0])                                             # truthy is not True
    def test_F03_basis_moved_after_freeze_is_not_exact(self):                                                    # F-03 (P9 diagnostic)
        self.assertFalse(K.exact_heads_equal(vec(B(b"J1", 1, 42, "new")), vec(B41)))

def trace_a(c, **over): return K.trace_a(**a_inputs(c, **over))

class TraceA(unittest.TestCase):
    def assertFail(self, r, code): self.assertEqual((r.consistency, r.code), ("FAIL", code)); self.assertEqual(r.authority, "HELD")
    def test_success_is_consistency_only_with_held_authority(self):
        for name, (v, s) in RESULT_CASES.items():
            if name == "stale": continue
            vis = VIS_NONE if v.TAG in (7, 8) else VIS_FULL; q = dataclasses.replace(CQ, required_scopes=v.searched_scopes) if v.TAG == 3 else CQ
            c = build_chain(v, s, vis, FOUND_DERIVED if v.TAG == 1 else None, q)
            r = trace_a(c, own_query=q); self.assertTrue(r.ok, (name, r.code)); self.assertEqual(r.authority, "HELD"); self.assertEqual(r.label, LABEL); self.assertIn(("delivery_proof_I-PROOF-1", "HELD"), r.held)
    def test_A1_replay_or_origin_is_not_a_current_decision_input(self):                                           # Y-20
        c = fixture(); env2, pkg2 = build_replay(c); self.assertFail(trace_a(c, package_bytes=pkg2), "A1_MODE_NOT_CURRENT")
    def test_A2_envelope_bound_to_this_consumers_request_challenge_and_reader(self):
        c = fixture()
        for kw in (dict(own_request_id=b"R8"), dict(own_challenge=b"Z" * 16), dict(own_reader_digest=H("x"))): self.assertFail(trace_a(c, **kw), "A2_ENVELOPE_BINDING_MISMATCH")   # Y-29 fresh challenge
    def test_A3_crd_derives_from_the_consumers_own_query_not_the_responders(self):
        c = fixture(); self.assertFail(trace_a(c, own_query=dataclasses.replace(CQ, search_policy=PolicyRef(b"SEARCHPOL", b"v2", H("searchpol")))), "A5_RESULT_DIGEST_MISMATCH")
    def test_A4_visibility_bytes_compared_with_bytes_and_digests_with_digests(self):
        c = fixture(); self.assertFail(trace_a(c, visibility_bytes=VIS_RESTRICTED.encode()), "A4_VISIBILITY_BYTES_MISMATCH")
        self.assertFail(trace_a(c, visibility_bytes=c["env"]), "MALFORMED:MALFORMED_DOMAIN")                       # a digest-typed or foreign object in the bytes slot is refused, never coerced
        self.assertEqual(trace_a(c, visibility_bytes=O.sha(c["vis"])).consistency, "FAIL")                          # the 32-byte digest in the bytes slot is never accepted
    def test_Y25_visibility_class_must_fit_the_variant(self):                                                     # Y-25 (consistency)
        c = build_chain(FOUND, slot(B41), VIS_NONE, FOUND_DERIVED); self.assertFail(trace_a(c), "VISIBILITY_CLASS_VARIANT")
        c = build_chain(UNAUTH, slot(), VIS_FULL); self.assertFail(trace_a(c), "VISIBILITY_CLASS_VARIANT")
    def test_A5_result_digest_mismatch(self):
        c = fixture(); env = O.Envelope.decode(c["env"]); bad = O.Package(dataclasses.replace(env, result_digest=H("x")).encode(), DELIVERY_PROOF).encode(); self.assertFail(trace_a(c, package_bytes=bad), "A5_RESULT_DIGEST_MISMATCH")
    def test_Y19_envelope_slot_read_class_and_query_mode(self):                                                  # Y-19
        c = fixture(); env = O.Envelope.decode(c["env"])
        self.assertFail(trace_a(c, package_bytes=O.Package(dataclasses.replace(env, slot=slot(B50)).encode(), DELIVERY_PROOF).encode()), "A6_SLOT_MISMATCH")
        for rc in (2, 3): self.assertFail(trace_a(c, package_bytes=O.Package(dataclasses.replace(env, read_class=rc).encode(), DELIVERY_PROOF).encode()), "A6_READ_CLASS_OR_MODE")
        qa = dataclasses.replace(CQ, basis_at=vec(B41)); self.assertFail(trace_a(build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, qa), own_query=qa), "A6_READ_CLASS_OR_MODE")
    def test_Y24_stale_whose_actual_satisfies_required_is_refused(self):                                          # Y-24
        s = O.Stale(vec(B41)); q = dataclasses.replace(CQ, min_basis=vec(B41)); c = build_chain(s, slot(B41), VIS_FULL, None, q); r = trace_a(c, own_query=q); self.assertFail(r, "STALE_BUT_SATISFIED")
    def test_stale_must_name_the_consumers_min_basis(self):
        q60 = dataclasses.replace(CQ, min_basis=vec(B(b"J1", 1, 60, "m"))); self.assertFail(trace_a(build_chain(STALE, slot(B41), VIS_FULL, None, q60), own_query=q60), "STALE_REQUIRED_BASIS_NOT_MIN_BASIS")
        q50 = dataclasses.replace(CQ, min_basis=vec(B50)); self.assertTrue(trace_a(build_chain(STALE, slot(B41), VIS_FULL, None, q50), own_query=q50).ok)
    def test_A3_bounded_control_fork_rejected_before_stale(self):                                                # Y-31 / Manager A3
        fork_actual = B(b"J1", 1, 50, "different-hash-at-same-seq"); q = dataclasses.replace(CQ, min_basis=vec(B50)); c = build_chain(STALE, slot(fork_actual), VIS_FULL, None, q)
        r = trace_a(c, own_query=q); self.assertFail(r, "BASIS_FORK")      # not A6_STALE_*: a fork is never an acceptable STALE
    def test_fork_against_min_basis_is_rejected_for_a_non_stale_variant(self):
        q = dataclasses.replace(CQ, min_basis=vec(B50)); c = build_chain(FOUND, slot(B(b"J1", 1, 50, "fork")), VIS_FULL, FOUND_DERIVED, q); self.assertFail(trace_a(c, own_query=q), "BASIS_FORK")
    def test_min_basis_not_satisfied_for_a_non_stale_variant(self):
        q = dataclasses.replace(CQ, min_basis=vec(B50)); self.assertFail(trace_a(build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, q), own_query=q), "MIN_BASIS_NOT_SATISFIED")
    def test_Y26_absent_complete_must_search_exactly_the_requested_scopes_over_all_eras(self):                    # Y-26 (consistency)
        def go(**kw):
            q = dataclasses.replace(CQ, **kw); return trace_a(build_chain(ABSENT, slot(B41, B2), VIS_FULL, None, q), own_query=q)
        self.assertFail(go(required_scopes=(SC1,)), "SEARCHED_SCOPES_NOT_REQUEST"); self.assertFail(go(required_scopes=(SC2, SC1), lookup_era_scope=1), "ABSENCE_NOT_ALL_ERAS"); self.assertTrue(go(required_scopes=(SC2, SC1)).ok)
    def test_every_absent_input_is_a_hold_never_a_pass_including_own_request_challenge_and_reader(self):
        c = fixture()
        for k in a_inputs(c):                                                                                      # iterates the REAL parameter set, not a hand-picked subset
            r = trace_a(c, **{k: None}); self.assertEqual((r.consistency, r.code), ("HOLD", K.INPUT_ABSENT_HELD + ":" + k), k)
        import inspect; self.assertEqual(set(a_inputs(c)), set(inspect.signature(K.trace_a).parameters))            # a new parameter without a hold test would fail here
    def test_malformed_input_fails_closed(self):
        c = fixture(); self.assertEqual(trace_a(c, package_bytes=c["pkg"][:-3]).consistency, "FAIL"); self.assertEqual(trace_a(c, result_bytes=c["rb"] + b"x").consistency, "FAIL")

class TraceB(unittest.TestCase):
    def setUp(self): self.c = fixture()
    def assertFail(self, r, code): self.assertEqual((r.consistency, r.code), ("FAIL", code)); self.assertEqual(r.authority, "HELD")
    def test_success_lists_every_authority_check_as_held_not_authenticated(self):
        r = K.trace_b(**b_inputs(self.c)); self.assertTrue(r.ok); self.assertEqual(r.authority, "HELD"); self.assertEqual(r.label, LABEL)
        self.assertEqual([h[0] for h in r.held], ["B9_original_mode1_delivery_proof_I-PROOF-1", "B10_origin_proof_I-AUTH-1", "B11_originating_evidence_I-AUTH-1", "visibility_policy_sufficiency_beyond_scope_coverage", "by_ref_chain_direction_and_by_identity_match_semantics", "companion_derived_block_not_independently_bound"]); self.assertTrue(all(h[1] == "HELD" for h in r.held))        # R57 item 5: FOUND adds two named holds
    def test_A1_every_input_is_explicit_and_absent_means_hold_including_the_originating_evidence(self):
        for k in b_inputs(self.c):
            r = K.trace_b(**b_inputs(self.c, **{k: None})); self.assertEqual(r.consistency, "HOLD", k); self.assertEqual(r.code, "INPUT_ABSENT_HELD:" + k)
    def test_A1_supplied_digest_is_compared_with_the_operation_evidence_field_not_just_the_evidence_object(self):
        oe = opev(self.c, operation_binding_digest=H("a-different-binding")); ev = self.c["evo"]
        self.assertFail(K.trace_b(**b_inputs(self.c, operation_evidence_bytes=oe.encode(), frozen_pointer_value=oe.evidence_digest)), "OPERATION_BINDING_MISMATCH")
        self.assertFail(K.trace_b(**b_inputs(self.c, expected_operation_binding_digest=H("x"))), "OPERATION_BINDING_MISMATCH")
        ev2 = dataclasses.replace(ev, operation_binding_digest=H("y")); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev2.encode())), "OPERATION_BINDING_MISMATCH")
        self.assertFail(K.trace_b(**b_inputs(self.c, binding_bytes=dataclasses.replace(BINDING, order_id=b"ORD-2").encode())), "OPERATION_BINDING_MISMATCH")
    def test_V16_absent_query_bytes_is_refused_with_no_fallback_to_a_supplied_digest(self):                        # V-16
        ev = dataclasses.replace(self.c["evo"], canonical_content_request_bytes=b""); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "QUERY_BYTES_ABSENT")
    def test_V17_query_digest_mismatch(self):                                                                       # V-17
        ev = dataclasses.replace(self.c["evo"], content_request_digest=H("x")); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "QUERY_DIGEST_MISMATCH")
        other = dataclasses.replace(CQ, lookup_era_scope=1).encode(); ev = dataclasses.replace(self.c["evo"], canonical_content_request_bytes=other, content_request_digest=O.sha(other))
        self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "RESULT_DIGEST_MISMATCH")      # a self-consistent but different query no longer matches the digest inside result_digest
    def test_result_digest_mismatch_against_stored_and_operation_evidence(self):
        self.assertFail(K.trace_b(**b_inputs(self.c, **self._opev(s2_result_digest=H("x")))), "RESULT_DIGEST_MISMATCH")
        ev = dataclasses.replace(self.c["evo"], result_digest=H("x")); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "RESULT_DIGEST_MISMATCH")
    def _opev(self, **o): oe = opev(self.c, **o); return dict(operation_evidence_bytes=oe.encode(), frozen_pointer_value=oe.evidence_digest)
    def test_V11_delivery_digest_must_match_stored_and_operation_evidence(self):                                    # V-11
        self.assertFail(K.trace_b(**b_inputs(self.c, **self._opev(s2_delivery_digest=H("x")))), "DELIVERY_DIGEST_MISMATCH")
        ev = dataclasses.replace(self.c["evo"], s2_delivery_digest=H("x")); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "DELIVERY_DIGEST_MISMATCH")
    def test_V19_original_package_must_be_mode1_without_origin(self):                                                 # V-19
        env2, pkg2 = build_replay(self.c); ev = dataclasses.replace(self.c["evo"], delivery_package_bytes=pkg2)
        r = K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())); self.assertEqual(r.consistency, "FAIL")
    def test_V19_missing_origin_attest_is_refused(self):
        ev = dataclasses.replace(self.c["evo"], origin_attest_bytes=b""); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "ORIGIN_MISMATCH")
        ev = dataclasses.replace(self.c["evo"], origin_attest_bytes=O.origin_attest(H("other"), self.c["sdd"])); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "ORIGIN_MISMATCH")
    def test_Y07_companion_digest_and_content_mismatch(self):                                                         # Y-07
        ev = dataclasses.replace(self.c["evo"], report_companion_digest=H("x")); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "COMPANION_MISMATCH")
        other = O.Companion(self.c["obd"], self.c["rd"], self.c["sdd"], 1, VIS_FULL.digest, O.Found(b"ENTRY-REF-9", b"ACTIVE_NAME", (), SH1), slot(B41), FOUND_DERIVED).encode()
        ev = dataclasses.replace(self.c["evo"], companion_bytes=other, report_companion_digest=O.sha(other)); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "COMPANION_MISMATCH")
        bad_hdr = O.Companion(H("other-op"), self.c["rd"], self.c["sdd"], 1, VIS_FULL.digest, FOUND, slot(B41), FOUND_DERIVED).encode()
        ev = dataclasses.replace(self.c["evo"], companion_bytes=bad_hdr, report_companion_digest=O.sha(bad_hdr)); self.assertFail(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=ev.encode())), "COMPANION_MISMATCH")
    def test_frozen_pointer_must_equal_the_operation_evidence_digest(self):
        self.assertFail(K.trace_b(**b_inputs(self.c, frozen_pointer_value=H("someone-elses"))), "FROZEN_POINTER_MISMATCH")
    def test_Y31_fork_in_stored_evidence_is_rejected_before_anything_stale(self):
        fork = O.Stale(vec(B50)); c = build_chain(fork, slot(B(b"J1", 1, 50, "fork")), VIS_FULL); self.assertFail(K.trace_b(**b_inputs(c)), "BASIS_FORK")
    def test_A1_hash_recomputation_is_not_authentication(self):
        forged = dataclasses.replace(self.c["evo"], origin_proof=W.Proof(b"FORGED", b"nobody", b"forged-statement"))
        r = K.trace_b(**b_inputs(self.c, s2_evidence_bytes=forged.encode()))
        self.assertTrue(r.ok); self.assertEqual(r.authority, "HELD")                                                  # the shape check cannot tell: that is exactly why authority stays HELD
        from stage_a.tracker.registry_candidate_synthetic import interfaces as I
        self.assertEqual(I.validate_origin_proof(forged.origin_proof).code, I.HELD_I_AUTH_1)
    def test_malformed_stored_object_fails_closed(self):
        self.assertEqual(K.trace_b(**b_inputs(self.c, s2_evidence_bytes=self.c["evo"].encode()[:-5])).consistency, "FAIL"); self.assertEqual(K.trace_b(**b_inputs(self.c, binding_bytes=b"junk")).consistency, "FAIL")

class TraceC(unittest.TestCase):
    def setUp(self): self.c = fixture()
    def assertFail(self, r, code): self.assertEqual((r.consistency, r.code), ("FAIL", code)); self.assertEqual(r.authority, "HELD")
    def test_success_is_historical_and_not_fresh_with_all_authority_held(self):
        r = K.trace_c(**c_inputs(self.c)); self.assertTrue(r.ok); self.assertEqual(r.code, "C_CANDIDATE_HISTORICAL_CONSISTENT_NOT_FRESH"); self.assertEqual(r.authority, "HELD"); self.assertEqual(r.label, LABEL)
        names = [n for n, _ in r.held]; self.assertEqual(len(names), len(set(names)))
        for n in ("C11_replay_delivery_proof_I-PROOF-1", "C12_origin_proof_I-AUTH-1", "C13_trace_B_authority", "B9_original_mode1_delivery_proof_I-PROOF-1", "B10_origin_proof_I-AUTH-1", "B11_originating_evidence_I-AUTH-1", "visibility_policy_sufficiency_beyond_scope_coverage"): self.assertIn(n, names)
        self.assertTrue(any(n.startswith("C14_") for n in names))
    def test_A1_every_input_explicit_absent_means_hold(self):
        for k in c_inputs(self.c):
            r = K.trace_c(**c_inputs(self.c, **{k: None})); self.assertEqual(r.consistency, "HOLD", k); self.assertTrue(r.code.startswith("INPUT_ABSENT_HELD:"), k)
    def test_every_parameter_of_trace_c_is_covered_by_an_absence_hold(self):
        import inspect; self.assertEqual(set(c_inputs(self.c)), set(inspect.signature(K.trace_c).parameters))
    def test_read_authorization_has_three_distinct_states_and_a_supplied_true_is_never_authentication(self):
        absent = K.trace_c(**c_inputs(self.c, read_authorized=None)); denied = K.trace_c(**c_inputs(self.c, read_authorized=False)); supplied = K.trace_c(**c_inputs(self.c, read_authorized=True))
        self.assertEqual((absent.consistency, absent.code), ("HOLD", "INPUT_ABSENT_HELD:read_authorized")); self.assertEqual((denied.consistency, denied.code), ("FAIL", "UNAUTHORIZED"))
        self.assertTrue(supplied.ok); self.assertEqual(supplied.authority, "HELD"); self.assertTrue(any(h[0].startswith("C14_") and h[1] == "HELD" and "not_authentication" in h[0] for h in supplied.held))
        self.assertEqual(len({absent.code, denied.code, supplied.code}), 3)
    def test_truthy_non_booleans_are_not_a_read_authorization(self):
        for bad in ("False", "True", 1, 0, "yes", object(), [True], b"1"):
            r = K.trace_c(**c_inputs(self.c, read_authorized=bad)); self.assertEqual((r.consistency, r.code), ("FAIL", "MALFORMED_DIAGNOSTIC_INPUT:read_authorized"), repr(bad))
    def test_A1_trace_C_requires_the_operation_evidence_pointer_and_originating_evidence(self):
        for k in ("operation_evidence_bytes", "frozen_pointer_value", "originating_evidence"): self.assertEqual(K.trace_c(**c_inputs(self.c, **{k: None})).code, "INPUT_ABSENT_HELD:" + k)
    def test_C4_trace_B_failures_propagate(self):
        self.assertEqual(K.trace_c(**c_inputs(self.c, frozen_pointer_value=H("x"))).code, "C4_TRACE_B:FROZEN_POINTER_MISMATCH")
        ev = dataclasses.replace(self.c["evo"], content_request_digest=H("x")); self.assertEqual(K.trace_c(**c_inputs(self.c, s2_evidence_bytes=ev.encode())).code, "C4_TRACE_B:QUERY_DIGEST_MISMATCH")
    def test_V20_replay_original_binding_digest_must_equal_the_held_binding_and_the_operation_evidence(self):         # V-20
        env = O.Envelope.decode(build_replay(self.c)[0]); bad = O.Package(dataclasses.replace(env, original_operation_binding_digest=H("other")).encode(), DELIVERY_PROOF, ORIGIN_PROOF).encode()
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=bad)), "OPERATION_BINDING_MISMATCH")
        self.assertEqual(K.trace_c(**c_inputs(self.c, binding_bytes=dataclasses.replace(BINDING, order_id=b"ORD-2").encode())).code, "C4_TRACE_B:OPERATION_BINDING_MISMATCH")
    def _mut(self, **kw):
        env = O.Envelope.decode(build_replay(self.c)[0]); return O.Package(dataclasses.replace(env, **kw).encode(), DELIVERY_PROOF, ORIGIN_PROOF).encode()
    def test_Y27_original_delivery_digest_must_equal_the_frozen_digest(self):                                       # Y-27
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=self._mut(original_s2_delivery_digest=H("x")))), "ORIGIN_MISMATCH")
    def test_V18_original_request_id_must_equal_the_stored_original_envelopes(self):                                # V-18
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=self._mut(original_request_id=b"R99"))), "REQUEST_ID_MISMATCH")
    def test_C6_original_result_digest_must_equal_the_envelopes(self):
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=self._mut(original_result_digest=H("x")))), "C6_RESULT_DIGEST_MISMATCH")
    def test_Y29_replayed_old_envelope_against_a_fresh_challenge_is_refused(self):                                    # Y-29 (consistency part)
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_challenge=b"E" * 16)), "C1_REPLAY_BINDING_MISMATCH"); self.assertFail(K.trace_c(**c_inputs(self.c, replay_request_id=b"R7")), "C1_REPLAY_BINDING_MISMATCH")
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_reader_digest=H("x"))), "C1_REPLAY_BINDING_MISMATCH")
    def test_Y20_a_mode1_delivery_cannot_stand_in_for_a_replay(self):
        self.assertEqual(K.trace_c(**c_inputs(self.c, replay_package_bytes=self.c["pkg"], replay_request_id=b"R7", replay_challenge=CHAL, replay_reader_digest=READER)).consistency, "FAIL")
    def test_Y28_replay_without_origin_proof_is_unproven_origin(self):                                              # Y-28
        env2 = build_replay(self.c)[0]; no_origin = W.bstr(env2) + DELIVERY_PROOF.encode() + W.u8(0)
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=no_origin)), "UNPROVEN_ORIGIN")
    def test_C8_visibility_slot_and_read_class(self):
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=self._mut(read_class=1))), "C8_READ_CLASS")
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=self._mut(slot=slot(B50)))), "C8_VISIBILITY_OR_SLOT_MISMATCH")
        self.assertFail(K.trace_c(**c_inputs(self.c, replay_package_bytes=self._mut(visibility_bytes=VIS_RESTRICTED.encode()))), "C8_VISIBILITY_OR_SLOT_MISMATCH")
    def test_C9_supplied_crd_must_equal_the_stored_one(self):
        self.assertFail(K.trace_c(**c_inputs(self.c, supplied_crd=H("x"))), "QUERY_DIGEST_MISMATCH")
    def test_the_replay_never_satisfies_a_current_decision(self):
        env2, pkg2 = build_replay(self.c); r = trace_a(self.c, package_bytes=pkg2, own_request_id=b"R9", own_challenge=b"D" * 16, own_reader_digest=H("reader2")); self.assertEqual((r.consistency, r.code), ("FAIL", "A1_MODE_NOT_CURRENT"))
    def test_historical_chains_for_every_positive_variant_use_their_own_queries(self):
        for name in ("found", "absent", "stale", "unauthorized"):
            c = case_chain(name); r = K.trace_c(**c_inputs(c)); self.assertTrue(r.ok, (name, r.code))

class SharedStructuralValidation(unittest.TestCase):
    """The same internally-legal-combination rules hold on the current (A), stored (B) and historical (C) paths."""
    def all_paths(self, c, code, c_code=None):
        a = K.trace_a(**a_inputs(c)); b = K.trace_b(**b_inputs(c)); h = K.trace_c(**c_inputs(c))
        self.assertEqual((a.consistency, a.code), ("FAIL", code)); self.assertEqual((b.consistency, b.code), ("FAIL", code)); self.assertEqual((h.consistency, h.code), ("FAIL", "C4_TRACE_B:" + code))
        for r in (a, b, h): self.assertEqual(r.authority, "HELD")
    def test_1a_restricted_visibility_that_does_not_cover_the_requested_scopes_is_insufficient(self):
        c = build_chain(FOUND, slot(B41), O.Visibility(2, VISPOL, (SC2,)), FOUND_DERIVED); self.all_paths(c, "VISIBILITY_INSUFFICIENT_FOR_QUERY")
    def test_1a_restricted_visibility_that_covers_the_scopes_passes_with_the_policy_remainder_named_as_a_hold(self):
        c = build_chain(FOUND, slot(B41), VIS_RESTRICTED, FOUND_DERIVED); a = K.trace_a(**a_inputs(c)); self.assertTrue(a.ok); self.assertIn(("visibility_policy_sufficiency_beyond_scope_coverage", "HELD"), a.held)
        self.assertTrue(K.trace_b(**b_inputs(c)).ok); self.assertTrue(K.trace_c(**c_inputs(c)).ok)
    def test_1a_full_registry_visibility_passes_and_denial_variants_keep_class_0(self):
        for n in ("found", "unauthorized"): self.assertTrue(K.trace_a(**a_inputs(case_chain(n))).ok)
    def test_1b_two_survivors_with_one_candidate_is_malformed_on_every_codec_path(self):
        one = O.Conflict(b"TWO_SURVIVORS", ((b"ENTRY-REF-1", b"ACTIVE_NAME"),))
        with self.assertRaises(W.CodecError): O.encode_result(one, slot(B41))
        raw = b"\x05" + W.bstr(b"TWO_SURVIVORS") + W.u32(1) + W.bstr(b"ENTRY-REF-1") + W.bstr(b"ACTIVE_NAME") + slot(B41).encode()
        with self.assertRaises(W.CodecError): O.decode_result(raw)
        with self.assertRaises(W.CodecError): O.Companion(H("o"), H("r"), H("s"), 1, H("v"), one, slot(B41)).encode()
        self.assertTrue(O.encode_result(O.Conflict(b"CHAIN_CYCLE", ((b"ENTRY-REF-1", b"ACTIVE_NAME"),)), slot(B41)))            # other reasons keep their own rule
        self.assertTrue(O.encode_result(CONFL, slot(B41)))
    def test_1c_stored_min_basis_fork_is_rejected_by_B_and_C_as_well_as_A(self):
        q = dataclasses.replace(CQ, min_basis=vec(dataclasses.replace(B41, head_hash=H("fork")))); c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, q); self.all_paths(c, "BASIS_FORK")
    def test_1c_a_fork_against_the_stored_at_basis_is_also_rejected(self):
        q = dataclasses.replace(CQ, basis_at=vec(dataclasses.replace(B41, head_hash=H("fork")))); c = build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, q)
        self.assertEqual(K.trace_b(**b_inputs(c)).code, "BASIS_FORK")
    def test_1d_found_with_class0_visibility_is_rejected_on_every_path(self):
        self.all_paths(build_chain(FOUND, slot(B41), VIS_NONE, FOUND_DERIVED), "VISIBILITY_CLASS_VARIANT")
    def test_1d_denial_variants_with_a_full_class_are_rejected_on_every_path(self):
        self.all_paths(build_chain(UNAUTH, slot(), VIS_FULL), "VISIBILITY_CLASS_VARIANT"); self.all_paths(build_chain(UNAVAIL, slot(), VIS_RESTRICTED), "VISIBILITY_CLASS_VARIANT")
    def test_1d_stale_required_basis_must_equal_the_stored_min_basis(self):
        self.all_paths(build_chain(STALE, slot(B41), VIS_FULL, None, CQ), "STALE_REQUIRED_BASIS_NOT_MIN_BASIS")
        q = dataclasses.replace(CQ, min_basis=vec(B(b"J1", 1, 60, "m"))); self.all_paths(build_chain(STALE, slot(B41), VIS_FULL, None, q), "STALE_REQUIRED_BASIS_NOT_MIN_BASIS")
    def test_1d_stale_whose_actual_basis_already_satisfies_the_requirement_is_rejected(self):
        q = dataclasses.replace(CQ, min_basis=vec(B41)); self.all_paths(build_chain(O.Stale(vec(B41)), slot(B41), VIS_FULL, None, q), "STALE_BUT_SATISFIED")
    def test_1d_absent_scopes_must_equal_the_stored_query_scopes(self):
        self.all_paths(build_chain(ABSENT, slot(B41, B2), VIS_FULL, None, CQ), "SEARCHED_SCOPES_NOT_REQUEST")
        q = dataclasses.replace(Q_ABSENT, lookup_era_scope=1); self.all_paths(build_chain(ABSENT, slot(B41, B2), VIS_FULL, None, q), "ABSENCE_NOT_ALL_ERAS")
    def test_1d_non_stale_variant_must_satisfy_the_stored_min_basis(self):
        q = dataclasses.replace(CQ, min_basis=vec(B50)); self.all_paths(build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, q), "MIN_BASIS_NOT_SATISFIED")
    def test_valid_denial_and_incomplete_evidence_is_preserved(self):
        for v, s_, vis in ((UNAUTH, slot(), VIS_NONE), (UNAVAIL, slot(), VIS_NONE), (INCOMP, slot(B41), VIS_FULL), (INCOMP, slot(B41), VIS_RESTRICTED)):
            c = build_chain(v, s_, vis); self.assertTrue(K.trace_a(**a_inputs(c)).ok, v.TAG); self.assertTrue(K.trace_b(**b_inputs(c)).ok, v.TAG); self.assertTrue(K.trace_c(**c_inputs(c)).ok, v.TAG)
    def test_shared_layer_is_pure_and_returns_named_holds_not_passes_by_silence(self):
        code, held = K.validate_result_against_query(CQ, VIS_FULL, FOUND, slot(B41)); self.assertIsNone(code); self.assertTrue(held)

if __name__ == "__main__": unittest.main()


class ReplayBoundaryDiagnostics(unittest.TestCase):
    """Manager review of 7a1cbc36, Part A: every public A/B/C parse boundary returns a labelled FAIL with authority HELD; nothing escapes as an exception; named holds survive."""
    BAD_BYTES = (b"junk", b"", VIS_FULL.encode()[:-1], VIS_FULL.encode() + b"\x00", VIS_NONE.encode()[:-1])
    def setUp(self): self.c = fixture()
    def assertLabelledFail(self, r, prefix="MALFORMED:"):
        self.assertEqual(r.consistency, "FAIL"); self.assertTrue(r.code.startswith(prefix), r.code); self.assertEqual(r.authority, "HELD"); self.assertEqual(r.label, LABEL)
    def test_trace_c_malformed_truncated_trailing_visibility_bytes_are_a_labelled_fail(self):
        for bad in self.BAD_BYTES: self.assertLabelledFail(K.trace_c(**c_inputs(self.c, visibility_bytes=bad)))
    def test_wrong_type_bytes_inputs_are_a_labelled_fail_on_A_B_and_C(self):
        for bad in ("text", 5, bytearray(b"x"), object(), [b"x"]):
            for k in ("binding_bytes", "replay_package_bytes", "visibility_bytes", "result_bytes", "s2_evidence_bytes", "operation_evidence_bytes"):
                self.assertLabelledFail(K.trace_c(**c_inputs(self.c, **{k: bad})), "MALFORMED:MALFORMED_TYPE:")
            for k in ("package_bytes", "visibility_bytes", "result_bytes"): self.assertLabelledFail(K.trace_a(**a_inputs(self.c, **{k: bad})), "MALFORMED:MALFORMED_TYPE:")
            for k in ("binding_bytes", "s2_evidence_bytes", "operation_evidence_bytes"): self.assertLabelledFail(K.trace_b(**b_inputs(self.c, **{k: bad})), "MALFORMED:MALFORMED_TYPE:")
    def test_a_and_b_visibility_and_stored_bytes_also_fail_closed(self):
        for bad in self.BAD_BYTES:
            self.assertLabelledFail(K.trace_a(**a_inputs(self.c, visibility_bytes=bad)))
    def test_every_hostile_replay_input_is_a_result_never_an_exception(self):
        import itertools
        junk = (b"", b"\x00", b"junk", b"\xff" * 40)
        for k, bad in itertools.product(("binding_bytes", "replay_package_bytes", "visibility_bytes", "result_bytes", "s2_evidence_bytes", "operation_evidence_bytes"), junk):
            r = K.trace_c(**c_inputs(self.c, **{k: bad})); self.assertEqual(r.consistency, "FAIL", (k, bad)); self.assertEqual(r.authority, "HELD")
    def test_named_holds_survive_from_B_into_C_on_pass_and_on_later_failure(self):
        rb = K.trace_b(**b_inputs(self.c)); rc = K.trace_c(**c_inputs(self.c)); name = "visibility_policy_sufficiency_beyond_scope_coverage"
        self.assertIn((name, "HELD"), rb.held); self.assertIn((name, "HELD"), rc.held)
        for h in rb.held: self.assertIn(h, rc.held)
        late = K.trace_c(**c_inputs(self.c, supplied_crd=b"\x00" * 32)); self.assertEqual(late.code, "QUERY_DIGEST_MISMATCH"); self.assertIn((name, "HELD"), late.held)
        self.assertEqual(len(rc.held), len(set(rc.held)))
    def test_a_trace_b_failure_keeps_the_holds_c_already_knew_and_its_own(self):
        r = K.trace_c(**c_inputs(self.c, frozen_pointer_value=b"\x01" * 32)); self.assertEqual(r.consistency, "FAIL"); self.assertTrue(r.code.startswith("C4_TRACE_B:"))
        self.assertTrue(any(n.startswith("B9_") for n, _ in r.held)); self.assertTrue(any(n.startswith("C11_") for n, _ in r.held))
    def test_a_programming_error_is_not_swallowed(self):
        import unittest.mock as mock
        for name in ("validate_result_against_query",):
            with mock.patch.object(K, name, side_effect=RuntimeError("sentinel")):
                with self.assertRaises(RuntimeError): K.trace_c(**c_inputs(self.c))
                with self.assertRaises(RuntimeError): K.trace_a(**a_inputs(self.c))
        with mock.patch.object(K.Visibility, "decode", side_effect=KeyError("sentinel")):
            with self.assertRaises(KeyError): K.trace_c(**c_inputs(self.c))
