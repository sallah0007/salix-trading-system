"""R56 consumption-claims ledger EXPECTED-HISTORY seam: deleting the WHOLE claims log (HEAD included) is indistinguishable from an empty ledger when the log is the only witness of its own completeness. An OPTIONAL SUPPLIED expected-head readback (held OUTSIDE the log's store) is compared to the recovered (n, last). The anchor's own custody/durability is NOT established (no production supplier exists; none is invented); legacy (no port) behaviour is unchanged and the gap is shown, not hidden."""
import unittest
from stage_a.errors import Refusal
from stage_a.ml import durable_ml as DML, consumption_claim as CC
from tests.trk_stage_a.test_r56_durable_ml import MemL, code
from tests.trk_stage_a.test_r56_consumer_request import H
def log(st): return DML.EventLog(st, "ml/claims", H)
def build(n=2):
    st = MemL(); led = DML.DurableClaimLedger(log(st))
    for i in range(n): led.record(CC.ConsumptionClaim("c%d" % i, "B1", "D1", 10 + i, False, "ERA", None), manifest_feed_era_id="ERA")
    return st, led
def anchor_of(led): return {"n": led._log._n, "last": led._log._last}
def rec(st, eh, allow_empty=True): return DML.DurableClaimLedger.recover(log(st), allow_empty, expected_head=eh)
class ClaimsExpectedHead(unittest.TestCase):
    def test_whole_log_deletion_is_refused_only_with_the_supplied_expected_history_and_legacy_is_unchanged(self):
        st, led = build(); a = anchor_of(led); self.assertEqual(a["n"], 2); self.assertTrue(isinstance(a["last"], str))
        self.assertEqual(len(rec(st, lambda: dict(a)).claims()), 2)                                                                        # positive: exact history
        seen = []; rec(st, lambda: seen.append(1) or dict(a)); self.assertEqual(seen, [1])                                                     # read ONCE
        saved = {k: v for k, v in st.d.items() if k.startswith("ml/claims")}
        for k in saved: del st.d[k]                                                                                                           # the WHOLE log, HEAD included
        self.assertEqual(rec(st, None).claims(), ())                                                                                          # LEGACY: indistinguishable from empty (the disclosed gap, unchanged)
        self.assertEqual(code(rec, st, lambda: dict(a)), "DURABLE_ML_LOG_EXPECTED_HISTORY_MISSING")                                           # with the supplied history it is refused
        self.assertEqual(rec(st, lambda: {"n": 0, "last": None}).claims(), ())                                                                # a genuine first run (expected empty) is still allowed
        st.d.update(saved); self.assertEqual(len(rec(st, lambda: dict(a)).claims()), 2)                                                       # exact restoration
    def test_stale_other_last_and_unusable_anchor_never_read_as_absence(self):
        st, led = build(); a = anchor_of(led)
        self.assertEqual(code(rec, st, lambda: {"n": 1, "last": "x"}), "DURABLE_ML_LOG_EXPECTED_HEAD_STALE_OR_ADVANCED")                         # log advanced past the anchor
        self.assertEqual(code(rec, st, lambda: {"n": 0, "last": None}), "DURABLE_ML_LOG_EXPECTED_HEAD_STALE_OR_ADVANCED")                        # expected empty but events exist
        self.assertEqual(code(rec, st, lambda: {"n": 3, "last": "x"}), "DURABLE_ML_LOG_EXPECTED_HISTORY_MISSING")
        self.assertEqual(code(rec, st, lambda: {"n": 2, "last": "other"}), "DURABLE_ML_LOG_EXPECTED_HEAD_MISMATCH")                              # same count, different history
        boom = lambda: (_ for _ in ()).throw(RuntimeError())
        for bad in (boom, lambda: None, lambda: "x", lambda: {"n": 2}, lambda: dict(a, extra=1), lambda: {"n": True, "last": "x"}, lambda: {"n": -1, "last": None}, lambda: {"n": 0, "last": "x"}, lambda: {"n": 2, "last": None}, lambda: {"n": 2, "last": ""}, lambda: {"n": 1.0, "last": "x"}):
            self.assertEqual(code(rec, st, bad), "DURABLE_ML_EXPECTED_HEAD_HELD")
        with self.assertRaises(Refusal): DML.DurableClaimLedger.recover(log(st), True, expected_head=3)                                         # a non-callable port is not a silent skip (calling it raises -> HELD)
        self.assertEqual(len(rec(st, lambda: dict(a)).claims()), 2)                                                                            # restoration
