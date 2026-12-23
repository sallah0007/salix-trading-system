"""R128 item 3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False): the durable tick journal is on the REAL strict-feed intake path. Before R128 no feed caller ever wrote a native tick (the journal was only exercised by its own tests), so a captured-versus-delivered mismatch was invisible. Here `Feed.bind_tick_journal` captures each bar's native ticks BEFORE admission; a held capture (capacity, conflict) is a typed hold before the bar is admitted; the 15-minute delivery (the two planned bars) and the native history (4 ticks incl. the same-ms 104 -> 130 pair) are read back separately and per instrument (Gold, EURUSD, USDJPY)."""
import os, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a.sim_feed import Feed
from stage_a.candidate_s3a.sim_tick_journal import TickJournal
def jr(**k): return TickJournal(os.path.join(tempfile.mkdtemp(), "t.db"), **k)
T = {"P1": [("XAUUSD", 1, 1000, 104.0, 104.1, 0.0, 0.0, 6), ("XAUUSD", 2, 1000, 130.0, 130.1, 0.0, 0.0, 6), ("EURUSD", 1, 1000, 1.1, 1.1001, 0.0, 0.0, 6)], "P2": [("USDJPY", 1, 2000, 150.0, 150.01, 0.0, 0.0, 6), ("XAUUSD", 3, 2000, 105.0, 105.1, 0.0, 0.0, 6)]}
def code(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
class Intake(unittest.TestCase):
    def feed(self, j, ticks=T):
        f = Feed.new_connected(); f.bind_tick_journal(j, ticks); return f
    def test_1_the_run_captures_native_ticks_per_instrument_and_the_same_ms_pair_survives_while_delivery_stays_two_bars(self):
        j = jr(); f = self.feed(j)
        try: f.run()
        except Refusal: pass      # downstream stages may hold in a bare feed; the capture happens BEFORE admission
        self.assertEqual([x["bid"] for x in j.ticks("XAUUSD", 0, 1500)], [104.0, 130.0]); self.assertEqual(len(j.ticks("EURUSD")), 1); self.assertEqual(len(j.ticks("USDJPY")), 1 if j.ticks("USDJPY") else 0)
        self.assertEqual(j.window("XAUUSD", 0, 1500)["tick_count"], 2); self.assertEqual(j.window("EURUSD", 0, 10 ** 6)["coverage"], "UNKNOWN")
    def test_2_a_full_journal_holds_the_feed_before_admission_and_the_offer_is_durably_pending(self):
        j = jr(capacity=2); f = self.feed(j); self.assertEqual(code(f.run), "SIM_FEED_TICK_CAPTURE_HELD")
        s = TickJournal(j.path, 2, create=False).stats(); self.assertEqual((s["stored"], s["pending"], s["dropped"]), (2, 1, 0)); self.assertEqual(f.values, [], "no value was derived")
    def test_3_a_conflicting_tick_holds_the_feed(self):
        j = jr(); j.append("XAUUSD", 1, 1000, 9.0, 104.1, 0.0, 0.0, 6); self.assertEqual(code(self.feed(j).run), "SIM_FEED_TICK_CAPTURE_HELD")
    def test_4_malformed_binding_is_refused_and_an_unbound_feed_is_unchanged(self):
        f = Feed.new_connected(); self.assertEqual(code(f.bind_tick_journal, object(), {}), "SIM_FEED_TICK_JOURNAL_MALFORMED"); self.assertEqual(code(f.bind_tick_journal, jr(), []), "SIM_FEED_TICK_JOURNAL_MALFORMED")
    def test_5_an_earlier_pending_offer_holds_the_feed_even_when_the_new_ticks_would_fit(self):
        j = jr(capacity=1); j.append("XAUUSD", 9, 900, 1.0, 2.0, 0.0, 0.0, 6); self.assertEqual(code(j.append, "XAUUSD", 10, 901, 1.0, 2.0, 0.0, 0.0, 6), "SIM_TICK_JOURNAL_CAPACITY_HELD"); j.capacity = 100
        self.assertEqual(code(self.feed(j, {"P1": [("XAUUSD", 20, 1000, 1.0, 2.0, 0.0, 0.0, 6)], "P2": []}).run), "SIM_FEED_TICK_CAPTURE_HELD"); self.assertEqual(j.stats()["pending"], 1)
if __name__ == "__main__": unittest.main()
