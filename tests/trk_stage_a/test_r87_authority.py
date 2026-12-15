"""R87 items 4-5 (SIM; CODER_AUTHORED_EXECUTION): authority is PRESERVED at restart and a fresh effect is serialized.  R86 baseline (Manager reproduction, recorded before the fix): revoking the program at `legFW_done` left all seven image roles byte-identical, and `Feed.compose` re-minted allowed authority, so `resume` gave FW REPLAY_CURRENT, ML FRESH, outcomes 5 -> 10, a recording and an issuance.  R87: the authority is its OWN durable role (`authority`, hash-linked non-repeating epochs); compose rebuilds it only from that role; a new effect needs the live head supplied from OUTSIDE the image; a same-thread mutation inside a commit is rejected."""
import copy, threading, time, unittest
from stage_a.errors import Refusal, UnknownCommit
from stage_a.candidate_s3a import sim_feed as F, sim_open as O, sim_authority as AU
RA, RC = F.A.B79.RA, F.A.B79.RC
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    except Exception as e: return "RAW:" + type(e).__name__
def run_with(at, fn):
    f = F.Feed.new()
    def st(label):
        if label == at: fn(f)
        f.cut(label)
    try: f.run(stages=st)
    except Refusal: pass
    return f
def cut_of(f, label): return [c for c in f.cuts if c[0] == label][0]
def open_cut(f, label):
    _, wit, img = cut_of(f, label)
    return O.open_replay(copy.deepcopy(img), wit, trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES).world
def epoch_of(img): return AU.DurableAuthority.read_log(F._mk(img["authority"]))[-1][0]["epoch"]
def counts(g): im = g.images(); return {k: len(im[k]) for k in ("outcomes", "issuer", "derived", "audit", "rows")}

