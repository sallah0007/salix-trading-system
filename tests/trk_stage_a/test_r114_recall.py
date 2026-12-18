"""R114 item 16 (v149 actions 07/08; Tracker/Composer scope only; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False): scoped ties, partial query scope, unknown evidence, typed restore, provenance, late-ack scope. Every case runs for FW and ML, before and after restore, in BOTH insertion orders."""
import unittest
from . import test_r109_schedule as S
from stage_a.errors import Refusal
N, P = S.N, S.P
def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    except Exception as e: return "CRASH:" + type(e).__name__      # an untyped crash is an ASSERTION failure here, never a pass
KS = ("dispatched", "acknowledged", "received", "used")
EMPTY = {k: set() for k in KS}
UNK = "UNRESOLVED_CONFLICTING_RECALL_DECISIONS"
class _B(unittest.TestCase):
    reg = S.Recall.reg; ev = S.Recall.ev
    def twin(self, side, order):
        r = self.reg(); a = dict(rid="G1", kw=dict(instrument="XAUUSD", timeframe="MN1")); b = dict(rid="G2", kw=dict(legacy=True))
        for x in (a, b) if order == 0 else (b, a): r.append(x["rid"], **x["kw"], **self.ev(side=side))
        return r
    def restored(self, r): return N.RecallRegister.restore(r._day, r.events())

class Ties(_B):
    def test_1_scoped_and_unscoped_twins_conflict_in_both_orders_before_and_after_restore(self):
        seen = []
        for side in ("FW", "ML"):
            for order in (0, 1):
                r = self.twin(side, order)
                for reg in (r, self.restored(r)):
                    self.assertEqual(reg.account(side, "MN1_MEAN12", 200, [181], EMPTY, instrument="XAUUSD", timeframe="MN1"), {181: UNK}, (side, order))
                    c = code(reg.recall_for, side, "MN1_MEAN12", 200, instrument="XAUUSD", timeframe="MN1"); self.assertEqual(c, P + "RECALL_DECISIONS_CONFLICT_HELD", (side, order))
                    try: reg.recall_for(side, "MN1_MEAN12", 200, instrument="XAUUSD", timeframe="MN1")
                    except Exception as e: seen.append((side, e.args[0] if e.args else str(e)))
                self.assertEqual({e["id"] for e in r.events()}, {"G1", "G2"}, "both ids are preserved")
        self.assertTrue(all("G1,G2" in w for _, w in seen), "the conflict names BOTH ids sorted, whatever the insertion order")
    def test_2_two_identical_scoped_decisions_stay_a_deterministic_conflict_free_tie_in_both_orders(self):
        for order in (0, 1):
            r = self.reg(); ids = ("A", "B") if order == 0 else ("B", "A")
            for i in ids: r.append(i, instrument="XAUUSD", timeframe="MN1", **self.ev())
            for reg in (r, self.restored(r)): self.assertEqual(reg.account("FW", "MN1_MEAN12", 200, [181], EMPTY, instrument="XAUUSD", timeframe="MN1"), {181: "ENDED"}, order)
    def test_3_xauusd_stop_181_and_xagusd_stop_201_never_leak_into_each_other(self):
        for order in (0, 1):
            r = self.reg(); a = ("XA", dict(instrument="XAUUSD", timeframe="MN1"), self.ev()); b = ("XG", dict(instrument="XAGUSD", timeframe="MN1"), self.ev(effective_at=201, first_excluded_cutoff=201))
            for rid, sc, e in ((a, b) if order == 0 else (b, a)): r.append(rid, **sc, **e)
            for reg in (r, self.restored(r)):
                self.assertEqual(reg.account("FW", "MN1_MEAN12", 210, [181, 201], {"dispatched": {201}, "acknowledged": set(), "received": set(), "used": set()}, instrument="XAUUSD", timeframe="MN1")[201], "UNEXPECTED_POST_STOP_DELIVERY")
                self.assertEqual(reg.account("FW", "MN1_MEAN12", 210, [181], {"dispatched": {181}, "acknowledged": set(), "received": set(), "used": set()}, instrument="XAGUSD", timeframe="MN1")[181], "DISPATCHED_UNACKNOWLEDGED", "the XAGUSD stop starts at 201, so 181 still dispatches")

