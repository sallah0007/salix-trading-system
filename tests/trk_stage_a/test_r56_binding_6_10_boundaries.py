"""R56 Root245/247: Composer Binding V1 clauses 6-10 mapped to the phase/call boundary that enforces them. STRENGTH LABELS (Root247): clause 6 = ML enum tuple equality plus request-record enum controls only (the FW names are excluded from that tuple; no claim that no FW mechanism exists elsewhere); clause 7 = the no-order refusal (one case) plus the dispatcher route mapping; the same-candidate cross-target, issued-order positive and stored-constraint negative bodies are the ACTUAL R29/R31 tests linked in the record, not repeated here; clause 8 rests on the earlier #374/#377 pipeline/verdict bodies and adds nothing here; clause 9 = actual request-record FW-positive / foreign-origin negatives plus a LEXICAL literal scan (an observation, NOT a Stream-A adoption test; the adopted FW change carrier is held under the Composer consumer-specific manifest governance owner); clause 10 = an H1 presence/pair transition at the delivery boundary plus the Tracker-intake order-local-contract readback in test_r56_order_local_contract_readback.py. Candidate/SIM only; no governed carrier is claimed."""
import unittest
from stage_a.composer.request_record import check_request_record, TARGET_CONSUMERS, REQUEST_CLASSES
from stage_a.composer.build_gate import accept_build_start
from stage_a.composer import request_classification as RC
from stage_a.gateway import v038 as V
from stage_a.errors import Refusal
from .test_r29_intake_order import rec, code

class Clause6ManifestPurposeNamespaces(unittest.TestCase):
    def test_ml_class_tuple_equality_and_fw_class_names_are_not_members_of_it(self):
        self.assertEqual(V.ML_MANIFEST_CLASSES, ("OFFICIAL_ML_TRAINING_MANIFEST", "ML_SIMULATION_MANIFEST", "RESEARCH_MANIFEST"))
        self.assertFalse({"OFFICIAL_FW_MANIFEST", "FW_SIMULATION_MANIFEST"} & set(V.ML_MANIFEST_CLASSES))      # lexical membership only: where FW-side manifest classes are governed is the Composer consumer-specific manifest owner's (p482-486); an absent token here is not proof that no mechanism exists elsewhere
    def test_target_consumer_scopes_purpose_only_unknown_consumer_is_review_required_not_a_default(self):
        self.assertEqual(check_request_record(rec(TARGET_CONSUMER="UNKNOWN"), "ORDER"), "REVIEW_REQUIRED"); self.assertEqual(check_request_record(rec(), "ORDER"), "OK")
        self.assertEqual(code(check_request_record, rec(TARGET_CONSUMER="SOMEONE"), "ORDER"), "REQUEST_ENUM_VALUE_NOT_IN_SOURCE_LIST")

class Clause7BuildAuthority(unittest.TestCase):
    def test_a_build_with_no_tracker_order_refuses_at_the_build_gate(self):
        from .fixtures import Rig
        c = Rig().claims
        self.assertEqual(code(accept_build_start, c, "ORD-NONE", {}), "COMPOSER_BUILD_WITHOUT_TRACKER_ORDER")             # ONE case (the id strings are not distinct requester paths); the issued-order positive, same-candidate cross-target and stored-constraint negatives are the actual tests: test_r29_intake_order.TrackerIssuedOrder.test_same_candidate_other_consumer_attaches_provenance_but_changed_constraints_are_not_coalesced / test_build_gate_verifies_the_claim_order_and_requires_every_constraint and test_r31_order_lifecycle.PrefixedLocalContract
        self.assertEqual(code(accept_build_start, c, object(), {}), "COMPOSER_BUILD_NEEDS_TRACKER_ORDER_ID")          # an order OBJECT is not an order
    def test_route_dispatcher_maps_adapter_outcomes_and_never_returns_direct_tracker_feature(self):
        from stage_a.tracker import quant_intake_adapter as A
        self.assertEqual(RC.route_from_adapter(A.QUANT_FEATURE), "COMPOSER_BUILT_QUANT_FEATURE"); self.assertEqual(RC.route_from_adapter(A.NO_QUANT_FEATURE), "NO_QUANT_FEATURE")
        for bad in (A.FAILED_REQUESTED_BUILD, "DIRECT_TRACKER_FEATURE", "x", None): self.assertIn(code(RC.route_from_adapter, bad), ("FAILED_BUILD_NOT_ROUTABLE", "UNKNOWN_CLASSIFICATION"), repr(bad))      # the dispatcher is CALLED; nothing it receives can produce the DIRECT route (no source defines its predicate)

class Clause9StreamAB(unittest.TestCase):
    def test_only_forward_walk_originates_stream_b_at_the_request_record_phase(self):
        self.assertEqual(check_request_record(rec(REQUEST_CLASS="STREAM_B_EXPLORATION_REQUEST", REQUEST_ORIGIN="FORWARD_WALK"), "ORDER"), "OK")
        for o in ("MACHINE_LEARNING", "MANAGER", None, "forward_walk"):
            self.assertEqual(code(check_request_record, rec(REQUEST_CLASS="STREAM_B_EXPLORATION_REQUEST", REQUEST_ORIGIN=o), "ORDER"), "STREAM_B_ORIGIN_NOT_FORWARD_WALK", repr(o))
    def test_literal_scan_manifest_change_event_token_in_composer_tracker_directories(self):
        import pathlib
        hits = [str(p) for d in ("stage_a/composer", "stage_a/tracker", "tracker_component") for p in pathlib.Path(d).rglob("*.py") if "MANIFEST_CHANGE_EVENT" in p.read_text()]
        self.assertEqual(hits, [])                                                                                    # LEXICAL observation only (not a Stream-A adoption test): Composer p482-486 puts consumer-specific manifest/configuration governance, specifically FW for the governed change event / new locked FW manifest, with the FW/Composer owners; the adopted FW change carrier and the Tracker's blocked handoff sit under that boundary. An absent token is not the absence of a mechanism

class Clause10EventDerivedFeatures(unittest.TestCase):
    def test_coverage_basis_and_applicability_pair_are_enforced_at_the_gateway_h1_phase(self):
        from . import test_r55_consumer_context_path as CC
        base = dict(CC.fwh1()); V.check_h1(base)                                                                         # positive control: the genuine H1 passes
        bad = dict(base, COVERAGE_STATE="COMPLETE"); bad.pop("COVERAGE_BASIS", None)
        self.assertEqual(code(V.check_h1, bad), "H1_CONDITIONAL_GROUP_INCOMPLETE")
        half = dict(base, APPLICABILITY_MAP_ID="AM1"); half.pop("APPLICABILITY_MAP_VERSION", None)
        self.assertEqual(code(V.check_h1, half), "H1_CONDITIONAL_GROUP_INCOMPLETE")
    def test_order_binding_fields_do_not_name_event_coverage_fields_and_the_applicable_local_contract_is_read_back_elsewhere(self):
        from stage_a.composer import order_authority as OA
        self.assertFalse({"COVERAGE_BASIS", "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION"} & set(OA.ORDER_BINDING_FIELDS))      # only three top-level order fields are excluded here; the applicable TEMPORAL_EVIDENCE_CONTRACT / VINTAGE_MODE / ALLOWED_INPUTS are consumer-local ORDER fields and are matched/drift/missing/restoration-tested at Tracker intake in test_r56_order_local_contract_readback.py
if __name__ == "__main__": unittest.main()
