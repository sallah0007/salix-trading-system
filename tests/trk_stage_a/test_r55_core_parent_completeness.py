"""R55 (Registry p100 / B02): parent completeness is PROVED inside the owning Core `resolve_sealed_snapshot` (and carrier/adapter) from the SUPPLIED segmentation and the Core's own recorded, sealed child observations; a caller-asserted bool is recorded as unverified. Candidate evidence: the segmentation is a supplied governed-calendar input, nothing derived/defaulted."""
import unittest
from stage_a.core import time_family as TF
from stage_a.errors import Refusal
from stage_a.tracker import snapshot_carrier as SC
from stage_a.tracker.observation_snapshot import ObservationSnapshotAdapter as A
from .test_r26_snapshot import SealedResolution as SR, SimulationStore, InMemoryObjectStore, ObjectStoreJournal, TrackerCore, REG
from .test_r24_core import facts
from .test_r44_snapshot_carrier import HI, code
SEG = {"P0": ["a1", "a2"], "P1": ["c1", "c2"]}; WM = {"H4": 19, "H1": 19}
class CoreProof(unittest.TestCase):
    def rig(self, parents, kids, leaves=()):
        self.store = SimulationStore(InMemoryObjectStore()); j = ObjectStoreJournal(self.store, "r55", "w"); j.acquire_epoch(); c = TrackerCore(j, simulation=True, timeframes=REG())      # the supplied store + namespace are RETAINED for a genuine restart
        def put(tf, b, av): f = facts(timeframe=tf, bar_identity=b); c.admit_observation(f, ("p-" + b).encode(), av, "ORIGINAL_AS_OBSERVED"); return c.obs_key(f)      # reference registry: H4 -> H1 -> M15 (M15 is the leaf)
        pk = {b: put("H4", b, av) for b, av in parents}; ck = {b: put("H1", b, av) for b, av in kids}; ck.update({b: put("M15", b, av) for b, av in leaves}); return c, pk, ck
    def res(self, c, pk, ck, cand, seg=SEG, q=20, fence=20, members=None, wm=WM):
        mem = members if members is not None else list(pk.values()) + list(ck.values())
        return c.resolve_sealed_snapshot("XAUUSD", q, fence, mem, {"H4": cand}, {"H4": wm["H4"]}, segmentation=seg)
    def sel(self, out): return (out["state"], out["resolution"].entry("H4").selection.state, out["resolution"].entry("H4").selection.parent_id)
    def test_complete_control_resolves_and_survives_restart_readback(self):
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8), ("c2", 9)]); o = self.res(c, pk, ck, [(pk["P1"], {"children": [ck["c1"], ck["c2"]]})])
        self.assertEqual(self.sel(o), ("RESOLVED", "SELECTED", pk["P1"])); b = c.resolved_manifest(o["resolved_manifest_hash"]); self.assertEqual(b["completeness_basis"], {pk["P1"]: "SEGMENTATION_PROVEN"}); self.assertNotIn("parent_completeness", b["supplied_unadmitted"])
        self.assertEqual(o, self.res(c, pk, ck, [(pk["P1"], {"children": [ck["c1"], ck["c2"]]})]))      # same-writer idempotent replay
        cand = [(pk["P1"], {"children": [ck["c1"], ck["c2"]]})]
        j2 = ObjectStoreJournal(self.store, "r55", "w"); j2.acquire_epoch(); c2 = TrackerCore(j2, simulation=True, timeframes=REG())      # genuine fresh journal over the SAME store+namespace: unconditional, no if-available skip
        self.assertEqual(c2.resolved_manifest(o["resolved_manifest_hash"]), b)                                                         # persisted manifest read back after restart
        o2 = c2.resolve_sealed_snapshot("XAUUSD", 20, 20, list(pk.values()) + list(ck.values()), {"H4": cand}, {"H4": 19}, segmentation=SEG); self.assertEqual((o2["state"], o2["resolved_manifest_hash"]), (o["state"], o["resolved_manifest_hash"]))      # retry is idempotent
        self.assertEqual(len([x for x in c2._j.read_from(0) if x.kind == "SNAPSHOT_RESOLVED_MANIFEST"]), 1)
    def test_missing_child_is_held_not_selected_and_matches_helper(self):
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8)]); o = self.res(c, pk, ck, [(pk["P1"], {"children": [ck["c1"]]})]); self.assertEqual(self.sel(o)[1:], ("NONE_VISIBLE", None)); self.assertNotEqual(o["state"], "RESOLVED")
        self.assertEqual(TF.parent_completeness(c._timeframes, "H4", "P1", SEG, ["c1"])[0], TF.INCOMPLETE)
    def test_caller_true_is_not_proof_and_is_labelled_unverified(self):
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8)]); o = self.res(c, pk, ck, [(pk["P1"], True)]); self.assertEqual(o["state"], "RESOLVED")      # legacy flag still accepted ...
        self.assertEqual(c.resolved_manifest(o["resolved_manifest_hash"]).get("supplied_unadmitted"), ["watermarks", "parent_completeness", "segmentation"])    # ... and still named supplied/unadmitted (unverified)
        o2 = self.res(c, pk, ck, [(pk["P1"], {"children": [ck["c1"]]})]); self.assertNotEqual(o2["state"], "RESOLVED")      # the proof form refuses the same data
        self.assertEqual(code(self.res, c, pk, ck, [(pk["P1"], 1)]), "PARENT_COMPLETENESS_NOT_BOOLEAN_OR_PROOF")
    def test_mixed_call_labels_each_basis_and_keeps_the_legacy_flag_named_unadmitted(self):
        c, pk, ck = self.rig([("P0", 5), ("P1", 10)], [("a1", 2), ("a2", 3), ("c1", 8), ("c2", 9)])
        o = self.res(c, pk, ck, [(pk["P0"], True), (pk["P1"], {"children": [ck["c1"], ck["c2"]]})]); b = c.resolved_manifest(o["resolved_manifest_hash"])
        self.assertEqual(b["completeness_basis"], {pk["P0"]: "CALLER_ASSERTED_UNVERIFIED", pk["P1"]: "SEGMENTATION_PROVEN"}); self.assertIn("parent_completeness", b["supplied_unadmitted"])
    def test_extra_duplicate_wrong_level_and_unsealed_children_refuse(self):
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8), ("c2", 9), ("zz", 9)])
        self.assertEqual(code(self.res, c, pk, ck, [(pk["P1"], {"children": [ck["c1"], ck["zz"]]})]), "CHILD_NOT_IN_PARENT_SEGMENTATION")
        self.assertEqual(code(self.res, c, pk, ck, [(pk["P1"], {"children": [ck["c1"], ck["c1"]]})]), "DUPLICATE_CHILD_OBSERVATION")
        self.assertEqual(code(self.res, c, pk, ck, [(pk["P1"], {"children": [pk["P1"]]})]), "CHILD_TIMEFRAME_MISMATCH")
        self.assertEqual(code(self.res, c, pk, ck, [(pk["P1"], {"children": [ck["c1"], "ghost"]})]), "CHILD_NOT_IN_SEALED_SNAPSHOT")
        self.assertEqual(code(self.res, c, pk, ck, [(pk["P1"], {"children": [ck["c1"]], "x": 1})]), "PARENT_COMPLETENESS_PROOF_MALFORMED")
    def test_future_and_equality_children_are_not_witnesses(self):
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8), ("c2", 20), ("c3", 25)])
        for k in ("c2", "c3"): self.assertEqual(code(self.res, c, pk, ck, [(pk["P1"], {"children": [ck["c1"], ck[k]]})], members=[pk["P1"], ck["c1"], ck["c2"], ck["c3"]]), "CHILD_NOT_IN_SEALED_SNAPSHOT")      # available >= fence: excluded by the half-open fence
    def test_absent_or_foreign_segmentation_holds(self):
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8), ("c2", 9)])
        for seg in (None, {"OTHER": ["x"]}, {"P1": []}):
            o = self.res(c, pk, ck, [(pk["P1"], {"children": [ck["c1"], ck["c2"]]})], seg=seg); self.assertEqual(self.sel(o)[1], "NONE_VISIBLE"); self.assertNotEqual(o["state"], "RESOLVED")
    def test_older_complete_parent_wins_over_newer_incomplete_one(self):
        c, pk, ck = self.rig([("P0", 5), ("P1", 10)], [("a1", 2), ("a2", 3), ("c1", 8)])
        o = self.res(c, pk, ck, [(pk["P0"], {"children": [ck["a1"], ck["a2"]]}), (pk["P1"], {"children": [ck["c1"]]})]); self.assertEqual(self.sel(o), ("RESOLVED", "SELECTED", pk["P0"]))
    def test_unregistered_timeframe_and_leaf_level_refuse(self):
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8), ("c2", 9)], [("m1", 7)])
        self.assertEqual(code(c.resolve_sealed_snapshot, "XAUUSD", 20, 20, list(pk.values()) + list(ck.values()), {"D1": [(pk["P1"], {"children": []})]}, {"D1": 1}, segmentation=SEG), "UNKNOWN_TIMEFRAME")
        self.assertEqual(code(c.resolve_sealed_snapshot, "XAUUSD", 20, 20, list(pk.values()) + list(ck.values()), {"M15": [(ck["m1"], {"children": []})]}, {"M15": 1}, segmentation=SEG), "TIMEFRAME_HAS_NO_CHILD_LEVEL")
    def test_adapter_derives_children_from_own_receipts_and_carrier_passes_segmentation(self):
        SEG2 = dict(SEG, c1=["m1"], c2=["m2"]); c, pk, ck = self.rig([("P1", 10)], [("c1", 8), ("c2", 9)], [("m1", 6), ("m2", 7)])
        a = A(c, parent_complete=lambda key, f: True, watermark_source=lambda tf: 19)
        r = a.resolve(instrument="XAUUSD", query_asof=20, fence=20, timeframe="H4", held_inputs=HI, segmentation=SEG2); self.assertEqual(r["state"], "RESOLVED")
        self.assertEqual(c.resolved_manifest(r["resolved_manifest_hash"])["completeness_basis"][pk["P1"]], "SEGMENTATION_PROVEN")
        c2, pk2, ck2 = self.rig([("P1", 10)], [("c1", 8)], [("m1", 7)]); a2 = A(c2, parent_complete=lambda key, f: True, watermark_source=lambda tf: 19)
        r2 = a2.resolve(instrument="XAUUSD", query_asof=20, fence=20, timeframe="H4", held_inputs=HI, segmentation=SEG2); self.assertNotEqual(r2["state"], "RESOLVED"); self.assertIsNone(r2["manifest"])
    def test_cross_instrument_member_is_refused_by_the_shared_seal_guard_for_both_candidate_forms(self):      # TR-15 on the owning snapshot path: the guard is the seal's, so legacy-bool AND proof candidates both refuse
        c, pk, ck = self.rig([("P1", 10)], [("c1", 8), ("c2", 9)]); f = facts(instrument="EURUSD", timeframe="H4", bar_identity="E1"); c.admit_observation(f, b"e", 9, "ORIGINAL_AS_OBSERVED"); ek = c.obs_key(f)
        for cand in ((ek, True), (ek, {"children": [ck["c1"]]})): self.assertEqual(code(c.resolve_sealed_snapshot, "XAUUSD", 20, 20, [pk["P1"], ek], {"H4": [cand]}, {"H4": 19}, segmentation=SEG), "CROSS_INSTRUMENT_MEMBER")
if __name__ == "__main__": unittest.main()
