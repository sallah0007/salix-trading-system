"""Negative controls for the R57 Registry candidate substrate (Batch 1). NOT collected by pytest (no test_ prefix).

Each mutation removes or weakens ONE protection in a candidate source file, runs the candidate test files WITHOUT -x, and is classified:
  CAUGHT_INTENDED   at least one of the mutation's NAMED intended tests (resolved to EXACT identities file::Class::name) failed and EVERY failing intended identity failed by an assertion failure
  CAUGHT_INTENDED_BY_DECLARED_ERROR   the intended identities failed by an escaped exception (or by assertion for some and exception for others) and EXPECTED_KIND declares exactly that kind for this mutation
  KIND_MISMATCH     the observed per-run kind of the intended failures differs from the declared one (the sweep FAILS: the table no longer describes the evidence)
  CAUGHT_OTHER      tests failed but none of the intended ones (the sweep FAILS: the intended test does not protect what it claims to)
  INFRA             collection/import/syntax/internal error, a timeout or a missing pytest (the sweep FAILS: not evidence)
  SURVIVED          every test passed (the sweep FAILS)
Order: provenance -> clean baseline (must be all-pass) -> each mutation (file restored from a copy in `finally`, blob re-verified) -> final clean baseline and unchanged source hashes.
Run:  python tests/trk_stage_a/mutation_sweep_r57_registry_candidate.py            (refuses a dirty candidate tree: the run is then an exact-head run)
      python tests/trk_stage_a/mutation_sweep_r57_registry_candidate.py --allow-dirty   (pre-commit trial only; prints EXACT_HEAD_RUN = NO)"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PKG = os.path.join(ROOT, "stage_a", "tracker", "registry_candidate_synthetic")
TESTS = ["test_r57_registry_candidate_%s.py" % n for n in ("golden", "codec", "checkers", "store", "isolation", "manifest", "legacy_controls", "batch1_repairs", "amend2", "amend3", "amend4")]
def blob(p): return hashlib.sha1(open(p, "rb").read()).hexdigest()
CH, OB, WI, ST, IF = (os.path.join(PKG, n) for n in ("checkers.py", "objects.py", "wire.py", "store.py", "interfaces.py"))
SC = os.path.join(ROOT, "tests", "trk_stage_a", "r57_candidate_scan.py")
M = [
 ('satisfies: drop equal-sequence hash check', CH, '        if e.seq == r.seq and e.head_hash != r.head_hash: return False, None\n', '        pass\n', ['test_Y31_equal_sequence_different_hash_is_a_fork_not_a_stale']),
 ('satisfies: allow lower sequence', CH, 'if e is None or e.epoch != r.epoch or e.seq < r.seq: return False, None', 'if e is None or e.epoch != r.epoch: return False, None', ['test_lower_sequence_false_equal_exact_true_extra_journal_ok']),
 ('exact_heads_equal: compare only sequence', CH, 'return all(c.get(q.journal_id) == q for q in snaps[1]), None', 'return all(c.get(q.journal_id) is not None and c[q.journal_id].seq == q.seq for q in snaps[1]), None', ['test_exact_heads_equal_needs_journal_epoch_seq_and_hash']),
 ('fork_scan: never reports a fork', CH, 'if is_fork_pair(a, b): return (a.journal_id, a.epoch, a.seq)', 'if False: return (a.journal_id, a.epoch, a.seq)', ['test_Y09_fork_is_found_in_every_compared_pair']),
 ('trace A: fork not rejected before STALE', CH, '    if fork is not None: return "BASIS_FORK", held\n', '', ['test_A3_bounded_control_fork_rejected_before_stale', 'test_y09_fork_precedence_is_preserved_including_a_same_response_conflict']),
 ('trace A: envelope binding to own request/challenge/reader dropped', CH, 'if (env.request_id, env.challenge, env.reader_context_digest) != (own_request_id, own_challenge, own_reader_digest): return _fail("A2_ENVELOPE_BINDING_MISMATCH", h)', '', ['test_A2_envelope_bound_to_this_consumers_request_challenge_and_reader']),
 ('trace A: visibility bytes comparison dropped', CH, 'if env.visibility_bytes != visibility_bytes: return _fail("A4_VISIBILITY_BYTES_MISMATCH", h)   # bytes to bytes', '', ['test_A4_visibility_bytes_compared_with_bytes_and_digests_with_digests']),
 ('trace A: result digest check dropped', CH, 'if result_digest(crd, vd, result_bytes) != env.result_digest: return _fail("A5_RESULT_DIGEST_MISMATCH", h)', '', ['test_A3_crd_derives_from_the_consumers_own_query_not_the_responders']),
 ('trace A: replay accepted as current', CH, 'if env.delivery_mode != 1 or pkg.origin_proof is not None: return _fail("A1_MODE_NOT_CURRENT", h)', '', ['test_A1_replay_or_origin_is_not_a_current_decision_input']),
 ('trace A: searched_scopes vs request dropped (Y-26)', CH, '        if tuple(x.key() for x in variant.searched_scopes) != tuple(x.key() for x in query.required_scopes): return "SEARCHED_SCOPES_NOT_REQUEST", held\n', '', ['test_Y26_absent_complete_must_search_exactly_the_requested_scopes_over_all_eras']),
 ('trace A: stale-but-satisfied allowed (Y-24)', CH, '        if satisfies(sv, req_b): return "STALE_BUT_SATISFIED", held\n', '', ['test_Y24_stale_whose_actual_satisfies_required_is_refused']),
 ('trace B: operation_evidence binding field not compared', CH, 'if not (obd == expected_operation_binding_digest == ev.operation_binding_digest == oe.operation_binding_digest)', 'if not (obd == expected_operation_binding_digest == ev.operation_binding_digest)', ['test_A1_supplied_digest_is_compared_with_the_operation_evidence_field_not_just_the_evidence_object']),
 ('trace B: origin attest check dropped', CH, 'if ev.origin_attest_bytes != origin_attest(obd, sdd): return _fail("ORIGIN_MISMATCH", h)', '', ['test_V19_missing_origin_attest_is_refused']),
 ('trace B: frozen pointer check dropped', CH, 'if oe.evidence_digest != frozen_pointer_value: return _fail("FROZEN_POINTER_MISMATCH", h)', '', ['test_frozen_pointer_must_equal_the_operation_evidence_digest']),
 ('trace B: companion digest check dropped', CH, 'if sha(ev.companion_bytes) != ev.report_companion_digest: return _fail("COMPANION_MISMATCH", h)', '', ['test_Y07_companion_digest_and_content_mismatch']),
 ('trace B: query digest check dropped', CH, 'if crd != ev.content_request_digest: return _fail("QUERY_DIGEST_MISMATCH", h)', '', ['test_V17_query_digest_mismatch']),
 ('trace B: absent originating evidence not a hold', CH, 'operation_evidence_bytes=operation_evidence_bytes, frozen_pointer_value=frozen_pointer_value, originating_evidence=originating_evidence)\n    if miss: return miss\n', 'operation_evidence_bytes=operation_evidence_bytes, frozen_pointer_value=frozen_pointer_value)\n    if miss: return miss\n', ['test_A1_every_input_is_explicit_and_absent_means_hold_including_the_originating_evidence']),
 ('trace C: original delivery digest not compared with the frozen one', CH, 'if not (env.original_s2_delivery_digest == ev.s2_delivery_digest == oe.s2_delivery_digest): return _fail("ORIGIN_MISMATCH", h)', '', ['test_Y27_original_delivery_digest_must_equal_the_frozen_digest']),
 ('trace C: original request id not compared', CH, 'if env.original_request_id != orig_env.request_id: return _fail("REQUEST_ID_MISMATCH", h)', '', ['test_V18_original_request_id_must_equal_the_stored_original_envelopes']),
 ('trace C: replay binding to fresh challenge dropped', CH, 'if (env.request_id, env.challenge, env.reader_context_digest) != (replay_request_id, replay_challenge, replay_reader_digest): return _fail("C1_REPLAY_BINDING_MISMATCH", h)', '', ['test_Y29_replayed_old_envelope_against_a_fresh_challenge_is_refused']),
 ('trace C: trace B not called', CH, '    if not b.ok: return Result(b.consistency, "C4_TRACE_B:" + b.code, HELD, h)\n', '', ['test_C4_trace_B_failures_propagate']),
 ('R0: binding/evidence conflict ignored', CH, 'if b != operation_binding_digest or e != evidence_digest: return ("OP_ID_CONFLICT", None)', '', ['test_X10_same_operation_different_evidence_or_binding_is_a_conflict']),
 ('R0: read authorization ignored', CH, '    if read_authorized is not True: return ("UNAUTHORIZED", None)', '', ['test_X11_no_read_authorization_means_no_recorded_result']),
 ('P1-P9: missing key treated as true', CH, 'out = {k: (state.get(k) is True) for k in need}', 'out = {k: (state.get(k, True) is True) for k in need}', ['test_X07_X08_stale_generations_are_named_and_every_predicate_is_independently_required']),
 ('wire: bool accepted as an integer', WI, '    if type(n) is not int: raise CodecError("MALFORMED_TYPE", "%s must be an exact int, not %r" % (what, type(n).__name__))', '    if not isinstance(n, int): raise CodecError("MALFORMED_TYPE", "%s must be an exact int, not %r" % (what, type(n).__name__))', ['test_integers_reject_bool_negative_overflow_and_non_int']),
 ('wire: sort/duplicate check disabled', WI, '        if not a < b: raise CodecError("MALFORMED_ORDER"', '        if False: raise CodecError("MALFORMED_ORDER"', ['test_basis_vector_decode_rejects_unsorted_and_duplicate']),
 ('wire: trailing bytes accepted', WI, 'if self.i != len(self.d): raise CodecError("MALFORMED_TRAILING"', 'if False: raise CodecError("MALFORMED_TRAILING"', ['test_reader_truncation_and_trailing']),
 ('wire: profile regex anchors weakened ($ instead of \\Z)', WI, 'rb"\\A[A-Za-z0-9][A-Za-z0-9._-]*\\Z"', 'rb"^[A-Za-z0-9][A-Za-z0-9._-]*$"', ['test_token_and_version_whole_token_validation']),
 ('objects: result digest omits the visibility digest', OB, 'return sha(bstr(D_RESULT), hash256(content_request_digest), hash256(visibility_digest), result_bytes)', 'return sha(bstr(D_RESULT), hash256(content_request_digest), result_bytes)', ['test_all_variant_results_and_digests']),
 ('objects: mode 1 may carry original_* fields', OB, '            if any(x is not None for x in t): raise CodecError("MALFORMED_FORBIDDEN_FIELD", "mode 1 forbids original_* fields")', '            pass', ['test_V13_mode1_forbids_and_mode2_requires_original_fields']),
 ('objects: has_origin not tied to delivery mode (encode)', OB, 'if (self.origin_proof is not None) != (mode == 2): raise CodecError("MALFORMED_ORIGIN", "has_origin must be 1 iff delivery_mode is 2")\n        return bstr', 'return bstr', ['test_V14_has_origin_iff_mode_2']),
 ('objects: slot presence rule dropped', OB, '    if absent_slot != (slot.vector is None): raise CodecError("MALFORMED_SLOT", "slot presence is wrong for tag %d" % variant.TAG)\n', '', ['test_Y14_slot_presence_per_variant']),
 ('objects: scope_heads vs basis journals rule dropped', OB, '    if variant.TAG in (1, 3) and _heads_journals(variant.scope_heads) != _slot_journals(slot): raise CodecError("MALFORMED_CONSISTENCY", "scope_heads journals differ from the basis vector\'s")\n', '', ['test_Y10_scope_heads_journals_equal_the_basis_vector_journals']),
 ('objects: derived block rule dropped', OB, 'if (self.derived is not None) != (self.variant.TAG == 1): raise CodecError("MALFORMED_DERIVED", "a derived block exists for FOUND only")', '', ['test_Y23_derived_block_only_on_found']),
 ('objects: visibility class rule dropped', OB, 'if (self.cls == 2) != (len(self.scopes) > 0): raise CodecError("MALFORMED_BOUND", "visible_scopes only for class 2 and then 1..64")\n        return bstr(D_VIS)', 'return bstr(D_VIS)', ['test_Y25_visibility_class_rules']),
 ('objects: challenge bounds dropped', OB, 'bstr(self.challenge, 16, 64, "challenge")', 'bstr(self.challenge, 0, 4096, "challenge")', ['test_challenge_bounds']),
 ('store: s2 key/content binding check dropped', ST, '        if ev.operation_binding_digest != operation_binding_digest: raise StoreError("KEY_CONTENT_MISMATCH", "s2-evidence")\n', '', ['test_content_key_mismatch_is_refused_on_write_and_nothing_lands']),
 ('store: content hash not checked on read', ST, '        if sha(got[0]).hex() != digest_hex: raise StoreError("CORRUPT", kind)\n', '', ['test_V03_corrupted_or_deleted_objects_are_refused_on_read']),
 ('store: pointer ignores the first writer', ST, '        if self._b.put_if_absent(key, evidence_digest): self.writes += 1; return evidence_digest, True\n', '        self._b.put_if_absent(key, evidence_digest); return evidence_digest, True\n', ['test_F05_delayed_original_versus_retry_one_outcome']),
 ('store: different content silently accepted', ST, '        raise StoreError("CONFLICT_DIFFERENT_CONTENT", kind)', '        return "IDEMPOTENT"', ['test_a_different_object_already_planted_at_a_content_key_is_a_conflict_never_idempotent']),
 ('store: namespace isolation removed', ST, 'NAMESPACE = "r57-registry-candidate-synthetic/"', 'NAMESPACE = ""', ['test_every_key_lives_under_the_isolated_namespace']),
 ('interface: a commit result reports ok', IF, '    ok = False', '    ok = True', ['test_commit_new_and_reuse_refuse_with_zero_writes_whatever_is_supplied']),
 ('interface: commit_new no longer refuses', IF, '    """COMMIT_NEW: held on I-ATOM-1. Reads nothing, writes nothing."""\n    return Refusal(HELD_I_ATOM_1)', '    """COMMIT_NEW: held on I-ATOM-1. Reads nothing, writes nothing."""\n    return Refusal("OK")', ['test_commit_new_and_reuse_refuse_with_zero_writes_whatever_is_supplied']),
 ('interface: refusal reports an authority write', IF, 'self.authority_writes = 0', 'self.authority_writes = 1', ['test_commit_new_and_reuse_refuse_with_zero_writes_whatever_is_supplied']),
 ('shared: searched_scopes vs scope_heads rule dropped', OB, '    if variant.TAG == 3 and tuple(s.key() for s in variant.searched_scopes) != tuple(s.key() for s, _ in variant.scope_heads.items): raise CodecError("MALFORMED_CONSISTENCY", "searched_scopes differ from scope_heads")\n', '', ['test_companion_absent_complete_searched_scopes_must_match_scope_heads', 'test_Y26_absent_complete_internal_rules']),
 ('shared: visibility not sufficient for the query accepted', CH, '            if not all(x.key() in visible for x in query.required_scopes): return "VISIBILITY_INSUFFICIENT_FOR_QUERY", held\n', '', ['test_1a_restricted_visibility_that_does_not_cover_the_requested_scopes_is_insufficient']),
 ('shared: class/variant visibility rule dropped', CH, '    if (vis.cls == 0) != (variant.TAG in (7, 8)): return "VISIBILITY_CLASS_VARIANT", held\n', '', ['test_1d_found_with_class0_visibility_is_rejected_on_every_path']),
 ('shared: stored min_basis not enforced for non-stale variants', CH, 'elif sv is not None and qmin is not None and not satisfies(sv, qmin): return "MIN_BASIS_NOT_SATISFIED", held', 'elif False: pass', ['test_1d_non_stale_variant_must_satisfy_the_stored_min_basis']),
 ('shared: stale required_basis vs min_basis dropped', CH, '        if req_b != qmin: return "STALE_REQUIRED_BASIS_NOT_MIN_BASIS", held\n', '', ['test_1d_stale_required_basis_must_equal_the_stored_min_basis']),
 ('shared: fork scan omits min_basis and AT basis', CH, 'fork, bad = fork_scan_checked(*snaps)', 'fork, bad = fork_scan_checked(snaps[0], snaps[3])', ['test_1c_stored_min_basis_fork_is_rejected_by_B_and_C_as_well_as_A', 'test_1c_a_fork_against_the_stored_at_basis_is_also_rejected']),
 ('trace B: stored query not used for structural validation', CH, '    code, extra = validate_result_against_query(stored_query, vis, variant, slot); h = h + extra\n    if code: return _fail(code, h)\n', '', ['test_1c_stored_min_basis_fork_is_rejected_by_B_and_C_as_well_as_A', 'test_1d_absent_scopes_must_equal_the_stored_query_scopes', 'test_1d_denial_variants_with_a_full_class_are_rejected_on_every_path', 'test_1d_found_with_class0_visibility_is_rejected_on_every_path', 'test_1d_non_stale_variant_must_satisfy_the_stored_min_basis', 'test_1d_stale_required_basis_must_equal_the_stored_min_basis', 'test_1d_stale_whose_actual_basis_already_satisfies_the_requirement_is_rejected']),
 ('trace C: read_authorized not a required input', CH, 'replay_reader_digest=replay_reader_digest,\n                 read_authorized=read_authorized)', 'replay_reader_digest=replay_reader_digest)', ['test_read_authorization_has_three_distinct_states_and_a_supplied_true_is_never_authentication', 'test_every_parameter_of_trace_c_is_covered_by_an_absence_hold']),
 ('trace C: denied read authorization still passes', CH, '    if read_authorized is False: return _fail("UNAUTHORIZED", h)\n', '', ['test_read_authorization_has_three_distinct_states_and_a_supplied_true_is_never_authentication']),
 ('trace C: truthy non-boolean read authorization accepted', CH, '    if type(read_authorized) is not bool: return _fail("MALFORMED_DIAGNOSTIC_INPUT:read_authorized", h)', '', ['test_truthy_non_booleans_are_not_a_read_authorization']),
 ('R0: truthy non-boolean read authorization accepted', CH, '    if type(read_authorized) is not bool: return ("MALFORMED_READ_AUTHORIZATION", None)', '', ['test_truthy_strings_integers_and_objects_never_authorize_a_recorded_result']),
 ('trace A: own request id/challenge/reader not required inputs', CH, '_need(own_query=own_query, own_request_id=own_request_id, own_challenge=own_challenge, own_reader_digest=own_reader_digest,\n                 package_bytes', '_need(own_query=own_query,\n                 package_bytes', ['test_every_absent_input_is_a_hold_never_a_pass_including_own_request_challenge_and_reader']),
 ('objects: TWO_SURVIVORS minimum not enforced (encode)', OB, '        if self.reason == b"TWO_SURVIVORS" and len(self.candidates) < 2: raise CodecError("MALFORMED_BOUND", "TWO_SURVIVORS needs at least 2 candidates (spec 9.3)")\n', '', ['test_1b_two_survivors_with_one_candidate_is_malformed_on_every_codec_path']),
 ('objects: TWO_SURVIVORS minimum not enforced (decode)', OB, '        if reason == b"TWO_SURVIVORS" and len(cs) < 2: raise CodecError("MALFORMED_BOUND", "TWO_SURVIVORS needs at least 2 candidates (spec 9.3)")\n', '', ['test_1b_two_survivors_with_one_candidate_is_malformed_on_every_codec_path']),
 ('objects: companion encode skips shared consistency and read_class', OB, '        check_result_consistency(self.variant, self.slot); enum(self.read_class, (1, 2, 3), "read_class")\n', '', ['test_companion_read_class_is_closed_on_encode_and_decode', 'test_companion_slot_presence_per_variant_on_encode_and_decode']),
 ('objects: companion decode skips read_class enum', OB, 'enum(rcl, (1, 2, 3), "read_class"); v = read_variant_body', 'v = read_variant_body', ['test_companion_read_class_is_closed_on_encode_and_decode']),
 ('objects: companion decode skips shared consistency', OB, 'sl = BasisSlot.read(r); check_result_consistency(v, sl); d = None', 'sl = BasisSlot.read(r); d = None', ['test_companion_slot_presence_per_variant_on_encode_and_decode', 'test_companion_scope_heads_must_match_the_basis_vector_journals']),
 ('wire: enum accepts bool/float', WI, 'if type(n) is not int: raise CodecError("MALFORMED_TYPE", "%s must be an exact int, not %s"', 'if not isinstance(n, (int, float)): raise CodecError("MALFORMED_TYPE", "%s must be an exact int, not %s"', ['test_selector_kind_and_era_scope_reject_bool_float_and_str_before_branch_selection', 'test_integers_are_exact_int_only']),
 ('objects: selector kind not validated before branch', OB, '        k = enum(self.selector_kind, (1, 2, 3), "selector kind")', '        k = self.selector_kind', ['test_selector_kind_and_era_scope_reject_bool_float_and_str_before_branch_selection']),
 ('objects: absent-complete flags not validated', OB, '        enum(self.lookup_era_scope, (2,), "ABSENT_COMPLETE lookup_era_scope (ALL_ERAS)"); enum(self.lookup_complete, (1,), "ABSENT_COMPLETE lookup_complete")', '        pass', ['test_absent_complete_flags_reject_bool_and_float']),
 ('store: pointer value type/length not validated on write', ST, '_build_id(build_id); _hash(evidence_digest, "evidence_digest")\n        key = self._k("attempt-evidence", build_id)\n        if self._b.put_if_absent', '_build_id(build_id)\n        key = self._k("attempt-evidence", build_id)\n        if self._b.put_if_absent', ['test_pointer_value_must_be_exact_hash256_bytes_on_write_and_on_read', 'test_a_str_pointer_is_never_written_or_read_back']),
 ('store: pointer value not validated on read', ST, '        if type(got[0]) is not bytes or len(got[0]) != 32: raise StoreError("CORRUPT", "attempt-evidence pointer")\n', '', ['test_pointer_value_must_be_exact_hash256_bytes_on_write_and_on_read', 'test_a_str_pointer_is_never_written_or_read_back']),
 ('store: payload type not validated before hashing', ST, 'sha(_bytes(data, "entry-preimage")).hex()', 'sha(data).hex()', ['test_store_key_and_payload_types_are_validated_at_the_public_boundary']),
 ('store: hex key argument not validated on read', ST, '_hex64(digest_hex, kind); got = self._b.get(self._k(kind, digest_hex))', 'got = self._b.get(self._k(kind, digest_hex))', ['test_store_key_and_payload_types_are_validated_at_the_public_boundary']),
 ('trace C: replay visibility parse outside the CodecError handler', CH, '        vis = Visibility.decode(visibility_bytes); stored_query = ContentRequest.decode(ev.canonical_content_request_bytes)      # every replay-supplied and stored parse sits inside this one handler\n    except CodecError as e: return _fail("MALFORMED:" + e.code, h)\n', '    except CodecError as e: return _fail("MALFORMED:" + e.code, h)\n    vis = Visibility.decode(visibility_bytes); stored_query = ContentRequest.decode(ev.canonical_content_request_bytes)\n', ['test_trace_c_malformed_truncated_trailing_visibility_bytes_are_a_labelled_fail', 'test_every_hostile_replay_input_is_a_result_never_an_exception']),
 ('trace C: trace B named holds dropped', CH, "    h = _dedupe(h, b.held)                                          # B's named holds (including the visibility-policy HOLD) survive into C, on PASS and on every later FAIL\n", '', ['test_named_holds_survive_from_B_into_C_on_pass_and_on_later_failure', 'test_a_trace_b_failure_keeps_the_holds_c_already_knew_and_its_own']),
 ('trace C: wrong-type bytes guard dropped', CH, '    bad = _wrong_type(binding_bytes=binding_bytes, supplied_crd=supplied_crd, replay_request_id=replay_request_id, replay_challenge=replay_challenge, replay_reader_digest=replay_reader_digest,\n                      frozen_pointer_value=frozen_pointer_value, replay_package_bytes=replay_package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes,\n                      s2_evidence_bytes=s2_evidence_bytes, operation_evidence_bytes=operation_evidence_bytes)\n    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)\n', '', ['test_wrong_type_bytes_inputs_are_a_labelled_fail_on_A_B_and_C']),
 ('trace A: wrong-type bytes guard dropped', CH, '    bad = _wrong_type(own_request_id=own_request_id, own_challenge=own_challenge, own_reader_digest=own_reader_digest, package_bytes=package_bytes, visibility_bytes=visibility_bytes, result_bytes=result_bytes)\n    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)\n', '', ['test_wrong_type_bytes_inputs_are_a_labelled_fail_on_A_B_and_C']),
 ('trace B: wrong-type bytes guard dropped', CH, '    bad = _wrong_type(binding_bytes=binding_bytes, expected_operation_binding_digest=expected_operation_binding_digest, frozen_pointer_value=frozen_pointer_value, s2_evidence_bytes=s2_evidence_bytes,\n                      operation_evidence_bytes=operation_evidence_bytes)\n    if bad: return _fail("MALFORMED:MALFORMED_TYPE:" + bad, h)\n', '', ['test_wrong_type_bytes_inputs_are_a_labelled_fail_on_A_B_and_C']),
 ('store: build_id_key accepts ids outside the adapter profile', ST, '    if not _BUILD.match(text): raise StoreError("UNREPRESENTABLE_BUILD_ID", "outside the adapter key profile: refused, not normalised")\n', '', ['test_representable_ids_convert_exactly_and_the_rest_are_refused']),
 ('B: operation evidence package hash not bound to the operation binding', CH, '    if binding.package_hash != oe.package_hash: return _fail("PACKAGE_HASH_MISMATCH", h)', '    pass', ['test_a_frozen_pointer_rebuilt_over_a_foreign_package_is_not_this_operations_evidence_in_B_and_C']),
 ('shared: FOUND chain may revisit a ref', CH, '        if len(set(refs)) != len(refs): return "FOUND_CHAIN_REPEATS_REF", held', '        pass', ['test_a_chain_that_returns_to_a_ref_is_refused_on_every_trace']),
 ('shared: FOUND by_ref need not be the requested ref', CH, '        if query.selector_kind == 1 and query.selector[0] != variant.entry_ref and query.selector[0] not in refs: return "FOUND_NOT_THE_REQUESTED_REF", held', '        pass', ['test_a_foreign_by_ref_query_is_not_answered_by_an_empty_chain_found_for_another_ref']),
 ('B: derived block no longer named as not independently bound', CH, '    if comp.derived is not None: h = h + [("companion_derived_block_not_independently_bound", HELD)]', '    pass', ['test_a_regenerated_companion_with_a_changed_terminal_flag_cannot_read_as_bound']),
 ('B: current read class with an AT query accepted', CH, '    if env.read_class == 1 and stored_query.basis_at is not None: return _fail("B5_CURRENT_READ_CLASS_WITH_AT_QUERY", h)', '    pass', ['test_an_AT_query_delivered_as_class_1_fails_in_A_and_now_also_in_B_and_C']),
 ('B: replay read class accepted on an original', CH, '    if env.read_class == 3: return _fail("B5_ORIGINAL_READ_CLASS_IS_REPLAY", h)', '    pass', ['test_class_3_on_an_original_is_refused_and_class_2_is_a_named_hold_with_no_freshness_claim']),
 ('B: read class 2 hold dropped', CH, '    if env.read_class == 2: h = h + [("read_class_2_semantics_not_specified_no_freshness_claimed", HELD)]', '    pass', ['test_class_3_on_an_original_is_refused_and_class_2_is_a_named_hold_with_no_freshness_claim']),
 ('trace A: own query encode outside the CodecError handler', CH, '    try:\n        own_query_bytes = own_query.encode()                          # ONE encoding, over a shape that holds no iterator or stateful container; an out-of-profile own query (e.g. selector_kind=55) is a labelled FAIL, never an escaped exception\n        own_query = ContentRequest.decode(own_query_bytes)            # the SAME canonical request is used for the digest AND every check below\n        if own_query.encode() != own_query_bytes: return _fail("MALFORMED:QUERY_NOT_CANONICAL", h)\n    except CodecError as e: return _fail("MALFORMED:" + e.code, h)\n', '    own_query_bytes = own_query.encode()                          # ONE encoding, over a shape that holds no iterator or stateful container; an out-of-profile own query (e.g. selector_kind=55) is a labelled FAIL, never an escaped exception\n    own_query = ContentRequest.decode(own_query_bytes)            # the SAME canonical request is used for the digest AND every check below\n    if own_query.encode() != own_query_bytes: return _fail("MALFORMED:QUERY_NOT_CANONICAL", h)\n', ['test_an_out_of_profile_own_query_is_a_labelled_fail_not_an_exception']),
 ('trace A: own query type guard dropped', CH, '    if type(own_query) is not ContentRequest: return _fail("MALFORMED:MALFORMED_TYPE:own_query", h)\n', '', ['test_an_out_of_profile_own_query_is_a_labelled_fail_not_an_exception']),
 ('R0: digest type guard dropped', CH, '    if not (_hash32(operation_binding_digest) and _hash32(evidence_digest)): return ("MALFORMED_DIGEST", None)', '    pass', ['test_r0_with_none_digests_never_returns_a_record']),
 ('R0: committed record shape guard dropped', CH, '    if type(committed) is not tuple or len(committed) != 3 or not (_hash32(committed[0]) and _hash32(committed[1])): return ("MALFORMED_COMMITTED_RECORD", None)', '    pass', ['test_r0_with_none_digests_never_returns_a_record']),
 ('P9: missing/empty/duplicate vectors accepted (vector validation dropped)', CH, '        es, why = _snapshot(v)\n        if es is not None: why = _snapshot_refusal(es)\n        if why is not None: return False, name + ":" + why\n', '        es, why = _snapshot(v)\n        if es is None: return False, name + ":" + why\n', ['test_missing_empty_and_duplicate_vectors_are_never_equal']),
 ('basis_vector_refusal: the EMPTY code dropped (the codec bound still refuses; the typed code is the protection)', CH, '    if len(es) == 0: return "EMPTY"\n', '', ['test_codes_are_stable_and_distinct_for_the_distinct_defects']),
 ('P-diagnostics: order_live labelled as P3', CH, '"order_live": "P5_ORDER_LIVE"', '"order_live": "P3_CONFIG_GENERATION"', ['test_the_predicate_diagnostics_are_labelled_as_the_spec_table_and_P2_P3_P4_are_separate']),
 ('store: checked freeze ignores the stored S2', ST, '        if not (ev.result_digest == oe.s2_result_digest and ev.s2_delivery_digest == oe.s2_delivery_digest == sdd): raise StoreError("S2_EVIDENCE_NOT_THE_FROZEN_INPUT_HELD"', '        if False: raise StoreError("S2_EVIDENCE_NOT_THE_FROZEN_INPUT_HELD"', ['test_a_changed_challenge_retry_is_a_safe_hold_with_no_overwrite_and_no_pointer']),
 ('scanner: own directory skipped by bare prefix', SC, '(own_dir and (rel == own_dir or rel.startswith(own_dir.rstrip(os.sep) + os.sep)))', '(own_dir and rel.startswith(own_dir))', ['test_a_sibling_directory_named_like_the_package_is_not_skipped']),
 ('basis_vector_refusal: codec encode check dropped (P9 amendment 2)', CH, '    try: BasisVector(es).encode()\n    except CodecError as e: return "MALFORMED:" + e.code\n', '', ['test_every_malformed_vector_is_refused_with_a_typed_code_never_equal_and_never_a_throw', 'test_codes_are_stable_and_distinct_for_the_distinct_defects']),
 ('basis_vector_refusal: exact entry types dropped (P9 amendment 2)', CH, 'if not all(type(e.journal_id) is bytes and type(e.head_hash) is bytes and type(e.epoch) is int and type(e.seq) is int for e in es): return "MALFORMED_ENTRY_TYPE"\n', 'pass\n', ['test_every_malformed_vector_is_refused_with_a_typed_code_never_equal_and_never_a_throw', 'test_codes_are_stable_and_distinct_for_the_distinct_defects']),
 ('exact_heads_compare: the expected vector is not validated (P9 amendment 2)', CH, 'for name, v in (("cur", cur), ("expected", expected)):', 'for name, v in (("cur", cur),):', ['test_every_malformed_vector_is_refused_with_a_typed_code_never_equal_and_never_a_throw']),
 ('store checked freeze: the Trace B consistency result is ignored', ST, '        if not r.ok: raise StoreError("FREEZE_CHECK_FAILED:" + str(r.code), "the consistency checks did not pass; no pointer written")\n', '', ['test_empty_canonical_query_and_foreign_package_write_no_pointer_though_the_old_primitive_would', 'test_the_check_runs_before_the_pointer_for_every_trace_b_contradiction']),
 ('store checked freeze: the build key is not derived from the held binding', ST, 'key = build_id_key(OperationBinding.decode(binding_bytes).build_id)', 'key = "BLD-OTHER"', ['test_valid_chain_freezes_under_the_derived_key_and_the_retry_is_idempotent_and_verifies', 'test_another_build_key_is_not_selectable_and_a_foreign_binding_cannot_freeze_this_evidence']),

 ('P9 snapshot: a non-list/tuple container (iterator) is accepted as a vector', CH, '    if type(es) not in (tuple, list): return None, "NOT_A_VECTOR"\n    return tuple(es), None\n', '    return tuple(es), None\n', ['test_distinct_generators_are_a_typed_refusal_never_equal', 'test_invalid_entries_containers_never_raise_and_are_typed']),
 ('P9 snapshot: BasisVector.entries is not read (the wrapper itself is validated as the container)', CH, 'es = v.entries if type(v) is BasisVector else v\n    if type(es) not in (tuple, list): return None, "NOT_A_VECTOR"\n    return tuple(es), None', 'es = v\n    if type(es) not in (tuple, list): return None, "NOT_A_VECTOR"\n    return tuple(es), None', ['test_valid_list_tuple_and_basisvector_controls_compare_exactly']),

 ('relations: the typed container check is dropped (an iterator is consumed and compared)', CH, '    if type(es) not in (tuple, list): return None, "NOT_A_VECTOR"\n    es = tuple(es)\n', '    es = tuple(es)\n', ['test_untyped_containers_are_typed_refusals_never_iterated_never_raised', 'test_one_snapshot_a_stateful_vector_is_read_at_most_once_per_call']),
 ('relations: duplicate journals accepted (last-wins)', CH, '        if es is not None and not _unique_ids(es): return None, None, name + ":DUPLICATE_JOURNAL"\n', '        pass\n', ['test_duplicate_different_sequence_journals_are_refused_in_either_order_never_last_wins']),
 ('relations: a malformed vector is skipped by the fork scan', CH, '        if why is not None: return None, "vector[%d]:%s" % (i, why)\n', '        if why is not None: continue\n', ['test_untyped_containers_are_typed_refusals_never_iterated_never_raised', 'test_one_snapshot_a_stateful_vector_is_read_at_most_once_per_call']),
 ('relations: no requirement no longer satisfied', CH, '    if q is None: return True, None\n', '    if q is None: return False, None\n', ['test_none_none_and_the_legitimate_controls']),
 ('trace A: own query shape validation dropped', CH, '    q_why = _query_shape_defect(own_query)\n    if q_why: return _fail("MALFORMED:MALFORMED_TYPE:own_query." + q_why, h)\n', '', ['test_a_stateful_min_basis_never_passes_and_never_raises', 'test_invalid_query_forms_are_typed_fails_not_escaped_errors']),
 ('trace A: min_basis must be an exact BasisVector dropped', CH, 'type(v) is not BasisVector or _typed_entries(v)[1] is not None', '_typed_entries(v)[1] is not None', ['test_invalid_query_forms_are_typed_fails_not_escaped_errors']),
 ('relations: the wire-bounds check on entries is dropped', CH, '    if not all(1 <= len(e.journal_id) <= 64 and len(e.head_hash) == 32 and 0 <= e.epoch < 2 ** 64 and 0 <= e.seq < 2 ** 64 for e in es): return None, "ENTRY_OUT_OF_WIRE_BOUNDS"', '    pass', ['test_each_out_of_bounds_entry_is_refused_by_exact_heads_compare_and_by_the_helpers']),
 ('relations: the 8-entry bound is dropped', CH, '    if len(es) > 8: return None, "TOO_MANY_ENTRIES"', '    pass', ['test_more_than_eight_entries_is_not_a_vector']),
 ('relations: the token64 journal-id profile is dropped', CH, '        for e in es: token64(e.journal_id)', '        for e in es: pass', ['test_journal_ids_follow_the_existing_token64_profile_in_the_helpers_as_in_exact_heads_compare']),
 ('trace A: selector arity/type validation per kind dropped', CH, '    if sk == 2 and not (len(sel) == 3 and type(sel[0]) is bytes and type(sel[1]) is bytes and (sel[2] is None or type(sel[2]) is Scope)): return "selector"', '    pass', ['test_malformed_selectors_for_every_kind_are_typed_fails_and_the_valid_ones_are_not_malformed', 'test_the_two_reported_escapes_are_gone']),
 ('trace A: selector kind 1 arity validation dropped', CH, '    if sk == 1 and not (len(sel) == 1 and type(sel[0]) is bytes): return "selector"', '    pass', ['test_malformed_selectors_for_every_kind_are_typed_fails_and_the_valid_ones_are_not_malformed', 'test_the_two_reported_escapes_are_gone']),
]

def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True, cwd=ROOT).stdout.strip()
EXPECTED_KIND = {          # mutation name -> 'error' | 'both'; any mutation not listed is expected to be caught by ASSERTION only. Compared with the per-run observation of EVERY intended identity (KIND_MISMATCH in either direction), never used as an allow-list. Values observed on the exact head (6 entries).
    "store: pointer value type/length not validated on write": "both",                      # FileStore and InMemoryStore: escaped TypeError; the duck-typed backend test: assertion
    "store: payload type not validated before hashing": "error",
    "trace C: replay visibility parse outside the CodecError handler": "error",
    "trace C: wrong-type bytes guard dropped": "error",
    "trace A: own query encode outside the CodecError handler": "error",
    "basis_vector_refusal: exact entry types dropped (P9 amendment 2)": "both",
    "P9 snapshot: a non-list/tuple container (iterator) is accepted as a vector": "both",          # amendment 3, observed: the generator test asserts, the BasisVector(None/5/iter) container test escapes TypeError
    "relations: the typed container check is dropped (an iterator is consumed and compared)": "both",          # one test escapes TypeError from the consumed iterator, the one-snapshot test asserts
    "trace A: own query shape validation dropped": "both",          # the stateful-min_basis test asserts, the invalid-forms test escapes TypeError
    "trace A: min_basis must be an exact BasisVector dropped": "error",          # a bare list as min_basis escapes AttributeError (no .encode) from the codec boundary,
    'trace A: selector arity/type validation per kind dropped': 'error', 'trace A: selector kind 1 arity validation dropped': 'error',          # without the shape check the ValueError of the codec escapes: that escape IS the defect the tests catch
}
def _kind(message, text):
    """Assertion failure versus an exception that escaped the code under test (or the test). `message` is the junit failure message."""
    first = (message or text or "").strip().splitlines()[0] if (message or text) else ""
    token = first.split(":", 1)[0].strip()
    if first.startswith("assert ") or token in ("AssertionError", "assert") or first.startswith("Failed: DID NOT RAISE"): return "assertion"
    return "error:" + (token or "unknown")
_NAME = re.compile(r"(\w+)(?:\[([^\]]*)\])?((?: \[[^\n]*\])?(?: \([^\n]*\))?)")          # FULL match only (never `$`, which also accepts a trailing newline); group 2 is the pytest PARAMETER id, group 3 the subtest/suffix part
_CLS = re.compile(r"tests\.trk_stage_a\.(\w+?)(?:\.([A-Z]\w*))?")
_MODULES = None
def _identity_param(classname, name):
    """(identity, parameter id or "") or None. Fullmatch on BOTH fields: a trailing newline or any other surplus is not an authentic identity."""
    mods = _MODULES if _MODULES is not None else {t[:-3] for t in TESTS}
    m = _CLS.fullmatch(classname) if type(classname) is str else None; n = _NAME.fullmatch(name) if type(name) is str else None
    if not m or not n or m.group(1) not in mods: return None
    return "%s.py::%s%s" % (m.group(1), (m.group(2) + "::") if m.group(2) else "", n.group(1)), (n.group(2) or "")
def _identity(classname, name):
    """file::Class::name from a junit `classname` and a test `name`, or None when the pair is NOT an authentic identity. The classname must be EXACTLY `tests.trk_stage_a.<one of TESTS' modules>[.<Class>]` (a lookalike such as `alien.test_x.C` is not the same test), and the name must be a plain test name optionally followed by a real parameter `[...]` or subtest `[...]`/`(...)` form; any other suffix ('test_a other') is not that test."""
    r = _identity_param(classname, name); return None if r is None else r[0]
def parse_junit(tree, known=None):
    """(outcomes, errors); see `parse_junit_full`, which also returns the executed (identity, parameter) pairs."""
    o, e, _x = parse_junit_full(tree, known); return o, e
def parse_junit_full(tree, known=None):
    """(outcomes, errors) from a parsed junit tree. Fail closed: an unauthentic identity, an identity the collection did not report (when `known` is given), a testcase whose children contradict each other (skipped AND failure/error, or both a failure and a setup error), and two testcase entries with different outcomes for one identity are each an ERROR; none is ever credited as a catch."""
    outcomes, errors, executed, seen = {}, [], set(), set()
    for tc in tree.getroot().iter("testcase"):
        ip = _identity_param(tc.get("classname"), tc.get("name"))
        if ip is None: errors.append("ERROR unauthentic test identity %r %r" % (tc.get("classname"), tc.get("name"))); continue
        ident, param = ip
        if known is not None and ident not in known: errors.append("ERROR identity not in the collection " + ident); continue
        if isinstance(known, dict) and param not in known[ident]: errors.append("ERROR parameter not in the collection %s[%s]" % (ident, param)); continue          # an invented parameter id is not a collected test
        raw = (tc.get("classname"), tc.get("name"))
        if raw in seen: errors.append("ERROR duplicate testcase entry (ambiguous) " + ident); continue          # even an IDENTICAL repeated entry: one report line per executed test
        seen.add(raw)
        kinds = []
        for ch in tc:
            if ch.tag == "failure": kinds.append(_kind(ch.get("message"), ch.text))
            elif ch.tag == "error": kinds.append("error:setup")
            elif ch.tag == "skipped": kinds.append("skipped")
        if "skipped" in kinds and len(set(kinds)) > 1: errors.append("ERROR ambiguous outcome (skipped together with another result) " + ident); continue
        if "error:setup" in kinds and len(set(kinds)) > 1: errors.append("ERROR ambiguous outcome (setup error together with a failure) " + ident); continue
        errs = [k for k in kinds if k.startswith("error:")]; kind = errs[0] if errs else (kinds[0] if kinds else "pass")      # one escaped exception anywhere in a test makes it an ERROR kind; otherwise every child is an assertion
        if kind == "error:setup": errors.append("ERROR " + ident)
        if kind != "skipped": executed.add((ident, param))          # a SKIPPED test did not execute: it is not part of the execution population (R57 amendment 5 item 5)
        if ident in outcomes and outcomes[ident] != kind: errors.append("ERROR duplicate identity with different outcomes " + ident)
        outcomes[ident] = kind
    return outcomes, errors, executed
def coverage_defect(run):
    """None, or why this run did not execute EVERYTHING that was collected (identity AND parameter id). Applied to the baseline, every mutation run and the final run: a run that silently omits another collected test is not evidence."""
    if _KNOWN is None: return None
    ex = getattr(run, "executed", None)
    if isinstance(_KNOWN, dict) and ex is not None:
        absent = sorted((i, p) for i, ps in _KNOWN.items() for p in ps if (i, p) not in ex)
    else: absent = sorted(i for i in _KNOWN if run.outcomes.get(i, "skipped") == "skipped")          # missing OR skipped: not executed
    return ("collected tests absent from the run: %s (+%d)" % (absent[0], len(absent) - 1)) if absent else None
class Run:
    """One pytest run as EVIDENCE: rc, per-identity outcome ('pass' | 'skipped' | 'assertion' | 'error:<Type>'), the collection/setup errors, and whether a junit report was produced."""
    def __init__(self, rc, outcomes, errors, summary, have_report, executed=None): self.rc, self.outcomes, self.errors, self.summary, self.have_report, self.executed = rc, outcomes, errors, summary, have_report, executed
_KNOWN = None          # the exact collected identities, set by `main` before the first run (None only in a unit double)
def pytest():
    import xml.etree.ElementTree as ET
    fd, xml = tempfile.mkstemp(suffix=".xml"); os.close(fd)
    try:
        r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=no", "-rfE", "--junitxml=" + xml] + [os.path.join(ROOT, "tests", "trk_stage_a", t) for t in TESTS], capture_output=True, text=True, cwd=ROOT, timeout=900)
        errors = [l for l in r.stdout.splitlines() if l.startswith("ERROR ")]; outcomes = {}; executed = None
        try: tree = ET.parse(xml)
        except Exception: tree = None
        if tree is not None:
            outcomes, perr, executed = parse_junit_full(tree, _KNOWN); errors += perr
        elif r.returncode not in (0,): errors.append("ERROR no junit report")
        summary = [l for l in r.stdout.splitlines() if re.search(r"\d+ (passed|failed)", l)]
        return Run(r.returncode, outcomes, errors, summary[-1] if summary else r.stdout[-300:] + r.stderr[-300:], tree is not None, executed)
    finally:
        try: os.unlink(xml)
        except OSError: pass
class CollectionFailed(Exception): pass
def known_tests():
    """{identity (file::Class::name): frozenset of collected PARAMETER ids ("" for an unparameterized test)} of every collected test in the candidate files. A failing collection command, a collection error line or an empty collection raises CollectionFailed: it is a table defect, never an empty-but-valid set."""
    r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--collect-only"] + [os.path.join(ROOT, "tests", "trk_stage_a", t) for t in TESTS], capture_output=True, text=True, cwd=ROOT, timeout=300)
    return _parse_collection(r.returncode, r.stdout)
def _parse_collection(rc, stdout):
    if rc != 0: raise CollectionFailed("collection rc=%s" % rc)
    out = {}
    for l in stdout.splitlines():
        if l.startswith("ERROR"): raise CollectionFailed("collection error line: " + l[:120])
        if "::" not in l: continue
        f, *rest = l.strip().split("::"); last = rest[-1]; param = ""
        if "[" in last and last.endswith("]"): last, param = last[:last.index("[")], last[last.index("[") + 1:-1]
        ident = "%s::%s" % (os.path.basename(f), "::".join([x.split("[")[0] for x in rest[:-1]] + [last])); out.setdefault(ident, set()).add(param)
    if not out: raise CollectionFailed("empty collection")
    return {k: frozenset(v) for k, v in out.items()}
def resolve(intended, collected):
    """Maps each bare intended function name to ALL collected identities with that name (the store tests run under two backends); an unmatched name is a table defect. Returns (ids, unknown)."""
    ids, unknown = [], []
    for n in intended:
        hit = sorted(i for i in collected if i.split("::")[-1] == n)
        if hit: ids += hit
        else: unknown.append(n)
    return ids, unknown
def classify(intended_ids, run, name=""):
    """Returns (class, detail). Fail closed: no junit report, an intended identity absent from the report (substituted/not run) or skipped is INFRA, not a catch."""
    if run.rc not in (0, 1) or run.errors or not run.have_report: return "INFRA", "rc=%s %s" % (run.rc, "; ".join(run.errors[:2]) or ("NO_REPORT" if not run.have_report else ""))      # absent/malformed evidence is INFRA FIRST, never SURVIVED
    cov = coverage_defect(run)
    if cov: return "INFRA", "COVERAGE " + cov          # R57 amendment 4: every phase, not only baseline/final, must have executed everything collected
    missing = [i for i in intended_ids if i not in run.outcomes]
    if missing: return "INFRA", "EVIDENCE_MISSING " + missing[0]
    skipped = [i for i in intended_ids if run.outcomes[i] == "skipped"]
    if skipped: return "INFRA", "INTENDED_SKIPPED " + skipped[0]
    if run.rc == 0: return "SURVIVED", ""
    hit = {i: run.outcomes[i] for i in intended_ids if run.outcomes[i] not in ("pass", "skipped")}
    if not hit: return ("CAUGHT_OTHER" if any(k not in ("pass", "skipped") for k in run.outcomes.values()) else "INFRA"), "no intended identity failed"
    kinds = {"assertion" if k == "assertion" else "error" for k in hit.values()}; observed = "assertion" if kinds == {"assertion"} else ("error" if kinds == {"error"} else "both")
    declared = EXPECTED_KIND.get(name, "assertion")
    if observed != declared: return "KIND_MISMATCH", "observed %s, declared %s: %s" % (observed, declared, "; ".join("%s (%s)" % x for x in sorted(hit.items())[:3]))
    return ("CAUGHT_INTENDED" if observed == "assertion" else "CAUGHT_INTENDED_BY_DECLARED_ERROR"), observed
def clean_run_defect(intended_ids, run):
    """None only when a run is valid evidence of an UNMUTATED, fully passing tree: rc 0, a report was produced, no report/collection errors, and EVERY intended identity is present and passed (not missing, skipped, substituted or failed). Used for the initial baseline AND the final run, so the final evidence cannot be weaker than the first."""
    if run.rc != 0 or not run.have_report or run.errors: return "rc=%s have_report=%s errors=%s" % (run.rc, run.have_report, "; ".join(run.errors[:2]))
    bad = [(i, run.outcomes.get(i, "MISSING")) for i in intended_ids if run.outcomes.get(i) != "pass"]
    if bad: return "intended identity not passed: %s=%s" % bad[0]
    cov = coverage_defect(run)
    if cov: return cov
    other = [i for i, k in run.outcomes.items() if k not in ("pass", "skipped")]
    if other: return "failing test in a clean run: " + other[0]
    return None
CAUGHT = ("CAUGHT_INTENDED", "CAUGHT_INTENDED_BY_DECLARED_ERROR")
def main():
    global _KNOWN
    try: return _main()
    finally: _KNOWN = None          # the collected-identity set belongs to ONE sweep; it never leaks into a later caller or unit double
def _main():
    allow_dirty = "--allow-dirty" in sys.argv; only = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]          # --only=<substring> (repeatable) restricts the MUTATIONS run (a trial aid; the exact-head run uses none)
    paths = ["stage_a/tracker/registry_candidate_synthetic", "tests/trk_stage_a", "tools/r57_registry_golden.py"]
    dirty = git("status", "--porcelain", "--", *paths)
    print("PROVENANCE head=%s tree=%s" % (git("rev-parse", "HEAD"), git("rev-parse", "HEAD^{tree}")))
    print("EXACT_HEAD_RUN = %s" % ("YES (candidate paths clean)" if not dirty else "NO (uncommitted changes in candidate paths)"))
    if dirty and not allow_dirty: print(dirty); print("refusing: uncommitted changes (use --allow-dirty for a pre-commit trial)"); return 2
    originals = {os.path.basename(p): blob(p) for p in (CH, OB, WI, ST, IF)}
    global _KNOWN
    try: kt = known_tests()
    except (CollectionFailed, subprocess.TimeoutExpired) as e: print("SWEEP TABLE DEFECT: the collection command failed (%s); no identity set, no result" % e); return 5
    _KNOWN = kt; resolved = {}; unknown = []
    rows_to_run = [m for m in M if not only or any(o in m[0] for o in only)]
    for row in M:
        ids, unk = resolve(row[4], kt); resolved[row[0]] = ids; unknown += unk
    if unknown or sorted(set(EXPECTED_KIND) - {m[0] for m in M}): print("SWEEP TABLE DEFECT: intended names that are not collected test functions, or EXPECTED_KIND entries naming no mutation:"); [print("  ", u) for u in sorted(set(unknown))]; return 5
    all_ids = sorted({i for ids in resolved.values() for i in ids}); base = pytest(); print("BASELINE rc=%d %s" % (base.rc, base.summary))
    why = clean_run_defect(all_ids, base)
    if why: print("baseline is not clean evidence: no mutation result can be trusted (%s)" % why); return 3
    rows = []
    for name, path, old, new, expected in rows_to_run:
        src = open(path, encoding="utf-8").read()
        if src.count(old) != 1: rows.append((name, "INFRA", "pattern not unique/absent in " + os.path.basename(path))); continue
        before = blob(path); tmp = tempfile.mkdtemp(); backup = os.path.join(tmp, "orig"); shutil.copy2(path, backup)
        try:
            open(path, "w", encoding="utf-8").write(src.replace(old, new))
            try:
                run = pytest(); cls, detail = classify(resolved[name], run, name)
                fired = ["%s (%s)" % (i, run.outcomes[i]) for i in resolved[name] if run.outcomes.get(i) not in (None, "pass", "skipped")]
                rows.append((name, cls, "; ".join(fired) if fired else detail or run.summary))
            except subprocess.TimeoutExpired: rows.append((name, "INFRA", "timeout"))
        finally:
            shutil.copy2(backup, path); shutil.rmtree(tmp)
        if blob(path) != before: print("RESTORE FAILED for", name); return 4
    for n, c, t in rows: print("%-34s %s  [%s]" % (c, n, t[:600]))
    bad = [r for r in rows if r[1] not in CAUGHT]
    fin = pytest(); rc = fin.rc; print("\nFINAL BASELINE rc=%d %s" % (rc, fin.summary)); final_why = clean_run_defect(all_ids, fin)
    if final_why: print("FINAL RUN IS NOT CLEAN EVIDENCE: %s" % final_why)
    unchanged = all(blob(p) == originals[os.path.basename(p)] for p in (CH, OB, WI, ST, IF)); print("SOURCE HASHES UNCHANGED = %s" % unchanged)
    byc = {c: sum(1 for r in rows if r[1] == c) for c in sorted({r[1] for r in rows})}
    print("%d mutations: %d caught (%s), %d other" % (len(rows), len(rows) - len(bad), ", ".join("%s=%d" % x for x in byc.items()), len(bad)))
    return 0 if (not bad and final_why is None and unchanged) else 1
if __name__ == "__main__": sys.exit(main())
