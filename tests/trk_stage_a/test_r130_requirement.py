"""R130 line 2 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). Reproduced on 2f367b47 with a bare connected Feed/MlFeed cut at published1 (persisted images + historical witness) and a file journal: (A) a restore that omits the journal and does not rebind finished COMPLETE_VERIFIED on both routes (the binding was feed memory only); (B) the same map re-bound with another depends_on ({EURUSD}) after Gold 1 bid 109 finished; (D) emptying the caller's lists or changing bid 104 to 103 after bind finished with 0 / 4 stored (the feed read the live caller objects); (E) empty lists, or EURUSD-only offers, with a Gold dependency finished (the requirement was derived from the offers). Why the R129 tests missed it: they bound a journal on the same object in the same process, never restored without it, never re-bound with another scope, never mutated the caller's data, and always offered Gold. Repair: the requirement is one record in the operation's own ledger store; offers are private immutable copies; unknown / missing / proven empty are different."""
import copy, os, tempfile, unittest
from .test_r107_source import make, run, resume, reopen, code, Stop, REC
from .test_r129_intake import TICKS, J, KW, tk
def cut(kind, j, ticks=TICKS, dep=("XAUUSD",), label="published1", **bk):
    f = make(kind); f.bind_tick_journal(j, ticks, dep, **bk); box = {}
    def st(l):
        if l == label: box["img"] = copy.deepcopy(f.images()); box["w"] = REC.HistoricalWitness.capture("W-" + l, f.rec._astore, include_current=True); raise Stop()
    try: run(f, kind, stages=st)
    except Stop: pass
    return f, box
def back(kind, box, j=None, ticks=TICKS, dep=("XAUUSD",), **bk):
    g = reopen(kind, box); b = None
    if j is not None: b = code(g.bind_tick_journal, j, ticks, dep, **bk)
    return b, (None if b else code(resume, g, kind)), g.read()["status"], g
