"""R82 item 9 (F03/F04, TR-01/04-06): OMISSIONS of order-pinned fields. R81 left an omission unchanged (a contradiction-only default): the Manager reproduced that deleting REQUEST_SCHEMA_VERSION from the build output, or dropping EXPECTED_DELIVERY_CONTRACT from the record, is ACCEPTED (claim consumed, new stored keys). Default stays that way (LABELLED legacy: no adopted rule makes an omission a defect); the explicit versioned opt-in `SIM_STRICT_PINS_V1` (pipeline.use_order_pin_policy / accept_build_start(pin_policy=)) refuses an omission BEFORE any effect and holds an unknown policy label. SIMULATION; no source adoption; legacy unpinned orders unchanged."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker import quant_intake_adapter as QA
from .test_r56_order_local_contract_pipeline import world, pk
from .test_r29_intake_order import br
from .test_r53_row_route_delivery import code

STRICT = QA.PIN_POLICY_STRICT_SIM
def pins(o): return sorted(c for d, c in o.failures if "PINNED" in c or "PIN_POLICY" in c)
def no_effect(t, rig, oid, before):
    t.assertEqual(rig.raw_store._d, before); t.assertIsNone(rig.claims.claim("CLAIM:REQ-1")); t.assertEqual(rig.claims.lineage(oid, "REQ-1"), ["ORDER_ISSUED"])

class T(unittest.TestCase):
    def test_1_default_accepts_each_omission_the_reproduced_legacy_behaviour(self):
        for mk in (lambda oid, r: _no_out_version(pk(oid, copy.deepcopy(r))), lambda oid, r: pk(oid, {k: v for k, v in r.items() if k != "EXPECTED_DELIVERY_CONTRACT"})):
            rig, oid, r = world(); before = dict(rig.raw_store._d); o = rig.pipe.run(mk(oid, r)); self.assertTrue(o.accepted_ok, o.failures); self.assertNotEqual(rig.raw_store._d, before)       # legacy: consumed, effects written
    def test_2_strict_refuses_each_omission_before_any_effect_and_exact_restoration_accepts_on_the_same_world(self):
        cases = [(lambda oid, r: _no_out_version(pk(oid, copy.deepcopy(r))), ["ORDER_PINNED_BUILD_OUTPUT_SCHEMA_VERSION_MISSING"]),
                 (lambda oid, r: pk(oid, {k: v for k, v in r.items() if k != "EXPECTED_DELIVERY_CONTRACT"}), ["ORDER_PINNED_FIELD_MISSING:EXPECTED_DELIVERY_CONTRACT"]),
                 (lambda oid, r: pk(oid, {k: v for k, v in r.items() if k != "CANDIDATE_IDENTITY"}), ["ORDER_PINNED_FIELD_MISSING:CANDIDATE_IDENTITY"])]
        for mk, want in cases:
            rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); before = dict(rig.raw_store._d); o = rig.pipe.run(mk(oid, r))
            self.assertFalse(o.accepted_ok); self.assertEqual(pins(o), want); no_effect(self, rig, oid, before)
            o = rig.pipe.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, o.failures); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED")        # POSITIVE: the exact restored package accepts under strict on the SAME world
    def test_3_unknown_policy_label_is_held_before_effect_and_unknown_schema_version_is_a_difference(self):
        rig, oid, r = world(); rig.pipe.use_order_pin_policy("SIM_STRICT_PINS_V9"); before = dict(rig.raw_store._d); o = rig.pipe.run(pk(oid, copy.deepcopy(r)))
        self.assertFalse(o.accepted_ok); self.assertEqual(pins(o), ["ORDER_PIN_POLICY_UNKNOWN_HELD"]); no_effect(self, rig, oid, before)
        rig, oid, r = world(); rig.pipe.use_order_pin_policy(STRICT); o = rig.pipe.run(pk(oid, dict(r, REQUEST_SCHEMA_VERSION="99"))); self.assertIn("ORDER_PINNED_FIELD_DIFFERS:REQUEST_SCHEMA_VERSION", pins(o))
    def test_4_a_legacy_order_without_pins_is_unchanged_under_strict_and_aliases_do_not_matter(self):
        fails = []; r = dict(world()[2]); QA._check_order_local_contract(pk("o", r), lambda oid: {}, lambda d, c: fails.append(c), STRICT); self.assertNotIn("PINNED", ",".join(fails))
        oc = {"REQUEST_SCHEMA_VERSION": "1"}; snapshot = copy.deepcopy(oc); rr = {k: v for k, v in r.items() if k != "REQUEST_SCHEMA_VERSION"}; fails.clear()
        QA._check_order_local_contract(pk("o", rr), lambda oid: oc, lambda d, c: fails.append(c), STRICT); self.assertIn("ORDER_PINNED_FIELD_MISSING:REQUEST_SCHEMA_VERSION", fails); self.assertEqual(oc, snapshot)           # the readback is not mutated
        rr["REQUEST_SCHEMA_VERSION"] = "1"; p = pk("o", rr); caller = p.request_record; fails.clear(); QA._check_order_local_contract(p, lambda oid: oc, lambda d, c: fails.append(c), STRICT); self.assertEqual(caller, p.request_record)
    def test_5_build_gate_strict_refuses_an_omitted_schema_version_and_an_unknown_policy_default_unchanged(self):
        rig, oid, r = world(); good = br(REQUEST_SCHEMA_VERSION="1")
        self.assertIsNotNone(abs_(rig.claims, oid, dict(good), pin_policy=STRICT)); self.assertIsNotNone(abs_(rig.claims, oid, dict(good)))            # positive controls: restated and default
        omit = {k: v for k, v in good.items() if k != "REQUEST_SCHEMA_VERSION"}; self.assertIsNotNone(abs_(rig.claims, oid, dict(omit)))               # legacy default: an omission still passes
        self.assertEqual(code(lambda: abs_(rig.claims, oid, dict(omit), pin_policy=STRICT)), "COMPOSER_BUILD_OMITS_ORDER_CONSTRAINT")
        self.assertEqual(code(lambda: abs_(rig.claims, oid, dict(good), pin_policy="X")), "COMPOSER_BUILD_PIN_POLICY_UNKNOWN_HELD")
        self.assertEqual(code(lambda: abs_(rig.claims, oid, dict(good, REQUEST_SCHEMA_VERSION="2"), pin_policy=STRICT)), "COMPOSER_BUILD_DIFFERS_FROM_ORDER")
def _no_out_version(p): p.build_output.pop("REQUEST_SCHEMA_VERSION", None); return p
