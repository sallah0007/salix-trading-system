"""R97 S2 item 8 (SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; Decision-packet answer B: NO real historical provenance is appointed and no cross-process conditional storage exists; both stay with Sallah and the storage/publisher owner, A is recommended for a later SEPARATE approval;
no Gateway API change; no historical record is rewritten). The Manager reproduced that `HistoricalWitness(None | "" | False | 123, genuine entries)` read the genuine R94 image as COMPLETE_VERIFIED HISTORICAL_FORMAT_R94_WITNESSED. R97: the witness is IMMUTABLE and shape-validated (exact str source, key/label/digest shapes),
and a marker-less decision is verified ONLY when a SEPARATE, OUTSIDE pinned `WitnessSource` (explicit opt-in SIM) pins that witness's (source id, content digest); with no source the recorder is UNBOUND and fails closed. Nothing is cached: every read re-validates."""
import copy, hashlib, json, unittest
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC
from .test_r96_decision import load, dkey
R94 = "HISTORICAL_FORMAT_R94_WITNESSED"
IMG = load("r94_matrix_image.repr"); ENT = load("r94_matrix_witness.repr")
def W(sid="SRC-R94-CAPTURE", ent=None): return REC.HistoricalWitness(sid, ENT if ent is None else ent)
def read(w=None, src=None, img=None):
    im = copy.deepcopy(IMG if img is None else img); return F.Feed.compose(im, historical=w, witness_source=src).read()
def pinned(w): return REC.WitnessSource().pin(w)

class Store:
    def __init__(self, d): self.d = d
    def list_prefix(self, p): return [k for k in self.d["audit"] if k.startswith(p)]
    def get(self, k): return (self.d["audit"][k], 0)

class Source(unittest.TestCase):
    def test_1_the_manager_reproduction_none_empty_false_and_123_are_held_not_verified(self):
        for bad in (None, "", False, 123, 1.5, b"S", ("S",)):
            w = W(bad); self.assertEqual(w.problems(), "SOURCE_ID", bad)
            with self.assertRaises(ValueError): REC.WitnessSource().pin(w)      # it cannot even be pinned
            r = read(w, REC.WitnessSource()); self.assertEqual(r["status"], "INCOMPLETE", bad); self.assertTrue(any("WITNESS_MALFORMED_SOURCE_ID" in m for m in r["missing"]), r["missing"])
    def test_2_unbound_wrong_missing_stale_and_revoked_are_each_a_distinct_hold_and_the_genuine_pin_verifies(self):
        w = W(); r = read(w); self.assertEqual(r["status"], "INCOMPLETE"); self.assertTrue(any("SOURCE_UNBOUND" in m for m in r["missing"]))      # no source supplied: UNBOUND, fail closed
        r = read(w, REC.WitnessSource()); self.assertTrue(any("WITNESS_MISSING" in m for m in r["missing"]))      # a source that never pinned this id
        r = read(w, pinned(w)); self.assertEqual((r["status"], r["fields"].get("decision_format")), ("COMPLETE_VERIFIED", R94))
        k = dkey(IMG); other = W(ent={k: ("R94", "0" * 64)}); src = pinned(other); r = read(w, src); self.assertEqual(r["status"], "INCONSISTENT"); self.assertTrue(any("WITNESS_WRONG" in m or "WITNESS_WRONG" in str(r) for m in r["missing"] + r["problems"]), r)      # same id, different content
        src = pinned(w); src.pin(other); r = read(w, src); self.assertTrue("WITNESS_STALE" in str(r), r); self.assertEqual(r["status"], "INCONSISTENT")      # the pin moved on: the old witness is STALE
        src = pinned(w); src.revoke(w.source_id); r = read(w, src); self.assertEqual(r["status"], "INCOMPLETE"); self.assertTrue("WITNESS_REVOKED" in str(r), r)
    def test_3_shape_defects_are_malformed_exact_not_coerced(self):
        k = dkey(IMG); good = ENT[k][1]
        for name, ent, want in (("key", {"other/" + k: ("R94", good)}, "ENTRY_KEY"), ("label", {k: ("R95", good)}, "ENTRY_LABEL"), ("label_type", {k: (94, good)}, "ENTRY_LABEL"), ("short", {k: ("R94", good[:10])}, "ENTRY_DIGEST"),
                                ("upper", {k: ("R94", good.upper())}, "ENTRY_DIGEST"), ("bytes", {k: ("R94", good.encode())}, "ENTRY_DIGEST"), ("shape", {k: "R94"}, "ENTRY_LABEL"), ("not_dict", 5, "ENTRIES_SHAPE")):
            w = W(ent=ent); self.assertEqual(w.problems(), want, name); self.assertEqual(read(w, REC.WitnessSource())["status"], "INCOMPLETE", name)
    def test_4_the_witness_is_immutable_and_a_private_mutation_is_detected_at_use_not_trusted(self):
        w = W(); src = pinned(w)
        with self.assertRaises(AttributeError): w.source_id = "X"
        with self.assertRaises(AttributeError): w.entries = {}
        with self.assertRaises(TypeError): w.entries["x"] = 1      # read-only mapping view
        self.assertEqual(read(w, src)["status"], "COMPLETE_VERIFIED")
        object.__setattr__(w, "_items", tuple()); self.assertEqual(w.problems(), "MUTATED_AFTER_CONSTRUCTION"); r = read(w, src); self.assertEqual(r["status"], "INCOMPLETE"); self.assertTrue("MALFORMED_MUTATED_AFTER_CONSTRUCTION" in str(r))
        w2 = W(); object.__setattr__(w2, "_sid", "SRC-OTHER"); self.assertEqual(w2.problems(), "MUTATED_AFTER_CONSTRUCTION")      # even a source-id swap on an otherwise valid object

