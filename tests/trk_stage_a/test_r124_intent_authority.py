"""R124 S1-1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on 7d5bff39: side_rec('MACHINE_LEARNING', REQUEST_CLASS='STREAM_B_EXPLORATION_REQUEST') is held only because its REQUEST_ORIGIN is not FORWARD_WALK; changing ONLY REQUEST_ORIGIN='FORWARD_WALK' (ML requester type, id, context and target retained) was admitted, issued, accepted at build start and CONSUMED by the strict pipeline. Rule: Stream B exploration (A scheduled 15 min, B on-demand research) is owned by FORWARD_WALK alone; ML regular work goes through its own Consumer Gateway and ML research through the GOVERNED intake; requester authority, target, purpose, origin and route must agree before issue, reuse, association, build, return, restore and consumption. Nothing is cross-filled or promoted."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.composer import request_record as RR, order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker import quant_intake_adapter as QA
from .fixtures import Rig
from .test_r29_intake_order import rec, issue, br
from .test_r106_intake import side_rec
from .test_r56_order_local_contract_pipeline import pk, package, admit, SIM_CONF
STREAM_B = dict(REQUEST_CLASS="STREAM_B_EXPLORATION_REQUEST")
def code(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
class Record(unittest.TestCase):
    def test_1_the_reproduced_ml_stream_b_request_with_a_forward_walk_origin_is_refused(self):
        r = side_rec("MACHINE_LEARNING", REQUEST_ORIGIN="FORWARD_WALK", **STREAM_B)
        self.assertEqual(code(RR.check_request_record, r, "ORDER"), "STREAM_B_REQUESTER_NOT_FORWARD_WALK")
        self.assertEqual(code(RR.check_request_record, r, "PROPOSAL"), "STREAM_B_REQUESTER_NOT_FORWARD_WALK")
    def test_2_every_stream_b_field_must_agree_with_forward_walk_ownership(self):
        for k, v in (("REQUESTER_TYPE", "MACHINE_LEARNING"), ("TARGET_CONSUMER", "MACHINE_LEARNING"), ("TARGET_CONSUMER", "BOTH"), ("TARGET_CONSUMER", "UNKNOWN"), ("REQUEST_ORIGIN", "MACHINE_LEARNING")):
            r = side_rec("FORWARD_WALK", **STREAM_B); r[k] = v; self.assertIsNotNone(code(RR.check_request_record, r, "ORDER"), (k, v))
    def test_2b_an_owner_or_manager_requester_with_a_forward_walk_origin_stays_valid_per_the_source_pins(self):
        for t in ("OWNER", "MANAGER"): self.assertEqual(RR.check_request_record(side_rec("FORWARD_WALK", REQUESTER_TYPE=t, **STREAM_B), "ORDER"), "OK", t)
    def test_3_the_four_legitimate_paths_stay_valid_and_are_not_cross_filled(self):
        a = side_rec("FORWARD_WALK", REQUEST_CONTEXT="FW_MANIFEST_NEED", REQUEST_CLASS="GOVERNED_INTAKE_REQUEST")      # FW A: scheduled 15 minute manifest need
        b = side_rec("FORWARD_WALK", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS", **STREAM_B)                                  # FW B: on-demand research
        m = side_rec("MACHINE_LEARNING")                                                                                # ML regular through its own Consumer Gateway (governed intake)
        mr = side_rec("MACHINE_LEARNING", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS")                                          # ML research through the governed intake (never Stream B)
        for n, r in (("A", a), ("B", b), ("ML", m), ("ML research", mr)): self.assertEqual(RR.check_request_record(r, "ORDER"), "OK", n)
        self.assertEqual(mr["REQUEST_CLASS"], "GOVERNED_INTAKE_REQUEST")
STRICT = QA.PIN_POLICY_STRICT_SIM
def registered(r, **over):
    """R125: an INDEPENDENT SIM registry entry for the requester of `r` (the values are copied from the record only to build the positive control; the negative controls change one field)"""
    a = {"status": "REGISTERED", "requester_id": r["REQUESTER_ID"], "requester_type": "FORWARD_WALK", "fw_conversion": True, "scope": r.get("SCOPE"), "purpose": r.get("PURPOSE_STATEMENT"), "hypothesis": r.get("IDEA_BASIS"), "original_issue": r.get("IDEA_ORIGIN")}
    a.update(over); return (lambda rid, a=a, me=r["REQUESTER_ID"]: a if rid == me else None)
def run_strict(r, resolver="auto"):
    """the exact TB74 sequence: Rig, admit pk with SIM_CONF, issue(strict_ack=True, subject_key), accept_build_start STRICT with the intent keys, strict pipeline run -> (stage that stopped, code) or ('CONSUMED', None)"""
    rig = Rig(); oid = OA.order_id_for("cand-1"); p = package(order_id=oid, request_record=copy.deepcopy(r))
    sk = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF).subject_key
    try: got = issue(rig.claims, copy.deepcopy(r), strict_ack=True, subject_key=sk, requester_authority=(registered(r) if resolver == "auto" else resolver))
    except Refusal as e: return rig, "ISSUE", e.code
    if got["status"] != "ISSUED": return rig, "ISSUE", (got["status"], tuple(got.get("reasons", ())))
    try: abs_(rig.claims, oid, dict(br(REQUEST_SCHEMA_VERSION="1"), **{k: r[k] for k in OA.INTENT_KEYS if k in r}), pin_policy=STRICT)
    except Refusal as e: return rig, "BUILD", e.code
    rig.pipe.use_order_pin_policy(STRICT); o = rig.pipe.run(pk(oid, copy.deepcopy(r)))
    if not o.accepted_ok: return rig, "RUN", sorted(c for d, c in o.failures)
    cl = rig.claims.claim("CLAIM:REQ-1"); return rig, "CONSUMED" if cl and cl["state"] == "CONSUMED" else "RUN_NOT_CONSUMED", None
class Pipeline(unittest.TestCase):
    def test_4_the_reproduced_request_is_not_issued_built_or_consumed(self):
        rig, stage, why = run_strict(side_rec("MACHINE_LEARNING", REQUEST_ORIGIN="FORWARD_WALK", **STREAM_B))
        self.assertEqual((stage, why), ("ISSUE", ("FAIL_CLOSED", ("STREAM_B_REQUESTER_NOT_FORWARD_WALK",)))); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"))
    def test_5_the_legitimate_requests_are_issued_built_and_consumed_and_never_cross_filled(self):
        for n, r in (("FW A", side_rec("FORWARD_WALK")), ("FW B", side_rec("FORWARD_WALK", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS", **STREAM_B)), ("ML", side_rec("MACHINE_LEARNING")), ("ML research", side_rec("MACHINE_LEARNING", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS"))):
            rig, stage, why = run_strict(r); self.assertEqual((stage, why), ("CONSUMED", None), n)
    def test_6_a_package_returned_under_another_owner_intent_is_not_built_or_consumed(self):
        r = side_rec("FORWARD_WALK", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS", **STREAM_B); rig = Rig(); oid = OA.order_id_for("cand-1"); sk = admit(package(order_id=oid, request_record=copy.deepcopy(r)), accepted_fit_generations=rig.fits, conformance=SIM_CONF).subject_key
        self.assertEqual(issue(rig.claims, copy.deepcopy(r), strict_ack=True, subject_key=sk, requester_authority=registered(r))["status"], "ISSUED"); abs_(rig.claims, oid, dict(br(REQUEST_SCHEMA_VERSION="1"), **{k: r[k] for k in OA.INTENT_KEYS if k in r}), pin_policy=STRICT); rig.pipe.use_order_pin_policy(STRICT)
        for ch in (dict(REQUESTER_TYPE="MACHINE_LEARNING"), dict(TARGET_CONSUMER="MACHINE_LEARNING"), dict(REQUEST_ORIGIN="MACHINE_LEARNING"), dict(REQUEST_CLASS="GOVERNED_INTAKE_REQUEST"), dict(REQUESTER_TYPE="MACHINE_LEARNING", TARGET_CONSUMER="MACHINE_LEARNING", REQUEST_CONTEXT="ML_DATASET_OR_MODEL_NEED")):
            before = dict(rig.raw_store._d); o = rig.pipe.run(pk(oid, dict(copy.deepcopy(r), **ch))); self.assertFalse(o.accepted_ok, ch); self.assertEqual(rig.raw_store._d, before, ch); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"), ch)
class Association(unittest.TestCase):
    def test_7_the_reproduced_request_is_not_attached_as_provenance_to_a_legitimate_order_either(self):
        rig = Rig(); c = rig.claims; fr = side_rec("FORWARD_WALK", REQUEST_CONTEXT="RESEARCH_HYPOTHESIS", **STREAM_B); first = issue(c, fr, requester_authority=registered(fr)); self.assertEqual(first["status"], "ISSUED")
        got = issue(c, side_rec("MACHINE_LEARNING", REQUEST_ORIGIN="FORWARD_WALK", **STREAM_B)); self.assertEqual(got["status"], "FAIL_CLOSED"); self.assertEqual(len(c.order_provenance(first["order_id"])), 0)
if __name__ == "__main__": unittest.main()
