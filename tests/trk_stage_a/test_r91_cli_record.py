"""R91 item E (SIM; CODER_AUTHORED_EXECUTION). BASELINE on R90 (reproduced before repair): editing expected.json generation to 44 gave next generation 45; editing report.recorded, source_witness_hash to 64 nines or source_images_sha256 to {} still reopened COMPLETE_VERIFIED and allowed resume (generation 2). REPAIR: expected.json has a CLOSED field set per kind (base / resume), exact types; the generation is DERIVED from the hash-bound witness id (`W-resume-<n>-<prior8>`, explicit base offset 0, the id must name its own prior link); source_witness_hash must equal the witness's prior_hash; source_images_sha256 is shape-checked and DISPLAY-ONLY (the source generation's bytes are not retained, so it cannot be re-verified here: stated); the stored report fields are compared with the REOPENED world; the stored report carries historical_status and invocation_status separately. A refusal writes nothing. LIMITS: a directory with NO supplied trusted anchor still certifies only itself (witness id and expected.json are in the same directory); the anchor printed by the previous process is what binds the chain."""
import json, os, shutil, tempfile, unittest
from stage_a.candidate_s3a import sim_feed as F, sim_authority as AU
from .test_r89_cli_race import run_main
def tree(p): return {os.path.relpath(os.path.join(r, n), p): open(os.path.join(r, n), "rb").read() for r, _d, fs in os.walk(p) for n in fs}
class Rec(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(); cls.d = os.path.join(cls.t, "run"); run_main(["run", cls.d]); img = F.load_images(json.load(open(cls.d + "/images.json"))); log = AU.DurableAuthority.read_log(F._mk(img["authority"])); cls.auth = (str(log[-1][0]["epoch"]), log[-1][1])
        cls.g1 = os.path.join(cls.t, "g1"); cls.rc1, cls.r1 = run_main(["resume", os.path.join(cls.d, "cut_recorded"), cls.g1, *cls.auth, json.load(open(os.path.join(cls.d, "cut_recorded", "expected.json")))["witness_hash"]]); cls.tr1 = cls.r1["witness_hash"]
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.t, ignore_errors=True)
    def variant(self, label, fn):
        s = os.path.join(self.t, "v_" + label); shutil.copytree(self.g1, s); e = json.load(open(s + "/expected.json")); fn(e); json.dump(e, open(s + "/expected.json", "w")); return s
    def attempt(self, s, label):
        before = tree(s); o = os.path.join(self.t, "o_" + label); rc, r = run_main(["resume", s, o, *self.auth, self.tr1]); rc2, r2 = run_main(["reopen", s, self.tr1]); self.assertEqual((tree(s), os.path.exists(o)), (before, False), label); return (rc, r.get("code")), (rc2, r2.get("code"))
    def test_1_the_honest_chain_derives_each_generation_from_the_witness_and_status_is_split(self):
        self.assertEqual((self.rc1, self.r1["generation"]), (0, 1)); o2 = os.path.join(self.t, "g2"); rc, r = run_main(["resume", self.g1, o2, *self.auth, self.tr1]); self.assertEqual((rc, r["generation"]), (0, 2))
        e = json.load(open(o2 + "/expected.json")); self.assertEqual((e["generation"], e["report"]["historical_status"], e["report"]["invocation_status"]), (2, "FRESH" if json.load(open(self.g1 + "/expected.json"))["report"]["status"] == "FRESH" else json.load(open(self.g1 + "/expected.json"))["report"]["status"], e["report"]["status"]))
        self.assertEqual(F.derived_generation(F.witness_load(json.load(open(o2 + "/witness.json"))))[0], 2)
    def test_2_each_manager_edit_is_a_typed_hold_on_both_reopen_and_resume_with_nothing_written(self):
        for label, fn in (("gen44", lambda e: e.__setitem__("generation", 44)), ("gen_str", lambda e: e.__setitem__("generation", "1")), ("gen_bool", lambda e: e.__setitem__("generation", True)), ("gen_float", lambda e: e.__setitem__("generation", 1.0)),
                          ("report.recorded", lambda e: e["report"].__setitem__("recorded", [-8888, 0])), ("source_witness_9s", lambda e: e.__setitem__("source_witness_hash", "9" * 64)), ("source_images_{}", lambda e: e.__setitem__("source_images_sha256", {})),
                          ("source_images_bad_hex", lambda e: e.__setitem__("source_images_sha256", {k: "z" for k in e["source_images_sha256"]})), ("alien_field", lambda e: e.__setitem__("model_id", "x")), ("missing_field", lambda e: e.pop("source_witness_hash")),
                          ("array", lambda e: None), ("report_array", lambda e: e.__setitem__("report", [1])), ("report.finals_full", lambda e: e["report"].__setitem__("finals_full", {})), ("report.issuance", lambda e: e["report"].__setitem__("issuance", None))):
            s = self.variant(label, fn)
            if label == "array": json.dump([1], open(s + "/expected.json", "w"))
            a, b = self.attempt(s, label); self.assertEqual((a[0], b[0]), (1, 1), label); self.assertTrue((a[1] or "").startswith("SIM_FEED_"), (label, a)); self.assertTrue((b[1] or "").startswith("SIM_FEED_"), (label, b))
    def test_3_a_foreign_cut_or_a_same_value_cross_history_prior_link_is_held(self):
        other = os.path.join(self.t, "run2"); run_main(["run", other]); o = os.path.join(self.t, "x1"); rc, r = run_main(["resume", os.path.join(other, "cut_recorded"), o, *self.auth, json.load(open(os.path.join(other, "cut_recorded", "expected.json")))["witness_hash"]]); self.assertEqual(rc, 0)      # a different run of the SAME fixture is value-identical but its witness chain is its own
        s = os.path.join(self.t, "cross"); shutil.copytree(self.g1, s); e = json.load(open(s + "/expected.json")); e["source_witness_hash"] = json.load(open(os.path.join(other, "cut_recorded", "expected.json")))["witness_hash"]; json.dump(e, open(s + "/expected.json", "w"))
        a, b = self.attempt(s, "cross"); self.assertEqual((a[0], b[0]), (1, 1))
        s2 = os.path.join(self.t, "swap"); shutil.copytree(self.g1, s2); shutil.copy(os.path.join(o, "witness.json"), s2 + "/witness.json"); a, b = self.attempt(s2, "swap"); self.assertEqual((a[0], b[0]), (1, 1))
    def test_4_the_resume_id_must_name_its_own_prior_link(self):
        w = F.witness_load(json.load(open(self.g1 + "/witness.json"))); self.assertEqual(F.derived_generation(w), (1, []))
        import dataclasses
        self.assertEqual(F.derived_generation(dataclasses.replace(w, prior_hash="0" * 64))[1], ["resume_id_prior_hash_differs"]); self.assertEqual(F.derived_generation(dataclasses.replace(w, witness_id="W-resume-x-" + w.prior_hash[:8]))[1], ["resume_id_malformed"])
        self.assertEqual(F.derived_generation(dataclasses.replace(w, witness_id="W-final")), (0, []))
if __name__ == "__main__": unittest.main()
