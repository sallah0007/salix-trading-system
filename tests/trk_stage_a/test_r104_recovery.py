"""R104 S1: exact recovery on the NORMAL connected paths of the FW/ML Feed AND the ML-only Feed (B11-B16 B21 B23 D10 D11 D15 D16 TR-07 TR-13 TR-14 TR-15; SIM; CODER_AUTHORED_EXECUTION; strict opt-in; `qualified` stays False).
FOUND on R103 `9f71c8ae` (tools/evidence/r104_repro_before.txt): the strict mode of R103 was reachable only through explicit arguments and covered the marker-less R94 decision only. The NORMAL current-format world (create, compose, resume, reopen) lost a decision and the default recovery re-created it from the supplied approvals (an exact retry OR a different operation with fresh ids), the default cold recovery re-created different bytes, an omitted expectation silently fell back to LEGACY_ABSENT, and a lost decision together with its output was indistinguishable from a first use even when an independent witness named it.
R104: `Feed.new_connected` / `Feed.compose_connected` / `sim_open.open_connected` (strict plan from the first write; the independent expectation is REQUIRED; the pre-damage witness is verified at open and again at every resume; legacy compose stays readable and is labelled LEGACY_ABSENT, never current-eligible); the witness gains a CURRENT-format label ("CUR"); a lost decision is restored ONLY as the exact witnessed bytes at the insertion, and a witnessed decision lost TOGETHER with its output is a typed hold. The witness here is a TEST-captured pre-damage witness (a SIM stand-in; no real provenance source is appointed)."""
import copy, hashlib, unittest
from stage_a.errors import Refusal, UnknownCommit
from stage_a.candidate_s3a import sim_feed as F, sim_ml_feed as MF, sim_recording as REC, sim_open as O
from . import test_r99_new_effect as W
from .test_r95_mlfeed import anc
KINDS = ("fw", "ml")
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def build(kind):
    f = F.Feed.new_connected() if kind == "fw" else MF.MlFeed.new_connected(); (f.run() if kind == "fw" else f.run(ancestry=anc()))
    cls = type(f); w = REC.HistoricalWitness.capture("W-R104-" + kind, f.rec._astore, include_current=True); src = REC.WitnessSource().pin(w); return f, cls, w, src
def reopen(cls, f, w, src, img=None):
    return cls.compose_connected(copy.deepcopy(f.images() if img is None else img), historical=w, witness_source=src, expect_strict_loss=True)
def dk(f): ks = f.rec._astore.list_prefix("sim-recording/decision/"); assert len(ks) == 1, ks; return ks[0]
def raw(f, k): d = f.rec._astore.get(k); return None if d is None else (d[0] if isinstance(d[0], bytes) else d[0].encode())
def save(f, ids=None, bump=0.0, args=None):
    ref, ver, inst, tf, formula, ot, wall, val, fver, sv = args or W.args(f)
    try: return f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, val + bump, approvals=W.appr(f, formula, fver, sv, ids), formula_version=fver, source_view=sv), None
    except Refusal as e: return None, e.code
    except UnknownCommit as e: return None, "UNKNOWN_COMMIT"
