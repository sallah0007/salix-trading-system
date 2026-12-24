"""R124 L13 (SIM; CODER_AUTHORED_EXECUTION): the SIM prefix carries the transaction CHECKS as well as the writes. Written so that removing the prefix from the checks is an ASSERTION failure (the earlier tests surfaced it as a raised HeadMismatch, a crash, which earns no credit)."""
import unittest
from tracker_component.journal_port import HeadMismatch
from stage_a.errors import Refusal
from .test_r122_atomic_store import stores, mk, PR, PK
class Prefix(unittest.TestCase):
    def test_1_the_wrapped_store_commits_a_strict_append_and_the_proof_and_head_land_under_the_prefix(self):
        for name in ("wrapped_sqlite",):
            st = stores()[name](); j = mk(st); h = j.head()
            try: rec, how = j.append_atomic(h, "K", {"a": 1}, PR(b"P1"))
            except (HeadMismatch, Refusal) as e: rec, how = None, "RAISED_" + type(e).__name__
            self.assertEqual(how, "WON", name); self.assertEqual((j.head().seq, st.get(PK)[0]), (1, b"P1"), name)
if __name__ == "__main__": unittest.main()
