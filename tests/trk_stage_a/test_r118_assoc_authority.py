"""R119 AMENDMENT (21 Dec 2026): test_1 below originally REQUIRED the valid retry after a conflicting seed to be ATTACHED_AS_PROVENANCE and the verified view to gain the entry (that oracle is preserved in git history at 0d7d13fd). R119 overturned it: appending a clean record over conflicting same-intent history created new authority and the claim was consumed. test_1 now requires REVIEW_REQUIRED with zero writes; the full matrix is test_r119_assoc_history."""
"""R118 item 2 (R117/4-5, 02a/b, #190/#201/#203/#205-207; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 76d12096: `issue_order` answered ATTACHED_EXISTING_IDEMPOTENT whenever ANY stored association carried the same nested intent, whatever authority it had been attached under. After a seeded association (via `ClaimService.attach_provenance`) with absent authority, an OTHER issuer, a WRONG source or expiry 0, the valid strict_ack retry was reported idempotent while the verified `ORDER_ASSOCIATIONS` stayed EMPTY (use then blocked). WHY MISSED: R115/R116 tests seeded unauthorised entries and checked only that USE was blocked, never the status the valid retry received. FIX: an idempotent answer needs a stored association whose complete typed context (requester, target, constraints, intent AND authority) equals this request's; otherwise the valid association is attached (one append) or the result is a conflict, never a false retry."""
import copy, unittest
from stage_a.composer import order_authority as OA
from tracker_component.claims import ClaimService
from .fixtures import Rig, ANCHOR
from .test_r106_intake import side_rec
from .test_r29_intake_order import issue

SEEDS = {"absent_authority": lambda a: None, "other_issuer": lambda a: dict(a, issued_by="OTHER"), "wrong_source": lambda a: dict(a, source_binding_hash="SRC-OTHER"), "expiry_0": lambda a: dict(a, valid_until_seq=0)}
GOOD = dict(issued_by="MANAGER", source_binding_hash="SRC-BINDING-1", valid_until_seq=None)
def seed(c, oid, r, how):
    ctx = {"requester_id": r["REQUESTER_ID"], "requester_type": r["REQUESTER_TYPE"], "target_consumer": r["TARGET_CONSUMER"], "constraints": c.order(oid)["constraints"], "intent": {k: r[k] for k in OA.INTENT_KEYS if k in r}}
    a = SEEDS[how](dict(GOOD))
    if a is not None: ctx["authority"] = a
    c.attach_provenance(oid, ctx)
def view(c, oid): return c.verified_order(oid).constraints["ORDER_ASSOCIATIONS"]

class Assoc(unittest.TestCase):
    def _n(self): return None
    def test_1_a_valid_retry_after_an_unauthorised_seed_is_never_a_false_idempotent_and_is_reviewed_with_no_write(self):
        n = 0
        for start in ("FORWARD_WALK", "MACHINE_LEARNING"):
            for who in ("new_requester", "opposite_side"):
                for warm in (True, False):
                    for how in SEEDS:
                        rig = Rig(); c = rig.claims; first = issue(c, side_rec(start)); oid = first["order_id"]; self.assertEqual(first["status"], "ISSUED")
                        other = side_rec(start, REQUESTER_ID="agent-2") if who == "new_requester" else side_rec("MACHINE_LEARNING" if start == "FORWARD_WALK" else "FORWARD_WALK")
                        seed(c, oid, other, how); c2 = c if warm else ClaimService(rig.claims_journal, ANCHOR)
                        self.assertEqual(view(c2, oid), [], (start, who, warm, how, "the seeded entry is not authorised: nothing verified")); n0 = len(c2.order_provenance(oid))
                        got = issue(c2, other, strict_ack=True); tag = (start, who, warm, how, got)
                        self.assertNotEqual(got["status"], "ATTACHED_EXISTING_IDEMPOTENT", tag); self.assertEqual(got["status"], "REVIEW_REQUIRED", tag)      # R119 correction: the R118 oracle here required ATTACHED_AS_PROVENANCE (an append over conflicting same-intent history); superseded by test_r119_assoc_history
                        self.assertEqual((len(c2.order_provenance(oid)) - n0, len(view(c2, oid))), (0, 0), tag)
                        n += 1
        self.assertEqual(n, 32)
    def test_2_controls_exact_retries_write_nothing_and_new_valid_associations_append_once(self):
        for start in ("FORWARD_WALK", "MACHINE_LEARNING"):
            rig = Rig(); c = rig.claims; oid = issue(c, side_rec(start))["order_id"]
            self.assertEqual(issue(c, side_rec(start))["status"], "ATTACHED_EXISTING_IDEMPOTENT"); self.assertEqual(c.order_provenance(oid), [])
            o = side_rec(start, REQUESTER_ID="agent-9"); self.assertEqual(issue(c, o)["status"], "ATTACHED_AS_PROVENANCE"); self.assertEqual(issue(c, o)["status"], "ATTACHED_EXISTING_IDEMPOTENT"); self.assertEqual(len(c.order_provenance(oid)), 1); self.assertEqual(len(view(c, oid)), 1)
