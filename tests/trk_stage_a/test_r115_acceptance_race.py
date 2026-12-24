"""R115 item 10 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): the per-CAS-attempt acceptance time protocol over the durable SIM source - simultaneous OS-process takeover (a REAL compare-and-set race, barrier-forced), stale writers, lost acknowledgements (durable and not durable), exact replay, zero duplicate records. The production time source stays UNAPPOINTED."""
import json, tempfile, unittest
from unittest.mock import patch
from stage_a.errors import Refusal, StaleFence, UnknownCommit
from stage_a.candidate_s3a import sim_attempt_time as ATM
from stage_a.coordination import object_store_journal as OJ
from stage_a.tracker import row_acceptance as RA
from stage_a.tracker.registry import FeatureJournalSet
from tests.trk_stage_a import test_r53_row_acceptance as W, r115_proc as P

from stage_a.coordination import attempt_time as _R122_AT
_R122_SCOPE = []
def setUpModule():      # R122: this PRESERVED test exercises the split (non-atomic) durable time source, so it runs inside the EXPLICIT legacy scope; the strict acceptor otherwise holds such a source
    _R122_SCOPE.append(_R122_AT.legacy_split_proof_scope()); _R122_SCOPE[-1].__enter__()
def tearDownModule(): _R122_SCOPE.pop().__exit__(None, None, None)


def recs(js, rows, rh):
    row = rows.load(rh); j = js.journal(RA.row_namespace(row)); h = j.head()
    return [r for r in j.read_from(1) if r.seq <= h.seq and r.kind == RA.KIND and json.loads(r.body_json)["row_content_hash"] == rh]
def counting(b, fence=1000):
    from stage_a.storage.object_store import InMemoryObjectStore
    ts = ATM.DurableAttemptTime(b, start=100, fence=fence, witness=InMemoryObjectStore()); log = []; om = ts.mint
    def mint(): v = om(); log.append(v); return v
    ts.mint = mint; return ts, log