class Restart(unittest.TestCase):
    def test_1_manager_repro_revocation_at_the_cut_is_in_the_image_and_the_resumed_effect_is_held(self):
        f = run_with("legFW_done", lambda f: f.w.auth.mutate_program(RA, revoked=True))
        self.assertEqual(epoch_of(cut_of(f, "legFW_done")[2]), 2); self.assertEqual(epoch_of(cut_of(f, "finalFW_before_receipt")[2]), 1)        # R86: byte-identical; R87: the revocation is a durable authority record the witness covers
        self.assertNotEqual(cut_of(f, "legFW_done")[2]["authority"], cut_of(f, "finalFW_before_receipt")[2]["authority"])
        g = open_cut(f, "legFW_done"); before = counts(g); ev = g.w.auth.evidence()
        self.assertEqual(code(g.resume, ev), "SIM_EFFECT_PROGRAM_REVOKED_HELD")      # R88: the joint effect gate fires first (the route own CAND_BOUND_ARTIFACT_REVOKED check stays as the second layer); self.assertEqual(counts(g), before); self.assertEqual((before["outcomes"], before["issuer"], before["derived"]), (5, 0, 0))   # R86 gave outcomes 10 + recording + issuance
    def test_2_revoked_at_the_cut_and_still_a_clean_pure_read_of_the_history(self):
        f = run_with("legFW_done", lambda f: f.w.auth.mutate_program(RA, revoked=True)); g = open_cut(f, "legFW_done"); b = copy.deepcopy(g.images()); rd = g.read()
        self.assertEqual((rd["status"], g.images() == b), ("INCOMPLETE", True)); self.assertIn("final:ML", rd["missing"]); self.assertEqual(rd["fields"]["finals"]["FW"]["value"], 1106.0)       # historical FW evidence stays identifiable with NO authority evidence
    def test_3_revoked_after_capture_before_reopen_needs_fresh_evidence_and_the_old_image_is_not_current(self):
        f = run_with("legFW_done", lambda f: None); g = open_cut(f, "legFW_done"); self.assertEqual(g.w.auth.evidence().epoch, 1)
        f.w.auth.mutate_program(RA, revoked=True); live = f.w.auth.evidence(); self.assertEqual(live.epoch, 2)       # the LIVE source moved after the capture; the image still says allowed
        b = copy.deepcopy(g.images()); self.assertEqual(code(g.resume, live), "SIM_AUTHORITY_IMAGE_NOT_CURRENT_HELD"); self.assertEqual(g.images(), b)
        self.assertEqual(code(g.resume, None), "SIM_AUTHORITY_EVIDENCE_NOT_SUPPLIED_HELD"); self.assertEqual(code(g.resume, g.w.auth.evidence()) , None)      # control: with evidence equal to the image's own head (what the live source said at capture) the resume is a DIFFERENT, explicit decision - see test_4 for why it is only meaningful when supplied from outside
    def test_4_the_image_never_authenticates_its_own_authority(self):
        f = run_with("legFW_done", lambda f: None); g = open_cut(f, "legFW_done"); own = g.w.auth.evidence()
        for bad in (AU.AuthorityEvidence(own.epoch, "f" * 64), AU.AuthorityEvidence(own.epoch + 1, own.digest), "epoch-1", 1, {"epoch": 1}):
            h = open_cut(f, "legFW_done"); self.assertIn(code(h.resume, bad), ("SIM_AUTHORITY_IMAGE_NOT_CURRENT_HELD", "SIM_AUTHORITY_EVIDENCE_MALFORMED_HELD"), bad)
    def test_5_older_evidence_is_refused_as_older(self):
        f = run_with("legFW_done", lambda f: f.w.auth.set_rights("ALLOWED", "rights-syn-2")); g = open_cut(f, "legFW_done"); self.assertEqual(g.w.auth.evidence().epoch, 2)
        old = AU.AuthorityEvidence(1, "0" * 64); self.assertEqual(code(g.resume, old), "SIM_AUTHORITY_EVIDENCE_OLDER_THAN_THE_IMAGE_HELD")
    def test_6_changed_ceiling_and_denied_rights_hold_the_new_effect(self):
        for what, fn in (("ceiling", lambda f: f.w.auth.mutate_ceiling(RC, current=False)), ("rights", lambda f: f.w.auth.set_rights("DENIED", "rights-denied-1"))):
            f = run_with("legFW_done", fn); g = open_cut(f, "legFW_done"); before = counts(g); c = code(g.resume, g.w.auth.evidence())
            self.assertIsNotNone(c, what); self.assertTrue(c.startswith(("CAND_", "SIM_")), (what, c)); self.assertEqual(counts(g), before, what)
    def test_7_revoke_then_restore_is_a_new_epoch_and_the_pre_revoke_evidence_is_never_current(self):
        f = run_with("legFW_done", lambda f: (f.w.auth.mutate_program(RA, revoked=True), f.w.auth.mutate_program(RA, revoked=False))); g = open_cut(f, "legFW_done")
        self.assertEqual(g.w.auth.evidence().epoch, 3); pre = AU.AuthorityEvidence(1, cut_of(f, "finalFW_before_receipt")[2]["authority"] and AU.DurableAuthority.read_log(F._mk(cut_of(f, "finalFW_before_receipt")[2]["authority"]))[0][1])
        self.assertEqual(code(g.resume, pre), "SIM_AUTHORITY_EVIDENCE_OLDER_THAN_THE_IMAGE_HELD")                         # ABA: same CONTENT as epoch 1, but never the same revision
        self.assertNotEqual(g.w.auth.evidence().digest, pre.digest); log = AU.DurableAuthority.read_log(F._mk(cut_of(f, "legFW_done")[2]["authority"])); self.assertEqual([r["program"] for r, _ in log], [{}, {"revoked": True}, {"revoked": False}])
        self.assertEqual(code(g.resume, g.w.auth.evidence()), "SIM_STRICT_FRESH_EFFECT_HELD:SIM_USE_BASIS_MOVED_SINCE_OPERATION_START")      # a restored approval is NEVER silently current: the operation began at epoch 1, the basis moved twice, so it needs a NEW operation (the route's own rule), whatever evidence is supplied
    def test_8_rights_version_is_the_non_repeating_epoch_never_a_reused_one(self):
        f = F.Feed.new(); a = f.w.auth; v1 = a.rights_port("k", None, 0, 0).version; a.set_rights("DENIED", "x"); a.set_rights("ALLOWED", "rights-syn-1"); v3 = a.rights_port("k", None, 0, 0)
        self.assertEqual((v1, v3.version, v3.state), (1, 3, "ALLOWED")); self.assertNotEqual(v1, v3.version)
    def test_9_absent_or_corrupt_authority_source_fails_closed(self):
        f = run_with("issued", lambda f: None); _, wit, img = cut_of(f, "issued"); bad = copy.deepcopy(img); del bad["authority"]
        self.assertEqual(code(O.open_replay, bad, wit, trusted_hash=wit.witness_hash, latest_hash=wit.witness_hash, expect_namespace=F.NS, compose=F.Feed.compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES), "CAND_RESTORE_STORE_SET_DIFFERS_HELD")
        self.assertEqual(code(AU.DurableAuthority.load, F._mk({}), F.A.B79.art(), F.A.B79.cart()), "SIM_AUTHORITY_SOURCE_ABSENT_HELD")
        for label, edit in (("gap", lambda s: s.__setitem__("sim-auth/log/%020d" % 3, s["sim-auth/log/%020d" % 1])), ("garbage", lambda s: s.__setitem__("sim-auth/log/%020d" % 1, b"{}")), ("foreign key", lambda s: s.__setitem__("sim-auth/log/x", b"{}"))):
            im = dict(img["authority"]); edit(im); self.assertEqual(code(AU.DurableAuthority.load, F._mk(im), F.A.B79.art(), F.A.B79.cart()), "SIM_AUTHORITY_LOG_INVALID_HELD", label)
        self.assertEqual(code(f.w.auth.put_program, F.A.B79.art()), "SIM_AUTHORITY_PUT_REFUSED_HELD")                  # compose can no longer re-mint allowed authority
    def test_10_lost_acknowledgement_is_reconciled_by_the_exact_key_and_retry_is_safe(self):
        f = F.Feed.new(); st = f.authority_store; st.lose_ack_on_next_write = True; f.w.auth.mutate_program(RA, revoked=True)
        self.assertEqual(f.w.auth.evidence().epoch, 2); self.assertEqual(AU.DurableAuthority.load(st, F.A.B79.art(), F.A.B79.cart()).evidence(), f.w.auth.evidence())          # landed exactly once
        st.drop_next_write = True; self.assertEqual(code(f.w.auth.mutate_program, RA, revoked=False), "SIM_AUTHORITY_WRITE_UNKNOWN_HELD"); self.assertEqual(f.w.auth.evidence().epoch, 2)   # a write that did NOT land never advances memory

