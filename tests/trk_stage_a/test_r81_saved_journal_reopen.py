"""R81 item 10 (saved-data reopen; SIM; CODER_AUTHORED_EXECUTION): disposable COPIES of the object-store contents saved at different commit boundaries are REOPENED (a new `TrackerCore` over a new journal object and a new row store / final store over the copy) WITHOUT re-admitting anything, and what survives is verified: the admitted observations, the derived value, the stored rows and BOTH durable consumer outcomes.
Boundaries: IMG_ROWS (rows committed, nothing accepted), IMG_PUB (accepted and published), IMG_OUT (both consumer outcomes decided). Originals are never modified (digest asserted). DISTINCTION kept: a consistent EARLIER PREFIX (an image taken at an earlier boundary) reopens cleanly and is INDISTINGUISHABLE from the state at that earlier time without an independent witness; a gap or a corrupted record in the middle of a journal is DETECTED. No claim is made about what a lost tail contained. `cut-before == physical loss` is NOT assumed: only saved images are used.
LIMIT: the reopen rebuilds the observation Core, row store and final-resolution store; a full second Composition/Gateway assembly over the image is NOT rebuilt (the assembly constructor owns its own store): INSUFFICIENT_EVIDENCE for end-to-end consumer delivery from an image."""
import copy, hashlib, json
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.core.tracker_core import TrackerCore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.gateway import durable_final_store as D
from stage_a.tracker.materialization import row_store as RS
from . import r81_world as W
from .test_r81_value_chain import _Base
from .test_r53_row_acceptance import T

def digest(d): return hashlib.sha256(json.dumps(sorted((k, v[0].hex() if isinstance(v, tuple) else repr(v)) for k, v in d.items())).encode()).hexdigest()
def image(w): return copy.deepcopy(w.a.rig.store._i._d), copy.deepcopy(w.a.raws["B"]._d), copy.deepcopy(w.c._j._s._i._d)      # (feature/row/publication store, final-resolution store, the Core journal store)
def reopen_store(d): s = InMemoryObjectStore(); s._d = copy.deepcopy(d); return SimulationStore(s)
def reopen_obs(w, img): return TrackerCore(ObjectStoreJournal(reopen_store(img[2]), w.c._j._ns, "reopen"), simulation=True, timeframes=W.REG())
def reopen_final(w, img):
    s = InMemoryObjectStore(); s._d = copy.deepcopy(img[1]); fs = D.DurableFinalResolutionStore(s); return fs, fs.recover()

