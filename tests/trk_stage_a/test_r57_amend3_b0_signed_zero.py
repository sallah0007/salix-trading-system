"""R57 amendment 3, item 4: B0 exact equality keeps the SIGN of an admitted finite float (0.0 and -0.0 are equal numbers but different exact values with different canonical text and integrity). This does not choose an official timestamp type. Isolated candidate/SIM; nothing here admits a profile or policy."""
import copy
from stage_a.health import b0_producer as BP, envelope as EN
from . import test_r55_b0_producer as T
from .test_r55_b0_producer import Sink, code, GENUINE_TIMES

def signed(z): return lambda o, r: dict(GENUINE_TIMES, LAST_VERIFIED_GOOD_AT=z)
class SignedZero(T.B0Route):
    def state(self, p): return (dict(p._seq), dict(p._done), dict(p._ar._last))
    def make(self, z, sink=None):
        fk, rr, sub = self.fx(); s = sink or Sink(); p = self.producer(s, times_for=signed(z)); r = p.produce(rr, expected_subject=sub); return rr, sub, s, p, r
    def test_helper_distinguishes_the_sign_of_zero_and_nothing_else_changes(self):
        self.assertFalse(EN.exact_equal({"a": 0.0}, {"a": -0.0})); self.assertFalse(EN.exact_equal([0.0], [-0.0])); self.assertFalse(BP._same(0.0, -0.0))
        for a, b in ((0.0, 0.0), (-0.0, -0.0), (1.5, 1.5), (-2.5, -2.5)): self.assertTrue(EN.exact_equal(a, b), (a, b))
        self.assertFalse(EN.exact_equal(0, 0.0)); self.assertFalse(EN.exact_equal(0.0, False))
    def test_the_profile_integrity_differs_so_the_two_envelopes_are_genuinely_different(self):
        a = self.make(0.0)[4]["envelope"]; self.setUp(); b = self.make(-0.0)[4]["envelope"]; self.assertNotEqual(a["PRODUCER_SIGNATURE_OR_INTEGRITY_BINDING"], b["PRODUCER_SIGNATURE_OR_INTEGRITY_BINDING"])
    def test_controls_zero_and_negative_zero_each_commit_and_warm_replay_as_themselves(self):
        for z in (0.0, -0.0):
            with self.subTest(z=repr(z)):
                self.setUp(); rr, sub, s, p, r = self.make(z); eid = r["envelope"]["HEALTH_EVENT_ID"]; self.assertEqual(r["committed"], "COMMITTED")
                import math; self.assertEqual(math.copysign(1.0, s.s[eid]["LAST_VERIFIED_GOOD_AT"]), math.copysign(1.0, z)); self.assertEqual(p.produce(rr, expected_subject=sub)["committed"], "ALREADY_PRODUCED_SAME_RECEIPT")
    def test_warm_duplicate_whose_sink_copy_flipped_the_zero_sign_is_refused_with_no_state_advance(self):
        for z, w in ((0.0, -0.0), (-0.0, 0.0)):
            with self.subTest(z=repr(z)):
                self.setUp(); rr, sub, s, p, r = self.make(z); eid = r["envelope"]["HEALTH_EVENT_ID"]; before = self.state(p); s.s[eid] = dict(s.s[eid], LAST_VERIFIED_GOOD_AT=w)
                self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_DUPLICATE_ENVELOPE_NOT_THE_COMMITTED_ENVELOPE"); self.assertEqual(self.state(p), before)
    def test_restore_with_a_sink_copy_that_flipped_the_zero_sign_is_refused_with_no_state_advance(self):
        self.setUp(); rr, sub, s, p, r = self.make(0.0); eid = r["envelope"]["HEALTH_EVENT_ID"]; row = copy.deepcopy(s.s[eid]); s.s[eid] = dict(row, LAST_VERIFIED_GOOD_AT=-0.0); q = self.producer(s, times_for=signed(0.0))
        self.assertEqual(code(q.restore_from_index, lambda: [row], lambda: {"n": 1, "last": eid}), "B0_RESTORE_ROW_NOT_THE_SINK_ENVELOPE"); self.assertEqual(self.state(q), ({}, {}, {}))
        s.s[eid] = copy.deepcopy(row); ok = self.producer(s, times_for=signed(0.0)); ok.restore_from_index(lambda: [row], lambda: {"n": 1, "last": eid}); self.assertEqual(len(ok._seq) + len(ok._done) > 0, True)          # control: the unflipped copy restores
    def test_a_sink_that_stores_the_other_zero_on_the_first_commit_is_refused(self):
        class FlipSink(Sink):
            def commit(self, eid, payload): self.s[eid] = dict(copy.deepcopy(payload), LAST_VERIFIED_GOOD_AT=-0.0); self.commits += 1
        fk, rr, sub = self.fx(); p = self.producer(FlipSink(), times_for=signed(0.0)); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_SINK_READBACK_NOT_THE_ENVELOPE"); self.assertEqual(self.state(p), ({}, {}, {}))
for _n in [n for n in dir(T.B0Route) if n.startswith("test_") and n not in SignedZero.__dict__]: setattr(SignedZero, _n, None)
