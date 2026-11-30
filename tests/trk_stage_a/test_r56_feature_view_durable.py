"""R56 p337 FeatureViewStore OPTIONAL SUPPLIED durability: a NEW store instance (and a SEPARATE OS process) reads the registered view back from the ObjectStore through a SUPPLIED codec; foreign same-id / body drift / swapped record / absent / malformed codec refuse or hold; legacy in-memory store unchanged. The codec here is a TEST stand-in (JSON), NOT an admitted wire format; this proves durability of the existing manifest, not a cold ML chain."""
import dataclasses, json, subprocess, sys, tempfile, unittest, pathlib
from stage_a.errors import Refusal
from stage_a.ml import tracker_ml_contract as TM
from stage_a.storage.file_object_store import FileObjectStore
from stage_a.storage.object_store import InMemoryObjectStore
ROOT = pathlib.Path(__file__).resolve().parents[2]
def enc(m): return json.dumps(dataclasses.asdict(m), sort_keys=True).encode()
def dec(b): return TM.FeatureViewManifest(**json.loads(b))
def mk(mid="fv-1", **kw):
    m = TM.FeatureViewManifest(mid, (("ab", "1", "cd" * 32),), (("SRC/close", "ab" * 32),), "ORIGINAL_AS_OBSERVED", "tgt-1", "h-1", ("LBL/outcome",), (("train", 0, 100), ("validation", 100, 150), ("test", 150, 200)), (("w1", 0, 90),), (), (("scaler", "id1", "w1"),), 120, (("aa", "bb"),), (("ab", "r" * 64),), (), "x")
    return dataclasses.replace(m, **kw) if kw else m
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
class Durable(unittest.TestCase):
    def setUp(self): self.fs = InMemoryObjectStore(); self.st = TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)); self.m = mk()
    def test_new_instance_reads_the_registered_view_back_equal_and_legacy_store_is_unchanged(self):
        self.st.register("w", self.m); st2 = TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)); self.assertEqual(st2.get("fv-1"), self.m); self.assertIsNone(st2.get("fv-none"))
        leg = TM.FeatureViewStore({"w"}); leg.register("w", self.m); self.assertEqual(leg.get("fv-1"), self.m); self.assertIsNone(TM.FeatureViewStore({"w"}).get("fv-1"))          # legacy: memory only, a new instance has nothing
        self.assertEqual(st2.register("w", self.m), self.m)                                                                                                                       # identical re-registration through another instance is idempotent
    def test_different_body_same_id_from_another_instance_is_immutable_refused(self):
        self.st.register("w", self.m); st2 = TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)); self.assertEqual(code(st2.register, "w", mk(as_of_t=121)), "FEATURE_VIEW_MANIFEST_IMMUTABLE"); self.assertEqual(st2.get("fv-1"), self.m)
    def test_foreign_swapped_drifted_undecodable_and_bad_codec_fail_closed_then_restoration(self):
        self.st.register("w", self.m); k = TM.FeatureViewStore._key("fv-1"); good = self.fs.get(k)
        other = mk("fv-OTHER"); self.fs._d[k] = (enc(other), good[1]) if hasattr(self.fs, "_d") else None
        st2 = TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)); self.assertEqual(code(st2.get, "fv-1"), "FEATURE_VIEW_DURABLE_FOREIGN_MANIFEST")                       # a different view's bytes under this id
        self.fs._d[k] = (enc(self.m) + b" ", good[1]); self.assertEqual(code(TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)).get, "fv-1"), "FEATURE_VIEW_DURABLE_BODY_DRIFT")     # decodes, but is not the exact bytes the codec writes
        self.fs._d[k] = (b"not json", good[1]); self.assertEqual(code(TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)).get, "fv-1"), "FEATURE_VIEW_DURABLE_DECODE_FAILED")
        self.fs._d[k] = good; self.assertEqual(TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)).get("fv-1"), self.m)                                                        # own restoration
        self.assertEqual(code(TM.FeatureViewStore({"w"}, durable=(self.fs, lambda m: "str", dec)).register, "w", mk("fv-2")), "FEATURE_VIEW_DURABLE_CODEC_MALFORMED")
        self.assertEqual(code(TM.FeatureViewStore({"w"}, durable=(self.fs, enc, lambda b: "nope")).get, "fv-1"), "FEATURE_VIEW_DURABLE_NOT_A_MANIFEST")
        self.assertEqual(code(TM.FeatureViewStore, {"w"}, durable=(object(), enc, dec)), "FEATURE_VIEW_DURABLE_PORT_INVALID"); self.assertEqual(code(TM.FeatureViewStore, {"w"}, durable=(self.fs, enc)), "FEATURE_VIEW_DURABLE_PORT_INVALID")
    def test_cache_is_not_trusted_when_the_durable_record_changes_under_a_live_instance(self):
        self.st.register("w", self.m); k = TM.FeatureViewStore._key("fv-1"); good = self.fs.get(k); self.assertEqual(self.st.get("fv-1"), self.m)
        self.fs._d[k] = (enc(mk(as_of_t=999)), good[1]); self.assertEqual(code(self.st.get, "fv-1"), "FEATURE_VIEW_DURABLE_DRIFT_FROM_CACHE"); self.fs._d[k] = good; self.assertEqual(self.st.get("fv-1"), self.m)
    def test_grants_still_gate_registration_and_a_refused_register_writes_nothing(self):
        self.assertEqual(code(self.st.register, "stranger", self.m), "ML_CALLER_NOT_GRANTED"); self.assertEqual(code(TM.FeatureViewStore(None, durable=(self.fs, enc, dec)).register, "w", self.m), "ML_PRINCIPAL_GRANTS_UNBOUND_HELD"); self.assertIsNone(self.fs.get(TM.FeatureViewStore._key("fv-1")))
    def test_a_separate_os_process_reads_the_view_from_a_file_store(self):
        with tempfile.TemporaryDirectory() as d:
            TM.FeatureViewStore({"w"}, durable=(FileObjectStore(d), enc, dec)).register("w", self.m)
            code_ = "import sys; from tests.trk_stage_a.test_r56_feature_view_durable import *; st=TM.FeatureViewStore({'w'}, durable=(FileObjectStore(sys.argv[1]), enc, dec)); m=st.get('fv-1'); print(m==mk(), st.get('nope'))"
            r = subprocess.run([sys.executable, "-B", "-c", code_, d], capture_output=True, text=True, cwd=ROOT); self.assertEqual(r.stdout.strip(), "True None", r.stderr)
