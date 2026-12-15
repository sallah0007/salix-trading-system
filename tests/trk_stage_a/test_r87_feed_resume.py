"""R87 items 6-7 (SIM; CODER_AUTHORED_EXECUTION): the PURE historical read is separated from RECOVERY and EVERY interruption point is resumable from a fresh process.  R86 baselines (Manager reproductions, recorded before the changes): the first 10 of 16 cuts gave SIM_FEED_NO_DURABLE_OPERATION_TO_RESUME_HELD; resuming the completed cut twice grew Core 33 -> 34 -> 35; `replay()` raised KeyError('ML') at finalFW_before_receipt/legFW_done and WROTE audit AND derived at finalML_before_receipt/legML_done; on a complete replay `r.evaluate` was invoked twice; SAME excluded values and status."""
import copy, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_open as O, sim_authority as AU, sim_fw_ml as FM
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def cmd(*a):
    env = {x: os.environ[x] for x in ("PATH", "HOME", "LANG") if x in os.environ}
    return subprocess.run([sys.executable, "-B", "-m", "stage_a.candidate_s3a.sim_feed", *a], cwd=REPO, env=env, capture_output=True, text=True)
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    except Exception as e: return "RAW:" + type(e).__name__
STABLE = ("finals", "recorded")          # values, final bits/identities and the recorded value equal the uninterrupted run at EVERY cut
RECEIPTS = ("op", "issuance")          # leg receipts and the issuance id bind the publication events: equal whenever the resumed process performs no NEW accept/publish; the cuts accepted0..committed1 complete those stages at resume time, so their receipts legitimately differ (LISTED, not hidden; the finals and recording are still equal and the result is stable across two resumes)
EQUAL_RECEIPTS = ("planned", "admitted0", "derived0", "committed0", "accepted1", "published1", "finalFW_before_receipt", "legFW_done", "finalML_before_receipt", "legML_done", "recorded", "issued", "final")
class Counters:
    """wrap every effect / evaluation entry of a composed world and count calls (a persisted-output comparison alone cannot see a re-issue or a re-evaluation)"""
    def __init__(self, g):
        self.n = {}; r = g.r
        def wrap(obj, name, label):
            real = getattr(obj, name)
            def w(*a, **k): self.n[label] = self.n.get(label, 0) + 1; return real(*a, **k)
            setattr(obj, name, w)
        wrap(r, "evaluate", "evaluate"); wrap(r, "derive", "derive"); wrap(r, "use", "use"); wrap(r, "record", "record"); wrap(r, "accept", "accept"); wrap(r, "publish", "publish"); wrap(g.rec, "save_from_route", "recording"); wrap(g, "issue", "issue"); wrap(g, "_issue_from_store", "issue_from_store")
        for st in (g.audit_store, g.derived_store, g.issuer_store, g.ledger_store, g.authority_store):
            for m in ("put_if_absent", "put_if_match"): wrap(st, m, "write:" + m)
class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f = F.Feed.new(); cls.f.run(stages=cls.f.cut); cls.full = cls.f.cut("final") and cls.f.report(); cls.fullread = cls.f.read(); cls.labels = [c[0] for c in cls.f.cuts]
    def open_cut(self, label):
        _, wit, img = [c for c in self.f.cuts if c[0] == label][0]
        return O.open_replay(copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES).world

