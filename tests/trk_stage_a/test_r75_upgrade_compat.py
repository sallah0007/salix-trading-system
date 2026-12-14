"""R75: R73 -> R74 upgrade-compatibility boundary (documentation/conformance only; NO migration, nothing in stage_a changed) and direct claim-case maintenance/consumer coverage.
SIM profile, UNADMITTED, CODER_AUTHORED_EXECUTION.
EXECUTED here: historical R73-era acceptance is produced by emulating the R73 verifier subject (the two R74 subject fields and the R74 typed stability check removed) and the R73 acceptor (no stored-row binding) over the CURRENT sources. The emulation is checked for fidelity against result hashes pinned from the REAL R73 tree (17b2841b), which the Coder ran once (git worktree, same fixture): see R73_PIN. Anything else about a real R73 store is INFERRED, not executed."""
import contextlib, copy, hashlib, json
from unittest import mock
from stage_a.errors import Refusal
from stage_a.storage import authority_class as AC
from stage_a.tracker.registry import FeatureJournalSet
from stage_a.tracker import row_acceptance as RA, row_maintenance as RM
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.materialization import row_store as RS
from tests.trk_stage_a.test_r53_row_acceptance import T, rig, Time, CP, evidence_for, acc as acc_fn
from tests.trk_stage_a import test_r53_row_l2_maintenance as RLM
from tests.trk_stage_a import test_r55_typed_maintenance_positive as T55
from tests.trk_stage_a.test_r74_runtime_repairs import code, _claim_keys

# (row hash, result hash issued by the REAL R73 verifier/acceptor, evidence hash stored in the R73 acceptance) and the same rows under R74 (pinned from the Coder's runs of 17b2841b and of the R74 head).
R73_PIN = [("c527ef72f139d29a42741749aebeb22dd731522fb34aba66ed91f59b261d62c7", "773af09d97ae2a666989dd69a3a8d074001ae9ba71d12db20b2c151eb38f47f8"),
           ("c8a66826fcda69a0e8df6c2cc787849bcf13c17c36679d8194f25eb9344150f7", "a504b9303dd33a9f6078335b4478097bdf4c33bd64eb76659b5e097b5b0e28db"),
           ("62c02fa0106f904a152e148805c8a6f1f46f6f1a675e326c8028a4c09b62fbee", "f6af9ced32bce0af18eccd6a199fe5e2e474b6bca88db4bec0e01dea500020e9")]
R74_PIN = [("c527ef72f139d29a42741749aebeb22dd731522fb34aba66ed91f59b261d62c7", "fa6b7f3fe77c9a0bddc4db9c722f4f8d91b8122851313f17a7c068808a575dbb"),
           ("c8a66826fcda69a0e8df6c2cc787849bcf13c17c36679d8194f25eb9344150f7", "9ef437733ca67c145ff0d26e26af3c4f58095e7a01e7af5f089aebcaf7e4cce6"),
           ("62c02fa0106f904a152e148805c8a6f1f46f6f1a675e326c8028a4c09b62fbee", "fe00dbb911fd252c1c2e5f1d92cd0d3422516cea1d52a76cc0d11e7217894dfa")]
_NEW_SUBJECT = ("published_projection_bits", "step_index"); _NEW_CHECK = ("typed_expression_stable",)

@contextlib.contextmanager
def r73_era():
    """Emulate the R73 verifier subject/checks and the R73 acceptor (no stored-row binding) over the current sources."""
    real = VR._issue_result
    def issue(status, scope, subject, checks, reasons):
        return real(status, scope, {k: v for k, v in subject.items() if k not in _NEW_SUBJECT}, [c for c in checks if c[0] not in _NEW_CHECK], reasons)
    with mock.patch.object(VR, "_issue_result", issue), mock.patch.object(RA.RowAcceptor, "_bind_stored_row", lambda self, *a: None):
        yield