if __name__ == "__main__": unittest.main()
from tests.trk_stage_a import test_r53_ml_view_in_consumer_path as MV
class DurableViewInPath(MV.ViewInPath):
    """The ACTUAL MLConsumerPath with the p337-p349 view recovered from a DURABLE record by a NEW store instance (no manual re-registration): delivery blockers equal the original; absent/foreign/drift record fails closed; own restoration."""
    def test_new_store_instance_recovers_the_view_from_the_durable_record_and_consumption_matches_the_original(self):
        go, fv, m, st, res = self.build(); fs = InMemoryObjectStore(); w = TM.FeatureViewStore({"ml-writer"}, durable=(fs, enc, dec)); w.register("ml-writer", m)
        self.assertEqual(go(feature_view=fv).blockers, ()); cold = TM.FeatureViewStore({"ml-writer"}, durable=(fs, enc, dec))            # NEW instance, nothing in memory
        ok = go(feature_view=dict(fv, store=cold)); self.assertEqual(ok.blockers, ()); self.assertTrue(ok.usable_for_simulation); self.assertFalse(ok.qualified)
        pfv = dict(fv, store=TM.FeatureViewStore({"ml-writer"}, durable=(fs, enc, dec)), expected_replay_identity=m.replay_identity); self.assertEqual(go(feature_view=pfv).blockers, ()); self.assertNotIn("TRACKER_ML_VIEW_IDENTITY_NOT_PINNED_HELD", go(feature_view=pfv).held)
        empty = TM.FeatureViewStore({"ml-writer"}, durable=(InMemoryObjectStore(), enc, dec)); self.assertEqual(go(feature_view=dict(fv, store=empty)).blockers, ("TRACKER_ML_VIEW_NOT_REGISTERED",))      # nothing durable: still not promoted by absence
        k = TM.FeatureViewStore._key("fv-1"); good = fs.get(k); sneaky = dataclasses.replace(m, target_id="tgt-OTHER")                                                                              # same id, changed body, OLD replay identity kept, valid bytes through the codec
        fs._d[k] = (enc(sneaky), good[1]); b = go(feature_view=dict(fv, store=TM.FeatureViewStore({"ml-writer"}, durable=(fs, enc, dec)), expected_replay_identity=m.replay_identity)).blockers; self.assertIn("TRACKER_ML_DUTY_p349_FAIL", b)
        fs._d[k] = (enc(m) + b" ", good[1]); got = None
        try: r = go(feature_view=dict(fv, store=TM.FeatureViewStore({"ml-writer"}, durable=(fs, enc, dec)))); got = r.blockers
        except Refusal as e: got = e.code
        self.assertTrue(got and got != (), got); self.assertNotEqual(got, ())                                                                                                                         # drifted bytes never deliver
        fs._d[k] = good; self.assertEqual(go(feature_view=dict(fv, store=TM.FeatureViewStore({"ml-writer"}, durable=(fs, enc, dec)))).blockers, ())                                                  # own restoration
