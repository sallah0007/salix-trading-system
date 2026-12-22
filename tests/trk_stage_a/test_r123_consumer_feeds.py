"""R123 S2 (L8; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no production approver appointed): the recipient evidence is produced by the ACTUAL feeds, not a test wrapper: the paired FW/ML `sim_feed.Feed` through the world's `deliver` port (Composition.deliver / deliver_ml, the Gateway final and the FW/ML Binding), and the SOLO `sim_ml_feed.MlFeed` through `sim_ml_standalone.consume` (its own durable record). The request is frozen before the run; a fresh process replays the credit."""
import json, os, pickle, subprocess, sys, tempfile, unittest
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_consumer_evidence as CE
from .test_r95_mlfeed import anc
from .test_r122_consumer_evidence import legit
from . import test_r122_consumer_evidence as CEV
from .test_r123_consumer_value import attempt, ROOT
VAL = 1106.0
def rec_for(name): return CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "recipient.db"), name, wires=lambda v: CEV.ident(CEV.WORLD[0]) if v == "H1_LAST" else None)
def child(rec, side, rq, value, bound):
    f = os.path.join(tempfile.mkdtemp(), "b.pickle"); pickle.dump(bound, open(f, "wb"))
    p = subprocess.run([sys.executable, "-B", "-m", "tests.trk_stage_a.r123_consumer_child", rec.path, rec.rid, side, rq, repr(value), f], cwd=ROOT, env=dict(os.environ, PYTHONPATH=ROOT), capture_output=True, text=True, timeout=300)
    return json.loads(p.stdout.strip().splitlines()[-1])
class Paired(unittest.TestCase):
    def test_1_the_paired_feed_produces_the_recipient_evidence_through_its_own_deliver_port(self):
        rec = rec_for("FEED-PAIRED"); f = F.Feed.new(); CEV.WORLD[0] = f.w; f.w.recipient = rec
        for kind, rq in (("FW", "fw-a"), ("ML", "ml-a")): rec.freeze(rq, kind, ("H1_LAST",), "v1", "15m", "D1", legit(VAL, (kind,)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
        f.run()
        self.assertEqual(sorted((x["kind"], x["stage"]) for x in rec.records()), sorted([("FW", s) for s in ("dispatched", "acknowledged", "received")] + [("ML", s) for s in ("dispatched", "acknowledged", "received", "used")]))
        self.assertIn(["FW", "fw-a", CE.MISSING_FW_USE], [list(m) for m in rec.missing])
        for kind, rq, want in (("FW", "fw-a", 2), ("ML", "ml-a", 3)):
            p = legit(VAL, (kind,)); N, done = attempt(p, rec, kind, rq, ("H1_LAST",)); self.assertEqual(N._counts(rq)["INDEPENDENTLY_VERIFIED"], want, (kind, done)); self.assertEqual(child(rec, kind, rq, VAL, N.export_bound())["n"], want)
            self.assertFalse(child(rec, kind, rq, VAL + 7, N.export_bound())["ok"], "another package is refused in a fresh process")
    def test_2_a_frozen_value_that_is_not_the_one_the_feed_delivered_is_not_credited(self):
        rec = rec_for("FEED-WRONG"); f = F.Feed.new(); CEV.WORLD[0] = f.w; f.w.recipient = rec; rec.freeze("ml-a", "ML", ("H1_LAST",), "v1", "15m", "D1", legit(102.0, ("ML",)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w)); f.run()
        self.assertEqual(rec.records(), ()); self.assertTrue(any("VALUE_DIFFERS" in m[2] for m in rec.missing))
class Solo(unittest.TestCase):
    def test_3_the_solo_ml_feed_is_credited_from_the_standalone_consumers_own_durable_record(self):
        rec = rec_for("FEED-SOLO"); f = MF.MlFeed.new(); CEV.WORLD[0] = f.w; rec.freeze("ml-a", "ML", ("H1_LAST",), "v1", "15m", "D1", legit(VAL, ("ML",)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
        f.w.recipient = rec; f.recipient = rec; f.run(ancestry=anc())
        solo = [k for k, v in rec._all("solo/")]; self.assertEqual(len(solo), 1, "the standalone record was observed: " + repr(rec.missing))
        N, done = attempt(legit(VAL, ("ML",)), rec, "ML", "ml-a", ("H1_LAST",)); self.assertEqual(N._counts("ml-a")["INDEPENDENTLY_VERIFIED"], 3, done); self.assertEqual(child(rec, "ML", "ml-a", VAL, N.export_bound())["n"], 3)
    def test_4_a_solo_run_without_a_frozen_request_or_with_another_value_is_never_credited(self):
        rec = rec_for("FEED-SOLO-NONE"); f = MF.MlFeed.new(); CEV.WORLD[0] = f.w; f.w.recipient = rec; f.recipient = rec; f.run(ancestry=anc()); self.assertEqual((rec.records(), rec._all("solo/")), ((), []))
        rec = rec_for("FEED-SOLO-BAD"); f = MF.MlFeed.new(); CEV.WORLD[0] = f.w; rec.freeze("ml-a", "ML", ("H1_LAST",), "v1", "15m", "D1", legit(VAL + 7, ("ML",)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w)); f.w.recipient = rec; f.recipient = rec; f.run(ancestry=anc()); self.assertEqual((rec.records(), rec._all("solo/")), ((), []))
if __name__ == "__main__": unittest.main()
