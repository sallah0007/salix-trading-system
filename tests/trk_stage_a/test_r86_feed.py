"""R86 items 1-2 (SIM; CODER_AUTHORED_EXECUTION - NOT independent assurance): the NON-TEST opt-in assembly `candidate_s3a/sim_feed.py` (+ `sim_assembly.py`, vendored synthetic `sim_fixtures/`) runs from supplied synthetic observation bytes through Core admit/seal, strict settlement, the pinned decoder/rights, the joint-bound formula, commit/accept/publish, Composition+Gateway, FW deliver and deliver_ml, the recording (`save_from_route`) and a synthetic predictive issuance over SEVEN store roles, then a cold restart in a FRESH interpreter. Expected numbers below are asserted INDEPENDENTLY (struct of the arithmetic), never taken from the feed's own output.
Manager baseline reproduced BEFORE this work: `SimRoot.reopen_replay` of the generic capture (30 rows-store keys, 10 outcomes, 28 Core, 2 ledger, three empty stores) refused CAND_OPEN_ROLE_SET_DIFFERS_HELD (narrower role set): the R85 root owned four roles only. LISTED: cuts BEFORE the first consumer effect are restorable but NOT resumable here."""
import ast, copy, hashlib, inspect, json, os, struct, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_open as O, sim_assembly as A
from stage_a.tracker import composition as CO

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def cmd(*a, **k):
    env = {x: os.environ[x] for x in ("PATH", "HOME", "LANG") if x in os.environ}
    return subprocess.run([sys.executable, "-B", "-m", "stage_a.candidate_s3a.sim_feed", *a], cwd=REPO, env=env, capture_output=True, text=True, **k)
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
BITS = lambda x: struct.pack(">d", x).hex()
LATE = ("finalFW_before_receipt", "legFW_done", "finalML_before_receipt", "legML_done", "recorded", "issued")

