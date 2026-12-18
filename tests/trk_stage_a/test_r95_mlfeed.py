"""R95 CHECKPOINT B (SIM; CODER_AUTHORED_EXECUTION; SYNTHETICALLY_INTEGRATED / OPERATIONALLY_UNQUALIFIED; `qualified` stays False). The separate opt-in ML-ONLY Feed `sim_ml_feed.MlFeed`: own namespace/roles/plan key/version/seals/config; FW issuance N/A; the REAL `MLConsumerPath.consume` (via `sim_ml_standalone`) over THIS world's Gateway; a bound durable receipt in its own role; cold open never re-seeds authority. Every input is SYNTHETIC; no stub or fabricated receipt is counted as a connection."""
import copy, json, os, subprocess, sys, textwrap, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_ml_feed as M, sim_feed as F, sim_open as O, sim_ancestry as AN
from .test_r93_standalone import anc, FEAT_HEX
from .test_r89_shared_authority import RA
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
class Stop(Exception): pass
def done(cfg=None, steps=F.STEPS):
    f = M.MlFeed.new(steps, cfg); f.run(ancestry=anc()); return f
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def opened(img): return M.MlFeed.compose(copy.deepcopy(img))
def cuts():
    """images captured at EVERY durable boundary of one complete run (state AFTER the boundary's write)"""
    f = M.MlFeed.new(); got = {}
    f.run(ancestry=anc(), stages=lambda l: got.__setitem__(l, copy.deepcopy(f.images()))); return f, got
class Complete(unittest.TestCase):
    def test_1_a_complete_run_is_verified_with_only_ml_and_a_bound_durable_receipt(self):
        f = done(); rd = f.read(); self.assertEqual((rd["status"], rd["missing"], rd["problems"]), ("COMPLETE_VERIFIED", [], []))
        self.assertEqual(sorted(f.images()), sorted(M.ROLES)); self.assertEqual(list(rd["fields"]["finals"]), ["ML"]); self.assertEqual(list(rd["fields"]["op"]), ["ML"]); self.assertEqual(rd["fields"]["receipt"], "VERIFIED"); self.assertIs(rd["fields"]["qualified"], False)
        self.assertEqual(len(f.images()["mlreceipt"]), 1); rep = f.report(); self.assertEqual((rep["fw"], rep["issuance"], rep["qualified"]), ("NOT_APPLICABLE", "NOT_APPLICABLE", False)); self.assertEqual(rep["values"], [113.0, 993.0])
        pl = f.plan(); self.assertEqual((pl["version"], f.plan_key), ("mlfeed-1", "sim-mlfeed/plan/o-ml")); self.assertEqual(set(pl["seals"]), set(M.FLAGS)); self.assertEqual({k: set(v) for k, v in pl["seals"].items()}, M.SEAL_KEYS)
    def test_2_the_cold_open_rebuilds_over_copies_reads_verified_and_resume_is_a_zero_write_replay(self):
        f = done(); im = copy.deepcopy(f.images()); g = opened(im); b = copy.deepcopy(g.images()); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(g.images(), b)
        c = g.resume(g.w.auth.evidence(), ancestry=anc()); self.assertEqual((c["use"], c["record"], c["receive"], c["progress"], c["pipeline"]), (0, 0, 0, 0, 0)); self.assertEqual(g.images(), b)
        self.assertEqual(g.images()["authority"], im["authority"]); self.assertEqual(g.report()["status"], "COMPLETE_VERIFIED")      # the authority role is the image's own: never re-seeded
    def test_3_the_ml_only_plan_is_independent_of_the_fw_plan_and_every_fw_key_is_held(self):
        for k, v in (("fw_ml", "ML_STANDALONE"), ("ret", "x"), ("issued", ["a", "b"]), ("learned", None)): self.assertEqual(code(M.MlFeed, config={k: v}), "SIM_MLFEED_FW_CONFIG_KEY_NOT_APPLICABLE_HELD", k)
        self.assertEqual(code(M.MlFeed, config={"zzz": 1}), "SIM_MLFEED_CONFIG_MALFORMED_HELD"); self.assertEqual(code(M.MlFeed, config={"save": [10]}), "SIM_MLFEED_CONFIG_MALFORMED_HELD")
        self.assertNotEqual(M.NS, F.NS); self.assertNotIn("issuer", M.ROLES); self.assertNotEqual(set(M.ROLES), set(F.ROLES)); self.assertEqual(F.ROLES, ("audit", "authority", "core", "derived", "issuer", "ledger", "outcomes", "rows"))
    def test_4_a_foreign_world_identity_ancestry_is_held_before_any_write(self):
        g = AN.Graph("OTHER", {"OTHER": ("FEATURE", "1")}, [], declared="ML_STANDALONE", versions={"OTHER": "1"}, issuances=[], model_generation=None); f = M.MlFeed.new(); b = copy.deepcopy(f.images())
        self.assertEqual(code(f.run, ancestry=(g, AN.Pin.of(g))), "SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD"); self.assertEqual(f.images(), b); self.assertEqual(code(f.run, ancestry=None), "SIM_MLFEED_ANCESTRY_REQUIRED_HELD"); self.assertEqual(f.images(), b)
        saved = M.MlFeed._pre_check; M.MlFeed._pre_check = lambda self, a: M._graph_digests(a)      # R96 (dated 2026-12-16): the control returns the REAL digests so the new plan-before-effect check does not mask the consumer path's own binding. REMOVAL control: without the up-front binding the run writes the plan, the recording and the Gateway final BEFORE the consumer path finally holds
        try: f2 = M.MlFeed.new(); c = code(f2.run, ancestry=(g, AN.Pin.of(g))); w = sum(len(v) for v in f2.images().values())
        finally: M.MlFeed._pre_check = saved
        self.assertEqual(c, "SIM_MLSA_ANCESTRY_SUBJECT_NOT_THIS_ROW_HELD"); self.assertGreater(w, sum(len(v) for v in b.values()) + 5); self.assertEqual(f2.images()["mlreceipt"], {})