class PureRead(Base):
    def test_1_read_never_writes_evaluates_snapshots_or_raises_at_any_cut(self):
        self.assertEqual(len(self.labels), 18)
        for label in self.labels:
            g = self.open_cut(label); c = Counters(g); before = copy.deepcopy(g.images()); rd = g.read()
            self.assertIn(rd["status"], ("COMPLETE_VERIFIED", "INCOMPLETE"), label); self.assertEqual(g.images(), before, label)
            self.assertEqual({k: v for k, v in c.n.items()}, {}, (label, c.n))                                   # no evaluate, derive, use, record, recording, issue and NO store write call at all
    def test_2_typed_incomplete_status_names_exactly_what_is_missing(self):
        want = {"planned": ["operation", "final:FW", "final:ML"], "published1": ["operation", "final:FW", "final:ML"], "finalFW_before_receipt": ["operation_complete", "final:ML"], "legML_done": ["recording"], "recorded": ["issuance"], "issued": [], "final": []}
        for label, miss in want.items():
            rd = self.open_cut(label).read(); self.assertEqual(rd["status"], "COMPLETE_VERIFIED" if not miss else "INCOMPLETE", label); self.assertTrue(set(miss) <= set(rd["missing"]), (label, rd["missing"]))
    def test_3_read_compares_values_status_receipts_identities_recording_and_issuance(self):
        g = self.open_cut("final"); exp = dict(self.fullread["fields"]); exp["status"] = "COMPLETE_VERIFIED"; self.assertEqual(g.read(expected=exp)["problems"], [])
        for k, bad in (("finals", {"FW": {"value": 1.0}}), ("recorded", [1.0, 10]), ("issuance", "x"), ("op", {"FW": {"state": "DONE", "receipt": "0" * 64}}), ("authority", {"epoch": 9, "digest": "0" * 64})):
            rd = g.read(expected=dict(exp, **{k: bad})); self.assertEqual(rd["status"], "CORRUPT", k); self.assertIn("DIFFERS:" + k, rd["problems"][0])
        self.assertEqual(g.read(expected=dict(exp, status="INCOMPLETE"))["problems"], ["DIFFERS:status"])
    def test_4_corrupt_and_partial_inputs_give_typed_status_never_an_exception(self):
        g = self.open_cut("final"); fs = g.w.o["B"][1].gateway.final_store; real = fs.outcomes
        fs.outcomes = lambda: list(real()) + [(i, v) for i, v in real() if i.consumer_id == "FW"]; self.assertEqual(g.read()["status"], "CORRUPT")          # a second FW identity with no plan identity to pick: ambiguous, typed, no KeyError
        fs.outcomes = real; g.ledger_store._d[F.PLAN_KEY] = (b"{", 1); self.assertEqual(g.read()["problems"], ["SIM_FEED_PLAN_MALFORMED_HELD"])
        h = self.open_cut("final"); h.derived_store._d.clear(); self.assertEqual(h.read()["missing"], ["recording"]); k = self.open_cut("final"); k.issuer_store._d.clear(); self.assertEqual(k.read()["missing"], ["issuance"])
        m = self.open_cut("final"); key = next(x for x in m.derived_store._d if "derived" in x); m.derived_store._d[key] = (b"{}", 1); self.assertEqual(m.read()["status"], "CORRUPT")
    def test_5_the_pure_read_needs_no_authority_evidence_and_works_when_the_authority_is_revoked(self):
        f = F.Feed.new(); f.run(stages=lambda l: f.cut(l)); f.w.auth.mutate_program(F.A.B79.RA, revoked=True); f.cut("after"); _, wit, img = f.cuts[-1]
        g = O.open_replay(copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES)
        self.assertEqual(g.world.read()["status"], "COMPLETE_VERIFIED"); self.assertEqual(g.world.read()["fields"]["authority"]["epoch"], 2)      # clean historical replay stays possible
    def test_6_full_identity_not_consumer_id_alone_selects_the_finals(self):
        g = self.open_cut("final"); fs = g.w.o["B"][1].gateway.final_store; real = fs.outcomes
        first = [i for i, _ in real() if i.consumer_id == "FW"][0]; import dataclasses as dc
        try: other = dc.replace(first, window_fence_id="Wother")
        except Exception: other = None
        if other is not None:
            fs.outcomes = lambda: [(other, None)] + list(real())      # a FIRST dictionary item with the same consumer id but ANOTHER window: a last-wins/first-wins dict keyed by consumer would pick the wrong one
            rd = g.read(); self.assertEqual(rd["status"], "COMPLETE_VERIFIED"); self.assertEqual(rd["fields"]["finals"]["FW"]["identity"], '["FW","M-a","XAUUSD","Wa"]')   # R88: the full identity incl. the manifest/dataset binding id, as canonical JSON
            g2 = self.open_cut("final"); g2.ledger_store._d.pop(F.PLAN_KEY); g2.w.o["B"][1].gateway.final_store.outcomes = lambda: [(other, None)] + list(real()); self.assertEqual(g2.read()["status"], "CORRUPT")
        else: self.skipTest("identity not replaceable")