class Race(unittest.TestCase):
    def test_0_an_aborted_rendezvous_is_REPORTED_by_every_child_and_rejected_by_the_parent(self):
        d = tempfile.mkdtemp(); hs = P.build(d); res, codes = P.run(d, hs[0], ["w1", "w2"], race=True, abort_barrier=True)
        bad = P.verify_rendezvous(res, codes, strict=True); self.assertEqual(sorted(w for w, _x in bad), ["w1", "w2"], "strict: both children are rejected")
        self.assertTrue(any(x.get("rendezvous", {}).get("bar") == "BrokenBarrierError" for x in res), "the broken wait is REPORTED by the child, never swallowed into a local variable"); self.assertIn("WAIT_BROKEN", P.account(res, codes, cancelled=True)[0].values(), "a parent-ordered abort is accounted as WAIT_BROKEN for the child that reached the barrier")
    def test_1_simultaneous_os_process_takeover_exactly_one_winner_one_record_and_burned_losers(self):
        d = tempfile.mkdtemp(); hs = P.build(d); res, codes = P.run(d, hs[0], ["w1", "w2", "w3"], race=True)
        self.assertEqual(P.verify_rendezvous(res, codes), [], "R117: every child reached the SAME rendezvous and exited 0"); self.assertEqual(codes, [0, 0, 0]); ok = [r for r in res if r["ok"]]; bad = [r for r in res if not r["ok"]]
        self.assertEqual(len(ok), 1, res); w = ok[0]; self.assertTrue(all(r["code"] == "STALE_FENCE" for r in bad), res)      # the stale writers are refused by the fence, not swallowed
        every = sorted(x for r in res for x in r["minted"]); self.assertEqual(every, [101, 102, 103], "every attempt minted exactly ONE fresh, distinct time from the shared durable source")
        self.assertEqual(w["minted"], [w["time"]], "the recorded time is the WINNER's own mint, never a loser's")
        a, js, rows = P._acceptor(d, "reader", ATM.DurableAttemptTime(ATM.FileBackend(d + "/time.json"), start=100, fence=1000, witness=ATM.FileWitness(d + "/witness"), recover=True)); rs = recs(js, rows, hs[0])
        self.assertEqual(len(rs), 1, "zero duplicate acceptance records"); b = json.loads(rs[0].body_json); self.assertEqual((rs[0].record_hash, b["canonical_accepted_at"], b["available_asof"], b["sifp_fencing_epoch"]), (w["record_hash"], w["time"], w["time"], w["epoch"]))
    def test_2_an_exact_replay_by_a_fresh_process_returns_the_same_record_with_no_new_mint_and_no_new_record(self):
        d = tempfile.mkdtemp(); hs = P.build(d); res, _c = P.run(d, hs[0], ["w1", "w2"], race=True); self.assertEqual(P.verify_rendezvous(res, _c), []); w = [r for r in res if r["ok"]][0]
        res2, codes = P.run(d, hs[0], ["w9"]); r = res2[0]
        self.assertEqual(codes, [0]); self.assertTrue(r["ok"], r); self.assertEqual((r["record_hash"], r["time"], r["minted"]), (w["record_hash"], w["time"], []), "replay: the SAME record, the SAME time, ZERO mints")
        a, js, rows = P._acceptor(d, "reader", ATM.DurableAttemptTime(ATM.FileBackend(d + "/time.json"), start=100, fence=1000, witness=ATM.FileWitness(d + "/witness"), recover=True)); self.assertEqual(len(recs(js, rows, hs[0])), 1)
    def test_3_a_time_not_before_the_fence_is_refused_in_every_process_and_nothing_is_written(self):
        d = tempfile.mkdtemp(); hs = P.build(d); res, _c = P.run(d, hs[0], ["w1", "w2"], fence=101)
        self.assertTrue(all((not r["ok"]) and r["code"] in ("ATTEMPT_TIME_NOT_BEFORE_FENCE_HELD",) for r in res), res)
        a, js, rows = P._acceptor(d, "reader", ATM.DurableAttemptTime(ATM.FileBackend(d + "/time.json"), start=100, fence=101, witness=ATM.FileWitness(d + "/witness"), recover=True)); self.assertEqual(recs(js, rows, hs[0]), [])
    def test_4_a_stale_writer_is_refused_before_any_mint_or_write(self):
        s, js, rows, out, _a = W.rig(); rh = out[0][1].row_hash; ts, log = counting(ATM.MemBackend())
        a1 = RA.RowAcceptor(js, rows, W.T, ts, W.CP()); a1._j.journal(RA.row_namespace(rows.load(rh)))      # writer 1 holds epoch 1
        js2 = FeatureJournalSet(s, "acceptor-2"); ts2, log2 = counting(ATM.MemBackend()); a2 = RA.RowAcceptor(js2, rows, W.T, ts2, W.CP()); a2._j.journal(RA.row_namespace(rows.load(rh)))      # writer 2 takes over (epoch 2)
        try: W.acc(a1, rh); c = None
        except StaleFence as e: c = e.code
        self.assertEqual((c, log, recs(js, rows, rh)), ("STALE_FENCE", [], []), "the stale writer minted nothing and wrote nothing")
        r = W.acc(a2, rh); self.assertEqual((log2, json.loads(r.body_json)["sifp_fencing_epoch"], len(recs(js, rows, rh))), ([101], 2, 1))
    def test_5_a_lost_acknowledgement_after_a_durable_commit_finds_the_same_attempt_and_never_remints(self):
        s, js, rows, out, _a = W.rig(); rh = out[0][1].row_hash; ts, log = counting(ATM.MemBackend()); a = RA.RowAcceptor(js, rows, W.T, ts, W.CP()); orig = OJ.ObjectStoreJournal.append; st = {"n": 0}
        def app(self, basis, kind, body, *x, **k):
            r = orig(self, basis, kind, body, *x, **k)
            if st["n"] == 0: st["n"] = 1; raise UnknownCommit("ack lost after durable commit (test)")
            return r
        with patch.object(OJ.ObjectStoreJournal, "append", app): r = W.acc(a, rh)
        self.assertEqual((log, json.loads(r.body_json)["canonical_accepted_at"], len(recs(js, rows, rh))), ([101], 101, 1), "the durable attempt is FOUND (reread of the authoritative chain first); no second mint, no duplicate")
    def test_6_a_lost_acknowledgement_with_no_durable_commit_retries_with_a_FRESH_time_and_one_record(self):
        s, js, rows, out, _a = W.rig(); rh = out[0][1].row_hash; ts, log = counting(ATM.MemBackend()); a = RA.RowAcceptor(js, rows, W.T, ts, W.CP()); st = {"n": 0}; orig = OJ.ObjectStoreJournal.append
        def app(self, basis, kind, body, *x, **k):
            if st["n"] == 0: st["n"] = 1; raise UnknownCommit("ack lost, nothing committed (test)")
            return orig(self, basis, kind, body, *x, **k)
        with patch.object(OJ.ObjectStoreJournal, "append", app): r = W.acc(a, rh)
        self.assertEqual((log, json.loads(r.body_json)["canonical_accepted_at"], len(recs(js, rows, rh))), ([101, 102], 102, 1), "the failed attempt's time is burned; the retry mints fresh; the record carries the WINNING attempt's time only")
    def test_7_a_source_that_repeats_a_time_an_identity_clock_and_a_missing_port_are_refused_and_nothing_is_written(self):
        from stage_a.clocks import Clock
        class Same:
            n = 0
            def mint(self): self.n += 1; return 101
        class Clk(Clock):
            def __init__(self): pass
            def mint(self): return 5
        for name, port, want in (("repeat", Same(), None), ("identity", Clk(), "ATTEMPT_TIME_PORT_IS_IDENTITY_CLOCK"), ("none", None, "ATTEMPT_TIME_PORT_UNBOUND_HELD")):
            s, js, rows, out, _a = W.rig(); rh = out[0][1].row_hash
            try: W.acc(RA.RowAcceptor(js, rows, W.T, port, W.CP()), rh); c = None      # refused at construction or at the first mint, never later
            except Refusal as e: c = e.code
            except Exception as e: c = "CRASH:" + type(e).__name__
            if want is None: self.assertIsNone(c, "one acceptance mints one time; a repeated value is only a problem across attempts of the SAME call")
            else: self.assertEqual(c, want, name)
            self.assertEqual(len(recs(js, rows, rh)), 0 if want else 1, name)
