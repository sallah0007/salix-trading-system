"""R85 item 8 (SIM; CODER_AUTHORED_EXECUTION - NOT independent assurance): the reusable NON-TEST state root `sim_root.SimRoot` witnesses ALL four durable stores (ledger = pins + operations, audit, approved derived records, issuer state), is cut after each save (pin, FW issuance, approved recording), is reopened twice from the verified image with NO retained service and NO re-admission, and recovers idempotently. LIMIT: the root does not assemble a Tracker Composition / feed (owner missing; see module docstring)."""
import copy, inspect, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_root as SRT, sim_restore as R, sim_fw_ml as X
from . import test_r83_recording_policy as RP, test_r84_fw_ml_bridge as F

code, ap = RP.code, RP.ap
NS = "NS-R85"; PROOF = R.EmptyNamespaceProof(NS, SRT.ROLES, "EP-R85")
class World:
    def __init__(self):
        self.root = SRT.SimRoot.new_empty(NS); self.calls = []; self.rec = self.root.recorder(self._admit, {RP.POL.ref: RP.POL}, lambda i, t, at: True); self.cuts = []
        self.gw, self.g, self.desk, self.ret, self.aug, self.ml, self.out = F.rig()
    def _admit(self, *a): self.calls.append(a); raise AssertionError("save_derived must never admit raw observations")
    def cut(self, root=None, label=""):
        root = root or self.root; prior = self.cuts[-1] if self.cuts else None
        w = root.witness("W-%s" % label, prior=prior[0] if prior else None, prior_bytes=prior[1] if prior else None); self.cuts.append((w, copy.deepcopy(root.images()))); return w
    def pin(self): self.root.ledger().pin("k1", "bh1", "pin1"); return self.cut(label="pin")
    def fw(self): F.issued(self.root.issuer(), self.gw, self.ret, self.aug); return self.cut(label="fw")
    def record(self, value=5.0, ids=("C", "P")):
        c, p = ap("CALCULATE", 10, ids[0], "F"), ap("PERSIST_DERIVED", 10, ids[1], "F"); r = self.rec.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, value, approvals=(c, p)); return r
    def full(self): self.pin(); self.fw(); self.record(); return self.cut(label="rec")
def reopen(w, i=-1, **k):
    wit, img = w.cuts[i]; return SRT.SimRoot.reopen_replay(copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=w.cuts[-1][0].witness_hash, namespace=NS)

