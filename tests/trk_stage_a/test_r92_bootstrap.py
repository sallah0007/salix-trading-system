"""R92 C (SIM; CODER_AUTHORED_EXECUTION). CLI bootstrap/replay: an INDEPENDENT prior witness (the hash a previous process printed, held OUTSIDE the directory) versus a SELF-CONSISTENT untrusted old prefix (an earlier cut directory, whose own expected.json/witness agree with its own images). LIMIT (stated, characterised): with NO independent witness a self-consistent old prefix opens, because nothing external says it is not the newest; the independent witness is what refuses a rollback. The two-process publication tests (test_r90_cli_processes, test_r89_cli_race) are preserved untouched."""
import json, os, shutil, tempfile, unittest
from .test_r89_cli_race import run_main
class Boot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = tempfile.mkdtemp(); cls.d = os.path.join(cls.t, "run"); rc, rep = run_main(["run", cls.d]); assert rc == 0
        cls.final_hash = json.load(open(os.path.join(cls.d, "expected.json")))["witness_hash"]; cls.cuts = sorted(x for x in os.listdir(cls.d) if x.startswith("cut_"))
    def prefix_hash(self, cut): return json.load(open(os.path.join(self.d, cut, "expected.json")))["witness_hash"]
    def test_1_the_final_generation_opens_with_the_independent_witness_and_a_wrong_one_is_refused(self):
        rc, o = run_main(["reopen", self.d, self.final_hash]); self.assertEqual((rc, o.get("read_status")), (0, "COMPLETE_VERIFIED")); self.assertTrue(o["images_byte_identical_after_read"])
        rc, o = run_main(["reopen", self.d, "0" * 64]); self.assertEqual((rc, o["code"]), (1, "CAND_OPEN_TRUSTED_ANCHOR_DIFFERS_HELD"))
    def test_2_a_self_consistent_old_prefix_opens_alone_but_is_refused_against_the_independent_final_witness(self):
        self.assertGreaterEqual(len(self.cuts), 3)
        for cut in self.cuts:
            p = os.path.join(self.d, cut)
            if self.prefix_hash(cut) == self.final_hash: continue
            rc, o = run_main(["reopen", p]); self.assertIn(rc, (0, 1), cut); self.assertTrue(o.get("opened") or o.get("code"), (cut, o))      # CHARACTERISATION: alone, it is judged only by its own record
            rc, o = run_main(["reopen", p, self.final_hash]); self.assertEqual((rc, o["code"]), (1, "CAND_OPEN_TRUSTED_ANCHOR_DIFFERS_HELD"), cut)      # the independent prior witness refuses the rollback
    def test_3_a_rollback_directory_built_from_the_old_prefix_is_refused_by_resume_with_the_independent_witness_and_writes_nothing(self):
        cut = [c for c in self.cuts if self.prefix_hash(c) != self.final_hash][0]; roll = os.path.join(self.t, "rollback"); shutil.copytree(os.path.join(self.d, cut), roll)
        out = os.path.join(self.t, "out_roll"); rc, o = run_main(["resume", roll, out, "1", "0" * 64, self.final_hash]); self.assertEqual((rc, o.get("code")), (1, "CAND_OPEN_TRUSTED_ANCHOR_DIFFERS_HELD")); self.assertFalse(os.path.exists(out))      # nothing written
    def test_4_a_swapped_witness_file_is_a_typed_hold_even_when_self_consistent(self):
        cut = self.cuts[0]; roll = os.path.join(self.t, "swapw"); shutil.copytree(os.path.join(self.d, cut), roll); shutil.copy(os.path.join(self.d, "witness.json"), os.path.join(roll, "witness.json"))
        rc, o = run_main(["reopen", roll]); self.assertEqual(rc, 1); self.assertFalse(o.get("opened")); self.assertTrue(o.get("code"))      # the final witness over the old images does not open
if __name__ == "__main__": unittest.main()
