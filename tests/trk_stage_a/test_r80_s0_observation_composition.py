"""R80 S0: an ISOLATED SYNTHETIC composition through ACTUAL PUBLIC calls only: TrackerCore.admit_observation (the Core governed market-observation path alone writes facts) -> ObservationSnapshotAdapter.resolve -> snapshot_carrier.resolve_and_bind -> core.resolve_sealed_snapshot. No private shortcut, no stub standing in for a real step; unsupplied inputs are HELD. NOT real-caller proof: the production entry that feeds `admit_observation` (and calls the adapter) is NOT_FOUND_IN_SEARCHED_TERMS (see R80 doc section 1); the raw-bar source, rights, calendar/DST rule, event-coverage source and the watermark store are not modelled here and are named as held. Synthetic names/values only; CODER_AUTHORED_EXECUTION."""
import unittest
from stage_a.errors import Refusal
from stage_a.core import time_family as TF
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.core.tracker_core import TrackerCore, NEW, REPEAT, CONFLICT, OBS_FACTS_CANDIDATE
from stage_a.tracker.observation_snapshot import ObservationSnapshotAdapter as A, PORT_HELD
from stage_a.tracker import snapshot_carrier as SC
from .test_r24_core import facts
from .test_r44_snapshot_carrier import HI, code

def core():
    st = SimulationStore(InMemoryObjectStore()); j = ObjectStoreJournal(st, "r80s0", "w"); j.acquire_epoch()
    return TrackerCore(j, simulation=True, timeframes=TF.TimeframeRegistry([("H4", "H1"), ("H1", "M15"), ("M15", None)]))
def put(c, tf, bar, av, vint="ORIGINAL_AS_OBSERVED", payload=None, **fo):
    f = facts(timeframe=tf, bar_identity=bar, **fo); r = c.admit_observation(f, payload or ("p-" + bar).encode(), av, vint); return r, c.obs_key(f)
def adapter(c, wm=None, pc=lambda k, f: True): return A(c, parent_complete=pc, watermark_source=(wm or {"H4": 9, "H1": 10, "M15": 10}).get)
def resolve(a, tf="H1", q=10, fence=10, inst="XAUUSD", **kw): return a.resolve(instrument=inst, query_asof=q, fence=fence, timeframe=tf, held_inputs=HI, **kw)

