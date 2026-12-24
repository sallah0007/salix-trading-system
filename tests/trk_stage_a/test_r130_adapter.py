"""R130 line 2 (adapter window; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False). The R129 hold `CAND_WINDOW_INVENTORY_NOT_BUILT_HELD` of the candidate plane was untested. Finding: the candidate event records carry a STRUCTURED scope (`CONTEXT_SCOPE` = {scope_kind, value}) while `resolve_context(scope=)` and the daily comparison take a string, so the store inventory of the EventContextStore route cannot be reused without a scope-identity decision (owner: Manager/Source). The hold is therefore kept and pinned here; an inventory is never answered from the caller's names."""
import unittest
from .test_r70_candidate_adapter import plane, ev, dy, code
class AdapterWindow(unittest.TestCase):
    def test_1_a_requested_window_is_held_never_answered_from_the_callers_names(self):
        pl = plane(); ie = pl.put_event(ev()); idd = pl.put_daily(dy()); self.assertEqual(code(pl.resolver, "REQUIRED", idd, [ie], 100, None, "SNAPSHOT_FENCE", scope="XAUUSD", window=(0, 10 ** 12)), "CAND_WINDOW_INVENTORY_NOT_BUILT_HELD")
    def test_2_the_unscoped_candidate_route_is_unchanged(self):
        pl = plane(); ie = pl.put_event(ev()); idd = pl.put_daily(dy()); self.assertIsNone(code(pl.resolver, "REQUIRED", idd, [ie], 100, None, "SNAPSHOT_FENCE"))
    def test_3_the_scope_identity_mismatch_that_blocks_the_wiring_is_pinned(self):
        from stage_a.context import news_hub_v2 as N
        self.assertEqual(type(N.event_scope(ev())), dict, "structured candidate scope"); self.assertEqual(sorted(N.event_scope(ev())), ["scope_kind", "value"])
if __name__ == "__main__": unittest.main()
