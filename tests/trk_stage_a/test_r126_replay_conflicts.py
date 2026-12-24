"""R126 item 3 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False; no FW `used` without a source). TB74 reproductions on 542892ed: (a) `test_r125_evidence_chain.made(side)`: a second raw observation under the same request and basis with outcome 64 zeros (written like test_6) made `commit` hold MULTIPLE_OUTCOMES but the existing ledger counts, a fresh attempt and the real child process still gave FW 2 / ML 3, because `chain_ok` accepted ANY matching raw; (b) `test_r125_settlement_effects.trial('ml')` (both hooks, H1_LAST 1106): after a clean commit deleting `solo/ml-a`, changing the standalone raw `use` to False, changing its embedded request_id to ml-other, or adding a second contradictory raw each still gave 3/3 in every reader. Now a request's raw observations must be COHERENT (one outcome and one `use` per kind and basis, each naming the request), the stage outcome must equal its basis' outcome, `used` needs a raw that proves use and, on the standalone basis, the owner's current `solo/` claim; earlier valid history stays visible in the reader. Writes: an identical retry adds nothing, a contradiction is a typed miss and writes nothing (the legitimate Gateway and standalone bases stay two groups)."""
import json, os, sqlite3, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from .test_r125_evidence_chain import made, credit, fresh, RQ
from .test_r123_consumer_value import attempt
from . import test_r125_settlement_effects as SE
from .r112_settlement_fixture import Env, legacy_off, v6
from . import test_r122_consumer_evidence as CEV
from .test_r122_consumer_evidence import legit
from .test_r107_source import run
def edit(rec, prefix, fn):
    c = sqlite3.connect(rec.path)
    for k, d in c.execute("SELECT key, data FROM kv WHERE key LIKE ?", (rec.rid + "/" + prefix + "%",)).fetchall():
        v = fn(json.loads(d)); c.execute("UPDATE kv SET data=? WHERE key=?", (json.dumps(v, sort_keys=True).encode() if not isinstance(d, str) else json.dumps(v, sort_keys=True), k))
    c.commit(); c.close()
def second_raw(rec, rq, **chg):
    first = rec.raw_of(rq)[0]; rec._put("raw/%s/%06d" % (rq, rec._seq()), dict(first, **chg))
class GatewayBasis(unittest.TestCase):
    def test_1_a_second_contradictory_raw_removes_current_credit_in_every_reader_and_the_clean_control_keeps_it(self):
        for side, (rq, want) in RQ.items():
            w, r, rec, ids, pkg, _ = made(side); N, _d = attempt(pkg, rec, side, rq, ids); bound = N.export_bound(); self.assertEqual(credit(N, rq), want, "the control: clean credit " + side)
            second_raw(rec, rq, outcome="0" * 64)
            self.assertEqual(credit(N, rq), 0, ("existing", side)); self.assertEqual(credit(fresh(pkg, rec.path, rec.rid, side, rq, ids), rq), 0, ("fresh", side))
            try: got = credit(CE.cold_replay(pkg, bound, rec.path, rec.rid), rq)
            except Refusal: got = 0
            self.assertEqual(got, 0, ("cold", side)); self.assertEqual(rec.records(), (), "no stage of the contradicted request is current")
    def test_2_an_identical_retry_is_not_a_contradiction_and_credit_is_kept(self):
        w, r, rec, ids, pkg, _ = made("ML"); N, _d = attempt(pkg, rec, "ML", "ml-a", ids); n = len(rec.raw_of("ml-a"))
        second_raw(rec, "ml-a"); self.assertEqual(credit(N, "ml-a"), 3); self.assertEqual(len(rec.raw_of("ml-a")), n + 1)
    def test_3_the_write_refuses_a_contradiction_and_adds_nothing_for_an_identical_retry(self):
        w, r, rec, ids, pkg, _ = made("ML"); first = rec.raw_of("ml-a")[0]; n = len(rec.raw_of("ml-a"))
        self.assertTrue(rec._raw_put("ml-a", dict(first))); self.assertEqual(len(rec.raw_of("ml-a")), n, "an identical retry adds nothing")
        self.assertFalse(rec._raw_put("ml-a", dict(first, outcome="0" * 64))); self.assertEqual(len(rec.raw_of("ml-a")), n); self.assertIn("CONFLICTING_RAW_OBSERVATION:" + first["basis"], [m[2] for m in rec.missing])
        self.assertFalse(rec._raw_put("ml-a", dict(first, use=not first["use"]))); self.assertEqual(len(rec.raw_of("ml-a")), n)