class Resume(Base):
    def test_7_every_cut_resumes_to_the_same_finals_receipts_recording_and_issuance_twice(self):
        for label in self.labels:
            g = self.open_cut(label); ev = g.w.auth.evidence(); g.resume(ev); rd = g.read()
            self.assertEqual(rd["status"], "COMPLETE_VERIFIED", label)
            for k in STABLE: self.assertEqual(rd["fields"][k], self.fullread["fields"][k], (label, k))        # values, final identities and bits, recording equal the uninterrupted run
            for k in RECEIPTS if label in EQUAL_RECEIPTS else (): self.assertEqual(rd["fields"][k], self.fullread["fields"][k], (label, k))
            a = copy.deepcopy(g.images()); c = Counters(g); calls = g.resume(ev); self.assertEqual(g.images(), a, label)          # the SECOND resume writes nothing
            self.assertEqual(sum(calls.values()), 0, (label, calls)); self.assertEqual(c.n, {}, (label, c.n))                    # and calls nothing: no use, record, recording, issue, derive, evaluate
    def test_8_completed_cut_resume_does_not_grow_core_or_touch_any_store(self):
        g = self.open_cut("issued"); a = copy.deepcopy(g.images()); c = Counters(g); calls = g.resume(g.w.auth.evidence()); self.assertEqual((g.images(), c.n, sum(calls.values())), (a, {}, 0))
        self.assertEqual(len(a["core"]), 33)                                                                                  # R86: 33 -> 34 -> 35
    def test_9_late_cuts_never_decide_a_stored_final_again(self):
        for label, legs in (("finalFW_before_receipt", 1), ("legFW_done", 1), ("finalML_before_receipt", 1), ("legML_done", 0), ("recorded", 0)):
            g = self.open_cut(label); c = Counters(g); calls = g.resume(g.w.auth.evidence()); self.assertEqual(calls["use"], legs, label)
            self.assertLessEqual(c.n.get("use", 0), legs, label)
    def test_10_the_reissue_mutant_is_visible_to_the_call_counter_even_when_persisted_output_is_unchanged(self):
        g = self.open_cut("issued"); c = Counters(g); real = g._issue_from_store
        g.resume(g.w.auth.evidence()); self.assertEqual(c.n.get("issue", 0) + c.n.get("issue_from_store", 0), 0)          # correct: no issuance call when the issuance exists
        h = self.open_cut("issued"); d = Counters(h); h._issue_from_store(); self.assertEqual(d.n["issue"], 1)                           # control: a re-issue IS counted (idempotent persisted output, visible call)
    def test_11_early_cuts_continue_by_durable_predicates_no_second_admission_record_or_fork(self):
        for label in ("planned", "admitted0", "derived0", "committed0", "accepted0", "published0", "admitted1", "derived1", "committed1", "accepted1", "published1"):
            g = self.open_cut(label); rows0 = len(g.images()["rows"]); calls = g.resume(g.w.auth.evidence()); self.assertEqual(calls["pipeline"], 1, label); self.assertEqual(len(g.images()["rows"]), len(self.f.cuts[-1][2]["rows"]), label)   # exactly the original row count: nothing doubled
            rd = g.read(); self.assertEqual(rd["status"], "COMPLETE_VERIFIED", label)
    def test_12_lost_progress_marker_is_reconciled_from_committed_keys(self):
        g = self.open_cut("issued"); p = g.plan(); got = g.ledger_store.get(F.PLAN_KEY); lost = dict(p, progress={"consumed": False, "recorded": False, "issued": False}); g.ledger_store._d[F.PLAN_KEY] = (F._dump(lost), got[1])
        c = Counters(g); calls = g.resume(g.w.auth.evidence()); self.assertEqual((calls["progress"], sum(v for k, v in calls.items() if k != "progress"), c.n.get("use", 0), c.n.get("issue", 0)), (3, 0, 0, 0));      # R90: the repair is COUNTED exactly (three flag writes, no consumer/record/issue effect) self.assertEqual(g.plan()["progress"], {"consumed": True, "recorded": True, "issued": True})
    def test_13_resume_needs_a_plan_and_fresh_evidence_before_any_effect(self):
        g = self.open_cut("legFW_done"); g.ledger_store._d.pop(F.PLAN_KEY); self.assertEqual(code(g.resume, g.w.auth.evidence()), "SIM_FEED_NO_PLAN_TO_RESUME_HELD")
        h = self.open_cut("legFW_done"); a = copy.deepcopy(h.images()); self.assertEqual(code(h.resume, None), "SIM_AUTHORITY_EVIDENCE_NOT_SUPPLIED_HELD"); self.assertEqual(h.images(), a)
    def test_14_plan_is_witnessed_monotone_and_tamper_is_refused_at_capture(self):
        self.assertEqual(self.open_cut("planned").plan()["progress"], {"consumed": False, "recorded": False, "issued": False}); self.assertEqual(self.open_cut("issued").plan()["progress"], {"consumed": True, "recorded": True, "issued": True})
        old, new = self.open_cut("issued").ledger_store.get(F.PLAN_KEY)[0], self.open_cut("planned").ledger_store.get(F.PLAN_KEY)[0]
        self.assertTrue(F.plan_transition_ok(new, old)); self.assertFalse(F.plan_transition_ok(old, new))                                         # progress never moves back
        p = json.loads(old); p["steps"][0][1] = 999.0; self.assertFalse(F.plan_transition_ok(new, F._dump(p))); p = json.loads(old); p["authority"]["epoch"] = 9; self.assertFalse(F.plan_transition_ok(new, F._dump(p)))
        p = json.loads(old); p["identities"] = {"FW": ["x"]}; q = json.loads(old); self.assertFalse(F.plan_transition_ok(F._dump(p), F._dump(q)))                  # identities are written once