class Root(unittest.TestCase):
    def test_1_the_witness_covers_all_four_stores_and_each_save_extends_the_chain(self):
        w = World(); w.pin(); w.fw(); self.assertEqual(w.record(), (5.0, 10)); last = w.cut(label="rec")
        self.assertEqual([n for n, _ in last.stores], list(SRT.ROLES)); self.assertTrue(all(ks for _, ks in last.stores))                         # ledger, audit, derived and issuer ALL carry records in the witness
        self.assertEqual([c[0].cut_seq for c in w.cuts], [1, 2, 3]); self.assertEqual(w.calls, [])
        self.assertEqual(code(SRT.SimRoot, NS, {n: w.root.store(n) for n in SRT.ROLES[:3]}), "SIM_ROOT_ROLE_SET_DIFFERS_HELD")                       # a root with fewer stores is not a root
        self.assertEqual(code(R.capture, {n: r for n, r in w.root.readers().items() if n != "issuer"}, witness_id="x", namespace=NS, expected_roles=SRT.ROLES), "CAND_RESTORE_ROLE_SET_DIFFERS_HELD")
    def test_2_reopen_twice_gives_independent_worlds_the_originals_are_unchanged_and_nothing_is_re_admitted(self):
        w = World(); w.full(); before = copy.deepcopy(w.root.images()); a, b = reopen(w), reopen(w)
        self.assertIsNot(a.store("ledger"), b.store("ledger")); self.assertEqual(a.images(), before); self.assertEqual(b.images(), before)
        a.ledger().pin("k2", "bh2", "pin2"); self.assertNotEqual(a.images(), before); self.assertEqual(b.images(), before); self.assertEqual(w.root.images(), before)      # one reopened world's write reaches neither the other nor the original
        ra = a.recorder(w._admit, {RP.POL.ref: RP.POL}, lambda i, t, at: True); c, p = ap("CALCULATE", 10, "C", "F"), ap("PERSIST_DERIVED", 10, "P", "F")
        self.assertEqual(ra.save_derived("POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 5.0, approvals=(c, p)), (5.0, 10)); self.assertEqual(w.calls, [])      # the ORIGINAL result from the durable store: no admission, no new effect
        self.assertEqual({k: v for k, v in a.images().items() if k != "ledger"}, {k: v for k, v in before.items() if k != "ledger"})
    def test_3_a_fresh_service_refuses_an_approval_id_reused_with_other_content_and_a_changed_value(self):
        w = World(); w.full(); a = reopen(w); ra = a.recorder(w._admit, {RP.POL.ref: RP.POL}, lambda i, t, at: True); c, p = ap("CALCULATE", 10, "C", "F"), ap("PERSIST_DERIVED", 10, "P", "F")
        self.assertEqual(code(ra.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 6.0, approvals=(c, p)), "SIM_RECORDING_APPROVAL_ID_REUSED")             # REPRODUCED gap: R85 cp4 kept the audit only in memory, so a fresh service saw no reuse
        c2, p2 = ap("CALCULATE", 10, "C2", "F"), ap("PERSIST_DERIVED", 10, "P2", "F")
        self.assertEqual(code(ra.save_derived, "POLICY-SIM-1", 1, "XAUUSD", "H1", "F", 10, 10, 6.0, approvals=(c2, p2)), "SIM_RECORDING_DERIVED_CONFLICT_HELD")        # new approvals, different bytes: the stored winner stands
    def test_4_the_persisted_issuance_survives_reopen_and_a_second_issuance_is_refused(self):
        w = World(); w.full(); a = reopen(w); got = a.issuer().lookup("fw-req", "ret1"); self.assertEqual(got.result.model_id, "MODEL-A")
        self.assertEqual(code(a.issuer().issue, F.result(w.ret, w.aug, model_id="MODEL-X"), rebind=w.aug.gateway_rebind, fw_binding=F.FWB[0]), "SIM_AUG_PREDICTIVE_RESULT_IMMUTABLE_HELD")
        ev = F.adapter(w.gw, w.desk, a.issuer()).resolve("ml", w.aug, as_of=F.AS_OF); self.assertEqual((ev.model_id, ev.generation_id), ("MODEL-A", "GEN-A"))
    def test_5_cuts_before_and_after_each_save_recover_only_when_current_and_the_chain_continues_idempotently(self):
        w = World(); w.pin(); w.fw(); latest = w.cuts[-1][0]                                                                                         # crash AFTER the FW issuance, BEFORE the recording save
        r = reopen(w); self.assertEqual(sorted(k for k in r.images()["derived"]), [])                                                                # recovered: no derived record yet
        w.root = r; w.rec = r.recorder(w._admit, {RP.POL.ref: RP.POL}, lambda i, t, at: True); self.assertEqual(w.record(), (5.0, 10)); self.assertEqual(w.record(), (5.0, 10))   # the work resumes; the retry is idempotent
        last = w.cut(label="rec"); self.assertEqual(last.cut_seq, 3); self.assertEqual(last.prior_hash, latest.witness_hash)
        old_wit, old_img = w.cuts[0]                                                                                                               # a STALE prefix (the pin-only cut) is archival once a later witness is latest
        cut = R.restore(copy.deepcopy(old_img), old_wit, trusted_hash=old_wit.witness_hash, latest_hash=last.witness_hash, expect_namespace=NS); self.assertEqual(code(R.require_replay, cut), "CAND_RESTORE_CURRENTNESS_UNPROVEN_HELD")
        self.assertEqual(code(R.restore, copy.deepcopy(old_img), last, trusted_hash=last.witness_hash, latest_hash=last.witness_hash, expect_namespace=NS), "CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD")        # old bytes under the new witness
        lost = copy.deepcopy(w.cuts[-1][1]); lost["audit"].clear(); self.assertEqual(code(R.restore, lost, last, trusted_hash=last.witness_hash, latest_hash=last.witness_hash, expect_namespace=NS), "CAND_RESTORE_IMAGE_BEHIND_WITNESS_HELD")      # a lost audit store is detected
    def test_6_explicit_empty_bootstrap_needs_the_proof_and_established_history_is_never_a_fresh_start(self):
        w = World(); w.full(); empty = {n: {} for n in SRT.ROLES}
        self.assertEqual(SRT.SimRoot.reopen_fresh(copy.deepcopy(empty), namespace=NS, empty_proof=PROOF).images(), empty)
        self.assertEqual(code(SRT.SimRoot.reopen_fresh, copy.deepcopy(w.root.images()), namespace=NS, empty_proof=PROOF), "CAND_RESTORE_BOOTSTRAP_ON_ESTABLISHED_HISTORY_HELD")
        self.assertEqual(code(SRT.SimRoot.reopen_fresh, {n: {} for n in SRT.ROLES[:3]}, namespace=NS, empty_proof=PROOF), "CAND_RESTORE_BOOTSTRAP_ROLE_SET_INCOMPLETE_HELD")
    def test_7_the_root_imports_no_tests_and_adopts_no_policy(self):
        src = inspect.getsource(SRT); self.assertEqual([l for l in src.splitlines() if l.startswith(("import ", "from ")) and "tests" in l], [])
        for banned in ("strict_settlement", "adopt", "default"): self.assertNotIn(banned, src.split('"""')[2])
if __name__ == "__main__": unittest.main()
