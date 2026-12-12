"""R57 amendment 2, item 4: B0 equality is TYPE-EXACT (a tuple is not a list, a set is not a list, False is not 0) on the normal, pre-existing, timeout, warm-duplicate and restore paths, and the replay gate refuses a look-alike envelope. Isolated candidate/SIM; nothing here admits a profile or policy."""
import copy
from stage_a.errors import Refusal
from stage_a.health import b0_producer as BP, envelope as EN
from . import test_r55_b0_producer as T
from .test_r55_b0_producer import Sink, code

def tupled(env):
    e = copy.deepcopy(env); e["SUBJECT_IDENTITY"]["SUBJECT"] = tuple(e["SUBJECT_IDENTITY"]["SUBJECT"]); return e              # ONLY the outer list becomes a tuple
class TupleSink(Sink):
    def __init__(self, mode="returns"): super().__init__(); self.mode = mode
    def commit(self, eid, payload):
        self.s[eid] = tupled(payload); self.commits += 1
        if self.mode == "timeout": raise TimeoutError("landed then timed out")
    def readback(self, eid): return copy.deepcopy(self.s.get(eid))

class Exact(T.B0Route):
    def state(self, p): return (dict(p._seq), dict(p._done), dict(p._ar._last))
    def clean(self):
        fk, rr, sub = self.fx(); s = Sink(); p = self.producer(s); r = p.produce(rr, expected_subject=sub); return fk, rr, sub, s, p, r
    def test_clean_control_commits_warms_and_restores(self):
        fk, rr, sub, s, p, r = self.clean(); eid = r["envelope"]["HEALTH_EVENT_ID"]; self.assertEqual(r["committed"], "COMMITTED"); self.assertEqual(p.produce(rr, expected_subject=sub)["committed"], "ALREADY_PRODUCED_SAME_RECEIPT")
        out = self.producer(s).restore_from_index(lambda: [copy.deepcopy(s.s[eid])], lambda: {"n": 1, "last": eid}); self.assertEqual(out["COMPLETENESS"], "VERIFIED_AGAINST_SUPPLIED_EXPECTED_HISTORY")
    def test_a_sink_that_stores_the_subject_as_a_tuple_is_refused_on_the_normal_and_timeout_paths_with_no_state_advance(self):
        for mode, want in (("returns", "B0_SINK_READBACK_NOT_THE_ENVELOPE"), ("timeout", "B0_SINK_DIFFERENT_PAYLOAD")):
            with self.subTest(mode=mode):
                self.setUp(); fk, rr, sub = self.fx(); p = self.producer(TupleSink(mode)); self.assertEqual(code(p.produce, rr, expected_subject=sub), want); self.assertEqual(self.state(p), ({}, {}, {}))
    def test_a_pre_existing_tuple_form_payload_is_refused(self):
        fk, rr, sub, s, p, r = self.clean(); eid = r["envelope"]["HEALTH_EVENT_ID"]; pre = Sink(); pre.s[eid] = tupled(s.s[eid]); q = self.producer(pre)
        self.assertEqual(code(q.produce, rr, expected_subject=sub), "B0_SINK_DIFFERENT_PAYLOAD"); self.assertEqual(self.state(q), ({}, {}, {}))
    def test_warm_duplicate_whose_sink_copy_became_a_look_alike_is_refused_not_reported_as_the_same_receipt(self):
        fk, rr, sub, s, p, r = self.clean(); eid = r["envelope"]["HEALTH_EVENT_ID"]; before = self.state(p); s.s[eid] = tupled(s.s[eid])               # the committed copy changed ONLY in the subject's outer type
        self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_DUPLICATE_ENVELOPE_NOT_THE_COMMITTED_ENVELOPE"); self.assertEqual(self.state(p), before)
    def test_restore_with_a_look_alike_sink_copy_is_refused_even_with_matching_expected_history(self):
        fk, rr, sub, s, p, r = self.clean(); eid = r["envelope"]["HEALTH_EVENT_ID"]; row = copy.deepcopy(s.s[eid]); s.s[eid] = tupled(row); q = self.producer(s)
        self.assertEqual(code(q.restore_from_index, lambda: [row], lambda: {"n": 1, "last": eid}), "B0_RESTORE_ROW_NOT_THE_SINK_ENVELOPE"); self.assertEqual(self.state(q), ({}, {}, {}))
        s.s[eid] = copy.deepcopy(row); r2 = self.producer(s)
        self.assertEqual(code(r2.restore_from_index, lambda: [tupled(row)], lambda: {"n": 1, "last": eid}), "B0_RESTORE_ROW_MALFORMED"); self.assertEqual(self.state(r2), ({}, {}, {}))              # the index row itself as a look-alike
        deep = copy.deepcopy(row); deep["SUBJECT_IDENTITY"]["SUBJECT"][0] = tuple(deep["SUBJECT_IDENTITY"]["SUBJECT"][0]); self.assertEqual(code(self.producer(s).restore_from_index, lambda: [deep]), "B0_RESTORE_ROW_MALFORMED")
    def test_the_replay_gate_denies_a_look_alike_envelope_and_advances_nothing(self):
        fk, rr, sub, s, p, r = self.clean(); env = r["envelope"]; ar = EN.AntiReplay()
        with self.assertRaises(Refusal) as c: ar.admit(tupled(env), True)
        self.assertEqual(c.exception.code, "HEALTH_ENVELOPE_TYPES_NOT_EXACT"); self.assertEqual(ar._last, {}); ar.admit(copy.deepcopy(env), True); self.assertEqual(len(ar._last), 1)
    def test_envelope_slots_that_are_not_exact_json_are_refused_before_the_sink(self):
        fk, rr, sub = self.fx(); s = Sink(); p = self.producer(s, reason_for=lambda facts, state: ({"r"}, "1")); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_ENVELOPE_NOT_EXACT_JSON_TYPES"); self.assertEqual((s.commits, self.state(p)), (0, ({}, {}, {})))
    def test_exact_equality_distinguishes_every_alias(self):
        for a, b in (([1], (1,)), ({"a": 1}, {"a": True}), ([["x", "y"]], [("x", "y")]), (["a", "b"], {"a", "b"}), (0, False), (1, 1.0), ({"a": [1]}, {"a": [1.0]})): self.assertFalse(EN.exact_equal(a, b), (a, b)); self.assertFalse(BP._same(a, b))
        self.assertTrue(EN.exact_equal({"a": [1, "x", None, True, 1.5]}, {"a": [1, "x", None, True, 1.5]}))
for _n in [n for n in dir(T.B0Route) if n.startswith("test_") and n not in Exact.__dict__]: setattr(Exact, _n, None)
