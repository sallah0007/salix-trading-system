"""R96 item 12 (SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; no recording/retention policy is invented; storage and rights owners keep real durability, retention and rights policy; UNQUALIFIED). The Manager reproduced that a GENUINE R94 image (`test_r90_matrix.done().images()` at 76c8400d; its audit decision keys are exactly cd, ct, op, st) read INCONSISTENT DECISION_FORMAT_MARKER_MISSING_BUT_ORIGINAL_CONTENT_PRESENT on R95. A marker-less decision is AMBIGUOUS: it is what R93/R94 wrote AND what a CURRENT decision looks like with `fmt`/`ct` stripped. REPAIR (SIM): a marker-less decision is verified ONLY against an independent `HistoricalWitness` (format label + sha256 of the EXACT stored bytes) supplied from outside the image, AND the operation is still reconstructed from the durable claims and reservations (and, for R94, the stored original content must equal the durable content); without a witness the read is INCOMPLETE (hold), never VERIFIED and never a downgrade. No migration: the stored bytes are never rewritten. The fixture below is a verbatim `repr` captured from a git worktree of 76c8400d (isolated `ast.literal_eval`, never `eval`); its witness was captured in the same worktree. LIMIT: a witness that LIES (digests recomputed over tampered bytes) defeats it; the witness is an independent SYNTHETIC capture, not an appointed provenance source."""
import ast, copy, hashlib, json, os, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC
def PIN(*ws):      # R97 (dated 2026-12-16, documented edit): the SIM opt-in pinned source for the witnesses these R95/R96 tests already construct; WITHOUT it a marker-less decision is now INCOMPLETE (unbound), see test_r97_witness.py
    s = REC.WitnessSource()
    for w in ws:
        if type(w) is REC.HistoricalWitness and not w.problems(): s.pin(w)
    return s

HERE = os.path.dirname(os.path.abspath(__file__)); EV = os.path.join(HERE, "..", "..", "tools", "evidence")
def load(name): return ast.literal_eval(open(os.path.join(EV, name), "r", encoding="utf-8").read())
def dkey(img): return next(k for k in img["audit"] if k.startswith("sim-recording/decision/"))
def wit(img, label=None, k=None):
    k = k or dkey(img); d = json.loads(img["audit"][k]); lab = label or ("R94" if "ct" in d else "R93"); return REC.HistoricalWitness("SRC-SYN-W", {k: (lab, hashlib.sha256(img["audit"][k]).hexdigest())})