class Scope(_B):
    def r(self, side="FW"):
        r = self.reg(); r.append("G", instrument="XAUUSD", timeframe="MN1", **self.ev(side=side)); return r
    def test_4_a_half_scope_is_refused_before_any_lookup_at_recall_for_and_account(self):
        for side in ("FW", "ML"):
            r = self.r(side)
            for kw in (dict(timeframe="D1"), dict(instrument="XAUUSD"), dict(instrument="", timeframe="MN1"), dict(instrument="XAUUSD", timeframe=" ")):
                self.assertEqual(code(r.recall_for, side, "MN1_MEAN12", 200, **kw), P + "RECALL_QUERY_SCOPE_INCOMPLETE_HELD", (side, kw))
                self.assertEqual(code(r.account, side, "MN1_MEAN12", 200, [181], EMPTY, **kw), P + "RECALL_QUERY_SCOPE_INCOMPLETE_HELD", (side, kw))
            self.assertEqual(len(r.events()), 1, "nothing was written")
    def test_5_the_exact_controls_stay_isolated(self):
        for side in ("FW", "ML"):
            r = self.r(side)
            self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], EMPTY, instrument="XAUUSD", timeframe="MN1"), {181: "ENDED"})
            self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], {"dispatched": {181}, "acknowledged": set(), "received": set(), "used": set()}, instrument="EURUSD", timeframe="MN1"), {181: "DISPATCHED_UNACKNOWLEDGED"})
            self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], {"dispatched": {181}, "acknowledged": set(), "received": set(), "used": set()}, instrument="XAUUSD", timeframe="D1"), {181: "DISPATCHED_UNACKNOWLEDGED"})

class Unknown(_B):
    def test_6_unknown_stage_evidence_is_never_ended_and_a_positive_contradiction_still_wins(self):
        for side in ("FW", "ML"):
            for unk in ("acknowledged", "received", "used"):
                r = self.reg(); r.append("G", instrument="XAUUSD", timeframe="MN1", **self.ev(side=side)); ev = dict(EMPTY, **{unk: None})
                self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], ev, instrument="XAUUSD", timeframe="MN1"), {181: "UNRESOLVED_UNKNOWN_HISTORY"}, (side, unk))
                other = [k for k in ("acknowledged", "received", "used") if k != unk][0]
                self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], dict(ev, **{other: {181}}), instrument="XAUUSD", timeframe="MN1"), {181: "CONTRADICTORY_EVIDENCE_WITHOUT_DISPATCH"}, (side, unk))
            r = self.reg(); r.append("G", **self.ev(side=side)); self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], dict(EMPTY, dispatched=None)), {181: "UNRESOLVED_UNKNOWN_HISTORY"})

class Export(_B):
    def test_7_a_deleted_or_extra_key_in_an_exported_event_is_a_typed_hold_a_present_blank_stays_unresolved(self):
        for side in ("FW", "ML"):
            r = self.reg(); r.append("G", **self.ev(side=side)); base = r.events()
            for k in ("authority", "requester", "reason", "parent_ids", "legacy", "id", "side"):
                ev = [{x: y for x, y in e.items() if x != k} for e in base]; self.assertEqual(code(N.RecallRegister.restore, r._day, ev), P + "RECALL_EXPORT_MALFORMED_HELD", (side, k))
            self.assertEqual(code(N.RecallRegister.restore, r._day, [dict(base[0], extra=1)]), P + "RECALL_EXPORT_MALFORMED_HELD"); self.assertEqual(code(N.RecallRegister.restore, r._day, ["x"]), P + "RECALL_EXPORT_MALFORMED_HELD")
            l = self.reg(); l.append("L", legacy=True, **self.ev(side=side, authority="", reason="", parent_ids=(), before_version="v1", after_version="v1"))
            back = self.restored(l); self.assertEqual(back.events(), l.events()); self.assertEqual(back.account(side, "MN1_MEAN12", 200, [181], EMPTY), {181: "UNRESOLVED_INCOMPLETE_RECALL_RECORD"})
    def test_8_a_new_stop_needs_a_transition_and_parent_provenance_a_legacy_one_stays_unresolved(self):
        for side in ("FW", "ML"):
            r = self.reg()
            for kw in (dict(parent_ids=()), dict(before_version="v1", after_version="v1"), dict(before_version="", after_version="v2")):
                self.assertEqual(code(r.append, "N", **self.ev(side=side, **kw)), P + "RECALL_TRANSITION_OR_PARENT_PROVENANCE_MISSING_HELD", (side, kw))
            self.assertEqual(r.events(), [])
            r.append("L", legacy=True, **self.ev(side=side, parent_ids=())); self.assertEqual(r.account(side, "MN1_MEAN12", 200, [181], EMPTY), {181: "UNRESOLVED_INCOMPLETE_RECALL_RECORD"}, "empty parents never read as ENDED")
    def test_9_late_acknowledgements_are_scoped(self):
        r = self.reg(); r.append("G", instrument="XAUUSD", timeframe="MN1", **self.ev())
        a = r.late_acknowledgements("FW", "MN1_MEAN12", {170: 190}, instrument="XAUUSD", timeframe="MN1"); b = r.late_acknowledgements("FW", "MN1_MEAN12", {170: 190}, instrument="XAGUSD", timeframe="MN1")
        self.assertEqual((a, b), ({170: "LATE_ACK_OF_PRIOR_DISPATCH"}, {170: "ACK_IN_TIME"}))
        self.assertEqual(code(r.late_acknowledgements, "FW", "MN1_MEAN12", {170: 190}, instrument="XAUUSD"), P + "RECALL_QUERY_SCOPE_INCOMPLETE_HELD")
