"""R56 isinstance-sweep finding (order issuance, Composer/Tracker order authority): `issue_order` accepted `isinstance(v, str) and v`, so a str subclass with a forged __bool__ (empty content, truthy) was journaled as subject_key '' into the ONE order slot derived from the candidate id; the genuine later issue then returned REVIEW_REQUIRED ORDER_CONSTRAINTS_CONFLICT:subject_key (slot poisoned). `valid_until_seq` was unvalidated. Exact-type checks refuse BEFORE any write; own valid issue then succeeds in the same world. Candidate/SIM; no gate/hold effect."""
import unittest
from stage_a.errors import Refusal
from stage_a.composer import order_authority as OA
from .fixtures import Rig
from .test_r29_intake_order import rec, lk, SRC

class Truthy(str):
    __bool__ = lambda s: True
class Sub(str): pass
def issue(c, **k): return OA.issue_order(c, rec(), lk(), **dict(dict(subject_key="SUBJ-1", source_binding_hash=SRC, issued_by="MANAGER"), **k))
def code(f):
    try: f()
    except Refusal as e: return e.code

class ExactOrderInputs(unittest.TestCase):
    def test_forged_str_subclasses_are_refused_before_any_write_and_the_genuine_issue_then_succeeds(self):
        rig = Rig(); c = rig.claims; before = dict(rig.raw_store._d); oid = OA.order_id_for("cand-1")
        for k, v in (("subject_key", Truthy("")), ("source_binding_hash", Truthy("")), ("issued_by", Truthy("")), ("subject_key", Sub("SUBJ-1")), ("issued_by", Sub("MANAGER"))):
            self.assertEqual(code(lambda: issue(c, **{k: v})), "ORDER_AUTHORITY_INPUT_MISSING", (k, type(v).__name__)); self.assertIsNone(c.order(oid)); self.assertEqual(rig.raw_store._d, before)
        r = issue(c); self.assertEqual(r["status"], "ISSUED"); self.assertEqual(c.order(oid)["subject_key"], "SUBJ-1")
    def test_a_non_int_bool_or_negative_validity_bound_is_refused_before_any_write(self):
        rig = Rig(); c = rig.claims; before = dict(rig.raw_store._d)
        for bad in ("5", True, -1, 1.5, b"1"):
            self.assertEqual(code(lambda: issue(c, valid_until_seq=bad)), "ORDER_AUTHORITY_INPUT_INVALID", repr(bad)); self.assertEqual(rig.raw_store._d, before)
        self.assertEqual(issue(c, valid_until_seq=10**6)["status"], "ISSUED"); self.assertEqual(c.verified_order(OA.order_id_for("cand-1")).valid_until_seq, 10**6)
if __name__ == "__main__": unittest.main()