class S0(unittest.TestCase):
    def rig(self):
        c = core(); self.k = {n: put(c, tf, n, av)[1] for n, tf, av in (("P4", "H4", 5), ("P1", "H1", 8))}; return c
    def test_1_positive_raw_to_manifest_through_public_calls_only_and_the_result_is_candidate_not_authoritative(self):
        c = self.rig(); r = resolve(adapter(c)); self.assertEqual(r["state"], "RESOLVED"); self.assertFalse(r["bound"].authoritative)
        self.assertEqual((r["manifest"].instrument_id, r["manifest"].canonical_bar_or_event_identity, r["manifest"].timeframe_watermarks), ("XAUUSD", self.k["P1"], (("H1", 10), ("H4", 9))))
    def test_2_duplicates_repeat_and_a_conflicting_payload_quarantines_the_key_out_of_availability(self):
        c = core(); self.assertEqual(put(c, "H4", "P4", 5)[0], NEW); self.assertEqual(put(c, "H4", "P4", 5)[0], REPEAT)            # same facts, payload, availability, vintage
        self.assertEqual(put(c, "H4", "P4", 5, payload=b"other")[0], CONFLICT); self.assertEqual(c.observations_for("XAUUSD"), [])        # ambiguous: not an available receipt, never overwritten
        self.assertEqual(len(c.candidates(c.obs_key(facts(timeframe="H4", bar_identity="P4")))), 2)                                      # both complete candidates retained
    def test_3_timestamp_vs_fence_equality_is_half_open(self):
        c = self.rig(); self.pf = put(c, "H1", "Pfence", 10)[1]                                                                                          # a SECOND H1 bar, available_asof == fence
        r = resolve(adapter(c), fence=10, q=10); self.assertEqual((r["state"], r["manifest"].canonical_bar_or_event_identity), ("RESOLVED", self.k["P1"]))      # availability == fence is excluded: the earlier bar is the sole parent
        r2 = resolve(adapter(c, wm={"H4": 9, "H1": 11}), fence=11, q=11); self.assertEqual((r2["state"], r2["manifest"].canonical_bar_or_event_identity), ("RESOLVED", self.pf))     # at fence 11 both H1 bars are visible: the Core selects the LATEST available parent (OBSERVED), deterministically, with the earlier bar still a recorded receipt
    def test_4_m15_h1_h4_family_and_an_unregistered_timeframe(self):
        c = core(); self.assertEqual(code(put, c, "D1", "X", 5), "UNKNOWN_TIMEFRAME")                                                      # registry-governed; nothing written
        self.assertEqual(c.observations_for("XAUUSD"), []); put(c, "M15", "m1", 6); put(c, "H1", "h1", 7); put(c, "H4", "h4", 5)
        r = resolve(adapter(c), tf="M15"); self.assertEqual(r["state"], "RESOLVED"); self.assertEqual(sorted(w[0] for w in r["manifest"].timeframe_watermarks), ["H1", "H4", "M15"])
    def test_5_incomplete_parent_and_a_missing_completeness_proof_never_resolve(self):
        c = self.rig(); inc = resolve(adapter(c, pc=lambda k, f: False)); self.assertNotEqual(inc["state"], "RESOLVED"); self.assertIsNone(inc["manifest"])
        self.assertEqual(code(A(c, watermark_source={"H4": 9, "H1": 10}.get).resolve, instrument="XAUUSD", query_asof=10, fence=10, timeframe="H1", held_inputs=HI), PORT_HELD)       # no proof port, no segmentation: HELD
    def test_6_dst_and_calendar_are_not_modelled_the_completeness_proof_is_a_supplied_input(self):
        """no calendar/DST rule exists in the Core or adapter (opaque bar identities): a short (3-child) or long (5-child) H4 day is only as correct as the SUPPLIED segmentation. The same admitted rows are proven complete or held by that input alone, so DST correctness is HELD to the segmentation source and is NOT shown here"""
        c = core(); put(c, "H4", "D", 5); kids = {n: put(c, "H1", n, 6 + i)[1] for i, n in enumerate(("h0", "h1", "h2"))}; pk = c.obs_key(facts(timeframe="H4", bar_identity="D")); mem = [pk] + list(kids.values())
        def res(seg): return c.resolve_sealed_snapshot("XAUUSD", 20, 20, mem, {"H4": [(pk, {"children": [kids[n] for n in seg["D"] if n in kids]})]}, {"H4": 19}, segmentation=seg)
        self.assertEqual(res({"D": ["h0", "h1", "h2"]})["state"], "RESOLVED")                                                          # short day: the supplied segmentation names exactly the admitted children
        self.assertNotEqual(res({"D": ["h0", "h1", "h2", "h3"]})["state"], "RESOLVED")                                                # long day: a named child was never admitted: incomplete, held
    def test_7_watermark_source_unbound_or_returning_a_non_watermark_is_held(self):
        c = self.rig()
        self.assertEqual(code(A(c, parent_complete=lambda *a: True).resolve, instrument="XAUUSD", query_asof=10, fence=10, timeframe="H1", held_inputs=HI), SC.WATERMARK_HELD)
        for bad in (lambda tf: None, lambda tf: -1, lambda tf: True, lambda tf: "9"): self.assertEqual(code(A(c, parent_complete=lambda *a: True, watermark_source=bad).resolve, instrument="XAUUSD", query_asof=10, fence=10, timeframe="H1", held_inputs=HI), "SNAPSHOT_WATERMARK_SOURCE_RETURNED_NON_WATERMARK")
    def test_8_zero_rows_wrong_instrument_and_no_event_are_held_never_a_completed_search(self):
        c = self.rig(); z = resolve(adapter(c), inst="EURUSD"); self.assertEqual((z["state"], z["reason"], z["manifest"]), ("HELD_NO_RECORDED_OBSERVATIONS", "ZERO_ROWS_IS_NOT_A_COMPLETED_SEARCH", None))     # wrong instrument and a no-event/no-gap-proof are the same HELD outcome
        self.assertEqual(c.observations_for("EURUSD"), []); self.assertEqual(len(c.observations_for("XAUUSD")), 2)
    def test_9_a_correction_is_a_new_candidate_never_retroactively_available_and_never_mixes_vintages(self):
        c = self.rig(); self.assertEqual(put(c, "H1", "P1", 12, vint="CORRECTED_V2", payload=b"corrected")[0], CONFLICT)                    # same key, later availability, different payload: quarantined, not applied
        self.assertNotIn(self.k["P1"], [r[0] for r in c.observations_for("XAUUSD")]); self.assertEqual(code(resolve, adapter(c)), "SNAPSHOT_FIELD_DISAGREES_WITH_OWNING_OBSERVATIONS")      # the earlier receipt is WITHDRAWN while ambiguous: the H1 stream is empty, fail closed
        late = [cid for cid, v in c.candidates(self.k["P1"]).items() if v["available_asof"] == 12][0]; c.resolve_ambiguity(self.k["P1"], late, "creator-x", "certifier-y")                   # simulation-only, creator != certifier
        self.assertEqual(code(resolve, adapter(c), q=10, fence=10), "SNAPSHOT_FIELD_DISAGREES_WITH_OWNING_OBSERVATIONS")                  # the chosen correction is available_asof 12: invisible at fence 10 (no retroactive availability)
        r = resolve(adapter(c, wm={"H4": 9, "H1": 13}), q=13, fence=13); self.assertEqual((r["state"], r["reason"], r["manifest"]), ("UNRESOLVED_HELD", "MIXED_VINTAGE_REFUSED", None))     # a corrected H1 beside an original H4 is a mixed vintage: refused, never silently combined
    def test_10_unmodelled_inputs_are_named_not_defaulted(self):
        self.assertFalse(any("right" in f or "licen" in f for f in OBS_FACTS_CANDIDATE))                                                     # the observation path carries NO rights field: raw-bar rights are an unsupplied input, HELD to its owner
        self.assertFalse(hasattr(core(), "admit_event")); self.assertEqual(set(SC.HELD_INPUTS) & {"rights", "licence", "event_coverage"}, set())
