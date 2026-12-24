"""R118 item 2 (fourth bullet; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). IDEA_ORIGIN (OWNER) and IDEA_BASIS (research-A) are distinct from REQUEST_ORIGIN. FOUND on 76d12096: a saved package whose IDEA_ORIGIN / IDEA_BASIS was changed to MANAGER / research-B or omitted AFTER issue was accepted and its claim CONSUMED (`intent_check` compared only INTENT_KEYS, which exclude both). WHY MISSED: R117's 30 mutation controls changed values INSIDE a run (the copy guard) and varied the 15 fields only through that callback; no test edited the saved package. FIX: `intent_check` also compares every order-bound field outside INTENT_KEYS that the original order recorded (presence AND typed value)."""
import copy, unittest
from stage_a.tracker.strict_return import StrictReturn
from . import test_r117_purpose as P

CODE = "ORDER_PINNED_FIELD_DIFFERS"
class Idea(unittest.TestCase):
    def _run(self, side, f, v, omit):
        rig, oid, r, p = P.world(side)
        if omit: p.request_record.pop(f)
        else: p.request_record[f] = v
        out, code = P.cr(StrictReturn(rig.pipe, rig.claims).run, p); return rig, p, out, code, rig.claims.claim("CLAIM:" + p.request_id)
    def test_1_changed_or_omitted_idea_fields_are_held_before_the_first_claim_both_sides(self):
        n = 0
        for side in P.SIDES:
            for f, v in (("IDEA_ORIGIN", "MANAGER"), ("IDEA_BASIS", "research-B")):
                for omit in (False, True):
                    rig, p, out, code, c = self._run(side, f, v, omit)
                    self.assertTrue((out is None and code is not None) or (out is not None and not out.accepted_ok), (side, f, omit, code)); self.assertIsNone(c, (side, f, omit, "no claim consumed")); n += 1
        self.assertEqual(n, 8)
    def test_2_the_exact_original_is_accepted_once_and_the_corrected_reuse_after_a_refusal_works(self):
        for side in P.SIDES:
            rig, oid, r, p = P.world(side); bad = copy.deepcopy(p.request_record); bad["IDEA_ORIGIN"] = "MANAGER"; good = copy.deepcopy(p.request_record)
            p.request_record["IDEA_ORIGIN"] = "MANAGER"; out, code = P.cr(StrictReturn(rig.pipe, rig.claims).run, p); self.assertFalse(out is not None and out.accepted_ok); self.assertIsNone(rig.claims.claim("CLAIM:" + p.request_id))
            p.request_record.clear(); p.request_record.update(good); out, code = P.cr(StrictReturn(rig.pipe, rig.claims).run, p); self.assertTrue(out.accepted_ok, (side, code)); self.assertEqual(rig.claims.claim("CLAIM:" + p.request_id)["state"], "CONSUMED")
if __name__ == "__main__": unittest.main()
