"""R130 line 4 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; SIM scope, no appointed source). TB74 reproductions on 2f367b47 with test_r129_intake.trial: the journal pre-seeded with the SAME bytes of Gold 1 (104) captured by provider OTHER (or another epoch) finished with ML used on both routes (an offer of the same bytes is a RETRY and `disposition` compares the event digest only); a foreign provider re-offering a depended-on key at legFW_done / consumed also finished; two providers for one instrument in one operation (A seq 1 volume 2, B seq 2 volume 3) were merged to 5. Repair: one authenticated stream per depended-on instrument (provider, server, epoch of the offers is part of the requirement); the stored row's capture provenance is compared with the offered one at the effect; a row or a retry of another stream inside the operation's sequence range holds before any dependent effect; two streams for one instrument in one operation are a typed hold (no merged totals). LIMIT: source-qualified partitions (one journal per stream, or a stream column in the key) are the alternative; they are NOT built here and no multi-source join is guessed."""
import unittest
from .test_r129_intake import trial, J, KW, TICKS, tk
def preseed(j, **over): kw = dict(KW); kw.update(over); return j.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **kw)
class Provenance(unittest.TestCase):
    def test_1_the_clean_control_and_an_unrelated_foreign_instrument_complete(self):
        for k in ("fw", "ml"):
            j = J(); o = trial(k, j); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), k)
            j = J(); j.append("EURUSD", 1, 1000, 1.1, 140.0, 100.0, 20.0, 2, False, **dict(KW, provider="OTHER")); o = trial(k, j); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), (k, "EURUSD is not depended on"))
    def test_2_the_same_bytes_first_captured_by_another_provider_server_or_epoch_hold_before_any_effect(self):
        for k in ("fw", "ml"):
            for over in ({"provider": "OTHER"}, {"epoch": "epOTHER"}, {"server": "SRVOTHER"}):
                j = J(); self.assertEqual(preseed(j, **over), "STORED"); o = trial(k, j)
                self.assertIn("SIM_FEED_TICK_CAPTURE_HELD", o["code"] or "", (k, over, o["code"])); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, over)); self.assertEqual((o["stages"], o["finals"]), ([], []), (k, over))
    def test_3_a_foreign_stream_re_offering_a_depended_on_key_mid_run_holds_the_remaining_effects(self):
        for k, label in (("fw", "legFW_done"), ("ml", "consumed")):
            j = J(); o = trial(k, j, label=label, hook=lambda jj: jj.append("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **dict(KW, provider="OTHER")))
            self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, label)); self.assertIn("HELD", o["code"] or "", (k, label, o["code"])); self.assertNotIn(("ML", "used"), o["stages"], (k, label))
    def test_4_two_streams_for_one_instrument_in_one_operation_are_never_merged_in_either_arrival_order(self):
        from .test_r107_source import make, code
        a = ("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 2.0, 24, False, dict(KW, provider="A", epoch="eA")); b = ("XAUUSD", 2, 1500, 104.1, 140.0, 100.0, 3.0, 24, False, dict(KW, provider="B", epoch="eB"))
        for k in ("fw", "ml"):
            for order in ((a, b), (b, a)):
                f = make(k); self.assertEqual(code(f.bind_tick_journal, J(), {"P1": list(order), "P2": []}, ("XAUUSD",)), "SIM_FEED_TICK_MULTIPLE_SOURCES_FOR_ONE_INSTRUMENT_HELD", (k, order[0][1]))
    def test_5_the_journal_control_keeps_its_old_semantics_same_key_same_bytes_from_another_source_is_a_recorded_retry(self):
        j = J(); preseed(j); self.assertEqual(preseed(j, provider="OTHER"), "RETRY"); self.assertEqual(j.stats()["provenance_differs"], 1); self.assertEqual(j.stats()["stored"], 1)
if __name__ == "__main__": unittest.main()
