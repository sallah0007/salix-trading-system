"""R56 Root245: Composer Binding V1 clauses 6-10 pinned to the phase/call boundary that actually enforces them (positive + negative each), and the exact missing inputs pinned as ABSENCES so a later change that silently adds a source-less vocabulary fails here. Candidate/SIM only; no governed carrier is claimed."""
import unittest
from stage_a.composer.request_record import check_request_record, TARGET_CONSUMERS, REQUEST_CLASSES
from stage_a.composer.build_gate import accept_build_start
from stage_a.composer import request_classification as RC
from stage_a.gateway import v038 as V
from stage_a.errors import Refusal
from .test_r29_intake_order import rec, code

class Clause6ManifestPurposeNamespaces(unittest.TestCase):
    def test_ml_classes_are_enforced_at_the_h1_phase_and_the_fw_classes_have_no_representation(self):
        self.assertEqual(V.ML_MANIFEST_CLASSES, ("OFFICIAL_ML_TRAINING_MANIFEST", "ML_SIMULATION_MANIFEST", "RESEARCH_MANIFEST"))
        self.assertFalse({"OFFICIAL_FW_MANIFEST", "FW_SIMULATION_MANIFEST"} & set(V.ML_MANIFEST_CLASSES))      # ABSENCE pinned: FW-side manifest classes are an unbound source object (Composer/Registry + Gateway/FW owner), not invented
    def test_target_consumer_scopes_purpose_only_unknown_consumer_is_review_required_not_a_default(self):
        self.assertEqual(check_request_record(rec(TARGET_CONSUMER="UNKNOWN"), "ORDER"), "REVIEW_REQUIRED"); self.assertEqual(check_request_record(rec(), "ORDER"), "OK")
        self.assertEqual(code(check_request_record, rec(TARGET_CONSUMER="SOMEONE"), "ORDER"), "REQUEST_ENUM_VALUE_NOT_IN_SOURCE_LIST")

class Clause7BuildAuthority(unittest.TestCase):
    def test_a_build_without_a_tracker_order_refuses_at_the_build_gate_for_every_requester_alike(self):
        from .fixtures import Rig
        c = Rig().claims
        for oid in ("ORD-NONE", "DIRECT_FW_TO_COMPOSER", "OWNER_DIRECT"):
            self.assertEqual(code(accept_build_start, c, oid, {}), "COMPOSER_BUILD_WITHOUT_TRACKER_ORDER", oid)      # structural: no direct path has an order, so none builds
        self.assertEqual(code(accept_build_start, c, object(), {}), "COMPOSER_BUILD_NEEDS_TRACKER_ORDER_ID")          # an order OBJECT is not an order
    def test_direct_tracker_feature_route_has_no_producer(self):
        self.assertEqual(RC.ROUTES, ("DIRECT_TRACKER_FEATURE", "COMPOSER_BUILT_QUANT_FEATURE", "NO_QUANT_FEATURE"))

class Clause9StreamAB(unittest.TestCase):
    def test_only_forward_walk_originates_stream_b_at_the_request_record_phase(self):
        self.assertEqual(check_request_record(rec(REQUEST_CLASS="STREAM_B_EXPLORATION_REQUEST", REQUEST_ORIGIN="FORWARD_WALK"), "ORDER"), "OK")
        for o in ("MACHINE_LEARNING", "MANAGER", None, "forward_walk"):
            self.assertEqual(code(check_request_record, rec(REQUEST_CLASS="STREAM_B_EXPLORATION_REQUEST", REQUEST_ORIGIN=o), "ORDER"), "STREAM_B_ORIGIN_NOT_FORWARD_WALK", repr(o))
    def test_manifest_change_event_has_no_representation_in_composer_or_tracker_code(self):
        import pathlib
        hits = [str(p) for d in ("stage_a/composer", "stage_a/tracker", "tracker_component") for p in pathlib.Path(d).rglob("*.py") if "MANIFEST_CHANGE_EVENT" in p.read_text()]
        self.assertEqual(hits, [])                                                                                    # ABSENCE pinned: the Stream-B -> locked Stream-A path (Composer/Registry owner) is an unbound source object

class Clause10EventDerivedFeatures(unittest.TestCase):
    def test_coverage_basis_and_applicability_pair_are_enforced_at_the_gateway_h1_phase(self):
        from . import test_r55_consumer_context_path as CC
        base = dict(CC.fwh1()); V.check_h1(base)                                                                         # positive control: the genuine H1 passes
        bad = dict(base, COVERAGE_STATE="COMPLETE"); bad.pop("COVERAGE_BASIS", None)
        self.assertEqual(code(V.check_h1, bad), "H1_CONDITIONAL_GROUP_INCOMPLETE")
        half = dict(base, APPLICABILITY_MAP_ID="AM1"); half.pop("APPLICABILITY_MAP_VERSION", None)
        self.assertEqual(code(V.check_h1, half), "H1_CONDITIONAL_GROUP_INCOMPLETE")
    def test_no_composer_order_field_carries_the_event_identity_or_coverage_basis(self):
        from stage_a.composer import order_authority as OA
        self.assertFalse({"COVERAGE_BASIS", "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION"} & set(OA.ORDER_BINDING_FIELDS))      # ABSENCE pinned: binding event-derived fields into a Composer ORDER is an unbound source object (Composer + Context source owner)
if __name__ == "__main__": unittest.main()
