"""R123 S1 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the atomic attempt-time source is re-proven independently (marker, witnessed high water, generation count, chain floor) at open, at every re-proof and before an already-accepted record is returned; the accepted history is never touched. TB74 reproduction on R122: with the minted witness for 21 deleted, or the generation reset to 0, or `last` moved ahead alone, a reopen SUCCEEDED and accepted the next row; after a real commit followed by deleting the state / reverting it / deleting the marker and returning UnknownCommit the first call returned seq 1 (kept: the commit itself proved the source) and the reopen must HOLD."""
import json, unittest
from tests.trk_stage_a import test_r122_row_acceptance as R
from tests.trk_stage_a import r122_proc as P
from tests.trk_stage_a import test_r53_row_acceptance as W
from stage_a.candidate_s3a import sim_attempt_time as ATM
from stage_a.errors import Refusal, UnknownCommit
HELD = "ATTEMPT_TIME_SOURCE_CONTINUITY_HELD"
def pre(wrap): return "SIMULATION/" if wrap else ""
def accept_one(db, wrap, h):
    a, s = P.acceptor(db, wrap, True); r = W.acc(a, h); getattr(s, "_i", s).close(); return r
def reopen(db, wrap):
    try: a, s = P.acceptor(db, wrap, True)
    except Refusal as e: return e.code
    getattr(s, "_i", s).close(); return "OPENED"
def state(db, wrap): return json.loads(R.sql_get(db, pre(wrap) + ATM.AtomicAttemptTime.KEY)[0].decode())
class Reopen(unittest.TestCase):
    def after_first(self, wrap):
        d, db, hs = R.fresh(wrap); accept_one(db, wrap, hs[0]); self.assertEqual([(s, t) for s, t, _ in R.chain(db, wrap, hs)], [(1, 21)]); return d, db, hs
    def held_and_preserved(self, db, wrap, hs, tag):
        self.assertEqual(reopen(db, wrap), HELD, tag)
        self.assertEqual([(s, t) for s, t, _ in R.chain(db, wrap, hs)], [(1, 21)], "the accepted history is preserved untouched: %r" % (tag,))
    def test_1_a_deleted_minted_witness_holds_the_reopen(self):
        for wrap in (False, True):
            d, db, hs = self.after_first(wrap); R.sql_delete(db, pre(wrap) + ATM.AtomicAttemptTime.MINTED + "%020d" % 21); self.held_and_preserved(db, wrap, hs, ("witness", wrap))
    def test_2_a_generation_reset_holds_the_reopen(self):
        for wrap in (False, True):
            d, db, hs = self.after_first(wrap); st = state(db, wrap); st["generation"] = 0; R.sql_put(db, pre(wrap) + ATM.AtomicAttemptTime.KEY, json.dumps(st, sort_keys=True).encode()); self.held_and_preserved(db, wrap, hs, ("generation", wrap))
    def test_3_a_last_moved_ahead_alone_holds_the_reopen(self):
        for wrap in (False, True):
            d, db, hs = self.after_first(wrap); st = state(db, wrap); st["last"] = 31; R.sql_put(db, pre(wrap) + ATM.AtomicAttemptTime.KEY, json.dumps(st, sort_keys=True).encode()); self.held_and_preserved(db, wrap, hs, ("ahead", wrap))
    def test_4_a_state_reverted_to_the_prior_generation_holds_the_reopen(self):
        for wrap in (False, True):
            d, db, hs = R.fresh(wrap); prior = R.sql_get(db, pre(wrap) + ATM.AtomicAttemptTime.KEY)[0]; accept_one(db, wrap, hs[0]); R.sql_put(db, pre(wrap) + ATM.AtomicAttemptTime.KEY, prior); self.held_and_preserved(db, wrap, hs, ("revert", wrap))
class DamageAfterCommit(unittest.TestCase):
    def run_case(self, wrap, damage):
        d, db, hs = R.fresh(wrap); a, s = P.acceptor(db, wrap, True); raw = getattr(s, "_i", s); real = raw.txn; prior = R.sql_get(db, pre(wrap) + ATM.AtomicAttemptTime.KEY)[0]; K = pre(wrap) + ATM.AtomicAttemptTime.KEY; M = pre(wrap) + ATM.AtomicAttemptTime.CREATED
        def hook(checks, writes):
            ok = real(checks, writes)      # the REAL commit lands ...
            if damage == "state": R.sql_delete(db, K)
            elif damage == "revert": R.sql_put(db, K, prior)
            elif damage == "marker": R.sql_delete(db, M)
            raise UnknownCommit("ack lost after the damage")      # ... and the caller hears UnknownCommit
        raw.txn = hook
        try: W.acc(a, hs[0]); out = "RETURNED"
        except Refusal as e: out = e.code
        raw.txn = real; return db, hs, out
    def test_5_a_commit_followed_by_damage_and_an_unknown_ack_is_not_credited_and_the_reopen_holds(self):
        for wrap in (False, True):
            for damage in ("state", "revert", "marker"):
                tag = (wrap, damage); db, hs, out = self.run_case(wrap, damage)
                self.assertEqual(out, "RETURNED", "the commit proved the source INSIDE its transaction: the first call returns the landed record (seq 1); the damage is caught at the next use: %r" % (tag,))
                self.assertEqual([(s, t) for s, t, _ in R.chain(db, wrap, hs)], [(1, 21)], "the landed acceptance stays in the chain: %r" % (tag,))
                self.assertEqual(reopen(db, wrap), HELD, tag)
if __name__ == "__main__": unittest.main()
