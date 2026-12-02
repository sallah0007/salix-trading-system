"""R56 Root247: the order's applicable consumer-local contract (TEMPORAL_EVIDENCE_CONTRACT, VINTAGE_MODE, ALLOWED_INPUTS, ...) read back at Tracker intake against the package's request record, same order: matched / drift / missing / extra / restoration. Opt-in supplied readback (ClaimService.verified_order); candidate/SIM; no value grammar invented (values compared as opaque supplied values); manifest-input vs ALLOWED_INPUTS relation stays held."""
import copy, unittest
from stage_a.tracker.quant_intake_adapter import admit
from .fixtures import Rig, package, SIM_CONF
from .test_r29_intake_order import rec, issue
FIELDS = ("TEMPORAL_EVIDENCE_CONTRACT", "VINTAGE_MODE", "ALLOWED_INPUTS")

def world(order_rec=None):
    rig = Rig(); c = rig.claims; oid = issue(c, order_rec or rec())["order_id"]
    return c, oid, (lambda o: c.verified_order(o).constraints)
def run(oid, readback, record):
    return admit(package(order_id=oid, request_record=record), accepted_fit_generations={}, conformance=SIM_CONF, order_contract_of=readback)
def ocl(a): return sorted(c for d, c in a.failed if d == "REQUEST_RECORD" and c.startswith("ORDER_LOCAL_CONTRACT"))

class SameOrder(unittest.TestCase):
    def test_matched_record_has_no_order_local_failure_and_without_readback_admission_is_unchanged(self):
        c, oid, rb = world(); self.assertEqual(ocl(run(oid, rb, rec())), [])
        legacy = admit(package(order_id=oid, request_record=rec(ALLOWED_INPUTS="DRIFTED")), accepted_fit_generations={}, conformance=SIM_CONF); self.assertEqual(ocl(legacy), [])        # opt-in only
    def test_drift_in_each_field_is_refused_by_name_and_exact_restoration_passes(self):
        c, oid, rb = world()
        for f in FIELDS:
            self.assertEqual(ocl(run(oid, rb, rec(**{f: "drifted"}))), ["ORDER_LOCAL_CONTRACT_DIFFERS:" + f], f)
            self.assertEqual(ocl(run(oid, rb, rec())), [], f)                                                              # restoration: the exact order values pass again
    def test_missing_field_is_refused_by_name(self):
        c, oid, rb = world()
        for f in FIELDS:
            r = rec(); del r[f]; self.assertIn("ORDER_LOCAL_CONTRACT_OMITS:" + f, ocl(run(oid, rb, r)), f)
    def test_a_local_field_the_order_never_bound_is_refused_and_prefixed_orders_are_read_in_their_stored_shape(self):
        c, oid, rb = world(); self.assertEqual(ocl(run(oid, rb, rec(**{"ML_LOCAL:SCOPE": "x"}))), ["ORDER_LOCAL_CONTRACT_DIFFERS:ML_LOCAL:SCOPE"])
        from .test_r31_order_lifecycle import prefixed
        c2, oid2, rb2 = world(prefixed("FW_LOCAL")); self.assertEqual(ocl(run(oid2, rb2, prefixed("FW_LOCAL"))), [])
        F = ("CAUSAL_BOUNDARY_DECISION_T", "SCOPE", "TEMPORAL_EVIDENCE_CONTRACT", "VINTAGE_MODE", "CAUSAL_FEATURE_AVAILABILITY", "ALLOWED_INPUTS", "FORBIDDEN_INPUTS")
        self.assertEqual(ocl(run(oid2, rb2, rec())), sorted(["ORDER_LOCAL_CONTRACT_OMITS:FW_LOCAL:" + f for f in F] + ["ORDER_LOCAL_CONTRACT_DIFFERS:" + f for f in F]))      # no plain-vs-prefixed precedence is invented
    def test_unreadable_or_malformed_readback_holds_and_a_forged_equal_value_is_not_equal(self):
        c, oid, rb = world()
        def boom(o): raise RuntimeError("x")
        self.assertEqual(ocl(run(oid, boom, rec())), ["ORDER_LOCAL_CONTRACT_READBACK_HELD"]); self.assertEqual(ocl(run(oid, lambda o: None, rec())), ["ORDER_LOCAL_CONTRACT_READBACK_MALFORMED"])
        class S(str):
            def __eq__(s, o): return True
            __hash__ = str.__hash__
        self.assertEqual(ocl(run(oid, rb, rec(ALLOWED_INPUTS=S("different")))), ["ORDER_LOCAL_CONTRACT_DIFFERS:ALLOWED_INPUTS"])      # canonical bytes, not == (a forged __eq__ cannot match)
    def test_a_foreign_order_id_reads_back_nothing_it_can_match(self):
        c, oid, rb = world()
        def rb_foreign(o): return c.verified_order("ORD-NOT-ISSUED").constraints
        self.assertEqual(ocl(run(oid, rb_foreign, rec())), ["ORDER_LOCAL_CONTRACT_READBACK_HELD"])
if __name__ == "__main__": unittest.main()
