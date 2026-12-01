"""R56: opt-in sink-backed restoration of B0Producer anti-replay/sequence/duplicate state from a SUPPLIED index, on the ACTUAL producer and row-route fixture. Index/custody/canonical layout are held; legacy (no restore) unchanged."""
import copy
from stage_a.errors import Refusal
from stage_a.health import b0_producer as BP
from .test_r55_b0_producer import B0Route, Sink, prof, code


class Restore(B0Route):
    def two(self):
        fk, rr, sub = self.fx(); sink = Sink(); p = self.producer(sink); e0 = p.produce(rr, expected_subject=sub)["envelope"]
        self.src["in1"] = 77.0; e1 = p.produce(rr, expected_subject=sub)["envelope"]; self.assertEqual((e0["PRODUCER_SEQUENCE"], e1["PRODUCER_SEQUENCE"]), (0, 1))
        return rr, sub, sink, [e0, e1]

    def test_restored_producer_keeps_the_original_duplicate_and_continues_the_own_sequence_and_unrelated_subject_starts_fresh(self):
        rr, sub, sink, idx = self.two(); n = sink.commits
        q = self.producer(sink); out = q.restore_from_index(lambda: copy.deepcopy(idx)); self.assertEqual((out["restored_subjects"], out["restored_envelopes"], out["AUTHORITATIVE"]), (1, 2, False))
        d = q.produce(rr, expected_subject=sub); self.assertEqual((d["committed"], d["envelope"]), ("ALREADY_PRODUCED_SAME_RECEIPT", idx[1])); self.assertEqual(sink.commits, n)      # original retained, no second sequence
        self.src["in1"] = 2.0; e2 = q.produce(rr, expected_subject=sub)["envelope"]; self.assertEqual(e2["PRODUCER_SEQUENCE"], 2)                                                  # NOT reset to 0
        fka, rra, suba = self.fx("A"); self.assertEqual(q.produce(rra, expected_subject=suba)["envelope"]["PRODUCER_SEQUENCE"], 0)                                                  # unrelated subject independent
        fresh = self.producer(sink); self.assertEqual(fresh.produce(rr, expected_subject=sub)["envelope"]["PRODUCER_SEQUENCE"], 0)                           # legacy without restore: memory-only (the reset the restore closes)

    def test_restored_anti_replay_refuses_a_replayed_older_packet(self):
        rr, sub, sink, idx = self.two(); q = self.producer(sink); q.restore_from_index(lambda: idx)
        self.assertEqual(code(q._ar.admit, copy.deepcopy(idx[0]), True), "HEALTH_REPLAY_OR_STALE"); self.assertEqual(code(q._ar.admit, copy.deepcopy(idx[1]), True), "HEALTH_REPLAY_OR_STALE")

    def test_every_bad_index_refuses_all_or_nothing_and_the_producer_then_behaves_as_a_fresh_one(self):
        rr, sub, sink, idx = self.two(); e0, e1 = idx
        forged = copy.deepcopy(e1); forged["PRODUCER_REPORTED_LOCAL_STATE"] = "HEALTHY" if e1["PRODUCER_REPORTED_LOCAL_STATE"] != "HEALTHY" else "NOT_HEALTHY"
        foreign = copy.deepcopy(e0); foreign["PRODUCER_ID"] = "OTHER"
        bad_sub = copy.deepcopy(e0); bad_sub["SUBJECT_IDENTITY"]["SUBJECT"] = "x"
        ghost = copy.deepcopy(e1); ghost["HEALTH_EVENT_ID"] = "HE-GHOST"
        def boom(): raise RuntimeError("x")
        cases = [(None, "B0_RESTORE_INDEX_PORT_INVALID"), (boom, "B0_RESTORE_INDEX_UNREADABLE"), (lambda: 5, "B0_RESTORE_INDEX_UNREADABLE"), (lambda: ["x"], "B0_RESTORE_ROW_MALFORMED"),
                 (lambda: [e0, forged], "B0_RESTORE_ROW_NOT_THE_SINK_ENVELOPE"), (lambda: [e0, ghost], "B0_RESTORE_ROW_NOT_THE_SINK_ENVELOPE"), (lambda: [foreign], "B0_RESTORE_FOREIGN_PRODUCER"),
                 (lambda: [e1, e0], "B0_RESTORE_SEQUENCE_GAP_OR_ORDER"), (lambda: [e1], "B0_RESTORE_SEQUENCE_GAP_OR_ORDER"), (lambda: [e0, e0], "B0_RESTORE_DUPLICATE_EVENT"), (lambda: [bad_sub], "B0_RESTORE_ROW_MALFORMED")]
        for port, exp in cases:
            q = self.producer(sink); self.assertEqual(code(q.restore_from_index, port), exp, exp); self.assertEqual((q._seq, q._done, q._ar._last), ({}, {}, {}), exp)
        q = self.producer(sink); q.restore_from_index(lambda: idx); self.assertEqual(code(q.restore_from_index, lambda: idx), "B0_RESTORE_ONLY_ON_FRESH_PRODUCER")
        q = self.producer(sink); q.produce(rr, expected_subject=sub); self.assertEqual(code(q.restore_from_index, lambda: idx), "B0_RESTORE_ONLY_ON_FRESH_PRODUCER")
        class Down(Sink):
            def readback(self, eid): raise RuntimeError("down")
        self.assertEqual(code(self.producer(Down()).restore_from_index, lambda: idx), "B0_RESTORE_SINK_UNREADABLE")
        self.assertEqual(code(self.producer(sink, producer=None).restore_from_index, lambda: idx), "B0_PROFILE_SLOT_HELD")


