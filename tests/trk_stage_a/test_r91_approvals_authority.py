"""R91 item E (SIM; CODER_AUTHORED_EXECUTION; ids/times SYNTHETIC, no policy adopted). (1) Approval reuse across TWO operations (raw record and derived save) in ONE shared SIM claim domain, across two restarts and same-ID retries; claims counted independently of the derived content address. (2) Revoke/restore through a SECOND handle at the cut after `recorded`: a running hold with the OLD evidence is refused; a fresh open at the LATEST epoch proceeds, and that is NOT a silent reset: the durable authority log still carries the grant, the revoke and the restore, and the resumed world reports the later epoch. NOT a claim that a restore re-grants history."""
import copy, json, os, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_authority as AU, sim_assembly as A
from .test_r89_approvals import W, dap, ap, code
from .test_r89_cli_race import run_main
class Appr(unittest.TestCase):
    def test_1_one_id_spent_by_a_raw_record_is_not_reusable_by_a_derived_save_across_two_restarts(self):
        w = W(); self.assertEqual(w.rec("a15", 15, approvals=(ap("ON_DEMAND", 15, "USED"),)), "NEW"); w2 = W(w.audit, w.dstore, w.c); w3 = W(w2.audit, w2.dstore, w2.c)
        for x in (w2, w3):
            self.assertEqual(code(x.sd, 20, (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-1"), ap("PAUSE_OVERRIDE", 20, "USED"))), "SIM_RECORDING_APPROVAL_ID_REUSED"); self.assertEqual((x.claims(), len(x.dstore.list_prefix("sim-recording/derived/"))), (1, 0))
        self.assertIn(w3.rec("a15", 15, approvals=(ap("ON_DEMAND", 15, "USED"),)), ("NEW", "IDEMPOTENT_REPEAT")); self.assertEqual(w3.claims(), 1)      # the SAME id for the SAME operation is a retry, not a second claim
    def test_2_claims_follow_the_operations_not_the_derived_content_address(self):
        w = W(); a = (dap("CALCULATE", 20, "C-1"), dap("PERSIST_DERIVED", 20, "P-1"), ap("PAUSE_OVERRIDE", 20, "OV-1")); w.sd(20, a); self.assertEqual((w.claims(), len(w.dstore.list_prefix("sim-recording/derived/"))), (3, 1))
        w2 = W(w.audit, w.dstore, w.c); self.assertEqual(code(w2.sd, 20, (dap("CALCULATE", 20, "C-2"), dap("PERSIST_DERIVED", 20, "P-2"), ap("PAUSE_OVERRIDE", 20, "OV-2")), 9.0), "SIM_RECORDING_DERIVED_CONFLICT_HELD"); self.assertEqual((w2.claims(), len(w2.dstore.list_prefix("sim-recording/derived/"))), (3, 1))      # the conflicting second row spends nothing new and leaves one derived record
        self.assertEqual(w2.sd(20, a), w.sd(20, a)); self.assertEqual(w2.claims(), 3)
class Auth(unittest.TestCase):
    def test_3_revoke_and_restore_by_a_second_handle_at_the_recorded_cut_is_refused_when_stale_and_visible_when_fresh(self):
        t = tempfile.mkdtemp(); d = os.path.join(t, "run"); run_main(["run", d]); im = F.load_images(json.load(open(os.path.join(d, "cut_recorded", "images.json"))))
        log0 = AU.DurableAuthority.read_log(F._mk(im["authority"])); ev = AU.AuthorityEvidence(log0[-1][0]["epoch"], log0[-1][1]); f = F.Feed.compose(copy.deepcopy(im), None)
        h2 = AU.DurableAuthority.load(f.authority_store, A.B79.art(), A.B79.cart()); h2.mutate_program(A.B79.RA, revoked=True); h2.mutate_program(A.B79.RA, revoked=False)
        try: f.resume(ev); out = None
        except Refusal as e: out = e.code
        self.assertEqual(out, "SIM_AUTHORITY_EVIDENCE_OLDER_THAN_THE_IMAGE_HELD")      # the running hold cannot proceed on the pre-revoke evidence
        g = F.Feed.compose(copy.deepcopy(f.images()), None); log1 = AU.DurableAuthority.read_log(F._mk(g.images()["authority"])); self.assertEqual((len(log0), len(log1)), (len(log0), len(log0) + 2))      # the revoke and the restore are DURABLE history
        calls = g.resume(g.w.auth.evidence()); self.assertEqual(g.w.auth.evidence().epoch, ev.epoch + 2); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED")      # fresh open at the latest epoch proceeds and carries the later epoch: not a reset to the old one
    def test_4_a_revoked_program_at_open_is_held_and_not_resumed(self):
        t = tempfile.mkdtemp(); d = os.path.join(t, "run"); run_main(["run", d]); im = F.load_images(json.load(open(os.path.join(d, "cut_recorded", "images.json")))); f = F.Feed.compose(copy.deepcopy(im), None)
        h2 = AU.DurableAuthority.load(f.authority_store, A.B79.art(), A.B79.cart()); h2.mutate_program(A.B79.RA, revoked=True); g = F.Feed.compose(copy.deepcopy(f.images()), None); before = g.images()
        e = None
        try: g.resume(g.w.auth.evidence())
        except Refusal as x: e = x.code
        self.assertTrue(e is not None and "REVOKED" in e, e); self.assertEqual(g.images(), before)
if __name__ == "__main__": unittest.main()
