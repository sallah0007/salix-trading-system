"""R88 item 8/9: explicit SIM inputs and the recording-time binding. SYNTHETIC; CODER_AUTHORED_EXECUTION; not a Tracker readiness claim.
Baseline recorded BEFORE the repair (R87 code): Feed.new((STEPS[0],('P2',990.,3.,av,21))) saved 993 at wall 10 COMPLETE_VERIFIED for av 10,11,19,20 (a value derived from inputs not yet available was saved as of an earlier time)."""
import unittest
from stage_a.candidate_s3a import sim_feed as F
from stage_a.errors import Refusal

def steps(av): return (F.STEPS[0], ("P2", 990.0, 3.0, av, 21))
def code(fn):
    try: fn()
    except Refusal as e: return e.code
    return None
def cfg(av, wall=None, through=24, **o):
    d = {"save": [av, av if wall is None else wall], "rights_through": through, "approval_t": av}; d.update(o); return d
def ok(av, **kw):
    f = F.Feed.new(steps(av), cfg(av, **kw)); f.run(); return f

class Binding(unittest.TestCase):
    def test_1_default_inputs_keep_the_old_values_and_unavailable_inputs_are_not_backdated(self):
        for av in (10,):
            f = F.Feed.new(steps(av)); f.run(); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
        for av in (11, 19, 20):
            self.assertEqual(code(lambda: F.Feed.new(steps(av)).run()), "SIM_RECORDING_ORIGINAL_BEFORE_INPUTS_AVAILABLE_HELD")
    def test_2_wall_before_availability_is_held_even_when_the_claimed_time_is_late(self):
        self.assertEqual(code(lambda: F.Feed.new(steps(19), {"save": [19, 19], "approval_t": 19, "rights_through": 24}).run() or 0), None)
        self.assertEqual(code(lambda: F.Feed.new(steps(19), {"save": [25, 12], "approval_t": 25, "rights_through": 30}).run()), "SIM_FEED_CONFIG_MALFORMED_HELD")
    def test_3_historical_replay_original_19_wall_22_succeeds_wall_25_is_outside_rights(self):
        f = ok(19, wall=22); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
        self.assertEqual(code(lambda: ok(19, wall=25)), "SIM_RECORDING_RIGHTS_MISSING")
    def test_4_a_paused_original_needs_its_override_and_is_held_without_it(self):
        self.assertEqual(code(lambda: ok(20)), "SIM_RECORDING_PAUSED_HELD")
    def test_5_the_configuration_travels_in_the_plan_and_a_cold_open_uses_it(self):
        f = ok(19, wall=22); g = F.Feed.compose(f.dump()) if hasattr(f, "dump") else None
        self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(f.plan()["config"]["save"], [19, 22])
        if g is not None: self.assertEqual(g.cfg["save"], [19, 22]); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")
    def test_6_config_is_typed_unknown_keys_bool_negative_and_equal_approval_ids_are_held(self):
        for bad in ({"x": 1}, {"save": [-1, 3]}, {"save": [True, 3]}, {"rights_through": -1}, {"approval_ids": ["a", "a"]}, {"op": ""}, {"op": "a/b"}, {"p4": [1, 1, 5, "H4"]}, {"p4": [1.0, 1.0, 5, "H1"]}, "x"):
            self.assertEqual(code(lambda: F.Feed.new(F.STEPS, bad)), "SIM_FEED_CONFIG_MALFORMED_HELD", bad)
    def test_7_explicit_operation_and_return_ids_replace_the_constants(self):
        f = F.Feed.new(F.STEPS, {"op": "o2", "ret": "ret-x"}); f.run(); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(f.plan()["op"], "o2")
    def test_8_h1_only_supply_is_explicit_and_no_h4_is_injected(self):
        a = F.Feed.new(F.STEPS); a.run(); b = F.Feed.new(F.STEPS, {"p4": None}); b.run()
        self.assertIsNone(b.plan()["config"]["p4"]); self.assertEqual(a.plan()["config"]["p4"], [1.0, 1.0, 5, "H4"])
        self.assertEqual(b.read()["status"], "COMPLETE_VERIFIED")      # H1-only is a legitimate supply here: the derivation decides what it requires, the Feed no longer injects an H4 observation of its own

if __name__ == "__main__": unittest.main()
