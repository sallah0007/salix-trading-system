"""R103 S2 explicit opt-in STRICT recovery path (B03 B11-16 B21/23; SIM; CODER_AUTHORED_EXECUTION; `qualified` False; Option B: NO durable intent / cross-process exclusion / provenance is appointed).
DECISION TABLE (extended BEFORE the code; R101/R102 tables stand). Mode source x expectation x witness, at creation / compose / open_replay / reopen:
  plan selects strict (config `strict_loss` True, written ONLY when True so legacy plans are byte-identical) ... the recorder is strict on creation, `Feed._recorder`, compose, reopen/resume and a cold process (one definition) and the mode is LOCKED (a later toggle is a typed hold).
  independent expectation True, plan legacy / dropped / flipped ..... typed hold SIM_FEED_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD (no silent downgrade); expectation False vs a strict plan: the same hold (no silent upgrade).
  strict plan without the pre-damage witness, its source, or a source that no longer verifies it ... typed hold; no recorder is returned.
  no expectation ................................................................ the mode is the plan's own and is labelled PLAN_ONLY / LEGACY_ABSENT: never an independent binding, never a joint claim.
  open_replay(expect_strict_loss=...) compares the OPENED world's recorder, not a value the image or compose reports about itself.
  strict loss recovery: the R102 table (valid -> exact witnessed legacy bytes; revoked at use / false / empty / no-op / foreign -> typed hold; deleted again -> exact retry) is unchanged; a wrapper installed BEHIND the condition layer is refused by the R103 native insertion before any write.
  foreign bytes are never erased; nothing is deleted; no retention authority is created.
NAMED LIMITS: the pre-damage witness here is a TEST input standing for an independently held one; no real provenance is appointed; cross-process exclusion is not provided; a strict flag written into a legacy image's plan by the test is a TEST construction (creation is covered by test_2)."""
import copy, json, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC, sim_open as O, sim_prerequisites as PQ
from . import test_r99_new_effect as W
from . import test_r102_recording as R
IMG = W.IMG
def strict_plan(img):
    img = copy.deepcopy(img); k = next(x for x in img["ledger"] if x.startswith("sim-feed/plan/")); p = json.loads(img["ledger"][k]); p["config"]["strict_loss"] = True
    img["ledger"][k] = F._dump(p) if isinstance(img["ledger"][k], bytes) else F._dump(p).decode("ascii"); return img
def code(fn, *a, **k):
    try: fn(*a, **k); return None
    except Refusal as e: return e.code
def wit(): w, src = W.states()["valid"]; return w, src
class Creation(unittest.TestCase):
    def test_1_the_default_plan_is_byte_identical_and_strict_is_written_only_when_selected(self):
        a = F.Feed.new(); a.run(); b = F.Feed.new(config={"strict_loss": True}); b.run()
        pa = json.loads(a.ledger_store._d[a.plan_key][0]); pb = json.loads(b.ledger_store._d[b.plan_key][0])
        self.assertNotIn("strict_loss", pa["config"]); self.assertIs(pb["config"]["strict_loss"], True)
        self.assertEqual({k: v for k, v in pb["config"].items() if k != "strict_loss"}, pa["config"])
    def test_2_creation_selects_the_recorder_mode_and_locks_it(self):
        for cfg, want in ((None, False), ({"strict_loss": True}, True)):
            f = F.Feed.new(config=cfg); self.assertIs(f.rec.strict_loss, want)
        self.assertEqual(code(setattr, f.rec, "strict_loss", False), "SIM_RECORDING_STRICT_MODE_IS_LOCKED_HELD"); self.assertIs(f.rec.strict_loss, True)
        for bad in (1, "yes", None, 0):
            self.assertEqual(code(F.Feed.new, config={"strict_loss": bad}), "SIM_FEED_CONFIG_MALFORMED_HELD", bad)
class Compose(unittest.TestCase):
    def test_3_a_strict_plan_needs_the_verified_pre_damage_witness_and_binds_the_mode(self):
        img = strict_plan(IMG); w, src = wit()
        self.assertEqual(code(F.Feed.compose, copy.deepcopy(img)), "SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD")
        self.assertEqual(code(F.Feed.compose, copy.deepcopy(img), historical=w), "SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD")
        w2, rev = W.states()["revoked"]; self.assertEqual(code(F.Feed.compose, copy.deepcopy(img), historical=w2, witness_source=rev), "SIM_FEED_STRICT_MODE_NEEDS_THE_VERIFIED_PRE_DAMAGE_WITNESS_HELD")
        g = F.Feed.compose(copy.deepcopy(img), historical=w, witness_source=src); self.assertEqual((g.rec.strict_loss, g.strict_basis), (True, "PLAN_ONLY"))
        g = F.Feed.compose(copy.deepcopy(img), historical=w, witness_source=src, expect_strict_loss=True); self.assertEqual((g.rec.strict_loss, g.strict_basis), (True, "EXPECTED_INDEPENDENT")); self.assertEqual(code(setattr, g.rec, "strict_loss", False), "SIM_RECORDING_STRICT_MODE_IS_LOCKED_HELD")
    def test_4_no_silent_downgrade_or_upgrade_a_dropped_or_flipped_flag_is_held_against_the_independent_expectation(self):
        w, src = wit()
        self.assertEqual(code(F.Feed.compose, copy.deepcopy(IMG), historical=w, witness_source=src, expect_strict_loss=True), "SIM_FEED_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD")      # legacy / dropped
        self.assertEqual(code(F.Feed.compose, strict_plan(IMG), historical=w, witness_source=src, expect_strict_loss=False), "SIM_FEED_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD")      # no silent upgrade
        g = F.Feed.compose(copy.deepcopy(IMG), historical=w, witness_source=src); self.assertEqual((g.rec.strict_loss, g.strict_basis), (False, "LEGACY_ABSENT"), "no expectation: legacy and labelled so, never an independent binding")
        for bad in (1, "True", 0, [True]):
            self.assertEqual(code(F.Feed.compose, copy.deepcopy(IMG), historical=w, witness_source=src, expect_strict_loss=bad), "SIM_FEED_STRICT_EXPECTATION_MALFORMED_HELD", bad)
    def test_5_removal_control_without_the_mode_check_a_downgraded_image_composes_again(self):
        keep = F._check_strict; w, src = wit(); F._check_strict = lambda *a, **k: None
        try: g = F.Feed.compose(copy.deepcopy(IMG), historical=w, witness_source=src, expect_strict_loss=True)
        finally: F._check_strict = keep
        self.assertIs(g.rec.strict_loss, False, "with the check removed a downgrade is accepted: test_4 fails without it")
