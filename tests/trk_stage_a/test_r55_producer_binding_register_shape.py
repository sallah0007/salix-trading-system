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
