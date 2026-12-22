"""R125 S1 (4) (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). TB74 reproduction on ae8b4b5f (`test_r124_consumer_binding.world`, clean FW and ML): removing `issued/` or `raw/` evidence from a disposable copy of the recipient store still gave 2/3 for an existing ledger, a fresh sync and a cold replay; removing `dispatched` dropped only the fresh sync; removing `received` left an existing ML at 2 and a cold refusal. Now every stage is re-proved from CURRENT evidence (issued record digest, predecessor chain, raw observation) and a removed link makes the later stages history, never current credit. Also: commit(stored=None), several raw outcomes and a conflicting stage put are typed holds."""
import shutil, sqlite3, tempfile, os, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_consumer_evidence as CE
from . import test_r83_strict_route as S
from .test_r122_consumer_evidence import world, legit, freeze
from .test_r123_consumer_value import attempt
RQ = {"FW": ("fw-a", 2), "ML": ("ml-a", 3)}
def made(side):
    w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), (side,)); freeze(rec, side, pkg); r.use(d, v, 0, h, snapshot=S.snap(w, 28), kinds=(side,), operation="x"); return w, r, rec, ids, pkg, (d, v, h)
def copy_without(rec, prefixes):
    d = tempfile.mkdtemp(); p = os.path.join(d, "copy.db"); shutil.copyfile(rec.path, p)
    c = sqlite3.connect(p)
    for x in prefixes: c.execute("DELETE FROM kv WHERE key LIKE ?", (rec.rid + "/" + x + "%",))
    c.commit(); c.close(); return p
def credit(N, rq): return N._counts(rq)["INDEPENDENTLY_VERIFIED"]
def fresh(pkg, path, rid, side, rq, ids):
    N = CE.new_ledger(pkg, path, rid); N.request(side, rq, list(ids), effective_version="v1", schedule="15m", dispatch_id="D1")
    try: CE.sync(N, CE.RecipientReader(path, rid), rq, ids)
    except Refusal: pass
    return N
class Chain(unittest.TestCase):
    def test_1_the_control_credits_fresh_and_cold_so_the_removals_can_fail(self):
        for side, (rq, want) in RQ.items():
            w, r, rec, ids, pkg, _ = made(side); N, done = attempt(pkg, rec, side, rq, ids); self.assertEqual(credit(N, rq), want, side)
            L = CE.cold_replay(pkg, N.export_bound(), *rec.ref); self.assertEqual(credit(L, rq), want, side)
    def test_2_removed_issued_or_raw_evidence_removes_current_credit_in_fresh_sync_and_cold_replay(self):
        for side, (rq, want) in RQ.items():
            w, r, rec, ids, pkg, _ = made(side); N, _d = attempt(pkg, rec, side, rq, ids); bound = N.export_bound()
            for gone in (("issued/",), ("raw/",), ("issued/", "raw/")):
                p = copy_without(rec, gone); self.assertEqual(credit(fresh(pkg, p, rec.rid, side, rq, ids), rq), 0, (side, gone))
                try: L = CE.cold_replay(pkg, bound, p, rec.rid); got = credit(L, rq)
                except Refusal: got = 0
                self.assertEqual(got, 0, ("cold", side, gone))
    def test_3_a_removed_predecessor_stage_removes_the_later_stages_in_every_reader(self):
        for side, (rq, want) in RQ.items():
            for stage, keep in (("dispatched", 0), ("acknowledged", 0), ("received", 0 if side == "ML" else 0)):
                w, r, rec, ids, pkg, _ = made(side); N, _d = attempt(pkg, rec, side, rq, ids); bound = N.export_bound(); p = copy_without(rec, ("obs/%s/%s" % (rq, stage),))
                self.assertLess(credit(fresh(pkg, p, rec.rid, side, rq, ids), rq), want, (side, stage))
                try: got = credit(CE.cold_replay(pkg, bound, p, rec.rid), rq)
                except Refusal: got = 0
                self.assertLess(got, want, ("cold", side, stage))
    def test_4_the_history_of_an_existing_ledger_is_preserved_but_a_chain_break_is_visible_in_the_reader(self):
        w, r, rec, ids, pkg, _ = made("ML"); self.assertTrue(rec.chain_ok("ml-a", "used")); p = copy_without(rec, ("raw/",)); rd = CE.RecipientReader(p, rec.rid)
        self.assertIsNotNone(rd._stored("ml-a", "used")); self.assertIsNone(rd.read("ml-a", "used")); self.assertFalse(rd.chain_ok("ml-a", "dispatched"))
class Commit(unittest.TestCase):
    def test_5_commit_without_a_stored_outcome_selects_nothing(self):
        w, r, rows, rec, ids = world(); d, v, h = rows[0]; pkg = legit(float(v), ("ML",)); freeze(rec, "ML", pkg); rec.issue("ML", "ml-a")
        self.assertEqual(rec.commit("ML", "ml-a", None), ()); self.assertIn(CE.MISSING_COMMIT, [m[2] for m in rec.missing]); self.assertEqual(rec.records(), ())
        w, r, rec, ids, pkg, _ = made("ML"); self.assertTrue(rec.raw_of("ml-a"), "the raw observation exists, so only the stored-outcome guard can stop this one"); self.assertEqual(rec.commit("ML", "ml-a", None), ()); self.assertIn(CE.MISSING_COMMIT + ":NO_STORED_OUTCOME", [m[2] for m in rec.missing])
    def test_6_several_raw_outcomes_are_held_and_a_conflicting_stage_put_is_not_ignored(self):
        w, r, rec, ids, pkg, _ = made("ML"); first = rec.raw_of("ml-a")[0]
        rec._put("raw/ml-a/%06d" % rec._seq(), dict(first, outcome="0" * 64))
        try: got = rec.commit("ML", "ml-a", object())
        except Refusal as e: got = e.code
        self.assertEqual(got, ()); self.assertIn(CE.MISSING_COMMIT + ":MULTIPLE_OUTCOMES", [m[2] for m in rec.missing])
        w, r, rec, ids, pkg, _ = made("ML"); st = rec._stored("ml-a", "dispatched"); self.assertEqual(rec._write("ML", "ml-a", rec.request_of("ml-a"), "f" * 64, first["basis"], True, rec.issued("ml-a")), ())
        self.assertIn("CONFLICTING_STAGE_RECORD:dispatched", [m[2] for m in rec.missing]); self.assertEqual(rec._stored("ml-a", "dispatched"), st)
if __name__ == "__main__": unittest.main()
