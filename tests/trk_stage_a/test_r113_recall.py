"""R113 item 4 (MR09-13 evidence, Tracker/Composer scope only; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; Health owns incidents separately): blank requester/authority, supersession authority, hidden contradictory evidence, exact scope, restart. Controls: clean, failing, restored."""
import itertools, unittest
from . import test_r109_schedule as S
N, P, code = S.N, S.P, S.code
KS = ("dispatched", "acknowledged", "received", "used")
class _B(unittest.TestCase):
    reg = S.Recall.reg; ev = S.Recall.ev
class Authority(_B):
    def test_1_a_blank_requester_or_authority_is_not_a_decision_on_either_side(self):
        for side in ("FW", "ML"):
            for k in ("requester", "authority"):
                for bad in ("", "   ", None, 5):
                    r = self.reg(); self.assertEqual(code(r.append, "X", **self.ev(side=side, **{k: bad})), P + "RECALL_REQUESTER_OR_AUTHORITY_MISSING_HELD", (side, k, bad)); self.assertEqual(r.events(), [])
    def test_2_a_legacy_record_without_authority_stays_visible_but_never_reads_as_ended(self):
        for side in ("FW", "ML"):
            r = self.reg(); r.append("L", legacy=True, **self.ev(side=side, authority="", reason="")); self.assertEqual(r.events()[-1]["who_status"], "UNRESOLVED")
            self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], {k: set() for k in KS}), {181: "UNRESOLVED_INCOMPLETE_RECALL_RECORD"})
    def test_3_a_supersession_needs_a_named_requester_authority_reason_and_the_superseded_parent(self):
        r = self.reg(); r.append("A1", **self.ev())
        for label, kw in (("no parent", dict(parent_ids=())), ("other parent", dict(parent_ids=("Z",))), ("blank authority", dict(authority=" ", parent_ids=("A1",))), ("blank reason", dict(reason=" ", parent_ids=("A1",)))):
            self.assertIn(code(r.append, "B", supersedes="A1", **self.ev(**kw)), (P + "RECALL_SUPERSESSION_UNAUTHORISED_HELD", P + "RECALL_REQUESTER_OR_AUTHORITY_MISSING_HELD", P + "RECALL_REASON_MISSING_HELD"), label)
        self.assertEqual(len(r.events()), 1, "nothing was written by a refused supersession"); self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 200)["id"], "A1", "the reason of A1 was not replaced")
        r.append("B", supersedes="A1", **self.ev(reason="corrected", parent_ids=("A1",))); self.assertEqual(r.recall_for("FW", "MN1_MEAN12", 200)["reason"], "corrected")      # restored control: the valid one works
    def test_4_a_duplicate_or_blank_parent_id_is_refused(self):
        r = self.reg()
        for bad in (("P", "P"), ("",), (3,)): self.assertEqual(code(r.append, "X", **self.ev(parent_ids=bad)), P + "RECALL_PARENT_IDS_MALFORMED_HELD", bad)
class Patterns(_B):
    WANT = {(0, 0, 0, 0): "EXPECTED_BUT_NO_DISPATCH_EVIDENCE", (1, 0, 0, 0): "DISPATCHED_UNACKNOWLEDGED", (1, 1, 0, 0): "ACKNOWLEDGED_NOT_RECEIVED", (1, 1, 1, 0): "RECEIPT_ONLY", (1, 1, 1, 1): "USED"}
    def test_5_all_sixteen_patterns_without_a_stop_are_exact_and_no_later_evidence_is_hidden(self):
        for side in ("FW", "ML"):
            r = self.reg(); r.append("O", **self.ev(side="ML" if side == "FW" else "FW"))      # the OTHER side's stop never leaks
            for bits in itertools.product((0, 1), repeat=4):
                ev = {k: ({180} if b else set()) for k, b in zip(KS, bits)}; got = r.account(side, "MN1_MEAN12", 200, [180], ev)[180]
                want = self.WANT.get(bits) or ("CONTRADICTORY_EVIDENCE_WITHOUT_DISPATCH" if not bits[0] else "CONTRADICTORY_EVIDENCE_OUT_OF_ORDER"); self.assertEqual(got, want, (side, bits))
    def test_6_the_three_reported_patterns_are_contradictions(self):
        for bits in ((1, 0, 1, 1), (1, 1, 0, 1), (1, 0, 0, 1)):
            r = self.reg(); ev = {k: ({180} if b else set()) for k, b in zip(KS, bits)}; self.assertEqual(r.account("FW", "MN1_MEAN12", 200, [180], ev), {180: "CONTRADICTORY_EVIDENCE_OUT_OF_ORDER"}, bits)
    def test_7_unknown_history_and_future_cycles_are_unchanged(self):
        r = self.reg(); self.assertEqual(r.account("FW", "MN1_MEAN12", 200, [180], {"dispatched": None, "acknowledged": set(), "received": set(), "used": set()}), {180: "UNRESOLVED_UNKNOWN_HISTORY"})
        full = {k: {181} for k in KS}; self.assertEqual(r.account("FW", "MN1_MEAN12", 180, [181], full), {181: "NOT_DUE"})