def sha(b): return None if b is None else hashlib.sha256(b).hexdigest()
class Exact(unittest.TestCase):
    def test_1_the_normal_connected_world_restores_a_lost_decision_as_the_exact_witnessed_bytes_on_both_feeds(self):
        for kind in KINDS:
            f, cls, w, src = build(kind); k = dk(f); good = raw(f, k); g = reopen(cls, f, w, src); self.assertEqual((g.connected, g.strict_basis, g.current_recovery()), (True, "EXPECTED_INDEPENDENT", "ELIGIBLE"), kind)
            del g.rec._astore._d[k]; self.assertEqual(g.read()["status"] in ("COMPLETE_VERIFIED",), False, kind)      # the loss is visible before the repair
            res, err = save(g); self.assertIsNone(err, (kind, err)); self.assertEqual(sha(raw(g, k)), sha(good), kind); self.assertEqual(g.read()["status"], "COMPLETE_VERIFIED", kind)
            b = copy.deepcopy(g.images()); res2, err2 = save(g); self.assertEqual((err2, g.images() == b), (None, True), kind)      # an exact replay writes nothing
    def test_2_a_missing_unbound_or_revoked_witness_or_an_omitted_false_or_malformed_expectation_opens_nothing_on_both_feeds(self):
        for kind in KINDS:
            f, cls, w, src = build(kind); img = copy.deepcopy(f.images())
            for name, kw, want in (("no witness", dict(historical=None, witness_source=None), "SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD"), ("unbound source", dict(historical=w, witness_source=REC.WitnessSource()), "SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD")):
                self.assertEqual(code(cls.compose_connected, copy.deepcopy(img), expect_strict_loss=True, **kw), want, (kind, name))
            rev = REC.WitnessSource().pin(w); rev.revoke(w.source_id); self.assertEqual(code(cls.compose_connected, copy.deepcopy(img), historical=w, witness_source=rev, expect_strict_loss=True), "SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD", kind)
            for bad in (None, False, 1, "True"): self.assertEqual(code(cls.compose_connected, copy.deepcopy(img), historical=w, witness_source=src, expect_strict_loss=bad), "SIM_FEED_CONNECTED_NEEDS_THE_INDEPENDENT_STRICT_EXPECTATION_HELD", (kind, bad))
    def test_3_revocation_after_open_holds_the_repair_and_the_resume_with_zero_bytes_and_restoration_by_a_new_pin_is_labelled(self):
        for kind in KINDS:
            f, cls, w, src = build(kind); k = dk(f); g = reopen(cls, f, w, src); del g.rec._astore._d[k]; src.revoke(w.source_id); b = copy.deepcopy(g.images())
            res, err = save(g); self.assertIn("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD", err or "", kind); self.assertEqual(g.images(), b, kind); self.assertTrue(g.current_recovery().startswith("HELD:"), (kind, g.current_recovery()))
            self.assertIn("SIM_FEED_CONNECTED_RECOVERY_NOT_CURRENT_HELD", code(g.resume, g.w.auth.evidence()) or "", kind) if kind == "fw" else self.assertIn("SIM_FEED_CONNECTED_RECOVERY_NOT_CURRENT_HELD", code(g.resume, g.w.auth.evidence(), anc()) or "", kind)
            self.assertEqual(g.images(), b, kind)
    def test_4_a_different_operation_or_changed_content_is_held_with_zero_bytes_never_recreated_as_if_exact(self):
        for kind in KINDS:
            for how in ("op", "value"):
                f, cls, w, src = build(kind); k = dk(f); g = reopen(cls, f, w, src); del g.rec._astore._d[k]; b = copy.deepcopy(g.images())
                res, err = save(g, ids=("C-OTHER", "P-OTHER") if how == "op" else None, bump=1.0 if how == "value" else 0.0)
                self.assertIsNotNone(err, (kind, how)); self.assertEqual(g.images(), b, (kind, how)); self.assertIsNone(raw(g, k), (kind, how))
    def test_5_conflicting_bytes_at_the_decision_key_or_a_witness_for_a_different_world_are_held_with_zero_bytes(self):
        for kind in KINDS:
            f, cls, w, src = build(kind); k = dk(f); g = reopen(cls, f, w, src); b0 = raw(g, k); g.rec._astore._d[k] = (b'{"op":"x"}', g.rec._astore._d[k][1]); b = copy.deepcopy(g.images())
            res, err = save(g); self.assertIsNotNone(err, kind); self.assertEqual(g.images(), b, kind)      # a conflicting present decision is never overwritten
            f2, cls2, w2, src2 = build(kind); other = REC.HistoricalWitness("W-OTHER", {k: ("CUR", "0" * 64)}); h = reopen(cls2, f2, other, REC.WitnessSource().pin(other)); del h.rec._astore._d[k]; b2 = copy.deepcopy(h.images()); res, err = save(h)
            self.assertIn("HELD", err or "", kind); self.assertEqual(h.images(), b2, kind)      # a witness whose digest is not these bytes restores nothing
    def test_6_a_witnessed_decision_lost_together_with_its_output_is_a_typed_hold_and_an_unwitnessed_first_use_is_unchanged(self):
        for kind in KINDS:
            f, cls, w, src = build(kind); k = dk(f); g = reopen(cls, f, w, src); a = W.args(g); del g.rec._astore._d[k]
            for kk in [x for x in g.derived_store._d if x.startswith("sim-recording/derived/")]: del g.derived_store._d[kk]
            b = copy.deepcopy(g.images()); res, err = save(g, args=a); self.assertIn("TOTAL_LOSS_OF_A_WITNESSED_DECISION_HELD", err or "", (kind, err)); self.assertEqual(g.images(), b, kind)
    def test_7_an_interrupted_restore_and_a_lost_acknowledgement_leave_nothing_or_the_exact_bytes_and_the_retry_is_exact(self):
        for kind in KINDS:
            for how in ("drop", "lost_ack"):
                f, cls, w, src = build(kind); k = dk(f); good = raw(f, k); g = reopen(cls, f, w, src); del g.rec._astore._d[k]; b = copy.deepcopy(g.images())
                if how == "drop": g.rec._astore.drop_next_write = True
                else: g.rec._astore.lose_ack_on_next_write = True
                res, err = save(g); self.assertIsNotNone(err, (kind, how)); after = raw(g, k)
                self.assertTrue(after is None or sha(after) == sha(good), (kind, how)); self.assertTrue(how != "drop" or g.images() == b, (kind, how))      # dropped: nothing; lost ack: either nothing or EXACTLY the witnessed bytes, never other bytes
                res2, err2 = save(g); self.assertIsNone(err2, (kind, how, err2)); self.assertEqual(sha(raw(g, k)), sha(good), (kind, how)); self.assertEqual(len(g.rec._astore.list_prefix("sim-recording/decision/")), 1, (kind, how))
    def test_8_repeated_restarts_reuse_the_exact_bytes_and_a_legacy_compose_of_the_same_image_is_readable_but_never_current_eligible(self):
        for kind in KINDS:
            f, cls, w, src = build(kind); k = dk(f); good = raw(f, k); g = reopen(cls, f, w, src); del g.rec._astore._d[k]; save(g)
            for _ in range(3):
                h = reopen(cls, g, w, src, img=g.images()); self.assertEqual((sha(raw(h, k)), h.current_recovery(), h.read()["status"]), (sha(good), "ELIGIBLE", "COMPLETE_VERIFIED"), kind); g = h
            self.assertEqual(code(cls.compose, copy.deepcopy(g.images())), "SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD", kind)      # a strict plan is never opened without the witness
            leg = cls.compose(copy.deepcopy(g.images()), historical=w, witness_source=src); self.assertEqual((leg.read()["status"], leg.connected, leg.strict_basis, leg.current_recovery()), ("COMPLETE_VERIFIED", False, "PLAN_ONLY", "LEGACY_ABSENT"), kind)      # legitimate read; PLAN_ONLY and never an approval
            self.assertEqual(code(setattr, g, "connected", False), "SIM_FEED_CONNECTED_MODE_IS_LOCKED_HELD", kind)
    def test_9_a_legacy_plan_or_a_flipped_flag_or_a_legacy_compose_callable_is_held_on_the_connected_reopen_and_the_connected_config_cannot_be_contradicted(self):
        for kind in KINDS:
            f0 = F.Feed.new() if kind == "fw" else MF.MlFeed.new(); (f0.run() if kind == "fw" else f0.run(ancestry=anc())); cls = type(f0); w0 = REC.HistoricalWitness.capture("W-LEG", f0.rec._astore, include_current=True)
            self.assertEqual(code(cls.compose_connected, copy.deepcopy(f0.images()), historical=w0, witness_source=REC.WitnessSource().pin(w0), expect_strict_loss=True), "SIM_FEED_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD", kind)      # the legacy plan: no silent upgrade
            self.assertEqual(code(cls.new_connected, config={"strict_loss": False}), "SIM_FEED_CONNECTED_CONFIG_CONTRADICTS_STRICT_HELD", kind)
    def test_10_the_connected_open_replay_requires_the_expectation_and_the_connected_compose_and_a_rollback_to_an_earlier_cut_cannot_silently_recreate_the_witnessed_decision(self):
        f, cls, w, src = build("fw"); img = copy.deepcopy(f.images())
        cw = F.R.capture({n: F.R.inmemory_reader(F._mk(copy.deepcopy(i))) for n, i in img.items()}, witness_id="W-cut", namespace=F.NS, expected_roles=F.ROLES, transitions=F.TRANS)
        def op(compose, expect):
            return code(O.open_connected, copy.deepcopy(img), cw, trusted_hash=cw.witness_hash, latest_hash=cw.witness_hash, expect_namespace=F.NS, compose=compose, readers_of=lambda x: x.readers(), expected_roles=F.ROLES, expect_strict_loss=expect)
        good = lambda st: F.Feed.compose_connected(st, historical=w, witness_source=src, expect_strict_loss=True)
        self.assertIsNone(op(good, True)); self.assertEqual(op(good, None), "CAND_OPEN_CONNECTED_NEEDS_THE_INDEPENDENT_STRICT_EXPECTATION_HELD"); self.assertEqual(op(good, False), "CAND_OPEN_CONNECTED_NEEDS_THE_INDEPENDENT_STRICT_EXPECTATION_HELD")
        legacy = lambda st: F.Feed.compose(st, historical=w, witness_source=src, expect_strict_loss=True); self.assertEqual(op(legacy, True), "CAND_OPEN_CONNECTED_REQUIRES_THE_CONNECTED_COMPOSE_HELD")
        # rollback: the world as it was BEFORE the decision existed, with the later witness: the witnessed decision is absent together with its output
        early = copy.deepcopy(img); k = dk(f)
        del early["audit"][k]
        for kk in [x for x in early["derived"] if x.startswith("sim-recording/derived/")]: del early["derived"][kk]
        g = F.Feed.compose_connected(early, historical=w, witness_source=src, expect_strict_loss=True); self.assertEqual(g.current_recovery(), "ELIGIBLE")
        ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f); b = copy.deepcopy(g.images())
        try: g.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, val, approvals=W.appr(f, formula, fver, sv, None), formula_version=fver, source_view=sv); out = None
        except Refusal as e: out = e.code
        self.assertIn("TOTAL_LOSS_OF_A_WITNESSED_DECISION_HELD", out or "", out); self.assertEqual(g.images(), b)
if __name__ == "__main__": unittest.main()
