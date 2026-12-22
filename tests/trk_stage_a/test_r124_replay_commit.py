"""R124 L13 (SIM; CODER_AUTHORED_EXECUTION): two survivors of the first removal pass. (a) a frozen request identity with a blank or non-string value is held (not only a missing one); (b) a crash AFTER the route committed a leg and BEFORE the recipient committed its stages is repaired by the idempotent replay of the same operation (no second delivery, no blind reissue)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from . import test_r83_strict_route as S
from .test_r122_consumer_evidence import world, legit, freeze
from .test_r124_consumer_binding import MN1_ID, mn1
def code(f):
    try: f(); return None
    except Refusal as e: return e.code
class Frozen(unittest.TestCase):
    def test_1_a_blank_or_non_string_identity_value_is_held_and_the_exact_one_freezes(self):
        w, r, rows, rec, ids = world(); pkg = mn1("FW")
        for k in CE.ENTRY_IDENTITY_KEYS:
            for bad in ("", 7, None):
                self.assertIn("ENTRY_IDENTITY_MISSING_HELD", code(lambda: rec.freeze("fw-a", "FW", ("MN1_LAST",), "v1", "15m", "D1", pkg, {"MN1_LAST": "acc"}, entry_identity=dict(MN1_ID, **{k: bad}))) or "", (k, bad))
        self.assertIsNone(code(lambda: rec.freeze("fw-a", "FW", ("MN1_LAST",), "v1", "15m", "D1", pkg, {"MN1_LAST": "acc"}, entry_identity=dict(MN1_ID))))
class Crash(unittest.TestCase):
    def test_2_a_crash_between_the_committed_leg_and_the_recipient_commit_is_repaired_by_the_replay(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), ("ML",)); freeze(rec, "ML", pkg); real = rec.commit
        class Crashed(Exception): pass
        def dying(*a, **k): raise Crashed("process died after the route committed the leg")
        rec.commit = dying
        try:
            with self.assertRaises(Crashed): r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x")
        finally: rec.commit = real
        self.assertEqual(rec.records(), (), "the crash left no stage")
        r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x"); self.assertEqual(sorted(x["stage"] for x in rec.records()), ["acknowledged", "dispatched", "received", "used"])
        first = rec.records(); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=("ML",), operation="x"); self.assertEqual(rec.records(), first)
if __name__ == "__main__": unittest.main()
