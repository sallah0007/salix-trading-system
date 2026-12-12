"""R57 engineering item 3: B0 maintenance sink snapshot and TYPE-EXACT equality (isolated candidate/SIM; evidence is not control; nothing here admits a profile or policy or promotes anything)."""
import copy
from stage_a.errors import Refusal
from stage_a.health import b0_producer as BP, envelope as EN
from . import test_r55_b0_producer as T
from .test_r55_b0_producer import Sink, code

class Editing(Sink):
    """Edits the payload it was GIVEN (NOT_HEALTHY -> HEALTHY) before copying, then returns, raises (unknown outcome) or times out."""
    def __init__(self, mode): super().__init__(); self.mode = mode
    def commit(self, eid, payload):
        payload["PRODUCER_REPORTED_LOCAL_STATE"] = "HEALTHY"; self.s[eid] = copy.deepcopy(payload); self.commits += 1
        if self.mode == "unknown": raise RuntimeError("landed then raised")
        if self.mode == "timeout": raise TimeoutError("timed out after landing")
class FalseSeq(Sink):
    def __init__(self, mode): super().__init__(); self.mode = mode
    def commit(self, eid, payload):
        p = copy.deepcopy(payload); p["PRODUCER_SEQUENCE"] = False; self.s[eid] = p; self.commits += 1               # False == 0 in Python
        if self.mode == "timeout": raise TimeoutError("timed out after landing")

class Exact(T.B0Wired):
    def seq(self, p): return (dict(p._seq), dict(p._done), dict(p._ar._last))
    def test_clean_control_commits_and_the_unchanged_path_is_not_refused(self):
        self.wire(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[self.o["B"][0].key()][:2], ("PRODUCED", "COMMITTED"))
    def test_a_sink_that_edits_the_passed_state_is_refused_on_every_path_and_the_core_denial_is_unchanged(self):
        for mode in ("returns", "unknown", "timeout"):
            with self.subTest(mode=mode):
                self.setUp(); self.sink = Editing(mode); self.wire(); self.src["in1"] = 99.0                                                           # changed-only: the failing fact
                self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); k = self.o["B"][0].key(); st, how = self.o["B"][1].b0_results[k][:2]
                self.assertEqual(st, "REFUSED", mode); self.assertIn(how, ("B0_SINK_READBACK_NOT_THE_ENVELOPE", "B0_SINK_DIFFERENT_PAYLOAD"), mode)
                self.denied("B", "n0", 0, 14); self.denied("A", "na", 0, 14)                                                                            # FW/ML denial comes only from the Core record, unchanged by the refusal
    def test_the_refused_producer_advances_no_state_and_reports_the_snapshot_not_the_sinks_edit(self):
        for mode in ("returns", "unknown", "timeout"):
            with self.subTest(mode=mode):
                fk, rr, sub = self.fx(); self.src["in1"] = 99.0; sink = Editing(mode); p = self.producer(sink); before = self.seq(p)
                self.assertIn(code(p.produce, rr, expected_subject=sub), ("B0_SINK_READBACK_NOT_THE_ENVELOPE", "B0_SINK_DIFFERENT_PAYLOAD")); self.assertEqual(self.seq(p), before)
                self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_SINK_DIFFERENT_PAYLOAD")                                             # a retry meets the contradicting stored payload and refuses; it is not accepted as a second sequence
    def test_false_versus_int_zero_is_refused_on_normal_preexisting_timeout_and_restore_paths(self):
        fk, rr, sub = self.fx(); sink = FalseSeq("returns"); p = self.producer(sink)
        self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_SINK_READBACK_NOT_THE_ENVELOPE"); self.assertEqual(p._seq, {})                  # normal
        fk, rr, sub = self.fx(); good = Sink(); r = self.producer(good).produce(rr, expected_subject=sub); eid = r["envelope"]["HEALTH_EVENT_ID"]
        pre = Sink(); pre.s[eid] = copy.deepcopy(good.s[eid]); pre.s[eid]["PRODUCER_SEQUENCE"] = False
        self.assertEqual(code(self.producer(pre).produce, rr, expected_subject=sub), "B0_SINK_DIFFERENT_PAYLOAD")                                        # pre-existing
        to = FalseSeq("timeout"); self.assertEqual(code(self.producer(to).produce, rr, expected_subject=sub), "B0_SINK_DIFFERENT_PAYLOAD")             # timeout
        row = copy.deepcopy(good.s[eid]); fb = copy.deepcopy(row); fb["PRODUCER_SEQUENCE"] = False; s2 = Sink(); s2.s[eid] = fb
        self.assertEqual(code(self.producer(s2).restore_from_index, lambda: [row], lambda: {"n": 1, "last": eid}), "B0_RESTORE_ROW_NOT_THE_SINK_ENVELOPE")  # cold restore with a supplied matching count/last id
    def test_clean_unknown_retry_and_restore_still_work_exactly(self):
        fk, rr, sub = self.fx(); s = Sink(); s.fail_after = True; p = self.producer(s); r = p.produce(rr, expected_subject=sub); self.assertEqual(r["committed"], "COMMITTED_AFTER_UNKNOWN")
        self.assertEqual(p.produce(rr, expected_subject=sub)["committed"], "ALREADY_PRODUCED_SAME_RECEIPT")
        eid = r["envelope"]["HEALTH_EVENT_ID"]; q = self.producer(s); out = q.restore_from_index(lambda: [copy.deepcopy(s.s[eid])], lambda: {"n": 1, "last": eid}); self.assertEqual(out["restored_envelopes"], 1)
        s3 = Sink(); s3.fail_before = True; p3 = self.producer(s3); self.assertEqual(code(p3.produce, rr, expected_subject=sub), "B0_SINK_OUTCOME_UNKNOWN"); s3.fail_before = False; self.assertEqual(p3.produce(rr, expected_subject=sub)["committed"], "COMMITTED")
    def test_anti_replay_requires_an_actual_true_integrity_result(self):
        fk, rr, sub = self.fx(); s = Sink(); env = self.producer(s).produce(rr, expected_subject=sub)["envelope"]
        for bad in ("False", "True", 1, "yes", [1], object()):
            with self.subTest(bad=repr(bad)):
                with self.assertRaises(Refusal) as c: EN.AntiReplay().admit(copy.deepcopy(env), bad)
                self.assertEqual(c.exception.code, "HEALTH_INTEGRITY_BINDING_FAILED")
        EN.AntiReplay().admit(copy.deepcopy(env), True)
for _n in [n for n in dir(T.B0Wired) if n.startswith("test_") and n not in Exact.__dict__]: setattr(Exact, _n, None)