class RestoreCompleteness(B0Route):
    two = Restore.two
    def test_omitted_tail_is_refused_when_expected_history_is_supplied_and_labelled_unverified_when_not(self):
        rr, sub, sink, idx = self.two(); e0, e1 = idx; exp = lambda: {"n": 2, "last": e1["HEALTH_EVENT_ID"]}
        q = self.producer(sink); self.assertEqual(code(q.restore_from_index, lambda: [e0], exp), "B0_RESTORE_EXPECTED_HISTORY_MISSING"); self.assertEqual((q._seq, q._done, q._ar._last), ({}, {}, {}))       # Root187 omitted-tail control: old HEALTHY prefix refused
        self.assertEqual(code(self.producer(sink).restore_from_index, lambda: [], exp), "B0_RESTORE_EXPECTED_HISTORY_MISSING")                                                         # empty known history
        r = self.producer(sink).restore_from_index(lambda: [e0]); self.assertEqual(r["COMPLETENESS"], "UNVERIFIED_NO_EXPECTED_HISTORY")                                                  # legacy/no expected: runs, but never claims complete
        self.src["in1"] = 2.0; q2 = self.producer(sink); q2.restore_from_index(lambda: [e0]); self.assertEqual(q2.produce(rr, expected_subject=sub)["envelope"], e0)     # documents the UNVERIFIED limit: the old positive is still answered without the readback
    def test_full_index_with_matching_expected_history_restores_and_continues_and_bad_expectations_are_held_or_refused_before_swap(self):
        rr, sub, sink, idx = self.two(); e0, e1 = idx; lastid = e1["HEALTH_EVENT_ID"]
        q = self.producer(sink); out = q.restore_from_index(lambda: idx, lambda: {"n": 2, "last": lastid}); self.assertEqual(out["COMPLETENESS"], "VERIFIED_AGAINST_SUPPLIED_EXPECTED_HISTORY")
        self.src["in1"] = 2.0; self.assertEqual(q.produce(rr, expected_subject=sub)["envelope"]["PRODUCER_SEQUENCE"], 2)                                                                 # continues; HEALTHY old fact is not re-answered as seq 0
        def boom(): raise RuntimeError("x")
        for port, exp in ((boom, "B0_RESTORE_EXPECTED_HISTORY_HELD"), (lambda: None, "B0_RESTORE_EXPECTED_HISTORY_HELD"), (lambda: {"n": 2}, "B0_RESTORE_EXPECTED_HISTORY_HELD"), (lambda: {"n": -1, "last": None}, "B0_RESTORE_EXPECTED_HISTORY_HELD"),
                          (lambda: {"n": 2, "last": None}, "B0_RESTORE_EXPECTED_HISTORY_HELD"), (lambda: {"n": 1, "last": lastid}, "B0_RESTORE_EXPECTED_HEAD_STALE_OR_ADVANCED"), (lambda: {"n": 2, "last": e0["HEALTH_EVENT_ID"]}, "B0_RESTORE_EXPECTED_HEAD_MISMATCH")):
            z = self.producer(sink); self.assertEqual(code(z.restore_from_index, lambda: idx, port), exp); self.assertEqual((z._seq, z._done, z._ar._last), ({}, {}, {}), exp)
        self.assertEqual(code(self.producer(sink).restore_from_index, lambda: idx, lambda: {"n": 0, "last": None}), "B0_RESTORE_EXPECTED_HEAD_STALE_OR_ADVANCED")      # recorded-empty expectation vs a non-empty index