class Scope(_B):
    def test_8_the_exact_instrument_and_timeframe_travel_with_the_record_the_conflict_and_the_export(self):
        r = self.reg(); r.append("A", instrument="XAUUSD", timeframe="MN1", **self.ev(reason="x")); r.append("B", instrument="XAUUSD", timeframe="MN1", **self.ev(reason="y"))
        self.assertTrue(all((e["instrument"], e["timeframe"]) == ("XAUUSD", "MN1") for e in r.events()))
        with self.assertRaises(Exception) as cm: r.recall_for("FW", "MN1_MEAN12", 200, instrument="XAUUSD", timeframe="MN1")
        self.assertIn("XAUUSD", str(cm.exception)); self.assertIn("MN1", str(cm.exception)); self.assertEqual(r.account("FW", "MN1_MEAN12", 200, [181], {k: set() for k in KS}, instrument="XAUUSD", timeframe="MN1"), {181: "UNRESOLVED_CONFLICTING_RECALL_DECISIONS"})
    def test_9_another_scope_is_not_ended_by_this_scopes_stop_and_an_unscoped_record_is_unresolved_not_skipped(self):
        r = self.reg(); r.append("A", instrument="XAUUSD", timeframe="MN1", **self.ev()); E = {k: set() for k in KS}
        self.assertEqual(r.account("FW", "MN1_MEAN12", 200, [181], E, instrument="XAUUSD", timeframe="MN1"), {181: "ENDED"}); self.assertEqual(r.account("FW", "MN1_MEAN12", 200, [181], E, instrument="EURUSD", timeframe="MN1"), {181: "EXPECTED_BUT_NO_DISPATCH_EVIDENCE"})
        u = self.reg(); u.append("U", **self.ev()); self.assertEqual(u.account("FW", "MN1_MEAN12", 200, [181], E, instrument="XAUUSD", timeframe="MN1"), {181: "UNRESOLVED_INCOMPLETE_RECALL_RECORD"})
    def test_10_scope_must_be_both_fields_or_neither(self):
        for kw in (dict(instrument="XAUUSD"), dict(timeframe="MN1"), dict(instrument="", timeframe="MN1")): self.assertEqual(code(self.reg().append, "X", **dict(self.ev(), **kw)), P + "RECALL_SCOPE_MALFORMED_HELD", kw)
    def test_11_a_supersession_across_scopes_is_invalid(self):
        r = self.reg(); r.append("A", instrument="XAUUSD", timeframe="MN1", **self.ev()); self.assertEqual(code(r.append, "B", supersedes="A", instrument="EURUSD", timeframe="MN1", **self.ev(parent_ids=("A",))), P + "RECALL_SUPERSESSION_INVALID_HELD")
class Restart(_B):
    def test_12_a_restored_register_answers_exactly_like_the_original_in_both_insertion_orders(self):
        for first in ("a", "b"):
            r = self.reg(); r.append("A1", instrument="XAUUSD", timeframe="MN1", **self.ev(reason="no value")); r.append("A2", supersedes="A1", instrument="XAUUSD", timeframe="MN1", **self.ev(reason="accuracy", parent_ids=("A1",)))
            q = N.RecallRegister.restore(S.DAY, r.events()); E = {k: set() for k in KS}
            for rr in (r, q): self.assertEqual(rr.account("FW", "MN1_MEAN12", 200, [180, 181], E, instrument="XAUUSD", timeframe="MN1"), {180: "EXPECTED_BUT_NO_DISPATCH_EVIDENCE", 181: "ENDED"}); self.assertEqual(rr.recall_for("FW", "MN1_MEAN12", 200)["id"], "A2")
    def test_13_a_tampered_export_is_revalidated_not_loaded(self):
        r = self.reg(); r.append("A1", **self.ev()); ev = r.events(); ev[0]["authority"] = " "
        with self.assertRaises(Exception) as cm: N.RecallRegister.restore(S.DAY, ev)
        self.assertIn("RECALL_REQUESTER_OR_AUTHORITY_MISSING_HELD", cm.exception.code)
if __name__ == "__main__": unittest.main()
