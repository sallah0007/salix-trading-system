"""R92 A (SIM; CODER_AUTHORED_EXECUTION). The eight (issued, accepted, readback) combinations with the ACCEPTED LEARNED CONSTRUCTION as the accepted basis: the construction is created by the Feed's real accepted-feature path for pair `a`; the issued pair `i` is the issuer's; the readback pair is `r`; the anchors are CARRIED SEPARATELY (JSON) and handed to the new process. Only AAA and BBB pass. R91's eight-combo table used `feed(False)` with a lambda for the accepted side: that is kept as a SEPARATE control (test_r91_learned), and no learned ancestry is manufactured on the neutral base7 here."""
import itertools, json, os, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M
from .r91_world import feed, snap, changed, RB, PAIR
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PP = {"A": PAIR, "B": ("MODEL-B", "GEN-B")}
SCRIPT = ("import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r)\nfrom tests.trk_stage_a import conftest\nfrom stage_a.errors import Refusal\nfrom stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_learned as LN\nfrom tests.trk_stage_a.r91_world import RB, feed\n"
          "mode, d, i, a, r = sys.argv[1:6]; P = {'A': ('MODEL-R86', 'GEN-R86'), 'B': ('MODEL-B', 'GEN-B')}\n"
          "if mode == 'create':\n"
          "    g = feed(list(P[a]), issued=list(P[i])); json.dump(F.dump_images(g.images()), open(d + '/images.json', 'w')); open(d + '/anchors.json', 'w').write(g.anchors.to_json())\n"
          "else: g = F.Feed.compose(F.load_images(json.load(open(d + '/images.json'))), LN.AnchorLedger.from_json(open(d + '/anchors.json').read()))\n"
          "c = M.SimFwMlConsume(g)\n"
          "try: z = c.consume(readback=RB(P[r]), accepted_upstream=c.learned_basis()); out = ['ok', list(z.blockers), list(c.effects()), z.replayed, z.writes]\n"
          "except Refusal as e: out = ['held', e.code, list(c.effects())]\n"
          "json.dump(F.dump_images(g.images()), open(d + '/images.json', 'w')); print(json.dumps(out))\n") % (ROOT, os.path.join(ROOT, "tests"))
def proc(mode, d, i, a, r):
    p = subprocess.run([sys.executable, "-B", "-c", SCRIPT, mode, d, i, a, r], cwd=ROOT, capture_output=True, text=True, timeout=300); assert p.returncode == 0, p.stderr[-400:]; return json.loads(p.stdout.strip().splitlines()[-1])
class Eight(unittest.TestCase):
    def test_1_live_only_aaa_and_bbb_pass_with_the_actual_learned_construction_and_each_other_combination_writes_nothing(self):
        got = {}
        for i, a, r in itertools.product("AB", repeat=3):
            f = feed(list(PP[a]), issued=list(PP[i])); c = M.SimFwMlConsume(f); b = snap(f)
            try: z = c.consume(readback=RB(PP[r]), accepted_upstream=c.learned_basis()); got[i + a + r] = (bool(z.blockers), c.effects(), changed(b, snap(f)) != {})
            except Refusal as e: got[i + a + r] = (True, c.effects(), changed(b, snap(f)) != {})
        self.assertEqual({k for k, v in got.items() if not v[0]}, {"AAA", "BBB"}); self.assertEqual([got[k][1:] for k in ("AAA", "BBB")], [((1, 1), True)] * 2)
        self.assertEqual({k: v[1:] for k, v in got.items() if k not in ("AAA", "BBB")}, {k: ((0, 0), False) for k in got if k not in ("AAA", "BBB")})
    def test_2_create_then_reopen_in_separate_processes_with_separately_carried_anchors(self):
        for i, a, r in itertools.product("AB", repeat=3):
            d = tempfile.mkdtemp(); c1 = proc("create", d, i, a, r); c2 = proc("reopen", d, i, a, r)
            if i == a == r: self.assertEqual((c1[:3], c2[:3], c1[3], c2[3], c2[4]), (["ok", [], [1, 1]], ["ok", [], [1, 1]], False, True, 0), i + a + r)      # the replay writes nothing
            else: self.assertEqual((c1[2], c2[2]), ([0, 0], [0, 0]), i + a + r)
    def test_3_a_missing_carried_anchor_is_held_in_the_new_process(self):
        d = tempfile.mkdtemp(); proc("create", d, "A", "A", "A"); os.remove(os.path.join(d, "anchors.json"))
        p = subprocess.run([sys.executable, "-B", "-c", SCRIPT, "reopen", d, "A", "A", "A"], cwd=ROOT, capture_output=True, text=True, timeout=300); self.assertNotEqual(p.returncode, 0)      # there is nothing to anchor to: it does not run on a guessed anchor
if __name__ == "__main__": unittest.main()
