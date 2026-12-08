"""Synthetic cases for tools/r57_r06_schema_check.py (the real governing members are not committed). Documentary helper only."""
import hashlib, importlib.util, json, pathlib, unittest
spec = importlib.util.spec_from_file_location("sc", pathlib.Path(__file__).resolve().parents[2] / "tools" / "r57_r06_schema_check.py"); sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)
def raw(o): return json.dumps(o).encode()
BODY = {"required_fields": {"authority_choice_ref": "Exact effective authority choice ID", "independent_return_ref": "Exact relied return ID; its author differs from the terminal assessor."}, "x": {"predicate_id": {"enum": ["V01", "V03"]}}}
CLOSED = {"required": ["independent_return_ref"], "properties": {"independent_return_ref": {"$ref": "#/$defs/reference"}, "authority_choice_ref": {"$ref": "#/$defs/reference"}, "assessment_evidence": {"items": {"properties": {"predicate_id": {"enum": ["V01", "V03"]}}}}}}
class Check(unittest.TestCase):
    def test_body_exclusion_text_means_p_b_changes_the_member_and_p_a_does_not(self):
        r = sc.check("body", raw(BODY)); self.assertTrue(r["field_description_states_author_differs_from_assessor"]); self.assertTrue(r["P_B_member_change_required"]); self.assertFalse(r["P_A_member_change_required"])
    def test_authority_words_enum_values_and_key_names_never_flag(self):
        b = {"required_fields": {"authority_choice_ref": "authority and independence record", "independent_return_ref": "Exact relied return ID, revision and hash."}}
        r = sc.check("body", raw(b)); self.assertFalse(r["field_description_states_author_differs_from_assessor"]); self.assertFalse(r["P_B_member_change_required"])
    def test_a_generic_closed_schema_with_the_same_key_needs_no_change_in_either_option(self):
        r = sc.check("closed", raw(CLOSED)); self.assertTrue(r["field_present"]); self.assertFalse(r["P_A_member_change_required"]); self.assertFalse(r["P_B_member_change_required"])
    def test_a_closed_schema_that_did_carry_the_sentence_would_flag_p_b_only(self):
        c = json.loads(json.dumps(CLOSED)); c["properties"]["independent_return_ref"]["description"] = "its author differs from the terminal assessor"
        r = sc.check("closed", raw(c)); self.assertTrue(r["P_B_member_change_required"]); self.assertFalse(r["P_A_member_change_required"])
    def test_authority_is_not_author_even_when_assessor_and_differs_are_present(self):
        b = {"required_fields": {"independent_return_ref": "Exact authority record; the assessor differs from the issuer."}}
        self.assertFalse(sc.check("body", raw(b))["field_description_states_author_differs_from_assessor"])
    def test_text_outside_description_strings_is_not_scanned(self):
        c = json.loads(json.dumps(CLOSED)); c["properties"]["assessment_evidence"]["items"]["properties"]["predicate_id"]["enum"] = ["its author differs from the terminal assessor"]; c["required"].append("author_differs_from_assessor"); c["properties"]["attempt_id"] = {"type": "string", "pattern": "its author differs from the terminal assessor"}
        r = sc.check("closed", raw(c)); self.assertFalse(r["any_description_states_author_differs_from_assessor"]); self.assertFalse(r["P_B_member_change_required"])
    def test_the_full_sha256_is_compared_not_a_prefix(self):
        h = sc.PUB["body"][1]; b = raw(BODY); self.assertFalse(sc.check("body", b)["published_sha256_equal"])
        self.assertEqual(len(h), 64)
        orig = sc.PUB["body"]; sc.PUB["body"] = (len(b), hashlib.sha256(b).hexdigest()[:8] + "0" * 56)      # same 8-digit prefix, different tail
        try: self.assertFalse(sc.check("body", b)["published_sha256_equal"])
        finally: sc.PUB["body"] = orig
        sc.PUB["body"] = (len(b), hashlib.sha256(b).hexdigest())
        try: self.assertTrue(sc.check("body", b)["published_sha256_equal"])
        finally: sc.PUB["body"] = orig
    def test_a_missing_key_is_reported_not_assumed(self):
        self.assertFalse(sc.check("body", raw({"required_fields": {}}))["field_present"]); self.assertFalse(sc.check("closed", raw({"required": [], "properties": {}}))["field_present"])
