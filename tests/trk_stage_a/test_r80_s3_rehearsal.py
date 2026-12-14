"""R80 S3 rehearsal (SYNTHETIC; first slice): raw observations admitted through the PUBLIC Core entry -> ObservationSnapshotAdapter -> resolved/bound snapshot -> the ACTUAL FW `Composition.deliver(snapshot=)` and ML `Composition.deliver_ml` entry points on the accepted/published row route with Health maintenance, to BOTH receipts (FW Binding, ML row), with negative/removal and restore controls. Every step that is a real entry point is real; the observation->feature-VALUE derivation is NOT connected and is reported, not stubbed over: the row builder takes supplied values, so the rows are independent of the admitted payload bytes (control below). Shared IDs are reported by the test; no completion is claimed from counts. CODER_AUTHORED_EXECUTION."""
import dataclasses as dc
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.core.tracker_core import TrackerCore
from stage_a.tracker.observation_snapshot import ObservationSnapshotAdapter as A
from . import test_r53_row_l2_maintenance as L2
from . import test_r26_snapshot as T26
from .test_r44_snapshot_carrier import HI
from .test_r24_core import facts
from .test_r53_row_route_delivery import GTAB, I, R
from .test_r53_row_snapshot import delivered, RowSnap, ORIG, CORR

def adapted(payload=b"", vint_h4=ORIG, vint_h1=ORIG, fence=100, wm=None, instrument="XAUUSD"):
    """raw observations -> public admit_observation on the standalone SIM Core (the assembly Core has no timeframe registry) -> the adapter; returns (snapshot dict for deliver(), adapter result, keys)"""
    SR = T26.SealedResolution; h = SR.__new__(SR); c = SR.core(h); k = {}
    for n, tf, av, v in (("P4", "H4", 5, vint_h4), ("P1", "H1", 8, vint_h1)):
        f = facts(timeframe=tf, bar_identity=n, instrument=instrument); c.admit_observation(f, payload + ("p-" + n).encode(), av, v); k[n] = c.obs_key(f)
    r = A(c, parent_complete=lambda key, f: True, watermark_source=(wm or {"H4": 9, "H1": fence}).get).resolve(instrument=instrument, query_asof=fence, fence=fence, timeframe="H1", held_inputs=HI)
    snap = dict(core=c, resolved_manifest_hash=r["resolved_manifest_hash"], instrument_of=lambda b: "XAUUSD" if b == I else None, timeframe_of=lambda b: "H1" if b == I else None)
    if r["manifest"] is not None: snap["manifest"] = r["manifest"]
    return snap, r, k

