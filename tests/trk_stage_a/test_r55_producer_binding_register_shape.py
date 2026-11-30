"""R55 item 8 BEFORE/AFTER: the seven-field producer binding as the C25 register ACTUALLY records it (Drive 1GuI4R58P3G8x9mo5NY9fGurA_Cq-lNjG; A17/A19 entries): interface_id / content_hash / source_authority / acceptance_record are JSON objects, not text.
BEFORE: check_shape required text for all seven, so every register-shaped instance was refused (fail-closed, but nothing real could ever be admitted). Structural values here are identities/hashes only, no private source text. SIM authority; admission stays qualified=False."""
import copy, unittest
from stage_a.binding import producer_binding as PB, producer_admission as PA

H = "145b2bf1872856febdf6e3d77a01f2b5efc54fda8657e3e3c430f75a9f2fb113"
def rec():
    return {"scope": "partial consumer scopes only", "interface_id": {"artifact": "SALIX_A17_GENERIC_SPEC_PROJECTION_A03", "runtime_namespace_minted": False}, "version": {"projection": "A03"},
            "content_hash": {"file": "SALIX_A17_GENERIC_SPEC_PROJECTION_A03.json", "bytes": 137182, "sha256": H}, "source_authority": {"adopting_authority": "Owner"},
            "acceptance_record": {"record_id": "C22-A17-OWNER-ADOPTION-2026-11-04-A02", "sha256": "0ffb2a9dd5763f006023977fd29689f79d65e060c268a7f1629882e482748110"}, "validity/supersession": "documentary use only"}
class RegisterShape(unittest.TestCase):
    def test_register_shaped_record_passes_shape_and_is_admitted_only_against_an_equal_supplied_authority(self):
        r = rec(); self.assertIs(PB.check_shape(r), r)
        d = PA.admit(r, lambda *a: copy.deepcopy(r), "SIM-AUTH"); self.assertEqual((d.status, d.qualified), (PA.ADMITTED_AGAINST_SUPPLIED_AUTHORITY, False))
        bad = copy.deepcopy(r); bad["acceptance_record"]["record_id"] = "other"
        self.assertEqual(PA.admit(r, lambda *a: bad, "SIM-AUTH").reason, "FIELD_MISMATCH:acceptance_record")
        self.assertEqual(PA.admit(r, lambda *a: None, "SIM-AUTH").reason, "UNSATISFIED_NO_AUTHORITY_RECORD")
    def test_absent_or_empty_structured_values_and_bad_digests_are_still_refused(self):
        for f, v, code in [("interface_id", {}, "BINDING_FIELD_EMPTY_OR_NOT_TEXT"), ("version", [], "BINDING_FIELD_EMPTY_OR_NOT_TEXT"), ("source_authority", {"a": " "}, "BINDING_FIELD_EMPTY_OR_NOT_TEXT"),
                           ("acceptance_record", None, "BINDING_FIELD_EMPTY_OR_NOT_TEXT"), ("scope", 3, "BINDING_FIELD_EMPTY_OR_NOT_TEXT"), ("validity/supersession", {"x": None}, "BINDING_FIELD_EMPTY_OR_NOT_TEXT"),
                           ("content_hash", {"file": "x"}, "BINDING_HASH_NOT_SHA256_HEX"), ("content_hash", {"sha256": "ABC"}, "BINDING_HASH_NOT_SHA256_HEX"), ("content_hash", "z" * 64, "BINDING_HASH_NOT_SHA256_HEX")]:
            r = rec(); r[f] = v
            with self.assertRaises(PB.Refusal) as c: PB.check_shape(r)
            self.assertEqual(c.exception.code, code, (f, v))
        r = rec(); r["extra"] = "x"
        with self.assertRaises(PB.Refusal): PB.check_shape(r)
        r = rec(); del r["version"]
        with self.assertRaises(PB.Refusal): PB.check_shape(r)
        self.assertEqual(PB.check_shape(dict(rec(), content_hash=H))["content_hash"], H)                                                  # bare text digest still accepted
if __name__ == "__main__": unittest.main()

class AdmissionIntegrity(unittest.TestCase):
    """Reviewer finding on #170/#172: the authority callback must not alias the caller's record. Candidate supplied-authority integrity only; not a principal/sandbox/provider/admission qualification."""
    def test_callback_mutating_its_key_inputs_cannot_make_a_foreign_answer_admit_and_the_caller_record_is_unchanged(self):
        r = rec(); before = copy.deepcopy(r); foreign = rec(); foreign["interface_id"]["artifact"] = "FOREIGN-AUTHORIZED"; foreign["version"]["projection"] = "B99"
        def authority(scope, i, v): i["artifact"] = "FOREIGN-AUTHORIZED"; v["projection"] = "B99"; return copy.deepcopy(foreign)
        d = PA.admit(r, authority, "SIM-AUTH"); self.assertEqual((d.status, d.reason, d.qualified), (PA.UNSATISFIED, "FIELD_MISMATCH:interface_id,version", False)); self.assertEqual(r, before)
    def test_callback_changing_ANY_field_through_its_input_aliases_or_returning_the_callers_live_objects_is_still_judged_on_the_original(self):
        r = rec(); before = copy.deepcopy(r)
        def alias(scope, i, v): return r                                                                       # returns the caller's own live record: equal to itself, admits only if it equals the ORIGINAL
        self.assertEqual(PA.admit(r, alias, "SIM-AUTH").status, PA.ADMITTED_AGAINST_SUPPLIED_AUTHORITY); self.assertEqual(r, before)
        def mut(scope, i, v): i["extra"] = "x"; return rec()
        self.assertEqual(PA.admit(r, mut, "SIM-AUTH").status, PA.ADMITTED_AGAINST_SUPPLIED_AUTHORITY); self.assertEqual(r, before)    # mutation of the detached key does not poison the genuine exact answer either
    def test_ordinary_foreign_mismatch_genuine_positive_and_safe_failures(self):
        r = rec(); foreign = rec(); foreign["interface_id"]["artifact"] = "F"; foreign["version"]["projection"] = "B"
        self.assertEqual(PA.admit(r, lambda *a: foreign, "S").reason, "FIELD_MISMATCH:interface_id,version")
        self.assertEqual(PA.admit(r, lambda *a: copy.deepcopy(r), "S").status, PA.ADMITTED_AGAINST_SUPPLIED_AUTHORITY)
        def boom(*a): raise RuntimeError("x")
        self.assertEqual(PA.admit(r, boom, "S").reason, "AUTHORITY_LOOKUP_RAISED")
        self.assertTrue(PA.admit(r, lambda *a: {"scope": "s"}, "S").reason.startswith("AUTHORITY_RECORD_MALFORMED"))
        self.assertTrue(PA.admit(r, lambda *a: 5, "S").reason.startswith("AUTHORITY_RECORD_MALFORMED"))
    def test_callback_mutating_the_callers_record_through_a_closure_is_judged_against_the_original_validated_binding(self):
        r = rec(); orig = copy.deepcopy(r)
        def authority(scope, i, v): r["interface_id"]["artifact"] = "FOREIGN"; return copy.deepcopy(r)         # poisons the caller's live record, then answers with the poisoned copy
        d = PA.admit(r, authority, "S"); self.assertEqual((d.status, d.reason), (PA.UNSATISFIED, "FIELD_MISMATCH:interface_id"))