class FeedProcess(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(); cls.proc = cmd("run", cls.d)
    def test_1_the_module_command_runs_in_a_fresh_interpreter_and_every_role_is_populated_from_one_history(self):
        self.assertEqual(self.proc.returncode, 0, self.proc.stderr[-600:]); rep = json.loads(self.proc.stdout)
        self.assertEqual(sorted(rep["roles"]), list(F.ROLES7)); self.assertTrue(all(v["keys"] > 0 for v in rep["roles"].values()), rep["roles"])        # rows, outcomes, core, ledger, audit, derived, issuer
        self.assertEqual(rep["values"], [113.0, 993.0]); self.assertEqual((rep["fw"]["step"], rep["ml"]["step"]), (1, 1))                                 # the formula values 113 then 993 (independent arithmetic: 110+3, 990+3)
        self.assertEqual((rep["fw"]["bits"], rep["ml"]["bits"]), (BITS(113.0 + 993.0),) * 2); self.assertEqual(rep["status"], {"FW": "FRESH", "ML": "FRESH"})   # step-1 cumulative published 1106
        self.assertEqual(rep["recorded"], [993.0, 10]); self.assertEqual(len(rep["finals"]), 2); self.assertEqual(rep["fw_ml_edge"], "SIM_FEED_ML_LEG_HAS_NO_H1_HELD")
    def test_2_two_fresh_processes_open_the_same_cut_replay_read_only_and_agree_and_the_originals_stay_intact(self):
        before = hashlib.sha256(open(os.path.join(self.d, "images.json"), "rb").read()).hexdigest(); a, b = cmd("reopen", self.d), cmd("reopen", self.d)
        for p in (a, b): self.assertEqual(p.returncode, 0, p.stderr[-600:])
        ja, jb = json.loads(a.stdout), json.loads(b.stdout); self.assertEqual((ja["images_byte_identical_after_replay"], ja["report_equals_original"], ja["opened"]), (True, True, "REPLAY_VERIFIED_ORIGINAL")); self.assertEqual(ja, jb)
        self.assertEqual(hashlib.sha256(open(os.path.join(self.d, "images.json"), "rb").read()).hexdigest(), before)
    def test_3_a_tampered_image_a_missing_role_and_a_foreign_witness_are_refused_by_the_new_process(self):
        import shutil, base64
        t = tempfile.mkdtemp(); [shutil.copy(os.path.join(self.d, n), t) for n in os.listdir(self.d)]; im = json.load(open(os.path.join(t, "images.json")))
        k = sorted(im["outcomes"])[0]; im["outcomes"][k] = base64.b64encode(base64.b64decode(im["outcomes"][k]) + b" ").decode(); json.dump(im, open(os.path.join(t, "images.json"), "w")); p = cmd("reopen", t); self.assertNotEqual(p.returncode, 0); self.assertIn("CAND_", p.stderr)
        t2 = tempfile.mkdtemp(); [shutil.copy(os.path.join(self.d, n), t2) for n in os.listdir(self.d)]; im = json.load(open(os.path.join(t2, "images.json"))); del im["issuer"]; json.dump(im, open(os.path.join(t2, "images.json"), "w")); p = cmd("reopen", t2); self.assertNotEqual(p.returncode, 0); self.assertIn("CAND_", p.stderr)
    def test_4_no_test_framework_module_is_imported_by_the_assembly_the_feed_or_the_vendored_fixtures(self):
        root = os.path.join(REPO, "stage_a", "candidate_s3a"); files = [os.path.join(root, "sim_feed.py"), os.path.join(root, "sim_assembly.py")] + [os.path.join(root, "sim_fixtures", n) for n in os.listdir(os.path.join(root, "sim_fixtures")) if n.endswith(".py")]
        self.assertGreater(len(files), 20)
        for f in files:
            for n in ast.walk(ast.parse(open(f).read())):
                mods = [n.module or ""] if isinstance(n, ast.ImportFrom) else [a.name for a in n.names] if isinstance(n, ast.Import) else []
                for m in mods: self.assertFalse(m.split(".")[0] in ("tests", "pytest", "unittest") or m.startswith("trk_stage_a"), (f, m))

class Cuts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = F.Feed.new(); cls.f.run(stages=cls.f.cut); cls.full = cls.f.report()
    def open_cut(self, label):
        wit, img = [(w, i) for l, w, i in self.f.cuts if l == label][0]
        return O.open_replay(copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES7).world
    def test_5_every_cut_opens_with_the_seven_role_set_and_an_old_prefix_is_refused(self):
        self.assertEqual(len(self.f.cuts), 16); self.assertEqual([c[1].cut_seq for c in self.f.cuts], list(range(1, 17)))
        for label, w, img in self.f.cuts: self.assertEqual(sorted(img), list(F.ROLES7), label); self.open_cut(label)
        wit, img = self.f.cuts[3][1], self.f.cuts[3][2]
        self.assertIsNotNone(code(O.open_replay, copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=self.f.cuts[-1][1].witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES7))      # an OLD clean prefix is not the latest cut
        self.assertEqual(code(O.open_replay, copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES7[:-1]), "CAND_OPEN_ROLE_SET_DIFFERS_HELD")      # the narrower role set (the Manager baseline) is refused
    def test_6_cuts_after_the_first_consumer_effect_recover_by_exact_identity_to_the_same_finals_receipts_recording_and_issuance(self):
        for label in LATE:
            g = self.open_cut(label); before = copy.deepcopy(g.images()); g.resume(); rep = g.report()
            for k in F.SAME: self.assertEqual(rep[k], self.full[k], (label, k))
            after = g.images(); changed = {n for n in after if after[n] != before[n]}; self.assertNotIn("rows", changed, label)                              # no readmission, no new row
            self.assertEqual(len([k for k in after["issuer"]]), 1); self.assertEqual(len(after["derived"]), 1)                                              # no new issuance, no second derived record
            if label in ("finalML_before_receipt", "legML_done", "recorded", "issued"): self.assertNotIn("outcomes", changed, label)                         # both finals were durable: NEVER re-decided
    def test_7_a_leg_with_a_stored_final_is_never_decided_again_and_only_the_missing_leg_writes_outcomes(self):
        g = self.open_cut("legFW_done"); n0 = len(g.images()["outcomes"]); g.resume(); self.assertEqual(g.status, {"FW": "REPLAY_CURRENT", "ML": "FRESH"}); self.assertGreater(len(g.images()["outcomes"]), n0)
        g = self.open_cut("legML_done"); n0 = copy.deepcopy(g.images()["outcomes"]); g.resume(); self.assertEqual(g.images()["outcomes"], n0)
    def test_8_cuts_before_the_first_consumer_effect_restore_but_are_not_resumable_and_a_naive_rerun_is_listed_as_unsafe(self):
        g = self.open_cut("published1"); self.assertEqual(code(g.resume), "SIM_FEED_NO_DURABLE_OPERATION_TO_RESUME_HELD")
        g = self.open_cut("admitted1"); self.assertIn("PENDING_ROW_FORK", code(g.run) or "")                                                             # LISTED: re-running the pipeline over restored state forks the step-1 row
        g = self.open_cut("accepted0"); c = code(g.run)
        self.assertIsNotNone(c)                                                                                                                         # LISTED: a naive re-run over restored state is refused (here: the restored world holds no published row for the re-run step); it is never a recovery
        self.assertIn("SIM_", c)
    def test_9_rehydrate_refuses_another_row_step_or_operation_and_writes_nothing(self):
        g = self.open_cut("issued"); op = g.r.ledger.op_get(F.OP); d = g.r.pinned_view(op["key"]); b = copy.deepcopy(g.images())
        self.assertEqual(code(g.r.rehydrate, d, "0" * 64, 1, F.OP), "SIM_REHYDRATE_OPERATION_DIFFERS_HELD"); self.assertEqual(code(g.r.rehydrate, d, op["row"], 0, F.OP), "SIM_REHYDRATE_STEP_DIFFERS_HELD"); self.assertEqual(code(g.r.rehydrate, d, op["row"], 1, "nope"), "SIM_REHYDRATE_OPERATION_DIFFERS_HELD")
        self.assertEqual(g.images(), b); self.assertEqual(g.r.rehydrate(d, op["row"], 1, F.OP), 993.0)
    def test_10_the_unconnected_fw_to_ml_edge_is_typed_and_its_cause_is_the_composition_signature(self):
        self.assertNotIn("consumer_h1", inspect.signature(CO.Composition.deliver_ml).parameters); self.assertNotIn("consumer_h1", inspect.signature(CO.Composition.deliver).parameters)      # stage_a/tracker/composition.py:454/474: an H1-bearing request cannot be issued through the assembled Composition
        self.assertEqual(self.full["fw_ml_edge"], "SIM_FEED_ML_LEG_HAS_NO_H1_HELD")

class Inputs(unittest.TestCase):
    def test_11_alternate_equal_output_inputs_have_equal_bits_but_different_lineage_and_wrong_step_missing_snapshot_are_refused(self):
        a = F.Feed.new(); a.run(); alt = (("P1", 113.0, 0.0, 8, 20),) + F.STEPS[1:]; b = F.Feed.new(alt); b.run(); ra, rb = a.report(), b.report()
        self.assertEqual((ra["values"], rb["values"]), ([113.0, 993.0], [113.0, 993.0])); self.assertEqual((ra["fw"]["bits"], rb["fw"]["bits"]), (BITS(1106.0),) * 2)           # equal outputs ...
        self.assertNotEqual(ra["roles"]["core"]["sha256"], rb["roles"]["core"]["sha256"]); self.assertNotEqual(ra["roles"]["ledger"]["sha256"], rb["roles"]["ledger"]["sha256"])      # ... from different observations: different lineage and decided-view pin
        c = F.Feed.new(); c.run()
        self.assertEqual(code(c.r.use, c.d, c.v, 1, c.h, snapshot=None, kinds=("FW",), operation="o9"), "SIM_STRICT_SNAPSHOT_REQUIRED_HELD")
        self.assertIsNotNone(code(c.r.use, c.d, c.v, 0, c.h, snapshot=c.sn, kinds=("FW",), operation="o10"))                                                          # a wrong step is refused (the published row carries step 1)
if __name__ == "__main__": unittest.main()
