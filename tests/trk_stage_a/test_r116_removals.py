"""R116 item 8 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the three R115 guards that survived removal are now DISTINGUISHABLE. Every assertion is on CALLS and EFFECTS (mints, append attempts, committed records), not only on the final refusal, because a lower layer (the journal's own fence) masks a removed upper guard in the outcome."""
import json, tempfile, unittest
from unittest.mock import patch
from stage_a.errors import Refusal, StaleFence, UnknownCommit
from stage_a.candidate_s3a import sim_attempt_time as ATM, sim_settled_parent as SPM
from stage_a.coordination import object_store_journal as OJ
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import row_acceptance as RA
from stage_a.tracker.registry import FeatureJournalSet
from tests.trk_stage_a import test_r53_row_acceptance as W, test_r112_recovery as R

from stage_a.coordination import attempt_time as _R122_AT
_R122_SCOPE = []
def setUpModule():      # R122: this PRESERVED test exercises the split (non-atomic) durable time source, so it runs inside the EXPLICIT legacy scope; the strict acceptor otherwise holds such a source
    _R122_SCOPE.append(_R122_AT.legacy_split_proof_scope()); _R122_SCOPE[-1].__enter__()
def tearDownModule(): _R122_SCOPE.pop().__exit__(None, None, None)


def cr(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
    except StaleFence as e: return "STALE_FENCE"
    except Exception as e: return "CRASH:" + type(e).__name__
def file_clock(start=300, fence=350):
    d = tempfile.mkdtemp(); ts = ATM.DurableAttemptTime(ATM.FileBackend(d + "/t.json"), start=start, fence=fence, witness=ATM.FileWitness(d + "/w")); log = []; om = ts.mint
    def mint(): v = om(); log.append(v); return v
    ts.mint = mint; return ts, log
def recs(js, rows, rh):
    row = rows.load(rh); j = js.journal(RA.row_namespace(row)); h = j.head()
    return [r for r in j.read_from(1) if r.seq <= h.seq and r.kind == RA.KIND and json.loads(r.body_json)["row_content_hash"] == rh]

class LostAck(unittest.TestCase):
    def _run(self, drop, lose_last):
        ts, log = file_clock(); s, js, rows, out, _a = W.rig(time=ts); rh = out[0][1].row_hash; a = RA.RowAcceptor(js, rows, W.T, ts, W.CP()); orig = OJ.ObjectStoreJournal.append; st = {"n": 0}; calls = []
        def app(self, basis, kind, body, *x, **k):
            st["n"] += 1; calls.append(st["n"])
            if st["n"] <= drop: raise UnknownCommit("acknowledgement lost and NOT committed (test)")
            r = orig(self, basis, kind, body, *x, **k)
            if lose_last: raise UnknownCommit("acknowledgement lost after a durable commit (test)")
            return r
        with patch.object(OJ.ObjectStoreJournal, "append", app):
            try: r = W.acc(a, rh); c = None
            except Refusal as e: r, c = None, e.code
            n_after = len(log); r2 = None if c else W.acc(a, rh)
        return c, r, r2, log, n_after, len(calls), recs(js, rows, rh)
    def test_1_two_dropped_then_a_committed_attempt_whose_ack_is_lost_is_found_by_find_attempt_with_no_remint(self):
        c, r, r2, log, n_after, calls, rr = self._run(2, True)
        self.assertEqual((c, log, calls, len(rr)), (None, [301, 302, 303], 3, 1), "three attempts, three fresh mints, ONE committed row"); self.assertEqual(json.loads(r.body_json)["canonical_accepted_at"], 303)
        self.assertEqual((r2.record_hash, len(log)), (r.record_hash, 3), "the retry returns the SAME record and mints nothing")
    def test_2_zero_control_all_three_dropped_is_exhausted_with_no_row(self):
        c, r, r2, log, n_after, calls, rr = self._run(3, False)
        self.assertEqual((c, log, calls, rr), ("ROW_ACCEPTANCE_RACE_EXHAUSTED", [301, 302, 303], 3, []), "all dropped: exhausted, every attempt burned, nothing committed")

class Epoch(unittest.TestCase):
    def _world(self):
        s, js, rows, out, _a = W.rig(); rh = out[0][1].row_hash; ts, _ = file_clock(100, 1000); log = []; om = ts.mint; hooks = {"during": None}
        def mint():
            v = om(); log.append(v)
            if hooks["during"]: hooks["during"]()
            return v
        ts.mint = mint; a = RA.RowAcceptor(js, rows, W.T, ts, W.CP()); ns = RA.row_namespace(rows.load(rh)); a._j.journal(ns)      # writer 1 holds epoch 1
        return s, js, rows, rh, a, ns, log, hooks
    def _takeover(self, s, rows, rh, ns): js2 = FeatureJournalSet(s, "acceptor-2"); js2.journal(ns); return js2      # a second writer takes epoch 2
    def test_3_a_takeover_before_acceptance_is_refused_with_no_mint_and_no_append_attempt(self):
        s, js, rows, rh, a, ns, log, _h = self._world(); self._takeover(s, rows, rh, ns); appends = []; orig = OJ.ObjectStoreJournal.append
        def app(self, *x, **k): appends.append(1); return orig(self, *x, **k)
        with patch.object(OJ.ObjectStoreJournal, "append", app): c = cr(W.acc, a, rh)
        self.assertEqual((c, log, appends, recs(js, rows, rh)), ("STALE_FENCE", [], [], []), "the FIRST guard: no mint, no append attempt, no record")
    def test_4_a_takeover_during_the_mint_is_refused_before_the_append_is_attempted(self):
        s, js, rows, rh, a, ns, log, hooks = self._world(); hooks["during"] = lambda: self._takeover(s, rows, rh, ns); appends = []; orig = OJ.ObjectStoreJournal.append
        def app(self, *x, **k): appends.append(1); return orig(self, *x, **k)
        with patch.object(OJ.ObjectStoreJournal, "append", app): c = cr(W.acc, a, rh)
        self.assertEqual((c, log, appends, recs(js, rows, rh)), ("STALE_FENCE", [101], [], []), "the PRE-APPEND guard: the mint was burned, the append was never attempted, no record")
    def test_5_the_identical_control_without_a_takeover_commits_exactly_one_record(self):
        s, js, rows, rh, a, ns, log, _h = self._world(); appends = []; orig = OJ.ObjectStoreJournal.append
        def app(self, *x, **k): appends.append(1); return orig(self, *x, **k)
        with patch.object(OJ.ObjectStoreJournal, "append", app): c = cr(W.acc, a, rh)
        self.assertEqual((c, log, len(appends), len(recs(js, rows, rh))), (None, [101], 1, 1))

class DeclareRace(unittest.TestCase):
    def _cut(self, k, payload):
        with R.legacy_off():
            env = R.Env(k); orig = SPM.SettledParent._check_declared; st = {"n": 0}
            def chk(self_, g):
                orig(self_, g)
                if st["n"] == 0:
                    st["n"] = 1; dur = getattr(self_._iss(g), "_dur"); dur.put_if_absent(self_.DECLARED, payload(self_, g))      # a competing declaration lands between the check and the write
            with env.active(), patch.object(SPM.SettledParent, "_check_declared", chk): return cr(R.cut, k, env, "published0")
    def test_6_a_competing_different_declaration_between_the_check_and_the_write_is_held(self):
        for k in ("fw", "ml"): self.assertEqual(self._cut(k, lambda sp, g: json.dumps({"horizon": "h2"}).encode()), "SIM_SETTLED_PARENT_REGISTERED_REQUEST_DIFFERS_FROM_THE_RECORDED_ONE_HELD", k)
    def test_7_the_identical_winner_control_succeeds(self):
        for k in ("fw", "ml"): self.assertIsNone(self._cut(k, lambda sp, g: sp._declared(g)), k)
if __name__ == "__main__": unittest.main()