class Lifecycle(unittest.TestCase):
    def test_5_restart_cold_reopen_and_resume_revalidate_every_time_and_write_nothing(self):
        w = W(); src = pinned(w); im = copy.deepcopy(IMG); before = copy.deepcopy(im)
        g = F.Feed.compose(im, historical=w, witness_source=src); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(im, before)
        g2 = F.Feed.compose(copy.deepcopy(g.images()), historical=w, witness_source=src); self.assertEqual(g2.read()["status"], "COMPLETE_VERIFIED")      # cold reopen from the saved images with the SAME outside source
        b = copy.deepcopy(g2.images()); g2.resume(g2.w.auth.evidence()); self.assertEqual(g2.images(), b, "resume of a complete witnessed image writes nothing")
        src.revoke(w.source_id); self.assertEqual(g2.read()["status"], "INCOMPLETE", "revocation applies to the very next read of an already-open object: nothing is cached")
        g3 = F.Feed.compose(copy.deepcopy(g.images()), historical=w, witness_source=REC.WitnessSource()); self.assertEqual(g3.read()["status"], "INCOMPLETE")      # a restart WITHOUT the outside source does not remember the pin
    def test_6_a_source_pinned_to_a_witness_over_other_bytes_does_not_verify_a_changed_decision(self):
        k = dkey(IMG); w = W(); src = pinned(w); d = json.loads(IMG["audit"][k]); d["cd"] = "0" * 64
        im = copy.deepcopy(IMG); im["audit"][k] = json.dumps(d, sort_keys=True).encode("ascii"); r = F.Feed.compose(im, historical=w, witness_source=src).read()
        self.assertNotEqual(r["status"], "COMPLETE_VERIFIED"); self.assertTrue(r["status"] in ("INCONSISTENT", "INCOMPLETE"), r["status"])
    def test_7_named_limit_a_witness_captured_from_the_same_image_is_indistinguishable_so_a_provenance_source_must_be_appointed(self):
        # CHARACTERISATION, NOT A DEFENCE: pinning a capture of the image's OWN marker-less bytes verifies them. R97 removes the free pass (no source = held; malformed = held; revoked/wrong/stale = held) but it cannot make an unappointed source honest.
        im = copy.deepcopy(IMG)
        self_w = REC.HistoricalWitness.capture("SRC-SELF", Store(im)); self.assertEqual(self_w.problems(), None); self.assertEqual(F.Feed.compose(copy.deepcopy(IMG), historical=self_w, witness_source=pinned(self_w)).read()["status"], "COMPLETE_VERIFIED")
if __name__ == "__main__": unittest.main()
