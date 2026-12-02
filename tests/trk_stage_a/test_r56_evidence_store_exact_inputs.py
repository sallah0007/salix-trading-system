"""R56 BATCH 53 (B19 owning JournalEvidenceStore; Coder finding; clears no gate): put/revoke refuse non-exact identity/timestamp inputs BEFORE the append; before the repair a list/dict ref was committed and every later snapshot raised TypeError."""
import unittest
from stage_a.errors import Refusal
from .test_r38_evidence_resolver import setup, rec, claim, pins, store, ER, VALID
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class Liar(str):
    def __eq__(s, o): return True
    __hash__ = str.__hash__
class ExactInputs(unittest.TestCase):
    def test_bad_put_and_revoke_append_nothing_snapshot_still_resolves_and_the_same_store_takes_genuine_input(self):
        s, r = setup(); h = s.head(); p = pins(s, "E1")
        for bad in (dict(ref=["x"]), dict(ref=None), dict(ref=""), dict(ref=Liar("E9")), dict(available_at=True), dict(available_at=1.5), dict(available_at=float("nan")), dict(max_age=True), dict(max_age=-1), dict(dependencies=(["d"],)), dict(dependencies="D1"), dict(subject=None), dict(result=5)):
            self.assertEqual(code(s.put, rec(**bad)), "EVIDENCE_RECORD_INVALID", bad)
        for ref, why in ((["x"], "r"), ({"a": 1}, "r"), (None, "r"), ("", "r"), (5, "r"), ("E1", ""), ("E1", None), (Liar("E1"), "r")): self.assertEqual(code(s.revoke, ref, why), "EVIDENCE_REVOCATION_INVALID", (ref, why))
        self.assertEqual(s.head(), h); s.snapshot()
        self.assertEqual(r.resolve(claim(), p, 20, 15).status, VALID)                                    # unaffected resolution still VALID
        s.put(rec("E2")); self.assertEqual(r.resolve(claim(evidence_refs=("E2",)), pins(s, "E2"), 20, 15).status, VALID)       # SAME store: a genuine second record
        s.revoke("E1", "superseded"); self.assertNotEqual(r.resolve(claim(), p, 20, 15).status, VALID)                              # genuine revocation still bites (a real effect, not a no-op)
        self.assertEqual(r.resolve(claim(evidence_refs=("E2",)), pins(s, "E2"), 20, 15).status, VALID)                              # unrelated E2 unaffected
if __name__ == "__main__": unittest.main()
