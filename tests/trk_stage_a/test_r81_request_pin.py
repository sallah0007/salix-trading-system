"""R81 F03/F04 (TR-05/06): the REQUEST_SCHEMA_VERSION and the BUILD_BOUND fields the order PINNED at creation, across the actual Composer `accept_build_start` and `TrackerPipeline.run` (admission) with the order evidence. Repair: `build_gate.accept_build_start` refuses a contradicting restatement of the stored schema version; `quant_intake_adapter._check_order_local_contract` compares the record's (and the build output's) pinned fields where the order stored them. Legacy orders that never stored a field create no key; omissions are not contradictions. SIM; CODER_AUTHORED_EXECUTION.
R80 reproduction (Manager): schema version '2' only in build_output, only in request_record, both, or removed from build_output, and EXPECTED_DELIVERY_CONTRACT drift all ACCEPTED (claim CONSUMED, +6 store keys); accept_build_start accepted dict(br(), REQUEST_SCHEMA_VERSION='2')."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker import quant_intake_adapter as QA
from .test_r56_order_local_contract_pipeline import world, pk
from .test_r29_intake_order import br, issue, Rig
from .test_r53_row_route_delivery import code

def bo(p): return p.build_output
def run(rig, p): return rig.pipe.run(p)
def pins(o): return sorted(c for d, c in o.failures if "PINNED" in c)

class Pin(unittest.TestCase):
    def refused_without_effect(self, mk, want):
        rig, oid, r = world(); before = dict(rig.raw_store._d); p = mk(oid, r); o = run(rig, p)
        self.assertFalse(o.accepted_ok); self.assertEqual(pins(o), want); self.assertEqual(rig.raw_store._d, before); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1")); self.assertEqual(rig.claims.lineage(oid, "REQ-1"), ["ORDER_ISSUED"])
        o = run(rig, pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, o.failures); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")          # exact restoration on the SAME world accepts
    def test_1_record_version_drift_is_refused_before_any_effect(self):
        self.refused_without_effect(lambda oid, r: pk(oid, dict(r, REQUEST_SCHEMA_VERSION="2")), ["ORDER_PINNED_FIELD_DIFFERS:REQUEST_SCHEMA_VERSION"])
    def test_2_build_output_version_drift_is_refused(self):
        def mk(oid, r): p = pk(oid, copy.deepcopy(r)); p.build_output["REQUEST_SCHEMA_VERSION"] = "2"; return p
        self.refused_without_effect(mk, ["ORDER_PINNED_BUILD_OUTPUT_SCHEMA_VERSION_DIFFERS"])
    def test_3_both_copies_drifted_refuse_for_the_record_and_the_output(self):
        def mk(oid, r): p = pk(oid, dict(r, REQUEST_SCHEMA_VERSION="2")); p.build_output["REQUEST_SCHEMA_VERSION"] = "2"; return p
        self.refused_without_effect(mk, ["ORDER_PINNED_BUILD_OUTPUT_SCHEMA_VERSION_DIFFERS", "ORDER_PINNED_FIELD_DIFFERS:REQUEST_SCHEMA_VERSION"])
    def test_4_a_build_output_without_the_version_is_unchanged_no_key_is_created(self):
        rig, oid, r = world(); p = pk(oid, copy.deepcopy(r)); p.build_output.pop("REQUEST_SCHEMA_VERSION", None); o = run(rig, p); self.assertTrue(o.accepted_ok, o.failures); self.assertNotIn("REQUEST_SCHEMA_VERSION", p.build_output)      # the output copy is required to AGREE only when present (s27 group 2 token); not every request key belongs in the output
    def test_5_expected_delivery_contract_and_the_other_pinned_fields_drift_is_refused(self):
        for k in ("EXPECTED_DELIVERY_CONTRACT", "CANDIDATE_IDENTITY", "OUTCOME_INFORMATION_ACCESS"):
            rig, oid, r = world(); self.assertIn(k, r, k)                                                                      # the key is really in the record (not vacuous)
            o = run(rig, pk(oid, dict(r, **{k: "drift"}))); self.assertFalse(o.accepted_ok, k); self.assertIn("ORDER_PINNED_FIELD_DIFFERS:" + k, pins(o), k)
    def test_6_types_and_aliases_are_exact_a_non_str_or_subclass_value_is_a_difference(self):
        class S(str): pass
        for bad in (b"1", bytearray(b"1"), 1, ["1"], None, S("2")):
            rig, oid, r = world(); o = run(rig, pk(oid, dict(r, REQUEST_SCHEMA_VERSION=bad))); self.assertFalse(o.accepted_ok, repr(bad))
        rig, oid, r = world(); self.assertTrue(run(rig, pk(oid, dict(r, REQUEST_SCHEMA_VERSION="1"))).accepted_ok)                    # control: the equal pinned text accepts
    def test_7_allowed_inputs_drift_is_still_refused_cleanly_and_unchanged(self):
        rig, oid, r = world(); o = run(rig, pk(oid, dict(r, ALLOWED_INPUTS="unrelated"))); self.assertEqual(sorted(c for d, c in o.failures if c.startswith("ORDER_LOCAL")), ["ORDER_LOCAL_CONTRACT_DIFFERS:ALLOWED_INPUTS"])
    def test_8_a_legacy_order_that_never_stored_the_fields_creates_no_key_and_is_unchanged(self):
        fails = []; p = pk("o", dict(world()[2])); QA._check_order_local_contract(p, lambda oid: {}, lambda d, c: fails.append(c))
        self.assertNotIn("ORDER_PINNED", ",".join(fails)); fails.clear()
        oc = {"REQUEST_SCHEMA_VERSION": "1"}; QA._check_order_local_contract(pk("o", dict(world()[2], REQUEST_SCHEMA_VERSION="3")), lambda oid: oc, lambda d, c: fails.append(c)); self.assertIn("ORDER_PINNED_FIELD_DIFFERS:REQUEST_SCHEMA_VERSION", fails)
        self.assertEqual(oc, {"REQUEST_SCHEMA_VERSION": "1"})                                                                          # the readback was not mutated
    def test_9_accept_build_start_refuses_a_contradicting_version_and_accepts_equal_absent_and_unknown_orders_held(self):
        rig, oid, r = world(); c = rig.claims
        self.assertEqual(code(abs_, c, oid, dict(br(), REQUEST_SCHEMA_VERSION="2")), "COMPOSER_BUILD_DIFFERS_FROM_ORDER")                  # was ACCEPTED on R80
        for bad in (b"1", bytearray(b"1"), 1): self.assertEqual(code(abs_, c, oid, dict(br(), REQUEST_SCHEMA_VERSION=bad)), "COMPOSER_BUILD_DIFFERS_FROM_ORDER", repr(bad))
        self.assertIsNotNone(abs_(c, oid, dict(br(), REQUEST_SCHEMA_VERSION="1"))); self.assertIsNotNone(abs_(c, oid, br()))             # equal restatement and the existing non-restating callers accept
        self.assertEqual(code(abs_, c, "forged", dict(br(), REQUEST_SCHEMA_VERSION="1")), "COMPOSER_BUILD_WITHOUT_TRACKER_ORDER")
