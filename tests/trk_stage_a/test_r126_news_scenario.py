"""R126 item 5 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; no production authority). The 10:15 price 104 -> 10:17 news -> 10:17:10 two-second spike to 130 -> 10:30 price 104 scenario against the EXISTING News Hub V2 resolver and the SIM native tick journal: the spike lives only in the native ticks (both 15-minute closes read 104), the news is consumable only from its own public AND receipt clocks (no lookahead, late receipt is withheld), a correction with another payload is MULTIPLE_CANDIDATES without a governed rule, a no-event attestation cannot coexist with a consumable event, a source outage is not NO_NEWS, interpretive causation labels are refused, and resolving urgent news adds no price bar and changes no cadence (it reads the context store only). A separate urgent-news-only SIM PROPOSAL record, restart enrolment, distinct route receipts, FW/ML evidence for news and the rule that no special request fills a regular gap are NOT BUILT (owner Coder; next dependency: a governed news proposal contract)."""
import os, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.context import news_hub_v2 as N
from stage_a.candidate_s3a.sim_tick_journal import TickJournal
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r13_context_resolver import ev, daily
T = 1_700_000_000 - (1_700_000_000 % 86400) + 10 * 3600      # 10:00:00 UTC of some day
def at(h, m, s=0): return T + (h - 10) * 3600 + m * 60 + s
def news(**o): return ev("NEWS-1", **dict(dict(rev_at=at(10, 17), PUBLICLY_AVAILABLE_AT=at(10, 17), SALIX_RECEIVED_AT=at(10, 17, 5), AVAILABLE_ASOF=at(10, 17, 5)), **o))
def code(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
def ticks():
    j = TickJournal(os.path.join(tempfile.mkdtemp(), "t.db")); s = 0
    for sec, px in ((at(10, 15), 104.0), (at(10, 17, 10), 130.0), (at(10, 17, 11), 130.5), (at(10, 17, 12), 111.0), (at(10, 30), 104.0)):
        j.append("XAUUSD", s, sec * 1000, px, px + 0.1, 0.0, 1.0); s += 1
    return j
class Scenario(unittest.TestCase):
    def test_1_the_spike_survives_in_the_native_ticks_while_both_quarter_hour_closes_read_104(self):
        j = ticks(); self.assertEqual([x["bid"] for x in j.ticks("XAUUSD", at(10, 15) * 1000, at(10, 15, 1) * 1000)], [104.0]); self.assertEqual([x["bid"] for x in j.ticks("XAUUSD", at(10, 30) * 1000, at(10, 30, 1) * 1000)], [104.0])
        self.assertEqual([x["bid"] for x in j.read_second("XAUUSD", at(10, 17, 10))], [130.0]); self.assertEqual(max(x["bid"] for x in j.ticks("XAUUSD")), 130.5)
    def test_2_news_is_not_consumable_before_its_public_and_receipt_clocks_and_is_after_them(self):
        d = daily(ISSUED_AT=at(10, 0)); before = N.resolve_context("REQUIRED", d, [news()], at(10, 15), None, "DECISION_CUTOFF"); after = N.resolve_context("REQUIRED", d, [news()], at(10, 30), None, "DECISION_CUTOFF")
        self.assertEqual((before["events"], [w[1] for w in before["withheld"]]), ([], ["REVISION_NOT_YET_AVAILABLE"])); self.assertEqual(len(after["events"]), 1)
    def test_3_late_receipt_withholds_the_news_even_though_it_was_public_at_ten_seventeen(self):
        late = news(SALIX_RECEIVED_AT=at(10, 40), AVAILABLE_ASOF=at(10, 40)); r = N.resolve_context("REQUIRED", daily(ISSUED_AT=at(10, 0)), [late], at(10, 30), None, "DECISION_CUTOFF")
        self.assertEqual((r["events"], [w[1] for w in r["withheld"]]), ([], ["SALIX_NOT_YET_RECEIVED"]))
    def test_4_a_correction_with_another_payload_is_multiple_candidates_without_a_governed_rule(self):
        r = N.resolve_context("REQUIRED", daily(ISSUED_AT=at(10, 0)), [news(h="h1"), news(h="h2", seq=2)], at(10, 30), None, "DECISION_CUTOFF"); self.assertEqual((r["verdict"], r["multiple_candidates"], r["events"]), ("MULTIPLE_CANDIDATES", ["NEWS-1"], []))
    def test_5_a_no_event_attestation_cannot_coexist_with_a_consumable_event(self):
        self.assertEqual(code(N.resolve_context, "REQUIRED", daily(ISSUED_AT=at(10, 0), EVENT_PRESENCE_STATE="NO_EVENT_RECORDED"), [news()], at(10, 30), None, "DECISION_CUTOFF"), "DAILY_PRESENCE_CONTRADICTS_EVENTS")
    def test_6_a_source_outage_or_partial_coverage_is_never_no_news(self):
        for chg in (dict(SOURCE_AVAILABILITY_STATE="UNAVAILABLE"), dict(COVERAGE_STATE="PARTIAL")):
            self.assertIsNotNone(code(N.resolve_context, "REQUIRED", daily(ISSUED_AT=at(10, 0), EVENT_PRESENCE_STATE="NO_EVENT_RECORDED", **chg), [], at(10, 30), None, "DECISION_CUTOFF"), chg)
        self.assertEqual(code(N.resolve_context, "REQUIRED", None, [], at(10, 30), None, "DECISION_CUTOFF"), "REQUIRED_CONTEXT_FAIL_CLOSED")
    def test_7_interpretive_causation_is_refused_and_resolving_news_adds_no_bar_or_tick_or_cadence(self):
        self.assertEqual(code(N.check_event_record, news(CAUSED_MOVE="yes")), "EVENT_RECORD_INTERPRETIVE_LABEL")
        j = ticks(); n0 = j.stats()["captured"]; ivs = D.INTERVALS; N.resolve_context("REQUIRED", daily(ISSUED_AT=at(10, 0)), [news()], at(10, 30), None, "DECISION_CUTOFF")
        self.assertEqual((j.stats()["captured"], D.INTERVALS), (n0, ivs)); self.assertNotIn("M20", D.INTERVALS)
    def test_8_a_simultaneous_instrument_with_no_tick_reads_empty_not_fabricated(self):
        j = ticks(); j.append("EURUSD", 0, at(10, 15) * 1000, 1.1, 1.1001, 0.0, 1.0); self.assertEqual(j.read_second("EURUSD", at(10, 17, 10)), []); self.assertEqual(j.summary("EURUSD", at(10, 17) * 1000, at(10, 18) * 1000)["tick_count"], 0); self.assertEqual(j.window("EURUSD", at(10, 17) * 1000, at(10, 18) * 1000)["coverage"], "UNKNOWN", "an empty window with nothing declared is UNKNOWN coverage, never proof of zero")
if __name__ == "__main__": unittest.main()
