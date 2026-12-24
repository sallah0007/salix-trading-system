"""R132 item 6 (news V426; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; real enrolment and the real SOURCE_SET policy stay Manager/Source). REPRODUCED on d1e6622c (R131 fixture): SOURCE_SET list ['A'] blocks provider B, but the string 'A' binds B (any non-list value was 'not judged'); an EMPTY list or a whitespace COVERAGE_BASIS still produced a BOUND quiet day on FW and ML.
R132: an opt-in INDEPENDENT SIM policy {version, sets{id: {event_class, map_version, members[{provider, source, dataset}]}}} resolves the daily SOURCE_SET to EXACT members (no wildcard, no substring); an unresolvable value is a typed hold; an empty/blank list is a hold; a quiet day needs the source-owned member coverage to equal the policy members."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import context_delivery as CD
from stage_a.ops.context_delivery_wiring import store_resolver
from stage_a.context import news_hub_v2 as N
from .test_r131_news import mk, EV, refs
from .test_r129_news import D, CTX, lane
POL = {"version": "SIMPOL-1", "sets": {"SET-A": {"event_class": "SIM_NEWS", "map_version": "MAP-1", "members": [{"provider": "A", "source": "s1", "dataset": "d1"}]}, "SET-AB": {"event_class": "SIM_NEWS", "map_version": "MAP-1", "members": [{"provider": "A", "source": "s1", "dataset": "d1"}, {"provider": "B", "source": "s1", "dataset": "d1"}]}}}
def bindp(s, idents, ml=False, policy=None, cov=None):
    h = lane("ML", ml=True, **CTX) if ml else lane("FW", **CTX)
    try: return CD.bind_event_context(store_resolver(s, policy, cov), h, requirement="REQUIRED", daily_ident="D", event_idents=idents, window_start=1, window_end=9, scope="XAUUSD")
    except Refusal as e: return e.code
def code(f, *a):
    try: f(*a); return None
    except Refusal as e: return e.code
class Typed(unittest.TestCase):
    def test_1_control_the_list_blocks_b_but_the_string_binds_b_without_a_policy_the_named_legacy_residual(self):
        for ml in (False, True):
            self.assertFalse(isinstance(bindp(mk([EV(p="A", ds="d1"), EV(p="B", ds="d1", EVENT_ID="E2")], ss=("A",)), ["A/d1/E1", "B/d1/E2"], ml), dict), ml)
            s = mk([EV(p="A", ds="d1"), EV(p="B", ds="d1", EVENT_ID="E2")], d=D(SOURCE_SET="A")); r = bindp(s, ["A/d1/E1", "B/d1/E2"], ml); self.assertIsInstance(r, dict, (ml, "legacy: a string SOURCE_SET is not judged unless the composer binds a policy"))
    def test_2_with_the_policy_the_string_set_blocks_b_and_binds_a_exactly_on_both_lanes(self):
        s = mk([EV(p="A", ds="d1"), EV(p="B", ds="d1", EVENT_ID="E2")], d=D(SOURCE_SET="SET-A"))
        for ml in (False, True):
            self.assertFalse(isinstance(bindp(s, ["A/d1/E1", "B/d1/E2"], ml, POL), dict), ml); self.assertEqual(refs(bindp(s, ["A/d1/E1"], ml, POL)), ["A/d1/E1"], ml)
    def test_3_a_member_is_exact_a_same_provider_other_dataset_is_outside_the_set(self):
        s = mk([EV(p="A", ds="d1"), EV(p="A", ds="d2", EVENT_ID="E3")], d=D(SOURCE_SET="SET-A"))
        for ml in (False, True): self.assertFalse(isinstance(bindp(s, ["A/d1/E1", "A/d2/E3"], ml, POL), dict), ml)
    def test_4_unknown_unresolvable_malformed_and_wildcard_sets_are_typed_holds(self):
        ev = [EV(p="A", ds="d1")]
        for val in ("NOPE", ["A"], None, 7, "a", " SET-A"):
            s = mk(ev, d=D(SOURCE_SET=val)) if val is not None else mk(ev, d=D(SOURCE_SET="SET-A"))
            if val is None: continue
            self.assertEqual(bindp(s, ["A/d1/E1"], False, POL), "CONTEXT_SOURCE_SET_UNRESOLVED_HELD", val)
        for bad in ({"version": "", "sets": {}}, {"version": "v", "sets": {"SET-A": {"event_class": "x", "map_version": "m", "members": [{"provider": "*", "source": "s1", "dataset": "d1"}]}}}, {"version": "v", "sets": {"SET-A": {"event_class": "x", "map_version": "m", "members": []}}}, {"version": "v", "sets": {"SET-A": {"event_class": "x", "map_version": "m", "members": [{"provider": "A", "source": "s1", "dataset": "d1"}] * 2}}}, {"version": "v", "sets": {"SET-A": {"event_class": "x", "map_version": "m", "members": [{"provider": "A", "source": "s1"}]}}}):
            self.assertEqual(code(N.resolve_source_set, "SET-A", bad), "CONTEXT_SOURCE_SET_UNRESOLVED_HELD", bad)
    def test_5_an_empty_or_blank_list_and_a_whitespace_basis_no_longer_bind_a_quiet_day(self):
        for ml in (False, True):
            for ss in ([], [""], [" "], ["A", " "]): self.assertEqual(bindp(mk([], ss=ss), [], ml), "CONTEXT_SOURCE_SET_EMPTY_OR_BLANK_HELD", (ml, ss))
        self.assertEqual(code(N.check_dimensions, "REQUIRED", "AVAILABLE", "COMPLETE", "NO_EVENT_RECORDED", "   "), "COMPLETE_WITHOUT_BASIS")
    def test_6_the_source_resolution_is_recorded_with_the_exact_members_policy_and_map_versions(self):
        s = mk([EV(p="A", ds="d1")], d=D(SOURCE_SET="SET-A")); r = store_resolver(s, POL)("REQUIRED", "D", ["A/d1/E1"], 20, None, "SNAPSHOT_FENCE", scope="XAUUSD", window=(1, 9))
        self.assertEqual(r["source_set_resolution"], {"members": [("A", "s1", "d1")], "event_class": "SIM_NEWS", "map_version": "MAP-1", "policy_version": "SIMPOL-1"})
    def test_7_a_quiet_day_needs_source_owned_coverage_equal_to_the_policy_members_a_missing_provider_is_not_quiet(self):
        s = mk([], d=D(pres="NO_EVENT_RECORDED", SOURCE_SET="SET-AB"))
        for cov in (None, [("A", "s1", "d1")], [("A", "s1", "d1"), ("B", "s1", "d1"), ("C", "s1", "d1")]): self.assertEqual(bindp(s, [], False, POL, cov), "CONTEXT_QUIET_DAY_WITHOUT_MEMBER_COVERAGE_HELD", cov)
        r = bindp(s, [], False, POL, [("A", "s1", "d1"), ("B", "s1", "d1")]); self.assertNotEqual(r, "CONTEXT_QUIET_DAY_WITHOUT_MEMBER_COVERAGE_HELD", r)
if __name__ == "__main__": unittest.main()
