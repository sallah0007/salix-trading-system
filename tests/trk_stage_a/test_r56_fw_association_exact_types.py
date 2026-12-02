"""R56 Stage 2: FwAssociation uses exact types. Pre-fix: a return id / lineage ref str subclass with a forged __eq__/__ne__ made a DIFFERENT return look identical-retry (idempotent) or satisfied the lineage-ref check."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
from stage_a.fw.association import FwAssociation
ID = FI("FW", "B1", "XAUUSD", "W1")
class Forged(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__
def mk():
    s = FinalResolutionStore(); s.resolve("R1", ID, lambda: "OUT1"); return FwAssociation(s)
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code

class Exact(unittest.TestCase):
    def test_forged_ids_refs_and_class_are_refused(self):
        a = mk()
        self.assertEqual(code(a.record_return, Forged("F1"), "R1", "EVIDENCE"), "FW_RETURN_ID_INVALID")
        self.assertEqual(code(a.record_return, "F1", Forged("R1"), "EVIDENCE"), "FW_RETURN_ID_INVALID")
        self.assertEqual(code(a.record_return, "F2", "R1", "LINEAGE", lineage_ref=Forged("x")), "FW_LINEAGE_REF_INVALID")
        self.assertEqual(code(a.record_return, "F3", "R1", Forged("EVIDENCE")), "FW_RETURN_CLASS_INVALID")
        self.assertEqual(a.all_returns(), ())
    def test_a_different_return_under_a_used_id_is_still_immutable(self):
        a = mk(); r = a.record_return("F1", "R1", "EVIDENCE")
        self.assertEqual(code(a.record_return, "F1", "R1", "REQUEST"), "FW_RETURN_IMMUTABLE"); self.assertIs(a.record_return("F1", "R1", "EVIDENCE"), r)
    def test_restoration_after_refusals(self):
        a = mk(); code(a.record_return, Forged("F9"), "R1", "EVIDENCE"); self.assertEqual(a.record_return("F9", "R1", "LINEAGE", lineage_ref="L").return_id, "F9")
if __name__ == "__main__": unittest.main()