def historical_world():
    s, js, rows, out, a = rig(); hist = []
    with r73_era():
        for _, rc in out:
            r, ev = evidence_for(a, rc.row_hash); rec = acc_fn(a, rc.row_hash); hist.append((rc.row_hash, r.result_hash, json.loads(rec.body_json)["verification_evidence_ref"][3]))
    return s, js, rows, out, a, hist
def cold(s, start=700):
    """A fresh store wrapper, journal set and acceptor over the SAME storage (cold restart)."""
    rows = RS.PendingRowStore(s, T); t = Time(start); return rows, RA.RowAcceptor(FeatureJournalSet(s, "acceptor-cold"), rows, T, t, CP()), t

def test_emulated_r73_era_reproduces_the_real_r73_result_hashes_fidelity_control():
    s, js, rows, out, a, hist = historical_world()
    assert [(h, r) for h, r, e in hist] == R73_PIN and [(h, e) for h, r, e in hist] == R73_PIN          # the acceptance stored the verification result hash as its evidence hash
    assert R73_PIN != R74_PIN and [h for h, _ in R73_PIN] == [h for h, _ in R74_PIN]               # row hashes are the same rows; every result hash differs

def test_benign_historical_rows_with_intact_claims_stay_valid_but_fresh_results_differ_and_replay_refuses_through_fresh_wrappers():
    s, js, rows, out, a, hist = historical_world(); ns = RA.row_namespace(out[0][0]); seq0 = js.journal(ns).head().seq; assert seq0 == 3
    rows2, a2, t2 = cold(s)                                                                         # cold restart
    for (h, r73, e73), (_, r74) in zip(hist, R74_PIN):
        row = rows2.load(h); rows2._claim_readback(row, None if row.predecessor_row_hash is None else row.predecessor_row_hash.hex(), h)      # stored row and its claim are intact (origin and successors)
        res, ev = evidence_for(a2, h)
        assert res.status == "PASS" and res.result_hash == r74 != r73                                  # the R74 verifier PASSes the same valid row, with a different result hash
        assert code(a2.accept, h, verification_result=res, verification_evidence_ref=ev, currentness_state="CURRENT", status_event="PUBLISHABLE") == "ROW_ACCEPTANCE_REPLAY_DIFFERS_FROM_RECORD"
    assert t2.calls == 0 and js.journal(ns).head().seq == seq0                                      # no time minted, nothing appended, history unchanged
    assert [json.loads(r.body_json)["verification_evidence_ref"][3] for r in js.journal(ns).read_from(1)] == [e for _, _, e in hist]          # the historical evidence hashes are untouched

def test_a_historical_result_replayed_through_the_r74_acceptor_is_also_refused_observed_not_a_migration_path():
    s, js, rows, out, a, hist = historical_world(); h = out[0][1].row_hash
    with r73_era(): res, ev = evidence_for(a, h)                                                     # the R73-shaped result (no projection/step fields)
    rows2, a2, t2 = cold(s)
    assert code(a2.accept, h, verification_result=res, verification_evidence_ref=ev, currentness_state="CURRENT", status_event="PUBLISHABLE") == "ROW_VERIFICATION_PROJECTION_OR_STEP_NOT_THE_STORED_ROW" and t2.calls == 0

def test_fresh_r74_twin_accepts_and_replays_idempotently_with_r74_evidence_control():
    s, js, rows, out, a = rig()
    recs = [acc_fn(a, rc.row_hash) for _, rc in out]
    assert [(rc.row_hash, json.loads(r.body_json)["verification_evidence_ref"][3]) for (_, rc), r in zip(out, recs)] == R74_PIN
    assert [acc_fn(a, rc.row_hash) for _, rc in out] == recs                                           # idempotent replay under R74 evidence

# ---- actual maintenance, publication and both consumers over HISTORICAL acceptance (legacy route and typed route)
def _null(cls, base):
    for n in [n for n in dir(base) if n.startswith("test_")]:
        if n not in cls.__dict__: setattr(cls, n, None)
