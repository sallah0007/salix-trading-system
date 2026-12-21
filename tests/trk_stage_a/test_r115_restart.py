"""R115 item 10 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): restart / reopen at EVERY label of the V6 feed (FW and ML), with the expected acceptance provenance read by an INDEPENDENT raw-record oracle (`r115_independent_chain`), never from the delivered object, never hard-coded, and never from `RowPublication._derive` (which publish shares)."""
import json, os, subprocess, sys, tempfile, unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_assembly as SA, sim_attempt_time as ATM
from stage_a.tracker import row_publication as RPB
from stage_a.schema.objects import Ref
from tests.trk_stage_a import test_r112_recovery as R, r115_independent_chain as IC, test_r53_row_acceptance as W
from tests.trk_stage_a.r115_restart_child import records
from tests.trk_stage_a.test_r107_source import code
LABELS = ('admitted0', 'derived0', 'committed0', 'accepted0', 'published0', 'admitted1', 'derived1', 'committed1', 'accepted1', 'published1')
FENCE = 60

def present(w):
    out = {}
    for rec in records(w):
        if "absent" not in rec: out[rec["step"]] = rec
    return out

from stage_a.candidate_s3a import sim_attempt_time as ATM_R122      # R122: these PRESERVED tests assert the split source's mint evidence (env.mints); they select it explicitly (the default Env world now uses the atomic source)
class Restart(unittest.TestCase):
    def test_1_every_cut_at_every_label_completes_after_a_cold_reopen_with_one_record_per_row_and_a_preserved_original_acceptance(self):
        n = 0
        for k in ('fw', 'ml'):
            for lab in LABELS:
                with R.legacy_off():
                    env = R.Env(k, time_backend=ATM_R122.MemBackend())
                    with env.active():
                        f, sp, box = R.cut(k, env, lab); pre = present(f.w); cut_mints = list(env.mints); g = R.reopen(k, env, box, env.sp())
                        self.assertIsNone(code(R.resume, g, k), (k, lab)); self.assertEqual(g.read()['status'], 'COMPLETE_VERIFIED', (k, lab))
                        post = present(g.w); self.assertEqual(sorted(post), [0, 1], (k, lab, "both rows accepted exactly once (the oracle raises on 0 or >1 records)"))
                        for s, rec in pre.items(): self.assertEqual(post[s], rec, (k, lab, s, "an accepted row keeps its ORIGINAL record: time, epoch, hash"))
                        new = env.mints[len(cut_mints):]; self.assertEqual(len(set(env.mints)), len(env.mints), (k, lab, "no time minted twice")); self.assertTrue(all(20 < t < FENCE for t in env.mints), (k, lab))
                        self.assertEqual(sorted(r["time"] for r in post.values()), sorted(set(r["time"] for r in post.values())))
                        for s, rec in post.items():
                            self.assertIn(rec["time"], env.mints, (k, lab, s, "the recorded time is one the durable source actually minted"))
                            if s not in pre: self.assertIn(rec["time"], new, (k, lab, s, "a newly accepted row carries a time minted AFTER the cut, never a rewound one")); self.assertGreater(rec["time"], max(cut_mints or [20]), (k, lab))
                        if pre and len(post) > len(pre): self.assertGreater(min(r["epoch"] for s, r in post.items() if s not in pre), max(r["epoch"] for r in pre.values()), (k, lab, "the reopened writer holds a NEWER epoch; the old record keeps its historical one"))
                n += 1
        self.assertEqual(n, 20)
    def test_2_a_wrong_SHARED_derivation_cannot_pass_because_expected_and_delivered_would_agree(self):
        o = RPB.RowPublication._derive; seen = {}
        def wrong_time(self, *a, **k): sup, org = o(self, *a, **k); return replace(sup, available_asof=sup.available_asof + 1), org
        def wrong_transition(self, *a, **k):
            sup, org = o(self, *a, **k); r = sup.canonical_transition_ref; return replace(sup, canonical_transition_ref=Ref(r.ref_type, r.target_id, r.target_version, bytes(32))), org
        for name, wrong in (("time+1", wrong_time), ("transition-hash", wrong_transition)):
            for k in ('fw', 'ml'):
                with R.legacy_off():
                    env = R.Env(k, time_backend=ATM_R122.MemBackend())
                    with env.active():
                        f, sp, box = R.cut(k, env, 'committed1'); g = R.reopen(k, env, box, env.sp())
                        with patch.object(RPB.RowPublication, "_derive", wrong): c = code(R.resume, g, k)
                        self.assertIsNotNone(c, (name, k, "the resume must HOLD: the delivered row now disagrees with the independently read winning record")); self.assertNotEqual(g.read()['status'], 'COMPLETE_VERIFIED', (name, k))
                        self.assertIn("DIFFERS_FROM_EXPECTED", str(c), (name, k, c))
    def test_3_the_old_shared_oracle_WOULD_have_agreed_with_the_wrong_derivation(self):
        """the blind spot this round closes: `authoritative_inputs` and publish share `_derive`; under a wrong `_derive` both return the same wrong value, so an expectation read through it can never fail"""
        o = RPB.RowPublication._derive
        def wrong_time(self, *a, **k): sup, org = o(self, *a, **k); return replace(sup, available_asof=sup.available_asof + 7), org
        with R.legacy_off():
            env = R.Env('fw', time_backend=ATM_R122.MemBackend())
            with env.active():
                f, sp, box = R.cut('fw', env, 'accepted0'); w = f.w; fk, co = w.o['B'][0], w.o['B'][1]; rh = w.chain['B'][0][1].row_hash
                t, tref, _r, _n = IC.facts(w.a.rig.journals, w.rows, SA.T, rh); rp = RPB.RowPublication(co._path, w.a.rig.journals, w.rows, SA.T, w.a.rig.store); kw = dict(visible_at=t, published_projection_hash=b"\0" * 32, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=None)
                right = rp.authoritative_inputs(fk, rh, **kw)[0].available_asof; self.assertEqual(right, t, "unpatched: the shared path and the independent oracle agree")
                with patch.object(RPB.RowPublication, "_derive", wrong_time): shared = rp.authoritative_inputs(fk, rh, **kw)[0].available_asof
                self.assertEqual(shared, t + 7, "patched: the shared path returns the WRONG time"); self.assertEqual(IC.facts(w.a.rig.journals, w.rows, SA.T, rh)[0], t, "the independent oracle still returns the winning record's time")