if __name__ == "__main__": unittest.main()

class Contradiction(unittest.TestCase):
    """R118 item 2 (third matrix): a LEGITIMATE second association is captured, seq/order_id stripped, nested intent and authority kept, and the OUTER requester_id, requester_type, target_consumer, constraints.SCOPE or PURPOSE_STATEMENT independently contradicted: on 76d12096 all 40 were acknowledged, built and consumed CLAIM:REQ-1 (order_authority.py:87 trusted raw history; claims.py:297-299 filtered authority but trusted the nested intent). Prior tests varied the INCOMING authority or checked only use."""
    MUT = {"requester_id": "agent-X", "requester_type": "MANAGER", "target_consumer": "OTHER"}
    def _one(self, start, other_side, warm, field):
        rig = Rig(); c = rig.claims; oid = issue(c, side_rec(start))["order_id"]; second = side_rec(other_side, REQUESTER_ID="agent-2"); self.assertEqual(issue(c, second)["status"], "ATTACHED_AS_PROVENANCE")
        good = [p for p in c.order_provenance(oid)][0]; self.assertEqual(len(view(c, oid)), 1, "the legitimate association is verified before the edit")
        body = {k: copy.deepcopy(v) for k, v in good.items() if k not in ("seq", "order_id")}
        if field in self.MUT: body[field] = self.MUT[field]
        elif field == "scope": body["constraints"]["SCOPE"] = "OTHER-SCOPE"
        else: body["constraints"]["PURPOSE_STATEMENT"] = "contradicting purpose"
        body["intent"]["REQUESTER_ID"] = "agent-2"
        rig2 = Rig(); c2 = rig2.claims; oid2 = issue(c2, side_rec(start))["order_id"]; c2.attach_provenance(oid2, body); c3 = c2 if warm else ClaimService(rig2.claims_journal, ANCHOR)
        return c3, oid2
    def test_1_each_contradicted_outer_field_removes_the_association_from_the_verified_view_both_sides_warm_and_cold(self):
        n = 0
        for start, other in (("FORWARD_WALK", "MACHINE_LEARNING"), ("MACHINE_LEARNING", "FORWARD_WALK")):
            for warm in (True, False):
                for field in ("requester_id", "requester_type", "target_consumer", "scope", "purpose"):
                    c, oid = self._one(start, other, warm, field)
                    self.assertEqual(view(c, oid), [], (start, warm, field, "a contradicted association is audit history only, never a verified one")); self.assertEqual(len(c.order_provenance(oid)), 1, "history is preserved"); n += 1
        self.assertEqual(n, 20)
    def test_2_the_uncontradicted_control_stays_verified_and_a_minimal_legacy_entry_is_unchanged(self):
        for start, other in (("FORWARD_WALK", "MACHINE_LEARNING"), ("MACHINE_LEARNING", "FORWARD_WALK")):
            rig = Rig(); c = rig.claims; oid = issue(c, side_rec(start))["order_id"]; self.assertEqual(issue(c, side_rec(other, REQUESTER_ID="agent-2"))["status"], "ATTACHED_AS_PROVENANCE"); self.assertEqual(len(view(c, oid)), 1)
            good = c.order_provenance(oid)[0]; legacy = {k: copy.deepcopy(v) for k, v in good.items() if k not in ("seq", "order_id", "constraints")}; legacy["requester_id"] = "agent-3"; legacy["intent"] = dict(legacy["intent"], REQUESTER_ID="agent-3")
            c.attach_provenance(oid, legacy); self.assertEqual(len(view(c, oid)), 2, "a valid minimal legacy entry (no constraints) is preserved")
