"""R118 item 1: per-participant rendezvous accounting. FOUND on 76d12096: the tolerant `verify_rendezvous` accepted TWO BrokenBarrierError waiters as soon as ANY early refusal existed (in a two-party run one early refusal cannot explain two broken waits). The accounting gives every participant exactly one verdict and requires broken waiters + early refusals to equal the participants; a parent-ordered abort (cancelled) is distinguished from a timeout."""
import unittest
from . import r115_proc as P

def r(who, n, ok, code=None, bar=False): return {"who": who, "ok": ok, "code": code, "rendezvous": dict({"n": n}, **({"bar": "BrokenBarrierError"} if bar else {}))}
class Acct(unittest.TestCase):
    def test_1_two_broken_waits_in_a_two_party_run_with_an_early_code_is_rejected(self):
        res = [r("w1", 1, True, bar=True), r("w2", 1, True, bar=True), r("w3", 0, False, "STALE")]
        v, bad = P.account(res[:2] + [], [0, 0]); self.assertEqual(sorted(w for w, _ in bad), ["w1", "w2"], "no early refusal at all: unexplained")
        v, bad = P.account([r("w1", 1, True, bar=True), r("w2", 1, True, bar=True), r("w3", 0, False, "STALE")], [0, 0, 0]); self.assertEqual(bad, [], "three writers: two broken waits + one early refusal account for all three")
        v, bad = P.account([r("w1", 1, True, bar=True), r("w2", 1, True, bar=True)] , [0, 0]); self.assertTrue(bad)
        res2 = [r("w1", 1, True, bar=True), r("w2", 0, False, "STALE"), r("w3", 1, True)]
        v, bad = P.account(res2, [0, 0, 0]); self.assertEqual(sorted(w for w, _ in bad), ["w1"], "a broken wait next to a FULL participant is not explained by the early refusal")
    def test_2_cancellation_ordered_by_the_parent_is_legitimate_and_a_full_rendezvous_is_not_cancellation(self):
        v, bad = P.account([r("w1", 1, True, bar=True), r("w2", 1, True, bar=True)], [0, 0], cancelled=True); self.assertEqual(bad, [])
        v, bad = P.account([r("w1", 1, True), r("w2", 1, True, bar=True)], [0, 0], cancelled=True); self.assertEqual([w for w, _ in bad], ["w1"])
    def test_3_unaccounted_and_nonzero_exit_are_rejected(self):
        v, bad = P.account([r("w1", 0, True), r("w2", 1, True)], [0, 1]); self.assertEqual(bad, [("w1", "UNACCOUNTED"), ("exit", 1)])
        v, bad = P.account([r("w1", 1, True), r("w2", 1, True)], [0, 0], strict=True); self.assertEqual(bad, [])
if __name__ == "__main__": unittest.main()
