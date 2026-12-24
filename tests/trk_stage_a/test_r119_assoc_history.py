"""R119 item 2 (02a/b; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on 0d7d13fd (R118 final): `issue_order` (stage_a/composer/order_authority.py, the ATTACH fall-through after the retry test) APPENDED a clean association whenever no stored association was an EXACT match, even when the stored history already held a CONFLICTING entry for the SAME intent/requester (absent authority, OTHER issuer, WRONG source, expiry 0). The append turned conflicting history into a NEW authorised association: the verified view gained the entry, the strict return was accepted and CLAIM:REQ-1 was CONSUMED (32/32 on 0d7d13fd). `claims._coherent` only filters the READ view. The R118 oracle (`test_r118_assoc_authority` test_1) REQUIRED that append (history preserved there; its oracle is corrected in the same commit, see that file). WHY MISSED: the prior tests asserted USE of the seeded entry was blocked and that the valid retry produced one valid entry, never that conflicting same-intent history must be reviewed BEFORE any mutation. FIX: a request whose intent or outer requester matches a stored entry that is not an exact association is REVIEW_REQUIRED with zero writes, decided atomically at the append head; absent OPTIONAL legacy fields (constraints and the outer requester keys) are not a mismatch."""
import copy, unittest
from stage_a.composer import order_authority as OA
from tracker_component.claims import ClaimService
from .fixtures import Rig, ANCHOR
from .test_r106_intake import side_rec
from .test_r29_intake_order import issue, lk
from .test_r56_order_local_contract_pipeline import world, pk
from stage_a.tracker import quant_intake_adapter as QA
from .test_r118_assoc_authority import SEEDS, GOOD, seed, view

SIDES = ("FORWARD_WALK", "MACHINE_LEARNING")
def opp(s): return "MACHINE_LEARNING" if s == "FORWARD_WALK" else "FORWARD_WALK"
def code(fn):
    try: return fn()
    except Exception as e: return "CRASH:" + type(e).__name__ + ":" + str(e)[:80]
def entry(r, c, oid, authority="GOOD"):
    e = {"requester_id": r["REQUESTER_ID"], "requester_type": r["REQUESTER_TYPE"], "target_consumer": r["TARGET_CONSUMER"], "constraints": c.order(oid)["constraints"], "intent": {k: r[k] for k in OA.INTENT_KEYS if k in r}}
    if authority == "GOOD": e["authority"] = dict(GOOD)
    elif authority is not None: e["authority"] = authority
    return e

def real_entry(start, other):
    """the exact body `issue_order` attaches for this retry (taken from a scratch world), so a stored valid entry is byte-identical to a real association"""
    r = Rig(); oid = issue(r.claims, side_rec(start))["order_id"]; issue(r.claims, other)
    return {k: copy.deepcopy(v) for k, v in r.claims.order_provenance(oid)[0].items() if k not in ("seq", "order_id")}

