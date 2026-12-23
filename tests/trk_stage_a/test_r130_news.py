"""R130 line 4 (news; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; source admission stays with Manager/Source; no alert route). TB74 reproduction on 2f367b47 through test_r129_news.bind (FW and ML H1 lanes, store identity provider/dataset/event, XAUUSD window 1..9, fence 20, E1 scheduled 5, revision 10): with the daily SOURCE_SET [A], an event stored by provider B still bound; naming A/d1/E1 and B/d1/E1 (or A/d1 and A/d2) bound whichever came FIRST (reverse the caller order and the stored ref flipped); with equal hashes the choice was the caller's order. Repair: a daily SOURCE_SET given as a list limits both the window inventory and every named fact; one event id named from two contributors (provider or dataset) is a typed ambiguity hold, never a choice; the exact stored identity is the pin when one contributor is named; a strict caller can require the scope. LIMIT: what a SOURCE_SET member denotes (provider id or provider/source id) is a stated SIM assumption owned by Manager/Source; contributor MERGING (keeping both refs) is not built; the unscoped legacy caller still gets the typed CALLER_NAMED_IDENTS_UNPROVEN, not a hold."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import context_delivery as CD
from stage_a.ops.context_delivery_wiring import store_resolver
from stage_a.context.event_context_store import EventContextStore as ECS
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r129_news import E, D, CTX, enc, dec, cols, validator, lane
def idq(f): return f["DAILY_EVENT_STATE_ID"] if "DAILY_EVENT_STATE_ID" in f else "%s/%s/%s" % (f["SOURCE_PROVIDER_ID"], f["SOURCE_ID"], f["EVENT_ID"])
def mk(evs, ss=("A",), obj=None):
    obj = obj if obj is not None else InMemoryObjectStore(); s = ECS(obj, encode=enc, decode=dec, identity_of=idq, columns_of=cols, semantic_validator=validator); s.put(D(SOURCE_SET=list(ss)))
    for e in evs: s.put(e)
    return s, obj
def EV(p, d="d1", **o): return E(SOURCE_PROVIDER_ID=p, SOURCE_ID=d, **o)
def bind(s, idents, ml=False, **kw):
    h = lane("ML", ml=True, **CTX) if ml else lane("FW", **CTX)
    try: return CD.bind_event_context(store_resolver(s), h, requirement="REQUIRED", daily_ident="D", event_idents=idents, window_start=1, window_end=9, **dict({"scope": "XAUUSD"}, **kw))
    except Refusal as e: return e.code
def refs(r): return r["h2"]["EVENT_RECORD_REFS"] if isinstance(r, dict) and r.get("state") == "BOUND" else r
NOTSET = ("CONTEXT_EVENT_SOURCE_NOT_IN_DAILY_SOURCE_SET_HELD", "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD")
class Contributors(unittest.TestCase):
    def test_1_the_declared_source_binds_on_both_lanes_with_the_exact_stored_identity(self):
        s, _ = mk([EV("A")]); self.assertEqual((refs(bind(s, ["A/d1/E1"])), refs(bind(s, ["A/d1/E1"], ml=True))), (["A/d1/E1"], ["A/d1/E1"]))
    def test_2_an_event_of_a_source_outside_the_daily_source_set_never_binds_on_either_lane(self):
        s, _ = mk([EV("B")])
        for ml in (False, True): self.assertIn(bind(s, ["B/d1/E1"], ml=ml), NOTSET, ml)
    def test_3_the_source_set_also_limits_the_inventory_so_naming_only_the_admitted_source_binds(self):
        s, _ = mk([EV("A"), EV("B")]); self.assertEqual(refs(bind(s, ["A/d1/E1"])), ["A/d1/E1"], "B is not in the inventory of a set that does not admit it"); self.assertIn(bind(s, ["A/d1/E1", "B/d1/E1"]), NOTSET)
    def test_4_one_event_id_from_two_contributors_is_a_hold_in_either_caller_order_never_a_choice(self):
        for evs, names in (([EV("A"), EV("B")], ("A/d1/E1", "B/d1/E1")), ([EV("A"), EV("A", "d2")], ("A/d1/E1", "A/d2/E1"))):
            s, _ = mk(evs, ss=("A", "B"))
            for order in (list(names), list(reversed(names))):
                for ml in (False, True): self.assertEqual(bind(s, order, ml=ml), "CONTEXT_EVENT_CONTRIBUTORS_AMBIGUOUS_HELD", (order, ml))
    def test_5_naming_exactly_one_contributor_still_binds_and_the_pin_is_that_stored_ref_after_two_restarts(self):
        s, obj = mk([EV("A"), EV("B")], ss=("A", "B")); self.assertEqual(bind(s, ["A/d1/E1"]), "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD", "the inventory has two contributors: one cannot be silently chosen")
        s, obj = mk([EV("A")], ss=("A", "B")); first = refs(bind(s, ["A/d1/E1"]))
        for _ in range(2): s2 = ECS(obj, encode=enc, decode=dec, identity_of=idq, columns_of=cols, semantic_validator=validator); self.assertEqual(refs(bind(s2, ["A/d1/E1"])), first)
    def test_6_a_strict_caller_requiring_scope_is_held_without_it_and_the_legacy_caller_is_typed_not_silent(self):
        s, _ = mk([EV("A")]); self.assertEqual(bind(s, ["A/d1/E1"], scope=None, scope_required=True), "CONTEXT_SCOPE_AUTHORITY_MISSING_HELD")
        legacy = CD.bind_event_context(store_resolver(s), lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=["A/d1/E1"], window_start=1, window_end=9); self.assertEqual(legacy["inventory_basis"], "CALLER_NAMED_IDENTS_UNPROVEN")
    def test_7_the_unscoped_legacy_caller_naming_an_event_outside_the_source_set_is_held_by_the_fact_itself(self):
        s, _ = mk([EV("B")])
        try: CD.bind_event_context(store_resolver(s), lane("FW", **CTX), requirement="REQUIRED", daily_ident="D", event_idents=["B/d1/E1"], window_start=1, window_end=9); got = None
        except Refusal as e: got = e.code
        self.assertEqual(got, "CONTEXT_EVENT_SOURCE_NOT_IN_DAILY_SOURCE_SET_HELD")
if __name__ == "__main__": unittest.main()