class Isolation(unittest.TestCase):
    def test_5_the_whole_feed_runs_and_reopens_in_a_cold_interpreter_with_stage_a_fw_blocked(self):
        lines = ["import sys, importlib.abc, copy",
                 "class B(importlib.abc.MetaPathFinder):",
                 "    def find_spec(self, name, path=None, target=None):",
                 "        if name == 'stage_a.fw' or name.startswith('stage_a.fw.'): raise ImportError('BLOCKED ' + name)",
                 "sys.meta_path.insert(0, B()); sys.path[:0] = [%r]" % ROOT,
                 "from stage_a.candidate_s3a import sim_ml_feed as M, sim_ancestry as AN",
                 "FH = %r" % FEAT_HEX,
                 "g = AN.Graph(FH, {FH: ('FEATURE', '1'), 'GEN': ('GENERATION', 'GEN-STANDALONE-SYN'), 'MODEL': ('MODEL', 'm1'), 'DS': ('DATASET', 'D-a')}, [('GEN', FH, 'LEARNED_DERIVED_MODEL_EDGE', True), ('MODEL', 'GEN', 'MODEL_GENERATION_INPUT_EDGE', True), ('DS', 'MODEL', 'DATASET_SOURCE_EDGE', True)], declared='ML_STANDALONE', issuances=[('MODEL', 'GEN')], versions={FH: '1', 'GEN': 'GEN-STANDALONE-SYN', 'MODEL': 'm1'}, model_generation=('MODEL', 'GEN'))",
                 "a = (g, AN.Pin.of(g)); f = M.MlFeed.new(); f.run(ancestry=a); h = M.MlFeed.compose(copy.deepcopy(f.images()))",
                 "print('COLD', f.read()['status'], h.read()['status'], any(m == 'stage_a.fw' or m.startswith('stage_a.fw.') for m in sys.modules))"]
        p = subprocess.run([sys.executable, "-B", "-I", "-c", "\n".join(lines)], capture_output=True, text=True, cwd=ROOT, timeout=240); self.assertEqual(p.returncode, 0, p.stderr[-800:]); self.assertEqual(p.stdout.strip(), "COLD COMPLETE_VERIFIED COMPLETE_VERIFIED False")
class Boundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.f, cls.got = cuts()
    def test_6_every_boundary_cut_is_not_verified_and_resume_completes_it_once_then_replays_with_zero_writes(self):
        self.assertTrue({"planned", "published1", "recorded", "finalML_before_receipt", "legML_done", "consumed", "received"} <= set(self.got), sorted(self.got)); seen = []
        for label, im in self.got.items():
            g = opened(im); rd = g.read()
            if label == "received": self.assertEqual(rd["status"], "COMPLETE_VERIFIED", label); continue
            self.assertIn(rd["status"], ("INCOMPLETE", "INCONSISTENT"), (label, rd["status"])); self.assertNotEqual(rd["status"], "COMPLETE_VERIFIED", label)
            b = copy.deepcopy(g.images()); g.read(); self.assertEqual(g.images(), b, label)      # the pure read writes nothing
            c = g.resume(g.w.auth.evidence(), ancestry=anc()); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", (label, g.read()["problems"], g.read()["missing"])); b2 = copy.deepcopy(g.images())
            c2 = g.resume(g.w.auth.evidence(), ancestry=anc()); self.assertEqual(g.images(), b2, label); self.assertEqual((c2["use"], c2["record"], c2["receive"], c2["progress"]), (0, 0, 0, 0), label); seen.append((label, c["record"], c["use"], c["receive"]))
        self.assertTrue(any(s[1] for s in seen) and any(s[2] for s in seen) and any(s[3] for s in seen), seen)      # each effect is genuinely completed from some cut
    def test_7_a_lost_ack_after_each_durable_effect_before_its_progress_flag_completes_without_repeating_the_effect(self):
        for flag, key in (("recorded", "record"), ("consumed", "use"), ("received", "receive")):
            f = M.MlFeed.new(); orig = f._progress
            def boom(fl, *a, _o=orig, _f=flag, **k):
                if fl == _f: raise Stop()
                return _o(fl, *a, **k)
            f._progress = boom
            try: f.run(ancestry=anc())
            except Stop: pass
            g = opened(f.images()); rd = g.read(); self.assertIn("progress:" + flag, rd["missing"], flag); self.assertNotEqual(rd["status"], "COMPLETE_VERIFIED")
            c = g.resume(g.w.auth.evidence(), ancestry=anc()); self.assertEqual(c[key], 0, (flag, c)); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", flag)
    def test_8_resume_with_a_different_same_world_ancestry_or_none_is_held_and_writes_nothing(self):
        im = self.got["recorded"]; g = opened(im); b = copy.deepcopy(g.images()); other, _ = anc(); other = copy.deepcopy(other); other.nodes["EXTRA"] = ("MODEL", "m9"); alt = (other, AN.Pin.of(other))      # R96 (dated 2026-12-16): the "different" graph must be world-VALID; an extra DATASET is now a wrong branch held by the world binding (test_r96_ancestry)
        self.assertEqual(code(g.resume, g.w.auth.evidence(), ancestry=alt), "SIM_MLFEED_ANCESTRY_NOT_THE_PLANNED_ONE_HELD"); self.assertEqual(code(g.resume, g.w.auth.evidence(), ancestry=None), "SIM_MLFEED_ANCESTRY_REQUIRED_HELD"); self.assertEqual(g.images(), b)
    def test_9_stale_or_absent_authority_evidence_is_held_before_any_effect(self):
        g = opened(self.got["recorded"]); b = copy.deepcopy(g.images()); ev0 = g.w.auth.evidence(); g.w.auth.mutate_program(RA, revoked=True); g.w.auth.mutate_program(RA, revoked=False); b = copy.deepcopy(g.images())
        self.assertIsNotNone(code(g.resume, ev0, ancestry=anc())); self.assertEqual(g.images(), b)
    def test_10_revoked_rights_hold_incomplete_with_no_commit_and_a_separately_revalidated_restore_finishes_once(self):
        for label in ("recorded", "consumed"):
            g = opened(self.got[label]); g.w.auth.mutate_program(RA, revoked=True); b = copy.deepcopy(g.images())
            self.assertIsNotNone(code(g.resume, g.w.auth.evidence(), ancestry=anc()), label); self.assertEqual(g.images(), b, label); rd = g.read(); self.assertEqual(rd["status"], "INCOMPLETE", label); self.assertNotEqual(rd["status"], "COMPLETE_VERIFIED")      # historical read still works and is not complete
            g.w.auth.mutate_program(RA, revoked=False); c = g.resume(g.w.auth.evidence(), ancestry=anc()); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", label); b2 = copy.deepcopy(g.images()); g.resume(g.w.auth.evidence(), ancestry=anc()); self.assertEqual(g.images(), b2)