class Reopen(_Base):
    def world(self):
        w = type(self)(); w.setUp(); w.build_chain("B", [("P1", 110.0, 3.0, 8, 20)]); self.img_rows = image(w)
        w.publish("B", 0); w.res = w.o["B"][1].recover_publication(w.o["B"][0]); w.wire("B"); self.img_pub = image(w)
        self.out = w.consume("B", "a", 0); self.img_out = image(w); self.orig = (digest(w.a.rig.store._i._d), digest(w.a.raws["B"]._d), digest(w.c._j._s._i._d)); return w
    def test_1_reopen_without_readmission_reproduces_the_observations_the_derived_value_the_rows_and_both_outcomes(self):
        w = self.world(); before = w.obs.observations_for("XAUUSD"); d0 = w.derive(20); v0 = w.evaluate(d0)[0]; self.orig = (digest(w.a.rig.store._i._d), digest(w.a.raws["B"]._d), digest(w.c._j._s._i._d))      # re-read on the ORIGINAL seals a snapshot (a journal write): the untouched-baseline is taken after it
        for name in ("img_rows", "img_pub", "img_out"):                                                                                  # observations are durable from the FIRST boundary on
            c2 = reopen_obs(w, getattr(self, name)); self.assertEqual(c2.observations_for("XAUUSD"), before, name)
        c2 = reopen_obs(w, self.img_out); c2._j.acquire_epoch(); w2 = type(self)()   # the reopened (copied) journal gets its OWN epoch: sealing a snapshot is a journal write on the COPY
        w2 = type(self)(); w2.setUp(); w2.obs = c2                                                      # a NEW world object whose observation Core is the REOPENED one (no admit call anywhere)
        w2.wm = dict(w.wm); d1 = w2.derive(20); self.assertEqual((d1.selected.payload, d1.selected.key, d1.inputs, d1.snapshot_hash), (d0.selected.payload, d0.selected.key, d0.inputs, d0.snapshot_hash))
        w2.auth = w.auth; self.assertEqual(w2.evaluate(d1)[0], v0); self.assertEqual(v0, 113.0)                                          # the same value derived from the REOPENED bytes
        rs = RS.PendingRowStore(reopen_store(self.img_out[0]), T); h = w.chain["B"][0][1].row_hash; self.assertEqual(rs.load(h), w.chain["B"][0][0])                                       # the stored row equals the original row object
        fs, n = reopen_final(w, self.img_out); self.assertEqual(n, 2)                                                                     # BOTH durable outcomes (FW and ML) recovered
        self.assertEqual(self.img_out[1], w.a.raws["B"]._d)                                                                                 # byte-identical durable decisions
        self.assertEqual((digest(w.a.rig.store._i._d), digest(w.a.raws["B"]._d), digest(w.c._j._s._i._d)), self.orig)                                                 # originals untouched by any reopen
    def test_2_an_earlier_prefix_reopens_cleanly_and_is_indistinguishable_from_that_earlier_time_without_a_witness(self):
        w = self.world(); fs, n_rows = reopen_final(w, self.img_rows); fs2, n_pub = reopen_final(w, self.img_pub); fs3, n_out = reopen_final(w, self.img_out)
        self.assertEqual((n_rows, n_pub, n_out), (0, 0, 2))                                                                               # the image saved before the outcomes recovers NO decision and raises nothing
        self.assertEqual(reopen_obs(w, self.img_pub).observations_for("XAUUSD"), w.obs.observations_for("XAUUSD"))                         # a consistent earlier prefix: no error, no signal that anything later existed
        witness = len(w.a.raws["B"]._d)                                                                                                   # ONLY an independent witness (the original's size) shows the prefix is not the latest state
        self.assertGreater(witness, len(self.img_pub[1]))
    def test_3_a_missing_middle_record_and_a_corrupted_record_are_detected_on_reopen_and_the_original_is_not_touched(self):
        w = self.world(); ns = w.c._j._ns; keys = sorted(k for k in self.img_out[2] if "/journal/%s/" % ns in k)
        self.assertGreaterEqual(len(keys), 2, keys)
        gap = copy.deepcopy(self.img_out[2]); del gap[keys[0]]                                                                           # remove the FIRST record, keep the later one
        with self.assertRaises(IntegrityFailure) as g: TrackerCore(ObjectStoreJournal(reopen_store(gap), ns, "reopen"), simulation=True, timeframes=W.REG()).observations_for("XAUUSD")
        bad = copy.deepcopy(self.img_out[2]); data, etag = bad[keys[-1]]; bad[keys[-1]] = (data[:-2] + (b"zz" if data[-2:] != b"zz" else b"yy"), etag)
        with self.assertRaises(IntegrityFailure) as b: TrackerCore(ObjectStoreJournal(reopen_store(bad), ns, "reopen"), simulation=True, timeframes=W.REG()).observations_for("XAUUSD")
        # R82 (supersedes the R81 observation): a corrupted record body is now a TYPED IntegrityFailure whose __cause__ is the original parse error; R81 reported an untyped json.JSONDecodeError
        self.assertIsInstance(b.exception.__cause__, json.JSONDecodeError); self.assertIn("malformed persisted record", str(b.exception))
        self.assertIn("missing record", str(g.exception)); self.assertEqual((digest(w.a.rig.store._i._d), digest(w.a.raws["B"]._d), digest(w.c._j._s._i._d)), self.orig)
    def test_4_a_decision_record_removed_from_the_final_store_copy_is_detected_by_recover_or_leaves_a_consistent_smaller_set(self):
        w = self.world(); s = InMemoryObjectStore(); s._d = copy.deepcopy(self.img_out[1]); ids = sorted(k for k in s._d if k.startswith("final-resolution/id/")); self.assertEqual(len(ids), 2)
        del s._d[ids[0]]                                                                                                                  # remove ONE decision's id record only
        try: n = D.DurableFinalResolutionStore(s).recover(); self.assertLess(n, 2)                                                           # either a smaller consistent set ...
        except (IntegrityFailure, Refusal) as e: self.assertTrue(str(e))                                                                      # ... or an explicit integrity failure: never the full 2