def both(k="ml"):
    with legacy_off():
        env = Env(k)
        with env.active():
            sp = env.sp(); f = env.adopt(v6(k, sp)); CEV.WORLD[0] = f.w
            rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "r.db"), "R-" + k, wires=CEV.WIRES); f.w.recipient = rec; f.recipient = rec
            rec.freeze("ml-a", "ML", ("H1_LAST",), "v1", "15m", "D1", legit(SE.VAL, ("ML",)), {"H1_LAST": "acc"}, entry_identity=CEV.ident(f.w))
            run(f, k); return rec
def stages(rec): return sorted((x["kind"], x["stage"]) for x in rec.records())
FULLML = sorted(("ML", s) for s in ("acknowledged", "dispatched", "received", "used"))
class Standalone(unittest.TestCase):
    def test_4_the_clean_both_hooks_run_has_all_four_ml_stages_and_one_solo_claim(self):
        rec = both(); self.assertEqual(stages(rec), FULLML); self.assertEqual(len(rec._all("solo/")), 1)
    def test_5_a_deleted_solo_claim_or_a_use_false_standalone_raw_removes_used_but_keeps_the_earlier_history(self):
        rec = both(); import sqlite3 as s3; c = s3.connect(rec.path); c.execute("DELETE FROM kv WHERE key LIKE ?", (rec.rid + "/solo/%",)); c.commit(); c.close()
        self.assertEqual(stages(rec), [x for x in FULLML if x[1] != "used"], "no standalone claim: no used")
        rec = both(); edit(rec, "raw/ml-a/", lambda v: dict(v, use=False) if v["basis"] == "STANDALONE_CONSUMER_RECORD" else v)
        self.assertEqual(stages(rec), [x for x in FULLML if x[1] != "used"], "a raw that does not prove use: no used")
    def test_6_a_standalone_raw_filed_for_another_request_or_a_second_contradictory_raw_removes_every_ml_stage(self):
        rec = both(); edit(rec, "raw/ml-a/", lambda v: dict(v, request_id="ml-other") if v["basis"] == "STANDALONE_CONSUMER_RECORD" else v); self.assertEqual(stages(rec), [], "raw for another request")
        rec = both(); second_raw(rec, "ml-a", outcome="0" * 64, basis="STANDALONE_CONSUMER_RECORD"); self.assertEqual(stages(rec), [], "contradictory second raw")
    def test_7_a_solo_claim_with_another_outcome_is_not_current_and_a_second_solo_claim_is_a_conflict(self):
        rec = both(); edit(rec, "solo/", lambda v: dict(v, outcome="0" * 64)); self.assertEqual(stages(rec), [x for x in FULLML if x[1] != "used"])
        class Stub:      # a standalone consumer whose own read() carries ANOTHER request digest than the stored claim
            entry = None
            def __init__(self, sha): self.sha = sha
            def read(self): return {"status": "VERIFIED", "effects": 1, "request_sha": self.sha, "key": "k", "authority": "a"}
            def _row_digest(self): return "row"
        rec = both(); rec._proven = lambda req, entry: None; n = len(rec.missing)
        solo0 = [v for k, v in rec._all("solo/ml-a")][0]
        rec.observe_standalone("ml-a", Stub("sha-other")); self.assertIn("CONFLICTING_SOLO_RECORD", [m[2] for m in rec.missing][n:])
        self.assertEqual([v for k, v in rec._all("solo/ml-a")][0], solo0, "the owner's claim is write-once")
if __name__ == "__main__": unittest.main()
