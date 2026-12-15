"""R88 item 5 (SIM; CODER_AUTHORED_EXECUTION). R87 BASELINE (Manager reproduction, recorded before repair): `resume DIR OUT` wrote ONLY images.json, so `reopen OUT` and a second `resume OUT OUT2` raised FileNotFoundError (expected.json) with no witness, for legFW_done, recorded and final alike. FIX: a successful resume writes a COHERENT GENERATION (images, a fresh witness chained to its source witness, expected.json LAST as the commit marker, each file atomically) whose witness hash is printed on stdout so the NEXT process can hold it as an INDEPENDENT anchor; an existing OUT, a partial or garbled generation and a differing anchor are typed holds. LIMITS (stated): files in one directory by one process; no cross-host fsync/lock claims."""
import json, os, shutil, subprocess, sys, tempfile, unittest
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CUTS = ("planned", "admitted0", "derived0", "committed0", "accepted0", "published0", "admitted1", "derived1", "committed1", "accepted1", "published1", "finalFW_before_receipt", "legFW_done", "finalML_before_receipt", "legML_done", "recorded", "issued")
def cmd(*a):
    p = subprocess.run([sys.executable, "-B", "-m", "stage_a.candidate_s3a.sim_feed", *a], cwd=ROOT, capture_output=True, text=True); return p
def last(p):
    try: return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception: return {}
class Chain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(); cls.rdir = os.path.join(cls.t, "run"); p = cmd("run", cls.rdir); assert p.returncode == 0, p.stderr[-300:]
        a = json.load(open(os.path.join(cls.rdir, "expected.json")))["report"]["authority"]; cls.auth = (str(a["epoch"]), a["digest"])
    @classmethod
    def tearDownClass(cls): shutil.rmtree(cls.t, ignore_errors=True)
    def test_1_every_cut_and_final_chain_across_three_processes_with_independent_anchors(self):
        for label in CUTS + ("final",):
            src = self.rdir if label == "final" else os.path.join(self.rdir, "cut_" + label)
            o1, o2 = os.path.join(self.t, label + "_1"), os.path.join(self.t, label + "_2")
            a = cmd("resume", src, o1, *self.auth); r1 = last(a); self.assertEqual((a.returncode, r1.get("resumed"), r1.get("generation")), (0, True, 1), (label, a.stderr[-300:], a.stdout[-200:]))
            self.assertEqual(sorted(os.listdir(o1)), [".claim", "expected.json", "images.json", "witness.json"], label)
            b = cmd("reopen", o1, r1["witness_hash"]); rb = last(b); self.assertEqual((b.returncode, rb["read_status"], rb["images_byte_identical_after_read"]), (0, "COMPLETE_VERIFIED", True), (label, b.stderr[-300:]))      # opened under the ANCHOR printed by the previous process
            c = cmd("resume", o1, o2, *self.auth, r1["witness_hash"]); r2 = last(c); self.assertEqual((c.returncode, r2.get("generation"), r2["calls"]), (0, 2, {"derive": 0, "issue": 0, "pipeline": 0, "progress": 0, "record": 0, "use": 0}), (label, c.stderr[-300:], c.stdout[-200:]))      # the second resume has NOTHING left: exact effect counts zero
            e2 = json.load(open(os.path.join(o2, "expected.json"))); self.assertEqual(e2["source_witness_hash"], r1["witness_hash"]); self.assertEqual(e2["generation"], 2)
            self.assertEqual(json.load(open(os.path.join(o2, "witness.json")))["prior_hash"], r1["witness_hash"], label); e1 = json.load(open(os.path.join(o1, "expected.json"))); self.assertEqual(json.load(open(os.path.join(o1, "witness.json")))["prior_hash"], e1["source_witness_hash"], label)      # each generation is CHAINED to its source
            self.assertEqual(json.load(open(os.path.join(o1, "expected.json")))["read"]["fields"]["finals"], e2["read"]["fields"]["finals"], label)
    def test_2_partial_garbled_rolled_back_and_differing_anchor_generations_hold_typed(self):
        src = os.path.join(self.rdir, "cut_legFW_done"); o1 = os.path.join(self.t, "neg_1"); r1 = last(cmd("resume", src, o1, *self.auth))
        part = os.path.join(self.t, "neg_partial"); shutil.copytree(o1, part); os.remove(os.path.join(part, "expected.json")); p = cmd("reopen", part); self.assertEqual((p.returncode, last(p)["code"]), (1, "SIM_FEED_GENERATION_INCOMPLETE_HELD"))      # a crash before the commit marker leaves NO coherent generation
        os.remove(os.path.join(part, "images.json")); self.assertEqual(last(cmd("reopen", part))["code"], "SIM_FEED_GENERATION_INCOMPLETE_HELD")
        gar = os.path.join(self.t, "neg_garbled"); shutil.copytree(o1, gar); open(os.path.join(gar, "images.json"), "w").write("{not json"); self.assertEqual(last(cmd("reopen", gar))["code"], "SIM_FEED_GENERATION_INCOMPLETE_HELD")
        p = cmd("reopen", o1, "0" * 64); self.assertEqual((p.returncode, last(p)["code"]), (1, "CAND_OPEN_TRUSTED_ANCHOR_DIFFERS_HELD"))                       # a rolled-back / foreign generation against the NEWER anchor
        o2 = os.path.join(self.t, "neg_2"); r2 = last(cmd("resume", o1, o2, *self.auth, r1["witness_hash"])); p = cmd("reopen", o1, r2["witness_hash"]); self.assertEqual(last(p)["code"], "CAND_OPEN_TRUSTED_ANCHOR_DIFFERS_HELD")      # the OLD generation against the new anchor: rollback refused
        p = cmd("resume", o1, o2, *self.auth, r1["witness_hash"]); self.assertEqual((p.returncode, last(p)["code"]), (1, "SIM_FEED_OUT_EXISTS_HELD"))           # no overwrite of an existing generation (stale writer / retry)
        tam = os.path.join(self.t, "neg_tampered"); shutil.copytree(o1, tam); im = json.load(open(os.path.join(tam, "images.json"))); k = sorted(im["rows"])[0]; im["rows"][k] = im["rows"][k][:-4] + "AAAA"; json.dump(im, open(os.path.join(tam, "images.json"), "w"))
        p = cmd("reopen", tam, r1["witness_hash"]); self.assertEqual(p.returncode, 1)                                                                        # byte tamper: the witness refuses
    def test_3_the_source_directory_is_never_modified_and_a_wrong_authority_epoch_writes_nothing(self):
        src = os.path.join(self.rdir, "cut_recorded"); before = {n: open(os.path.join(src, n), "rb").read() for n in os.listdir(src)}
        o = os.path.join(self.t, "auth_neg"); p = cmd("resume", src, o, "9", self.auth[1]); self.assertEqual((p.returncode, last(p)["resumed"]), (1, False)); self.assertFalse(os.path.exists(o) and os.listdir(o))
        self.assertEqual(before, {n: open(os.path.join(src, n), "rb").read() for n in os.listdir(src)})
if __name__ == "__main__": unittest.main()