class Opening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = M.MlFeed.new(); cls.f.run(ancestry=anc(), stages=lambda l: cls.f.cut(l)); cls.im = copy.deepcopy(cls.f.images()); cls.wit = cls.f.cuts[-1][1]
    def open(self, img, wit=None, **k):
        wit = wit or self.wit; kw = dict(trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=M.NS, compose=M.MlFeed.compose, readers_of=lambda x: x.readers(), expected_roles=M.ROLES); kw.update(k); return O.open_replay(copy.deepcopy(img), wit, **kw)
    def test_11_the_witnessed_open_succeeds_and_each_wrong_namespace_role_version_or_stale_witness_is_refused(self):
        w = self.open(self.im).world; self.assertEqual(w.read()["status"], "COMPLETE_VERIFIED")
        self.assertIsNotNone(code(self.open, self.im, expect_namespace=F.NS)); self.assertIsNotNone(code(self.open, self.im, expected_roles=F.ROLES)); self.assertIsNotNone(code(self.open, self.im, expected_roles=M.ROLES[:-1]))
        extra = copy.deepcopy(self.im); extra["issuer"] = {}; self.assertIsNotNone(code(self.open, extra)); miss = {k: v for k, v in self.im.items() if k != "mlreceipt"}; self.assertIsNotNone(code(self.open, miss))
        old = self.f.cuts[-2][1]; self.assertIsNotNone(code(self.open, self.im, wit=None, latest_hash=old.witness_hash)); self.assertIsNotNone(code(self.open, self.f.cuts[-2][2], wit=old, latest_hash=self.wit.witness_hash))      # rollback: an older clean prefix is not the latest
    def test_12_a_wrong_plan_version_a_foreign_fw_plan_or_a_receipt_edit_is_never_complete(self):
        pk = self.f.plan_key
        v = copy.deepcopy(self.im); p = json.loads(v["ledger"][pk]); p["version"] = 1; v["ledger"][pk] = F._dump(p); self.assertEqual(opened(v).read()["status"], "CORRUPT")      # a plan whose version is the FW plan's `1` is malformed here
        fw = copy.deepcopy(self.im); fw["ledger"]["sim-feed/plan/o"] = F._dump({"x": 1}); self.assertEqual(code(opened, fw), "SIM_MLFEED_FOREIGN_FW_PLAN_HELD")
        self.assertEqual(code(F.Feed.compose, self.im), "SIM_FEED_ROLE_SET_DIFFERS_HELD")      # R96 (dated 2026-12-16, edited OPENLY): R95 recorded an untyped KeyError("issuer") here as pre-existing behaviour; the FW+ML Feed now rejects a wrong role set with a TYPED hold, symmetric with the ML-only Feed (test_r96_recovery)
        r = copy.deepcopy(self.im); k = next(iter(r["mlreceipt"])); rec = json.loads(r["mlreceipt"][k]); rec["request"]["row_id"] = "row-z"; r["mlreceipt"][k] = F._dump(rec); self.assertNotEqual(opened(r).read()["status"], "COMPLETE_VERIFIED")
        e = copy.deepcopy(self.im); k = next(iter(e["mlreceipt"])); del e["mlreceipt"][k]; self.assertNotEqual(opened(e).read()["status"], "COMPLETE_VERIFIED"); x = copy.deepcopy(self.im); x["mlreceipt"]["sim-mlsa/effect/zz"] = b"{}"; self.assertNotEqual(opened(x).read()["status"], "COMPLETE_VERIFIED")
class Binding(unittest.TestCase):
    def test_14_an_edited_seal_or_planned_ancestry_digest_makes_the_complete_history_inconsistent(self):
        f = done(); pk = f.plan_key
        for stage, comp in (("recorded", "derived"), ("consumed", "finals"), ("received", "receipt")):
            im = copy.deepcopy(f.images()); p = json.loads(im["ledger"][pk]); p["seals"][stage][comp] = "0" * 64; im["ledger"][pk] = F._dump(p); rd = opened(im).read()
            self.assertEqual(rd["status"], "INCONSISTENT", stage); self.assertTrue(any("BINDING_DIFFERS:%s:%s" % (stage, comp) in x for x in rd["problems"]), (stage, rd["problems"]))
        im = copy.deepcopy(f.images()); p = json.loads(im["ledger"][pk]); p["ancestry"]["graph"] = "0" * 64; im["ledger"][pk] = F._dump(p); rd = opened(im).read()
        self.assertEqual(rd["status"], "INCONSISTENT"); self.assertTrue(any("RECEIPT_ANCESTRY_NOT_THE_PLANNED_ONE" in x for x in rd["problems"]), rd["problems"])
        im = copy.deepcopy(f.images()); p = json.loads(im["ledger"][pk]); p["seals"]["received"] = {}; im["ledger"][pk] = F._dump(p); self.assertTrue(any("SEAL_INCOMPLETE:received" in x for x in opened(im).read()["problems"]))
class Concurrent(unittest.TestCase):
    def test_13_a_concurrent_augmented_feed_and_an_ml_only_feed_each_complete_with_their_own_receipts(self):
        res = {}
        def aug(): h = F.Feed.new(); h.run(); res["aug"] = (h.read()["status"], sorted(h.images()), h.images()["issuer"] != {})
        def mlo(): g = M.MlFeed.new(); g.run(ancestry=anc()); res["ml"] = (g.read()["status"], sorted(g.images()), len(g.images()["mlreceipt"]))
        ts = [threading.Thread(target=aug), threading.Thread(target=mlo)]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(res["aug"], ("COMPLETE_VERIFIED", sorted(F.ROLES), True)); self.assertEqual(res["ml"], ("COMPLETE_VERIFIED", sorted(M.ROLES), 1))
if __name__ == "__main__": unittest.main()