class Genuine(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.img = load("r94_matrix_image.repr"); cls.w = REC.HistoricalWitness("SRC-R94-CAPTURE", load("r94_matrix_witness.repr"))
    def test_1_the_genuine_r94_decision_has_exactly_the_r94_shape(self): self.assertEqual(sorted(json.loads(self.img["audit"][dkey(self.img)])), ["cd", "ct", "op", "st"])
    def test_2_without_a_witness_it_is_held_incomplete_not_verified_and_not_inconsistent_and_the_bytes_are_unchanged(self):
        im = copy.deepcopy(self.img); r = F.Feed.compose(im).read(); self.assertEqual(r["status"], "INCOMPLETE"); self.assertIn("decision_settled:DECISION_HISTORICAL_FORMAT_NEEDS_AN_INDEPENDENT_WITNESS", r["missing"]); self.assertEqual(r["problems"], []); self.assertEqual(im, self.img)
    def test_3_with_the_genuine_witness_it_reads_complete_verified_labelled_r94_and_nothing_is_written_or_migrated(self):
        im = copy.deepcopy(self.img); g = F.Feed.compose(im, historical=self.w, witness_source=PIN(self.w)); r = g.read(); self.assertEqual((r["status"], r["fields"].get("decision_format")), ("COMPLETE_VERIFIED", "HISTORICAL_FORMAT_R94_WITNESSED")); b = copy.deepcopy(g.images()); self.assertEqual(g.read(), r); self.assertEqual(g.images(), b); self.assertEqual(g.images()["audit"], self.img["audit"])      # reads write nothing; the decision / claim / reservation bytes (audit role) are exactly the R94 ones (no migration); other roles are touched only by the existing compose recovery, as for any image
    def test_4_stripping_ct_or_the_whole_decision_shape_is_never_a_downgrade_the_witnessed_bytes_no_longer_match(self):
        k = dkey(self.img); d = json.loads(self.img["audit"][k]); del d["ct"]; im = copy.deepcopy(self.img); im["audit"][k] = json.dumps(d, sort_keys=True).encode("ascii")
        r = F.Feed.compose(im, historical=self.w, witness_source=PIN(self.w)).read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("SIM_FEED_CROSS_STORE_DECISION_DECISION_BYTES_NOT_THE_WITNESSED_ONES", r["problems"])
        self.assertNotEqual(F.Feed.compose(copy.deepcopy(im)).read()["status"], "COMPLETE_VERIFIED")      # and without any witness it is held too
    def test_5_a_wrong_format_label_or_a_foreign_key_or_a_non_witness_object_is_held(self):
        k = dkey(self.img); lab = REC.HistoricalWitness("SRC-X", {k: ("R93", self.w.entries[k][1])}); r = F.Feed.compose(copy.deepcopy(self.img), historical=lab, witness_source=PIN(lab)).read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("SIM_FEED_CROSS_STORE_DECISION_DECISION_FORMAT_NOT_THE_WITNESSED_ONE", r["problems"])
        empty = REC.HistoricalWitness("SRC-X", {}); self.assertEqual(F.Feed.compose(copy.deepcopy(self.img), historical=empty, witness_source=PIN(empty)).read()["status"], "INCOMPLETE")
        for fake in ({k: ("R94", self.w.entries[k][1])}, "R94", object()): self.assertEqual(F.Feed.compose(copy.deepcopy(self.img), historical=fake, witness_source=PIN(fake)).read()["status"], "INCOMPLETE", fake)      # a dict / string / object is self-attestation, not a witness
    def test_6_a_forged_operation_or_changed_original_content_is_still_inconsistent_even_with_a_witness_over_those_bytes(self):
        k = dkey(self.img); d = json.loads(self.img["audit"][k]); d["op"] = "7" * 64; im = copy.deepcopy(self.img); im["audit"][k] = json.dumps(d, sort_keys=True).encode("ascii"); self.assertEqual(F.Feed.compose(im, historical=wit(im), witness_source=PIN(wit(im))).read()["status"], "INCONSISTENT")      # reconstruction from the claims, not the witness, decides the operation
        d = json.loads(self.img["audit"][k]); d["ct"] = list(d["ct"]); d["ct"][0] = "OTHER"; im = copy.deepcopy(self.img); im["audit"][k] = json.dumps(d, sort_keys=True).encode("ascii"); r = F.Feed.compose(im, historical=wit(im), witness_source=PIN(wit(im))).read(); self.assertEqual(r["status"], "INCONSISTENT"); self.assertIn("SIM_FEED_CROSS_STORE_DECISION_DECISION_ORIGINAL_CONTENT_NOT_THE_DURABLE_CONTENT", r["problems"])
    def test_7_a_current_format_decision_with_fmt_and_ct_stripped_is_the_downgrade_and_is_held_without_the_witnessed_bytes(self):
        from . import test_r90_matrix as M
        cur = M.done().images(); k = dkey(cur); d = json.loads(cur["audit"][k]); self.assertIn("fmt", d)
        stripped = copy.deepcopy(cur); del d["fmt"]; del d["ct"]; stripped["audit"][k] = json.dumps(d, sort_keys=True).encode("ascii")
        self.assertNotEqual(F.Feed.compose(copy.deepcopy(stripped)).read()["status"], "COMPLETE_VERIFIED")      # no witness: held (R95 would have verified it as 'R93 format')
        genuine_w = REC.HistoricalWitness("SRC-W", {k: ("R93", hashlib.sha256(cur["audit"][k]).hexdigest())}); self.assertEqual(F.Feed.compose(copy.deepcopy(stripped), historical=genuine_w, witness_source=PIN(genuine_w)).read()["status"], "INCONSISTENT")      # the witness over the ORIGINAL (current) bytes does not match the stripped ones
        self.assertEqual(F.Feed.compose(copy.deepcopy(cur)).read()["status"], "COMPLETE_VERIFIED")      # an unchanged current image needs no witness
    def test_8_resume_of_a_complete_witnessed_r94_image_writes_nothing(self):
        g = F.Feed.compose(copy.deepcopy(self.img), historical=self.w, witness_source=PIN(self.w)); b = copy.deepcopy(g.images()); c = g.resume(g.w.auth.evidence()); self.assertEqual(g.images(), b); self.assertTrue(all(v == 0 for v in c.values()), c)
if __name__ == "__main__": unittest.main()
