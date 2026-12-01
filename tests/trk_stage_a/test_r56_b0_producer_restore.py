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
