"""R109 15/16/23 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; synthetic): the 15-minute six-native-stream snapshot gate and the append-only six-month recall register. Real broker calendars, durable store, retention table and Streamlit settings are OPEN."""
import datetime, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_native_schedule as N
P = "SIM_NATIVE_"
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
# R110 dated edit: the prior is typed and same-stream
def streams(**over):
    s = {n: {"due": False, "prior": {"close_id": "%s-prev" % n, "available": 100, "stream": n, "state": "VERIFIED"}} for n in N.NATIVE}; s["M15"] = {"due": True, "state": "VERIFIED", "close_id": "M15-now", "available": 1000}
    for k, v in over.items(): s[k] = v
    return s
DAY = lambda c: datetime.date(2026, 1, 1) + datetime.timedelta(days=c)      # SUPPLIED test calendar: cutoff = day offset from 2026-01-01
class Gate(unittest.TestCase):
    def test_1_only_the_due_stream_changes_and_the_rest_keep_their_last_verified_close_with_the_same_id(self):
        g = N.snapshot_gate(1001, streams()); self.assertEqual(g["closes"]["M15"], "M15-now"); self.assertEqual(g["closes"]["H1"], "H1-prev"); self.assertEqual(g["carried"], ("H1", "H4", "D1", "W1", "MN1"))
    def test_2_a_due_stream_missing_late_held_or_available_at_the_cutoff_holds_the_whole_package(self):
        for bad in ({"due": True, "state": "MISSING", "close_id": "x", "available": 5}, {"due": True, "state": "HELD", "close_id": "x", "available": 5}, {"due": True, "state": "VERIFIED", "close_id": "x", "available": 1001}, {"due": True, "state": "VERIFIED", "close_id": "x", "available": 2000}, {"due": True, "state": "VERIFIED", "close_id": "", "available": 5}):
            self.assertIn(code(N.snapshot_gate, 1001, streams(H1=bad)), (P + "DUE_STREAM_MISSING_OR_HELD", P + "DUE_STREAM_NOT_AVAILABLE_BEFORE_THE_CUTOFF_HELD"), repr(bad))
    def test_3_unknown_or_missing_intervals_and_a_not_due_stream_without_a_verified_prior_are_held_never_aggregated(self):
        s = streams(); s["H12"] = {"due": False, "prior": {"close_id": "x", "available": 1, "stream": "H12", "state": "VERIFIED"}}; self.assertEqual(code(N.snapshot_gate, 1001, s), P + "INTERVAL_UNKNOWN_REJECTED")
        s = streams(); del s["MN1"]; self.assertEqual(code(N.snapshot_gate, 1001, s), P + "INTERVAL_MISSING_HELD")
        self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": None})), P + "NOT_DUE_STREAM_HAS_NO_VERIFIED_PRIOR_CLOSE_HELD"); self.assertEqual(code(N.snapshot_gate, 1001, streams(D1={"due": False, "prior": {"close_id": "D1-prev", "available": 1001, "stream": "D1", "state": "VERIFIED"}})), P + "NOT_DUE_STREAM_HAS_NO_VERIFIED_PRIOR_CLOSE_HELD", "a prior not strictly before the cutoff")
        self.assertEqual(code(N.snapshot_gate, True, streams()), P + "SNAPSHOT_INPUT_MALFORMED_HELD")
class Recall(unittest.TestCase):
    def reg(self): return N.RecallRegister(DAY)
    def ev(self, **o): return dict(dict(requester="Owner", reason="r", authority="A", decided_at=1, effective_at=181, first_excluded_cutoff=181, before_version="v1", after_version="v2", side="FW", variable="MN1_MEAN12", parent_ids=("P1",)), **o)
    def test_1_the_window_is_jan1_to_jun30_inclusive_and_jul1_is_the_first_excluded_day(self):
        r = self.reg(); self.assertTrue(r.in_window(0, 2026)); self.assertTrue(r.in_window(180, 2026), "Jun 30 inclusive"); self.assertFalse(r.in_window(181, 2026), "Jul 1 excluded"); self.assertFalse(r.in_window(-1, 2026), "Dec 31 before")
        self.assertEqual(code(N.RecallRegister, None), P + "BROKER_CALENDAR_PORT_REQUIRED_HELD")
    def test_2_one_recipient_stops_and_the_other_is_unaffected_and_the_account_separates_each_state(self):
        r = self.reg(); r.append("R1", **self.ev()); cycles = [179, 180, 181, 182]
        ev = {"dispatched": {179, 180, 182}, "acknowledged": {179}, "received": {179}, "used": set()}
        a = r.account("FW", "MN1_MEAN12", 182, cycles, ev); self.assertEqual(a, {179: "RECEIPT_ONLY", 180: "DISPATCHED_UNACKNOWLEDGED", 181: "ENDED", 182: "UNEXPECTED_POST_STOP_DELIVERY"})
        b = r.account("ML", "MN1_MEAN12", 182, cycles, {"dispatched": set(cycles), "acknowledged": set(cycles), "received": set(cycles), "used": set(cycles)}); self.assertEqual(set(b.values()), {"USED"}, "the other side is unaffected")
        self.assertEqual(r.account("FW", "MN1_MEAN12", 182, [179], {"dispatched": None, "acknowledged": None, "received": None, "used": None}), {179: "UNRESOLVED_UNKNOWN_HISTORY"}, "unknown history is never zero-filled")
    def test_3_new_discretionary_changes_need_a_reason_old_records_stay_visible_as_unresolved_and_events_are_never_altered(self):
        r = self.reg()
        for bad in ("", "   ", None): self.assertEqual(code(r.append, "N" + repr(bad), **self.ev(reason=bad)), P + "RECALL_REASON_MISSING_HELD", repr(bad))
            
        r.append("OLD1", legacy=True, **self.ev(reason="")); r.append("OLD2", legacy=True, **self.ev(reason=None, side="ML")); self.assertEqual([e["reason_status"] for e in r.events()], ["UNRESOLVED", "UNRESOLVED"])
        snap = r.events(); snap[0]["reason"] = "tampered"; self.assertNotEqual(r.events()[0]["reason"], "tampered", "events() returns a copy"); self.assertEqual(code(r.append, "OLD1", **self.ev()), P + "RECALL_IDENTITY_HELD")
    def test_4_a_late_ack_of_a_prior_dispatch_is_not_a_post_stop_delivery_and_reenable_is_a_new_identity(self):
        r = self.reg(); r.append("R1", **self.ev()); self.assertEqual(r.late_acknowledgements("FW", "MN1_MEAN12", {180: 182, 179: 179}), {180: "LATE_ACK_OF_PRIOR_DISPATCH", 179: "ACK_IN_TIME"})
        r.append("R2", **self.ev(effective_at=200, first_excluded_cutoff=200, before_version="v2", after_version="v3")); self.assertEqual(len(r.events()), 2, "a second event, not a revival of the first")
if __name__ == "__main__": unittest.main()
