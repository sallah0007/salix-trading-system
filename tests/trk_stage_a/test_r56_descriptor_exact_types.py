"""R56 Stage 2: the FW10 descriptor reader's never-a-substitute fence and typed value checks use exact types. Pre-fix: a str subclass key whose __eq__ returns False and upper() returns another word slipped past the fence (AVAILABLE_ASOF / DECISION_CUTOFF read as HORIZON_ID); str-subclass values were accepted as typed text."""
import unittest
from stage_a.errors import Refusal
from stage_a.fw import descriptor_binding as D

B = {"scope": "s", "interface_id": "i", "version": "1", "content_hash": "a" * 64, "source_authority": "x", "acceptance_record": "r", "validity/supersession": "v"}
class Lying(str):
    def __eq__(s, o): return False
    def __ne__(s, o): return True
    def upper(s): return "NOTBANNED"
    __hash__ = str.__hash__

def read(key, val="hz"): return D.read_descriptor({key: val}, {"HORIZON_ID": B}, {"HORIZON_ID": key})
class Descriptor(unittest.TestCase):
    def test_positive_control_reads_with_unverified_status(self):
        self.assertEqual(read("payload_horizon").values["HORIZON_ID"], ("hz", "DIRECT_UNVERIFIED"))
    def test_banned_substitutes_are_refused_in_every_case(self):
        for k in ("AVAILABLE_ASOF", "available_asof", "DECISION_CUTOFF", "Policy_Id"):
            with self.subTest(k):
                with self.assertRaises(Refusal) as cm: read(k)
                self.assertEqual(cm.exception.code, "DESCRIPTOR_SUBSTITUTION_NOT_PERMITTED")
    def test_lying_str_subclass_key_is_refused(self):
        for k in (Lying("AVAILABLE_ASOF"), Lying("DECISION_CUTOFF"), Lying("payload_horizon")):
            with self.subTest(str.__str__(k)):
                with self.assertRaises(Refusal) as cm: read(k)
                self.assertEqual(cm.exception.code, "DESCRIPTOR_INPUT_INVALID")
    def test_subclass_value_is_not_typed_text(self):
        with self.assertRaises(Refusal) as cm: read("payload_horizon", Lying("hz"))
        self.assertEqual(cm.exception.code, "DESCRIPTOR_VALUE_MALFORMED")
    def test_restoration(self):
        with self.assertRaises(Refusal): read(Lying("AVAILABLE_ASOF"))
        self.assertIn("HORIZON_ID", read("payload_horizon").values)
if __name__ == "__main__": unittest.main()