class HistLegacy(RLM.RowL2):
    def setUp(self):
        with r73_era(): super().setUp()                                                              # rows accepted and published as R73 would have
    def test_maintenance_and_both_consumers_refuse_over_historical_evidence_and_history_stays_intact(self):
        for t in "AB": self.assertTrue(self.o[t][1].recover_publication(self.o[t][0]) is not None)          # the earlier publications remain recoverable
        b = self.reg(); r = RM.verify_stored_rows(b)
        self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertTrue(any("ROW_REVERIFICATION_DIFFERS_FROM_ACCEPTED_EVIDENCE" in v[1] for v in r["rows"].values()), r)
        self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); self.denied("B", "h0", 0, 14); self.denied("B", "h1", 1, 14)
        self.assertEqual([x[2] for x in self.maint(15)], ["RECORDED_NOT_PASS"])                           # a WARM re-run (same composition instance) gives the same answer; true restart is covered by R76 test_r76_upgrade_timing; nothing was migrated or re-accepted
_null(HistLegacy, RLM.RowL2)
class FreshLegacy(RLM.RowL2):
    def test_control_fresh_r74_acceptance_maintains_and_delivers_both_consumers(self):
        self.reg(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.delivered("B", "f0", 0, 14); self.delivered("B", "f1", 1, 14)
_null(FreshLegacy, RLM.RowL2)
class HistTyped(T55.Typed):
    def setUp(self):
        with r73_era(): super().setUp()
    def test_typed_route_maintenance_and_both_consumers_refuse_over_historical_evidence(self):
        self.preg(); r = RM.verify_stored_rows(self.bindingB())
        self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertTrue(any("ROW_REVERIFICATION_DIFFERS_FROM_ACCEPTED_EVIDENCE" in v[1] for v in r["rows"].values()), r)
        self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); self.denied("B", "t0", 0, 14); self.denied("B", "t1", 1, 14)
_null(HistTyped, T55.Typed)

# ---- direct missing / corrupt / conflicting claim -> maintenance and BOTH consumers (R75: the R74 module had only store-level claim cases)
class ClaimConsumers(T55.Typed):
    def claim_key_of(self, i): return AC._PREFIX + _claim_keys(self.chain["B"][i][1].row_hash, self.rows, self.a.rig.store)
    def test_missing_corrupt_or_conflicting_origin_or_successor_claim_stops_maintenance_and_both_consumers_and_restoring_returns_to_pass(self):
        self.preg(); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); n = 14; st = self.a.rig.store._i
        for i, label in ((0, "origin"), (1, "successor")):
            k = self.claim_key_of(i); saved = st._d[k]
            for how, val in (("missing", None), ("corrupt", (b"garbage", saved[1])), ("conflicting", (b"0" * 64, saved[1]))):
                if val is None: del st._d[k]
                else: st._d[k] = val
                self.preg(); r = RM.verify_stored_rows(self.bindingB())                                      # fresh wrapper rows view each time (the registered binding re-reads the store)
                self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", (label, how, r)); self.assertIn(r["overall"], ("FAIL", "UNAVAILABLE"), (label, how, r)); self.assertTrue(any(v[0] not in ("VERIFIED", "PENDING") for v in r["rows"].values()), (label, how, r))      # the affected row is FAIL (claim code or unauthentic sidecar), never VERIFIED
                self.assertEqual([x[2] for x in self.maint(n)], ["RECORDED_NOT_PASS"], (label, how)); self.denied("B", "c%d" % n, 0, n + 1); n += 2
                st._d[k] = saved                                                                             # restore the genuine claim: no automatic repair happened in between
                self.assertEqual(st._d[k], saved)
            self.preg(); self.assertEqual([x[2] for x in self.maint(n)], ["VERIFIED"], label); self.delivered("B", "ok%d" % i, 0, n + 1); n += 2
_null(ClaimConsumers, T55.Typed)