BOTH = ("fw", "ml")
def conflict(j): j.append("XAUUSD", 1, 1000, 109.0, 140.0, 100.0, 20.0, 2, False, **KW)
class Requirement(unittest.TestCase):
    def test_1_the_clean_restore_with_the_same_journal_and_scope_completes(self):
        for k in BOTH:
            j = J(); f, box = cut(k, j); b, c, st, g = back(k, box, j); self.assertEqual((b, c, st), (None, None, "COMPLETE_VERIFIED"), k)
    def test_2_a_restore_without_the_journal_is_held_before_any_effect_and_stays_incomplete(self):
        for k in BOTH:
            j = J(); f, box = cut(k, j); b, c, st, g = back(k, box, None); self.assertEqual(c, "SIM_FEED_TICK_JOURNAL_REQUIRED_NOT_BOUND_HELD", k); self.assertNotEqual(st, "COMPLETE_VERIFIED", k)
            c2 = code(resume, g, k); self.assertEqual(c2, "SIM_FEED_TICK_JOURNAL_REQUIRED_NOT_BOUND_HELD", "the second quiet restart proves nothing: still held")
    def test_3_a_kept_conflict_with_the_scope_narrowed_to_another_instrument_is_held_not_completed(self):
        for k in BOTH:
            j = J(); f, box = cut(k, j); conflict(j); b, c, st, g = back(k, box, j, TICKS, ("EURUSD",)); self.assertEqual(b, "SIM_FEED_TICK_REQUIREMENT_DIFFERS_FROM_PERSISTED_HELD", k); self.assertNotEqual(st, "COMPLETE_VERIFIED", k)
            b, c, st, g = back(k, box, j); self.assertIsNone(b); self.assertNotEqual(st, "COMPLETE_VERIFIED", "the right scope sees the conflict"); self.assertIn("HELD", c or "", k)
    def test_4_a_replaced_empty_journal_is_another_identity_and_is_held(self):
        for k in BOTH:
            j = J(); f, box = cut(k, j); j2 = J(); b, c, st, g = back(k, box, j2); self.assertEqual(b, "SIM_FEED_TICK_REQUIREMENT_DIFFERS_FROM_PERSISTED_HELD", k); self.assertNotEqual(st, "COMPLETE_VERIFIED", k); self.assertNotEqual(j.anchor(), j2.anchor()); self.assertEqual(j2.stats()["stored"], 0, "the replacement journal received nothing")
    def test_5_changing_the_callers_lists_after_bind_changes_nothing(self):
        for k in BOTH:
            for name, mut in (("emptied", lambda t: [t[x].clear() for x in t]), ("bid", lambda t: t["P1"].__setitem__(0, tk("XAUUSD", 1, 103.0)))):
                t = {x: list(v) for x, v in TICKS.items()}; j = J(); f = make(k); f.bind_tick_journal(j, t, ("XAUUSD",)); mut(t); c = code(run, f, k)
                self.assertEqual((c, f.read()["status"]), (None, "COMPLETE_VERIFIED"), (k, name)); self.assertEqual(j.stats()["stored"], 4, (k, name)); self.assertEqual(j.ticks("XAUUSD")[0]["bid"], 104.0, "the journal holds the OFFERED value")
    def test_6_unknown_missing_and_proven_empty_are_different(self):
        for k in BOTH:
            f = make(k); self.assertEqual(code(f.bind_tick_journal, J(), {"P1": [], "P2": []}, ("XAUUSD",)), "SIM_FEED_TICK_DEPENDED_ON_INSTRUMENT_NOT_OFFERED_HELD", k)
            f = make(k); self.assertEqual(code(f.bind_tick_journal, J(), {"P1": [tk("EURUSD", 1, 1.1)], "P2": []}, ("XAUUSD",)), "SIM_FEED_TICK_DEPENDED_ON_INSTRUMENT_NOT_OFFERED_HELD", k)
            f = make(k); self.assertEqual(code(f.bind_tick_journal, J(), {"P1": [], "P2": []}), "SIM_FEED_TICK_DEPENDENCY_UNKNOWN_HELD", k)
            f = make(k); j = J(); self.assertIsNone(code(f.bind_tick_journal, j, {"P1": [], "P2": []}, ("XAUUSD",), proven_empty={"XAUUSD": {"basis": "08d528033113acf65c67d6460bc787706715aa67b6bbd751538b502eec05715a", "range": [1, 3]}})); self.assertIsNone(code(run, f, k)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertIn("08d528033113acf65c67d6460bc787706715aa67b6bbd751538b502eec05715a", f.ledger_store.get(f.TICKREQ + f.op)[0].decode())
    def test_7_a_feed_that_never_bound_a_journal_stays_the_historical_unbound_feed(self):
        for k in BOTH:
            f = make(k); self.assertIsNone(code(run, f, k)); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertIsNone(f.ledger_store.get(f.TICKREQ + f.op))
    def test_8_a_second_different_requirement_for_the_same_operation_is_held(self):
        for k in BOTH:
            f = make(k); j = J(); f.bind_tick_journal(j, TICKS, ("XAUUSD",)); g = make(k); self.assertIsNone(code(g.bind_tick_journal, j, TICKS, ("XAUUSD",)), "another operation object binds the same journal")
            h = make(k); h.ledger_store = f.ledger_store; self.assertEqual(code(h.bind_tick_journal, j, TICKS, ("EURUSD", "XAUUSD")), "SIM_FEED_TICK_REQUIREMENT_DIFFERS_FROM_PERSISTED_HELD", k)
    def test_9_the_anchor_row_is_identity_not_an_incident_and_not_part_of_the_content_digest(self):
        a, b = J(), J()
        self.assertIsNotNone(a.anchor()); self.assertNotEqual(a.anchor(), b.anchor(), "two journals have different identities")
        self.assertEqual(a.stats()["incidents"], 0, "the anchor row is not counted as an incident")
        self.assertEqual(a.digest(), b.digest(), "two empty journals with the same content have the same digest whatever their identity")
if __name__ == "__main__": unittest.main()