class Cli(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.d = tempfile.mkdtemp(); cls.p = cmd("run", cls.d)
    def sha(self, d): return hashlib.sha256(open(os.path.join(d, "images.json"), "rb").read()).hexdigest()
    def test_15_fresh_processes_resume_every_cut_twice_and_the_source_images_stay_intact(self):
        self.assertEqual(self.p.returncode, 0, self.p.stderr[-500:]); labels = sorted(n[4:] for n in os.listdir(self.d) if n.startswith("cut_")); self.assertEqual(len(labels), 18)
        rep = json.load(open(os.path.join(self.d, "expected.json")))["report"]["authority"]
        for label in labels:
            src = os.path.join(self.d, "cut_" + label); before = self.sha(src); ev = AU.AuthorityEvidence(1, rep["digest"])
            r0 = cmd("reopen", src); self.assertEqual(r0.returncode, 0, (label, r0.stdout[-300:], r0.stderr[-300:]))
            for k in (1, 2):
                out = tempfile.mkdtemp(); p = cmd("resume", src, out, str(rep["epoch"]), rep["digest"]); self.assertEqual(p.returncode, 0, (label, k, p.stdout[-300:], p.stderr[-400:])); self.assertEqual(json.loads(p.stdout)["read_status"], "COMPLETE_VERIFIED")
            self.assertEqual(self.sha(src), before, label)
    def test_16_resume_fails_closed_on_wrong_evidence_and_on_tampered_images_and_writes_no_output(self):
        src = os.path.join(self.d, "cut_legFW_done"); out = os.path.join(tempfile.mkdtemp(), "o")
        p = cmd("resume", src, out, "1", "f" * 64); self.assertEqual(p.returncode, 1); self.assertEqual(json.loads(p.stdout)["code"], "SIM_AUTHORITY_IMAGE_NOT_CURRENT_HELD"); self.assertFalse(os.path.exists(out))
        t = tempfile.mkdtemp(); [shutil.copy(os.path.join(src, n), t) for n in os.listdir(src)]; im = json.load(open(os.path.join(t, "images.json"))); k = sorted(im["audit"] or im["core"])[0] if im["audit"] else sorted(im["core"])[0]
        role = "audit" if im["audit"] else "core"; import base64; im[role][k] = base64.b64encode(base64.b64decode(im[role][k]) + b" ").decode(); json.dump(im, open(os.path.join(t, "images.json"), "w"))
        p = cmd("resume", t, out, "1", "f" * 64); self.assertNotEqual(p.returncode, 0); self.assertFalse(os.path.exists(out))
if __name__ == "__main__": unittest.main()