class Oracle(unittest.TestCase):
    def setUp(self):
        s, self.js, self.rows, out, a = W.rig(); self.rh = out[0][1].row_hash; self.rec = W.acc(a, self.rh); self.ns = __import__("stage_a.tracker.row_acceptance", fromlist=["x"]).row_namespace(self.rows.load(self.rh))
    def stub(self, records):
        real = self.js.journal(self.ns); head = real.head()
        j = SimpleNamespace(head=lambda: head, read_from=lambda n: iter(records)); return SimpleNamespace(journal=lambda ns: j)
    def cr(self, records):
        try: IC.facts(self.stub(records), self.rows, W.T, self.rh); return None
        except Refusal as e: return e.code
        except Exception as e: return "CRASH:" + type(e).__name__
    def tamper(self, **ch):
        b = json.loads(self.rec.body_json); b.update(ch); return SimpleNamespace(seq=self.rec.seq, kind=self.rec.kind, body_json=json.dumps(b), record_hash=self.rec.record_hash)
    def test_1_the_untampered_record_is_read_back_exactly(self):
        t, ref, r, n = IC.facts(self.js, self.rows, W.T, self.rh); b = json.loads(self.rec.body_json); self.assertEqual((t, n, ref.target_hash.hex(), ref.target_id.hex()), (b["canonical_accepted_at"], 1, b["transition_hash"], self.rec.record_hash))
    def test_2_a_changed_time_with_the_stored_hash_unchanged_is_refused(self):
        b = json.loads(self.rec.body_json); t = b["canonical_accepted_at"] + 1
        self.assertEqual(self.cr([self.tamper(canonical_accepted_at=t, available_asof=t)]), "R115_ORACLE_STORED_TRANSITION_HASH_DISAGREES")
    def test_3_a_changed_transition_hash_is_refused(self):
        self.assertEqual(self.cr([self.tamper(transition_hash="00" * 32)]), "R115_ORACLE_STORED_TRANSITION_HASH_DISAGREES")
    def test_4_a_changed_epoch_or_evidence_ref_or_commit_point_is_refused(self):
        b = json.loads(self.rec.body_json)
        for ch in (dict(sifp_fencing_epoch=b["sifp_fencing_epoch"] + 1), dict(canonical_commit_point_id="00" * 16), dict(currentness_state_at_acceptance=[x for x in W.T.enums["CURRENTNESS_STATE"] if x != b["currentness_state_at_acceptance"]][0])):
            self.assertIn(self.cr([self.tamper(**ch)]), ("R115_ORACLE_STORED_TRANSITION_HASH_DISAGREES",) , ch)
    def test_5_zero_or_two_records_are_refused_not_guessed(self):
        self.assertEqual(self.cr([]), "R115_ORACLE_NOT_EXACTLY_ONE_ACCEPTED_RECORD:0"); self.assertEqual(self.cr([self.tamper(), self.tamper()]), "R115_ORACLE_NOT_EXACTLY_ONE_ACCEPTED_RECORD:2")

class Fresh(unittest.TestCase):
    def run_child(self, *a):
        p = subprocess.run([sys.executable, "-B", "-m", "tests.trk_stage_a.r115_restart_child", *a], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.getcwd()), timeout=300)
        self.assertEqual(p.returncode, 0, p.stderr[-600:]); return json.loads(p.stdout.strip().splitlines()[-1]) if p.stdout.strip() else {}
    def test_1_a_fresh_interpreter_over_the_same_durable_time_file_continues_the_clock_and_preserves_the_original_acceptance(self):
        for k in ('fw', 'ml'):
            for lab in ('accepted0', 'published0', 'admitted1', 'committed1'):
                d = tempfile.mkdtemp(); c = self.run_child("cut", k, lab, d); r = self.run_child("resume", k, lab, d); tag = (k, lab)
                self.assertIsNone(r["code"], tag); self.assertEqual(r["status"], "COMPLETE_VERIFIED", tag)
                pre = {x["step"]: x for x in c["records"] if "absent" not in x}; post = {x["step"]: x for x in r["records"]}; self.assertEqual(sorted(post), [0, 1], tag)
                for s, x in pre.items(): self.assertEqual(post[s], x, (tag, s))
                self.assertTrue(all(m > c["durable_last"] for m in r["mints"]), (tag, "a fresh process mints strictly AFTER the cut process's last durable value"))
                for s, x in post.items():
                    if s not in pre: self.assertIn(x["time"], r["mints"], (tag, s)); self.assertGreater(x["epoch"], max([y["epoch"] for y in pre.values()] or [0]), tag)
                self.assertEqual(r["durable_last"], max(c["mints"] + r["mints"]), tag)