class ConflictingRetries(unittest.TestCase):
    def test_1_the_32_conflicting_retries_are_reviewed_before_any_mutation_and_never_gain_authority(self):
        n = 0
        for start in SIDES:
            for who in ("new_requester", "opposite_side"):
                for warm in (True, False):
                    for how in SEEDS:
                        rig = Rig(); c = rig.claims; oid = issue(c, side_rec(start))["order_id"]
                        other = side_rec(start, REQUESTER_ID="agent-2") if who == "new_requester" else side_rec(opp(start))
                        seed(c, oid, other, how); c2 = c if warm else ClaimService(rig.claims_journal, ANCHOR); tag = (start, who, warm, how)
                        n0 = len(c2.order_provenance(oid)); got = issue(c2, other, strict_ack=True)
                        self.assertEqual(got["status"], "REVIEW_REQUIRED", (tag, got)); self.assertTrue(got["reasons"][0].startswith("ORDER_ASSOCIATION_HISTORY_CONFLICT"), (tag, got))
                        self.assertEqual(len(c2.order_provenance(oid)), n0, (tag, "zero writes before the review")); self.assertEqual(view(c2, oid), [], (tag, "no new entitlement"))
                        n += 1
        self.assertEqual(n, 32)
    def test_2_through_the_real_pipeline_the_32_style_retries_are_not_consumed_and_the_original_is_usable_once(self):
        n = 0
        for who in ("new_requester", "opposite_side"):
            for how in SEEDS:
                rig, oid, r = world(); rig.pipe.use_order_pin_policy(QA.PIN_POLICY_STRICT_SIM); sk = rig.claims.order(oid)["subject_key"]
                alt = dict(r, REQUESTER_ID="agent-2") if who == "new_requester" else dict(r, TARGET_CONSUMER="MACHINE_LEARNING", REQUESTER_TYPE="MACHINE_LEARNING", REQUESTER_ID="agent-ml", REQUEST_ORIGIN="MACHINE_LEARNING", REQUEST_CONTEXT="ML_DATASET_OR_MODEL_NEED")
                e = entry(alt, rig.claims, oid, authority=None); a = SEEDS[how](dict(GOOD))
                if a is not None: e["authority"] = a
                rig.claims.attach_provenance(oid, e); before = dict(rig.raw_store._d); n0 = len(rig.claims.order_provenance(oid))
                got = OA.issue_order(rig.claims, alt, lk(), subject_key=sk, source_binding_hash="SRC-BINDING-1", issued_by="MANAGER", strict_ack=True); tag = (who, how, got)
                self.assertEqual(got["status"], "REVIEW_REQUIRED", tag); self.assertEqual(len(rig.claims.order_provenance(oid)), n0, tag)
                o = rig.pipe.run(pk(oid, copy.deepcopy(alt))); self.assertFalse(o.accepted_ok, tag); self.assertIsNone(rig.claims.claim("CLAIM:REQ-1"), tag); self.assertEqual(rig.raw_store._d, before, "no effect")
                o = rig.pipe.run(pk(oid, copy.deepcopy(r))); self.assertTrue(o.accepted_ok, (tag, o.failures)); self.assertEqual(rig.claims.claim("CLAIM:REQ-1")["state"], "CONSUMED"); n += 1
        self.assertEqual(n, 8)
    def test_3_mixed_valid_and_wrong_issuer_for_the_same_intent_is_reviewed_in_both_orders(self):
        n = 0
        for start in SIDES:
            for order in ("valid_then_bad", "bad_then_valid"):
                for warm in (True, False):
                    rig = Rig(); c = rig.claims; oid = issue(c, side_rec(start))["order_id"]; other = side_rec(start, REQUESTER_ID="agent-2")
                    good = real_entry(start, other); bad = dict(copy.deepcopy(good), authority=dict(GOOD, issued_by="OTHER"))
                    for e in ((good, bad) if order == "valid_then_bad" else (bad, good)): c.attach_provenance(oid, e)
                    c2 = c if warm else ClaimService(rig.claims_journal, ANCHOR); n0 = len(c2.order_provenance(oid)); got = issue(c2, other, strict_ack=True); tag = (start, order, warm, got)
                    self.assertEqual(got["status"], "REVIEW_REQUIRED", tag); self.assertEqual(len(c2.order_provenance(oid)), n0, tag)
                    self.assertEqual(len(view(c2, oid)), 0, (tag, "R120 AMENDMENT: a valid row for an intent whose stored history is contested is NOT usable (R119 asserted 1 here; that oracle encoded the consumption defect; see test_r120_mixed_history; the old line is in git at 6f45bb4f)")); n += 1
        self.assertEqual(n, 8)
    def test_4_controls_legacy_minimal_retry_writes_nothing_and_genuinely_new_appends_once_and_unrelated_sharing_is_untouched(self):
        n = 0
        for start in SIDES:
            for warm in (True, False):
                rig = Rig(); c = rig.claims; oid = issue(c, side_rec(start))["order_id"]; legacy_r = side_rec(start, REQUESTER_ID="agent-3")
                c.attach_provenance(oid, {"requester_id": "agent-3", "intent": {k: legacy_r[k] for k in OA.INTENT_KEYS if k in legacy_r}, "authority": dict(GOOD)})
                other = side_rec(start, REQUESTER_ID="agent-2"); c2 = c if warm else ClaimService(rig.claims_journal, ANCHOR); n0 = len(c2.order_provenance(oid))
                self.assertEqual(issue(c2, legacy_r, strict_ack=True)["status"], "ATTACHED_EXISTING_IDEMPOTENT", (start, warm, "a valid minimal legacy retry")); self.assertEqual(len(c2.order_provenance(oid)), n0, "zero writes")
                self.assertEqual(issue(c2, other, strict_ack=True)["status"], "ATTACHED_AS_PROVENANCE", (start, warm, "genuinely new, unrelated to the legacy entry")); self.assertEqual(len(c2.order_provenance(oid)), n0 + 1, "appended once")
                self.assertEqual(issue(c2, other, strict_ack=True)["status"], "ATTACHED_EXISTING_IDEMPOTENT"); self.assertEqual(len(c2.order_provenance(oid)), n0 + 1); self.assertEqual(len(view(c2, oid)), 2); n += 1
        self.assertEqual(n, 4)
    def test_5_a_conflicting_entry_appended_between_the_read_and_the_commit_is_refused_at_the_append_head(self):
        rig = Rig(); c = rig.claims; oid = issue(c, side_rec("FORWARD_WALK"))["order_id"]; other = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        orig = c.order_provenance; fired = []
        def racing(o):
            out = orig(o)
            if not fired: fired.append(1); c.attach_provenance(oid, entry(other, c, oid, authority=dict(GOOD, issued_by="OTHER")))      # a concurrent writer lands a conflicting same-intent entry after this reader looked
            return out
        c.order_provenance = racing
        try: got = issue(c, other, strict_ack=True)
        finally: c.order_provenance = orig
        self.assertEqual(fired, [1]); self.assertEqual(got["status"], "REVIEW_REQUIRED", got); self.assertEqual(len(c.order_provenance(oid)), 1, "only the concurrent writer's entry: this request wrote nothing"); self.assertEqual(view(c, oid), [])
    def test_6_a_revoke_between_the_read_and_the_commit_is_refused_and_nothing_is_appended(self):
        rig = Rig(); c = rig.claims; oid = issue(c, side_rec("FORWARD_WALK"))["order_id"]; other = side_rec("FORWARD_WALK", REQUESTER_ID="agent-2")
        orig = c.order_provenance; fired = []
        def racing(o):
            out = orig(o)
            if not fired: fired.append(1); c.revoke_order(oid, "late")
            return out
        c.order_provenance = racing
        try: got = code(lambda: issue(c, other, strict_ack=True))
        finally: c.order_provenance = orig
        self.assertTrue(type(got) is str and got.startswith("CRASH:Refusal") or type(got) is dict and got["status"] == "REVIEW_REQUIRED", got)
        self.assertEqual(c.order_provenance(oid), [], "a revoked order gains no association")
if __name__ == "__main__": unittest.main()