for _n in dir(MV.ViewInPath):
    if _n.startswith("test_") and _n not in DurableViewInPath.__dict__: setattr(DurableViewInPath, _n, None)         # only this class's own test runs; inherited ones are covered in their own module
class CachedRetry(unittest.TestCase):
    """Manager finding on #274: a CACHED idempotent register used to return success without re-reading the durable record. Now every positive durable register re-reads/compares the actual record first."""
    def setUp(self): self.fs = InMemoryObjectStore(); self.st = TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)); self.m = mk(); self.st.register("w", self.m); self.k = TM.FeatureViewStore._key("fv-1"); self.good = self.fs.get(self.k)
    def put(self, data): self.assertTrue(self.fs.put_if_match(self.k, data, self.fs.get(self.k)[1]))
    def test_cached_retry_over_corrupt_changed_or_missing_record_refuses_without_overwriting_then_exact_restoration_passes(self):
        self.put(b"not json"); self.assertEqual(code(self.st.register, "w", self.m), "FEATURE_VIEW_DURABLE_DECODE_FAILED"); self.assertEqual(self.fs.get(self.k)[0], b"not json")                      # refused, NOT overwritten
        self.put(enc(mk(as_of_t=999))); self.assertEqual(code(self.st.register, "w", self.m), "FEATURE_VIEW_MANIFEST_IMMUTABLE"); self.assertEqual(self.fs.get(self.k)[0], enc(mk(as_of_t=999)))
        self.assertEqual(code(TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)).get, "fv-1"), None); self.put(self.good[0]); self.assertEqual(self.st.register("w", self.m), self.m); self.assertEqual(TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)).get("fv-1"), self.m)
        del self.fs._d[self.k]; self.assertEqual(code(self.st.register, "w", self.m), "FEATURE_VIEW_DURABLE_RECORD_MISSING_FOR_CACHED"); self.assertIsNone(self.fs.get(self.k))                    # not silently re-created
        self.assertEqual(TM.FeatureViewStore({"w"}, durable=(self.fs, enc, dec)).register("w", self.m), self.m)                                                                                  # a FRESH instance may legitimately write the first record
    def test_cached_retry_on_the_untouched_record_and_legacy_store_are_unchanged(self):
        self.assertEqual(self.st.register("w", self.m), self.m); leg = TM.FeatureViewStore({"w"}); leg.register("w", self.m); self.assertEqual(leg.register("w", self.m), self.m); self.assertEqual(code(leg.register, "w", mk(as_of_t=5)), "FEATURE_VIEW_MANIFEST_IMMUTABLE")
class DropsWrites(InMemoryObjectStore):
    def put_if_absent(self, key, data): return True            # claims success, keeps nothing
class Lying(unittest.TestCase):
    def test_a_store_that_acks_but_does_not_keep_the_write_is_refused_not_trusted(self):
        st = TM.FeatureViewStore({"w"}, durable=(DropsWrites(), enc, dec)); self.assertEqual(code(st.register, "w", mk()), "FEATURE_VIEW_MANIFEST_IMMUTABLE"); self.assertIsNone(st.get("fv-1"))
