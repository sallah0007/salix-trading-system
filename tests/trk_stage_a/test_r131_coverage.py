"""R131 item 1 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Independent TB74 reproduction on fec71193 re-derived here: the Gold offers cover only seq 1 and 2, the declared expected range is 1..3, and the missing seq 3 is preseeded by ANOTHER provider/server/epoch. On fec71193 both routes finished COMPLETE_VERIFIED with ML used because `_tick_verify_effect` read foreign rows only inside the offered min/max and `_tick_coverage` counted every row of the instrument whatever its stream; `window` summed 2 rows of A and 3 of B as 5 and answered COMPLETE. Repair: the required range is the hull of the offered AND the declared expected range, coverage is computed on the authenticated stream only, and a window that holds rows of more than one stream is never COMPLETE."""
import unittest
from .test_r129_intake import TICKS, KW, J, trial, tk, disp
FOREIGN = (dict(provider="OTHER"), dict(server="OTHERSRV"), dict(epoch="epOTHER"))
P2_NONE = dict(TICKS, P2=[])
def seed(j, seq, bid=105.0, **over):
    j.append("XAUUSD", seq, 1000, bid, 140.0, 100.0, 20.0, 2, False, **dict(KW, **over))
BOTH = ("fw", "ml")
class Required(unittest.TestCase):
    def held(self, o, k, why):
        self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", (k, why, o["code"])); self.assertTrue(o["code"] and "SIM_FEED_TICK" in o["code"], (k, why, o["code"]))
        self.assertFalse(o["stages"], (k, why, "no recipient effect")); self.assertEqual(o["solo"], 0, (k, why, "no standalone record")); self.assertEqual(o["finals"], [], (k, why, "no final written"))
    def test_1_a_foreign_stream_row_on_the_declared_missing_seq_never_fills_the_gap(self):
        for k in BOTH:
            for over in FOREIGN:
                j = J(); seed(j, 3, **over); o = trial(k, j, ticks=P2_NONE, expect=[("XAUUSD", 1, 3)]); self.held(o, k, over)
    def test_2_removing_gold_1_from_the_offers_with_a_foreign_row_on_1_is_held(self):
        for k in BOTH:
            j = J(); seed(j, 1, bid=104.0, provider="OTHER"); t = dict(TICKS, P1=[TICKS["P1"][1], TICKS["P1"][2]]); o = trial(k, j, ticks=t, expect=[("XAUUSD", 1, 3)]); self.held(o, k, "gold1 foreign")
    def test_3_the_clean_control_still_completes_and_unrelated_histories_do_not_widen_the_range(self):
        for k in BOTH:
            j = J(); o = trial(k, j, expect=[("XAUUSD", 1, 3)]); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), k)
            j = J(); j.append("EURUSD", 1, 1000, 1.2, 140.0, 100.0, 20.0, 2, False, **dict(KW, provider="OTHER")); o = trial(k, j, expect=[("XAUUSD", 1, 3)]); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), (k, "an unrelated instrument of another stream never holds"))
            j = J(); seed(j, 100, provider="OTHER"); o = trial(k, j, expect=[("XAUUSD", 1, 3)]); self.assertEqual((o["code"], o["status"]), (None, "COMPLETE_VERIFIED"), (k, "a foreign row far outside the required range is unrelated history"))
    def test_4_a_foreign_row_above_the_authenticated_top_does_not_widen_the_gap_test_either(self):
        for k in BOTH:
            j = J(); seed(j, 4, provider="OTHER"); o = trial(k, j, expect=[("XAUUSD", 1, 4)]); self.assertIn("SIM_FEED_TICK_COVERAGE_GAP_HELD", o["code"] or "", (k, "seq 4 exists only as another stream's row: the declared range is NOT covered")); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED")
    def test_8_a_second_stream_re_offering_a_stored_key_inside_the_declared_range_but_outside_the_offers_holds(self):
        for k in BOTH:
            j = J(); seed(j, 3); self.assertEqual(j.append("XAUUSD", 3, 1000, 105.0, 140.0, 100.0, 20.0, 2, False, **dict(KW, provider="OTHER")), "RETRY", "the same key and bytes from another provider is a recorded second claim"); o = trial(k, j, ticks=P2_NONE, expect=[("XAUUSD", 1, 3)])
            self.assertEqual(o["code"] and o["code"].startswith("SIM_FEED_TICK"), True, (k, o["code"])); self.assertNotEqual(o["status"], "COMPLETE_VERIFIED", k)
class Window(unittest.TestCase):
    def test_5_two_from_a_and_three_from_b_is_never_complete_and_the_streams_stay_separate(self):
        j = J(); j.declare_expected("XAUUSD", 1, 5)
        for s in (1, 2): seed(j, s, provider="A", server="SA", epoch="eA")
        for s in (3, 4, 5): seed(j, s, provider="B", server="SB", epoch="eB")
        w = j.window("XAUUSD", 0, 1 << 53); self.assertEqual(w["tick_count"], 5); self.assertNotEqual(w["coverage"], "COMPLETE"); self.assertEqual(w["coverage"], "MIXED_SOURCES"); self.assertEqual(sorted(w["sources"]), [("A", "SA", "eA"), ("B", "SB", "eB")])
        wa = j.window("XAUUSD", 0, 1 << 53, source=("A", "SA", "eA")); self.assertEqual((wa["tick_count"], wa["coverage"], wa["missing"]), (2, "GAPS", [(3, 5)]))
        wb = j.window("XAUUSD", 0, 1 << 53, source=("B", "SB", "eB")); self.assertEqual((wb["tick_count"], wb["coverage"], wb["missing"]), (3, "GAPS", [(1, 2)]))
    def test_6_one_stream_keeps_the_historical_answers(self):
        j = J(); j.declare_expected("XAUUSD", 1, 3)
        for s in (1, 2, 3): seed(j, s)
        w = j.window("XAUUSD", 0, 1 << 53); self.assertEqual((w["coverage"], w["sources"]), ("COMPLETE", [("P", "SRVP", "epP")]))
        self.assertEqual(J().window("XAUUSD", 0, 1)["coverage"], "UNKNOWN")
    def test_7_an_equal_value_swap_between_sources_is_not_the_same_evidence(self):
        j = J(); seed(j, 1, bid=104.0, provider="OTHER"); self.assertEqual(j.verify_offer("XAUUSD", 1, 1000, 104.0, 140.0, 100.0, 20.0, 2, False, **dict(KW)), "CAPTURE_PROVENANCE_DIFFERS")
if __name__ == "__main__": unittest.main()