def open_cold(img, w0, src, expect):
    """the Manager recipe: pre-damage witness over the images, then the ACTUAL open_replay with a compose bound to the independent expectation"""
    cw = F.R.capture({n: F.R.inmemory_reader(F._mk(copy.deepcopy(i))) for n, i in img.items()}, witness_id="W-cold", namespace=F.NS, expected_roles=F.ROLES, transitions=F.TRANS)
    return O.open_replay(copy.deepcopy(img), cw, trusted_hash=cw.witness_hash, latest_hash=cw.witness_hash, expect_namespace=F.NS, compose=lambda st: F.Feed.compose(st, historical=w0, witness_source=src, expect_strict_loss=expect), readers_of=lambda x: x.readers(), expected_roles=F.ROLES, expect_strict_loss=expect).world
class Cold(unittest.TestCase):
    def lose(self, f, key): del f.rec._astore._d[key]
    def test_6_the_manager_cold_repro_default_recovers_different_bytes_and_explicit_strict_restores_the_witnessed_ones(self):
        w0, src = wit(); key = W.dkey(IMG)
        base = open_cold(copy.deepcopy(IMG), w0, src, None); b0 = R.raw(base.rec, key)
        self.lose(base, key); src.revoke(w0.source_id)
        self.assertEqual(R.call(base), "OK"); different = R.raw(base.rec, key); self.assertNotEqual(different, b0, "default legacy: a revoked witness does not stop a re-creation with DIFFERENT bytes (Manager repro, preserved)")
        w1, src1 = wit(); s = open_cold(strict_plan(IMG), w1, src1, True); self.assertIs(s.rec.strict_loss, True); self.lose(s, key); src1.revoke(w1.source_id)
        self.assertNotEqual(R.call(s), "OK"); self.assertIsNone(s.rec._astore.get(key), "revoked: held, zero bytes")
        w2, src2 = wit(); s2 = open_cold(strict_plan(IMG), w2, src2, True); self.lose(s2, key); self.assertEqual(R.call(s2), "OK"); self.assertEqual(R.raw(s2.rec, key), b0, "valid: the exact witnessed bytes, identical to the original")
    def test_7_open_replay_compares_the_opened_world_with_the_independent_expectation(self):
        w0, src = wit()
        self.assertEqual(code(open_cold, copy.deepcopy(IMG), w0, src, True), "SIM_FEED_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD")
        cw = F.R.capture({n: F.R.inmemory_reader(F._mk(copy.deepcopy(i))) for n, i in IMG.items()}, witness_id="W-c", namespace=F.NS, expected_roles=F.ROLES, transitions=F.TRANS)
        self.assertEqual(code(O.open_replay, copy.deepcopy(IMG), cw, trusted_hash=cw.witness_hash, latest_hash=cw.witness_hash, expect_namespace=F.NS, compose=lambda st: F.Feed.compose(st, historical=w0, witness_source=src), readers_of=lambda x: x.readers(), expected_roles=F.ROLES, expect_strict_loss=True), "CAND_OPEN_STRICT_MODE_DIFFERS_FROM_THE_EXPECTED_HELD", "a compose that ignores the expectation is caught by the opened world's own recorder")
    def test_8_first_and_repeated_restarts_reuse_the_mode_and_a_tampered_or_erased_plan_is_held(self):
        w0, src = wit(); key = W.dkey(IMG); s = open_cold(strict_plan(IMG), w0, src, True); again = open_cold(s.images(), w0, src, True); self.assertIs(again.rec.strict_loss, True)
        img = s.images(); k = next(x for x in img["ledger"] if x.startswith("sim-feed/plan/")); p = json.loads(img["ledger"][k]); p["config"].pop("strict_loss"); img["ledger"][k] = F._dump(p) if isinstance(img["ledger"][k], bytes) else F._dump(p).decode("ascii")
        self.assertNotEqual(code(open_cold, img, w0, src, True), None, "a tampered (dropped) flag is held against the independent expectation")
        img2 = s.images(); img2["audit"] = {}; got = code(open_cold, img2, w0, src, True); self.assertTrue(got is not None or open_cold(img2, w0, src, True).read()["status"] != "COMPLETE_VERIFIED", "an erased audit role is held or read as not complete, never a strict COMPLETE")
    def test_9_revoked_just_before_the_put_with_no_preinstalled_layer_is_held_with_zero_bytes(self):
        f, r, w, src, key = R.build(); real = r._astore.put_if_absent      # the R102 repro: NO PQ preinstalled; the wrapper revokes at the key
        def p(k, d):
            if k == key: src.revoke(w.source_id)
            return real(k, d)
        r._astore.put_if_absent = p
        got = R.call(f); self.assertNotEqual(got, "OK"); self.assertIsNone(r._astore.get(key), "nothing written")
if __name__ == "__main__": unittest.main()
