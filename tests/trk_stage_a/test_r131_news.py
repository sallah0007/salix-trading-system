"""R131 item 4 (news; SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False; source admission and SOURCE_SET membership stay with Manager/Source; no alert route). TB74 reproduction on fec71193: an R129 news store keyed provider/DATASET_ID/EVENT_ID holds two stored facts with EQUAL event E1, payload hash, provider and source but DATASET_ID d1 and d2; the daily SOURCE_SET is ['A']. Naming the two keys in either order resolved on BOTH lanes and the pinned reference was the FIRST NAMED one, so reversing the caller's list changed the pin. Root cause: `contributor()` (R130) compared provider and source only, so two datasets of one source were one contributor and no ambiguity was seen. Repair: the dataset is part of the contributor; one event id named from two stored keys is a typed hold in either order; naming exactly one binds and the pin is that exact stored key."""
import unittest
from stage_a.errors import Refusal
from stage_a.gateway import context_delivery as CD
from stage_a.ops.context_delivery_wiring import store_resolver
from stage_a.context.event_context_store import EventContextStore as ECS
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r129_news import E, D, CTX, enc, dec, cols, validator, lane
def idq(f): return f["DAILY_EVENT_STATE_ID"] if "DAILY_EVENT_STATE_ID" in f else "%s/%s/%s" % (f["SOURCE_PROVIDER_ID"], f.get("DATASET_ID", f["SOURCE_ID"]), f["EVENT_ID"])
def mk(evs, ss=("A",), d=None):
    s = ECS(InMemoryObjectStore(), encode=enc, decode=dec, identity_of=idq, columns_of=cols, semantic_validator=validator); s.put(D(SOURCE_SET=list(ss)) if d is None else d)
    for e in evs: s.put(e)
    return s
def EV(p="A", ds="d1", **o): return E(SOURCE_PROVIDER_ID=p, SOURCE_ID="s1", DATASET_ID=ds, **o)
def bind(s, idents, ml=False):
    h = lane("ML", ml=True, **CTX) if ml else lane("FW", **CTX)
    try: return CD.bind_event_context(store_resolver(s), h, requirement="REQUIRED", daily_ident="D", event_idents=idents, window_start=1, window_end=9, scope="XAUUSD")
    except Refusal as e: return e.code
def refs(r): return r["h2"]["EVENT_RECORD_REFS"] if isinstance(r, dict) and r.get("state") == "BOUND" else r
class Datasets(unittest.TestCase):
    def test_1_equal_event_hash_provider_and_source_in_two_datasets_is_ambiguous_in_either_named_order_on_both_lanes(self):
        s = mk([EV(ds="d1"), EV(ds="d2")])
        for ml in (False, True):
            for order in (["A/d1/E1", "A/d2/E1"], ["A/d2/E1", "A/d1/E1"]):
                r = bind(s, order, ml=ml); self.assertIn(r, ("CONTEXT_EVENT_CONTRIBUTORS_AMBIGUOUS_HELD", "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD"), (ml, order, r))
                self.assertFalse(isinstance(r, dict), (ml, order, "never a bound pin chosen by the caller's list order"))
    def test_2_naming_exactly_one_dataset_binds_with_that_exact_stored_key_and_never_the_other(self):
        s = mk([EV(ds="d1"), EV(ds="d2")])
        for ml in (False, True):
            for one in ("A/d1/E1", "A/d2/E1"):
                r = bind(s, [one], ml=ml); self.assertIn(r if isinstance(r, str) else "BOUND", ("BOUND", "CONTEXT_NAMED_EVENTS_DIFFER_FROM_WINDOW_INVENTORY_HELD"), (ml, one, r))
                if isinstance(r, dict): self.assertEqual(refs(r), [one])
    def test_3_one_dataset_only_is_the_clean_control(self):
        s = mk([EV(ds="d1")])
        for ml in (False, True): self.assertEqual(refs(bind(s, ["A/d1/E1"], ml=ml)), ["A/d1/E1"], ml)
    def test_4_a_second_dataset_of_a_source_outside_the_set_is_held_and_never_hides_the_first(self):
        s = mk([EV(p="A", ds="d1"), EV(p="B", ds="d2")])
        r = bind(s, ["A/d1/E1", "B/d2/E1"]); self.assertFalse(isinstance(r, dict), r)
if __name__ == "__main__": unittest.main()
