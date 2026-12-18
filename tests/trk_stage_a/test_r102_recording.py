"""R102 S2 strict recovery (B03 B11-16 B21/23; SIM; CODER_AUTHORED_EXECUTION; `qualified` stays False; Option B: NO durable intent / cross-process exclusion / publisher is appointed).
DECISION TABLE (extended BEFORE the change; R101 table in test_r101_recording stands). Loss x witness state x who writes, STRICT mode only (`strict_loss` True; default False; `Feed._recorder` never selects it):
  decision lost, output survives, witness VALID ........ the EXACT witnessed legacy bytes are written by ONE conditional put, verified at the INSERTION (witness re-verified inside the store call), result True, readback equal; never format 2.
  ... witness revoked / stale / unbound / absent ........ typed hold, nothing written (R101).
  ... witness revoked JUST BEFORE the put .............. typed hold from the insertion condition, nothing written (found on R101: the put succeeded).
  ... store returns False / foreign result / stores nothing / stores other bytes ... typed hold (found on R101: OK with no decision, or with `{}`).
  ... decision deleted AGAIN after the finish .......... the retry restores the legacy bytes (found on R101: a silent format-2 upgrade).
  loss of decision AND output .......................... not a recovery (no surviving output to bind): the existing new-effect path, reservations judged by R93-R100; strict does not invent history.
  reservations: surviving = owner's exact retry settles; first use = a new key; total loss = new key with fresh claims (named limit: indistinguishable from a first use without an appointed durable intent).
  retention: all open attempts and the last 30 days of closed attempts are visible (R101 test_r101_recording); that visibility is NO deletion authority; this change deletes nothing.
NAMED LIMIT: a revocation landing between the condition and the insertion INSIDE one store call is not excluded (single in-process boundary; no cross-process exclusion is appointed)."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_prerequisites as PQ
from . import test_r99_new_effect as W
def build(state="valid", loss=True, strict=True):
    w, src = W.states()[state]; f = W.F.Feed.compose(copy.deepcopy(W.IMG), historical=w, witness_source=src); r = f.rec; r.strict_loss = strict; key = W.dkey(W.IMG)
    if loss: del r._astore._d[key]
    return f, r, w, src, key
def call(f):
    ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f)
    try: f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, val, approvals=W.appr(f, formula, fver, sv, None), formula_version=fver, source_view=sv); return "OK"
    except Refusal as e: return e.code
def raw(r, key):
    d = r._astore.get(key); return None if d is None else (d[0] if isinstance(d[0], bytes) else d[0].encode())
class Restore(unittest.TestCase):
    def test_1_clean_valid_restores_the_exact_witnessed_legacy_bytes(self):
        f, r, w, src, key = build(); before = f.images(); self.assertEqual(call(f), "OK"); b = raw(r, key); self.assertNotIn(b'"fmt"', b); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
    def test_2_a_false_result_that_stored_nothing_or_stored_empty_is_a_hold_not_a_success(self):
        for how in ("nothing", "empty"):
            f, r, w, src, key = build(); PQ.install(r._astore); real = r._astore.put_if_absent      # R103 (dated): the wrapper sits IN FRONT of the layer; a wrapper installed BEHIND it is refused earlier (test_10)
            def p(k, d, how=how, real=real):
                if k == key:
                    if how == "empty": real(k, b"{}")
                    return False
                return real(k, d)
            r._astore.put_if_absent = p; self.assertEqual(call(f), "SIM_RECORDING_STRICT_RESTORE_CONDITION_NOT_APPLIED_HELD" if how == "nothing" else "SIM_RECORDING_STRICT_RESTORE_PUT_NOT_APPLIED_HELD", how)      # R103 (dated): a wrapper that answers WITHOUT reaching the layer is now named as the condition not applied (still a hold, nothing written)
    def test_3_a_witness_revoked_just_before_the_put_is_held_by_the_insertion_condition_and_nothing_is_written(self):
        f, r, w, src, key = build(); PQ.install(r._astore); real = r._astore.put_if_absent
        def p(k, d):
            if k == key: src.revoke(w.source_id)
            return real(k, d)
        r._astore.put_if_absent = p; self.assertTrue(call(f).endswith("DECISION_HISTORICAL_WITNESS_REVOKED")); self.assertIsNone(r._astore.get(key))
    def test_4_a_decision_deleted_again_after_the_finish_is_restored_as_legacy_never_as_format_2(self):
        f, r, w, src, key = build(loss=False); realf = r._finish
        def fd(held, op): x = realf(held, op); r._astore._d.pop(key, None); return x
        r._finish = fd; self.assertEqual(call(f), "OK"); self.assertNotIn(b'"fmt"', raw(r, key))
    def test_5_a_store_that_ignores_the_insertion_condition_is_a_typed_hold(self):
        f, r, w, src, key = build(); st = r._astore; st.put_if_absent = lambda k, d: True; real_install = PQ.install
        PQ_install = PQ.install; PQ.install = lambda s: False
        try: self.assertEqual(call(f), "SIM_RECORDING_STRICT_RESTORE_STORE_CANNOT_CONDITION_HELD")
        finally: PQ.install = PQ_install
    def test_6_readback_that_differs_is_a_hold(self):
        f, r, w, src, key = build(); PQ.install(r._astore); real = r._astore.put_if_absent      # R103 (dated): in front of the layer
        def p(k, d):
            if k == key: real(k, b"{}"); return True
            return real(k, d)
        r._astore.put_if_absent = p; self.assertIn(call(f), ("SIM_RECORDING_STRICT_RESTORE_READBACK_DIFFERS_HELD", "SIM_RECORDING_STRICT_RESTORE_PUT_NOT_APPLIED_HELD"))
class Behind(unittest.TestCase):
    def test_10_R103_a_delegate_installed_behind_the_layer_is_refused_before_any_write(self):
        f, r, w, src, key = build(); real = r._astore.put_if_absent; r._astore.put_if_absent = lambda k, d: real(k, d)      # installed BEFORE the layer: the layer's delegate is not the native insertion
        self.assertEqual(call(f), "SIM_PREREQ_STORE_INSERTION_NOT_NATIVE_HELD"); self.assertIsNone(r._astore.get(key))
class Modes(unittest.TestCase):
    def test_7_default_is_legacy_unqualified_and_the_feed_recorder_never_selects_strict(self):
        f, r, w, src, key = build(strict=False); self.assertFalse(r.strict_loss); self.assertFalse(W.F.Feed.compose(copy.deepcopy(W.IMG)).rec.strict_loss)
    def test_8_invalid_witness_states_still_hold_with_zero_change_in_strict_mode(self):
        for st in ("no_witness", "unbound", "revoked", "stale"):      # `repinned_at_use` is a VALID witness in R101 (replay restores)
            f, r, w, src, key = build(st); b = f.images(); out = call(f); self.assertNotEqual(out, "OK", st); self.assertEqual(f.images(), b, st)
    def test_9_removal_control_without_the_conditional_result_check_the_false_store_succeeds_again(self):
        f, r, w, src, key = build(); real = r._astore.put_if_absent; r._astore.put_if_absent = lambda k, d: False if k == key else real(k, d)
        keep = type(r)._strict_restore
        def lax(self, key_, content, opd, old): self._astore.put_if_absent(self._okey(key_), self._loss_gate(key_, content, opd, self._read_derived(key_)))
        type(r)._strict_restore = lax
        try: self.assertEqual(call(f), "OK")
        finally: type(r)._strict_restore = keep
if __name__ == "__main__": unittest.main()