class Serialization(unittest.TestCase):
    def _use(self):
        f = F.Feed.new(); w, r = f.w, f.r; steps = []
        for i, (bar, x, y, av, fence) in enumerate(f.steps):
            w.admit(bar, x, y, av); w.admit("P4", 1.0, 1.0, 5, "H4"); d = r.derive(fence); v, _ = r.evaluate(d); steps.append((d, v))
        return f, w, r, steps
    def test_11_same_thread_mutation_inside_a_row_effect_callback_is_rejected_and_the_row_still_commits(self):
        f = F.Feed.new(); w, r = f.w, f.r; bar, x, y, av, fence = f.steps[0]; w.admit(bar, x, y, av); w.admit("P4", 1.0, 1.0, 5, "H4"); d = r.derive(fence); v, _ = r.evaluate(d)
        real = r.ports["commit_row"]; seen = []
        def cb(i, dd, vv):
            seen.append(code(w.auth.mutate_program, RA, revoked=True)); return real(i, dd, vv)
        r.ports["commit_row"] = cb; h = r.record(0, d, v); self.assertEqual(seen, ["SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD"]); self.assertEqual(w.auth.evidence().epoch, 1); self.assertTrue(h)
    def test_12_another_thread_waits_for_the_row_effect_and_lands_strictly_after_it(self):
        f = F.Feed.new(); w, r = f.w, f.r; bar, x, y, av, fence = f.steps[0]; w.admit(bar, x, y, av); w.admit("P4", 1.0, 1.0, 5, "H4"); d = r.derive(fence); v, _ = r.evaluate(d)
        real = r.ports["commit_row"]; order = []; t = threading.Thread(target=lambda: (w.auth.mutate_program(RA, revoked=True), order.append("mutated")))
        def cb(i, dd, vv):
            t.start(); time.sleep(0.2); order.append("blocked" if t.is_alive() else "NOT_BLOCKED"); out = real(i, dd, vv); order.append("committed"); return out
        r.ports["commit_row"] = cb; r.record(0, d, v); t.join(5); self.assertEqual(order, ["blocked", "committed", "mutated"]); self.assertEqual(w.auth.evidence().epoch, 2)
    def test_13_same_thread_mutation_inside_the_recording_save_is_rejected_and_nothing_deadlocks(self):
        f = F.Feed.new(); f.run(); d = f.d; real = f.r.evaluate; seen = []
        def ev(dd):
            seen.append(code(f.w.auth.mutate_program, RA, revoked=True)); return real(dd)
        f.r.evaluate = ev; fid, ap = f._approvals(d); f.rec.save_from_route(f.r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=ap)
        self.assertEqual(seen, ["SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD"]); self.assertEqual(f.w.auth.evidence().epoch, 1)
    def test_14_a_rejected_mutation_is_not_applied_after_the_section_either(self):
        f = F.Feed.new(); a = f.w.auth
        with a.hold(): self.assertEqual(code(a.mutate_program, RA, revoked=True), "SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD")
        self.assertEqual(a.evidence().epoch, 1); a.mutate_program(RA, revoked=True); self.assertEqual(a.evidence().epoch, 2)        # outside the section the same call applies
if __name__ == "__main__": unittest.main()