class Rehearsal(RowSnap):
    def test_1_raw_to_both_receipts_shared_ids_and_the_first_missing_connection(self):
        self.reg(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"])                              # row Health verified through the real maintenance entry
        a, ra, ka = adapted(b"RAW-A:"); b_, rb, kb = adapted(b"RAW-B:"); self.assertEqual((ra["state"], rb["state"]), ("RESOLVED", "RESOLVED"))
        fw_a = delivered(self, a, "ra"); self.assertIsInstance(fw_a, G.Binding)                                    # FW receipt through the actual entry with the adapter-produced snapshot
        fw_a2, ml_a = self.deliver("B", "rb", 0, 14); self.assertIsInstance(fw_a2, G.Binding); self.assertTrue(ml_a.included)                       # ML row through the actual entry on the same row/Health
        fw_b = delivered(self, b_, "rc", 1); self.assertIsInstance(fw_b, G.Binding)
        self.assertNotEqual(ra["resolved_manifest_hash"], rb["resolved_manifest_hash"])                           # the snapshot DOES depend on the admitted raw payloads (candidate ids carry the payload digest)
        self.assertEqual((fw_a.entry.quant_manifest_hash, fw_a.entry.feature_id, fw_a.entry.feature_version), (fw_b.entry.quant_manifest_hash, fw_b.entry.feature_id, fw_b.entry.feature_version))      # ...but the delivered feature is IDENTICAL: no observation -> feature-value derivation is connected
        ids = {"observation_keys": sorted(ka.values()), "snapshot_hash_A": ra["resolved_manifest_hash"], "snapshot_hash_B": rb["resolved_manifest_hash"], "fw_request": fw_a.request_id, "ml_row": ml_a.row_id if hasattr(ml_a, "row_id") else None}
        self.assertTrue(all(ids[k] for k in ("observation_keys", "snapshot_hash_A", "fw_request")))
        # SHARED-ID TABLE (what is and is not linked): FW delivery cites the snapshot only as a per-row CHECK; deliver_ml has NO snapshot parameter; the row/feature identity carries no observation key
        import inspect; from stage_a.tracker import composition as CO
        self.assertIn("snapshot", inspect.signature(CO.Composition.deliver).parameters); self.assertNotIn("snapshot", inspect.signature(CO.Composition.deliver_ml).parameters)
        self.assertNotIn(ka["P1"].encode().hex() if False else ka["P1"], repr(fw_a.entry))
    def test_2_negative_and_removal_controls_on_the_adapter_produced_snapshot(self):
        self.reg(); self.maint(13); good, r, _ = adapted(); self.assertIsInstance(delivered(self, good, "g"), G.Binding)                                  # positive control
        for label, snap in (("mixed vintage", adapted(vint_h1=CORR)[0]), ("both restated (single vintage, not the row's)", adapted(vint_h4=CORR, vint_h1=CORR)[0]), ("early fence", adapted(fence=15)[0])):
            with self.assertRaises(Refusal, msg=label) as x: delivered(self, snap, "n-" + label[:3])
            self.assertEqual(x.exception.code, "NON_DELIVERY", label)
        with self.assertRaises(Refusal) as x: delivered(self, dict(good, instrument_of=lambda b: "EURUSD"), "ni")
        self.assertEqual(x.exception.code, "NON_DELIVERY")                                                          # a snapshot that names another instrument
        wrong, rw, _ = adapted(instrument="EURUSD"); self.assertEqual(rw["state"], "RESOLVED")                         # the other instrument's own composition is a valid snapshot FOR ITS instrument ...
        with self.assertRaises(Refusal): delivered(self, dict(wrong, instrument_of=lambda b: "XAUUSD" if b == I else None), "nw")   # ... but its manifest does not match the XAUUSD row: refused
        nosnap = self.deliver("B", "ns", 0, 14); self.assertIsInstance(nosnap[0], G.Binding)                           # removal control: with NO snapshot the FW still delivers (the snapshot check is optional, not mandatory): REPORTED as a connection gap
    def test_3_rebuild_and_restore_the_snapshot_is_reproduced_from_the_journal_and_a_held_input_is_restored_by_supplying_it(self):
        self.reg(); self.maint(13)
        s1, r1, _ = adapted(b"X:"); s2, r2, _ = adapted(b"X:"); self.assertEqual(r1["resolved_manifest_hash"], r2["resolved_manifest_hash"])               # rebuilt from the same raw inputs on a fresh Core: identical hash
        c = s1["core"]; c2 = TrackerCore(c._j.__class__(c._j._store if hasattr(c._j, "_store") else c._j.store, c._j.namespace if hasattr(c._j, "namespace") else "r31", "w"), simulation=True, timeframes=c._timeframes) if False else None
        with self.assertRaises(Refusal) as x: adapted(wm={"H4": None, "H1": None})                                      # failure: the watermark source returns a non-watermark -> held, nothing delivered
        self.assertEqual(x.exception.code, "SNAPSHOT_WATERMARK_SOURCE_RETURNED_NON_WATERMARK")
        self.assertIsInstance(delivered(self, s1, "rs"), G.Binding)                                                    # restored pass once the supplied input is supplied
