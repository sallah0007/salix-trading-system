"""R82 priority: the derivation is bound to the SEALED member, and everything after it is rechecked BEFORE effect. Reproduces the Manager's R81 breaks (cross-store snapshot+payload, replaced inputs under an old proof, unused program digest, cached Derived after revocation, late admission changing a decided view, per-row snapshot of another store) and closes them on the new opt-in path (`candidate_s3a.sim_chain.SimValueChain` + `tracker.sim_value_chain`). Historical R81 routes (`test_r81_*` consumers without the guard) are LABELLED unchanged: the Gateway's per-row snapshot check is still optional and does not compare member identity (R81 matrix test_2); the SIM guard is the external bridge.
SIMULATION; CODER_AUTHORED_EXECUTION. Independent arithmetic oracle: the literals 113.0 / 993.0 / 128.0 are written here, never computed by the program evaluator or the materializer."""
import dataclasses as dc
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.tracker import sim_value_chain as V
from . import r81_world as W, test_r79_binding_snapshots as B79
from .test_r81_fw_ml_matrix import snap
from .test_r81_value_chain import bits

def code(f):
    try: f()
    except Refusal as e: return e.code
def mk(x, y):
    w = W.Chain(); w.setUp(); w.go([("P1", x, y, 8, 20)]); return w
def kinds(w): return (len(w.a.raws["B"]._d), len(w.a.rig.store._i._d))

class Sealed:
    def setUp(self): self.A, self.B, self.C = mk(110., 3.), mk(990., 3.), mk(100., 13.)

import unittest
class T(Sealed, unittest.TestCase):
    def test_1_cross_store_snapshot_and_payload_are_refused_both_ways_and_the_matching_pair_passes(self):
        for sc, pc in ((self.A, self.B), (self.B, self.A), (self.A, self.C)):
            self.assertEqual(code(lambda: V.derive_inputs(pc.obs, sc.adapter(), instrument="XAUUSD", timeframe="H1", query_asof=20, fence=20, held_inputs=W.HI, decoder=W.decoder, rights_port=W.rights_allowed, input_names=("x", "y"))), "SIM_SEALED_MEMBER_NOT_IN_PAYLOAD_SOURCE")
        d = V.derive_inputs(self.A.obs, self.A.adapter(), instrument="XAUUSD", timeframe="H1", query_asof=20, fence=20, held_inputs=W.HI, decoder=W.decoder, rights_port=W.rights_allowed, input_names=("x", "y")); self.assertEqual((d.inputs, self.A.evaluate(d)[0]), ((("x", 110.0), ("y", 3.0)), 113.0))
    def test_2_replaced_inputs_under_an_old_proof_are_refused_and_nothing_is_evaluated(self):
        w = self.A; d = w.derive(); t = dc.replace(d, inputs=(("x", 666.0), ("y", 3.0))); calls = []
        from stage_a.composer.expression import evaluator as EV; orig = EV.evaluate; EV.evaluate = lambda *a, **k: calls.append(1) or orig(*a, **k)
        try: c = code(lambda: w.evaluate(t))
        finally: EV.evaluate = orig
        self.assertEqual((c, calls), ("SIM_DERIVED_DIFFERS_FROM_PINNED_RECHECK", [])); self.assertEqual(w.evaluate(d)[0], 113.0)                  # positive control: the untouched derivation evaluates
        for f in (dc.replace(d, binding_hash="0" * 64), dc.replace(d, snapshot_hash="0" * 64), dc.replace(d, selected=dc.replace(d.selected, payload=b"x=1.0;y=1.0;"))): self.assertIsNotNone(code(lambda: w.evaluate(f)))
        self.assertEqual(code(lambda: V.recheck(w.obs, w.obs, "not a Derived", decoder=W.decoder, rights_port=W.rights_allowed, input_names=("x", "y"))), "SIM_DERIVED_NOT_EXACT_TYPE")
    def test_3_the_row_binds_the_program_digest_and_the_pinned_input(self):
        w = self.A; d = w.derive(); o = w.consume("B", "p", 0, snapshot=snap(w, 22)); row = w.chain["B"][0][0]; pd = B79.Z.program_digest_of_bytes(B79.PA)[1]
        ok = lambda **k: V.consumed_row_problems(o["fw"].entry, d, 113.0, step_index=0, program_digest=k.get("pd", pd), row=k.get("row", row))
        self.assertEqual(ok(), ()); self.assertEqual(ok(pd=b"WRONG"), ("SIM_ROW_INPUT_BINDING_DIFFERS",))                                          # the digest is USED now (R81: ignored)
        other = mk(990., 3.).derive(); self.assertEqual(V.consumed_row_problems(o["fw"].entry, other, 113.0, step_index=0, program_digest=pd, row=row), ("SIM_ROW_INPUT_BINDING_DIFFERS",))
        self.assertEqual(code(lambda: d.input_hash(None, bits(113.0))), "SIM_INPUT_HASH_NEEDS_PROGRAM_DIGEST_AND_VALUE_BITS")
    def test_4_snapshot_guard_refuses_another_store_a_different_member_and_accepts_the_proved_later_snapshot_at_22(self):
        A, B = self.A, self.B; d = A.derive(); ch = A.chain_obj(); before = kinds(A)
        self.assertEqual(code(lambda: A.consume_checked("B", "x", 0, d, 113.0, snapshot=snap(B, 22))), "SIM_SNAPSHOT_FROM_ANOTHER_CORE"); self.assertEqual(kinds(A), before)         # refused BEFORE any consumer effect: no write
        out, probs = A.consume_checked("B", "ok", 0, d, 113.0, snapshot=snap(A, 22)); self.assertEqual(probs, {"fw": (), "ml": ()}); self.assertIsInstance(out["fw"], G.Binding); self.assertTrue(out["ml"].included)   # POSITIVE: derived at 20, delivered with a snapshot at 22
        self.assertEqual(out["fw"].entry.published_projection_bits, bits(113.0)); self.assertEqual(out["fw"].entry.canonical_transition_ref, out["ml"].bindings[0].entry.canonical_transition_ref)
        A.admit("P2", 5.0, 1.0, 21); self.assertEqual(code(lambda: ch.snapshot_guard(snap(A, 22), d)), "SIM_SNAPSHOT_MEMBER_DIFFERS_FROM_DERIVATION")      # a snapshot that now selects a newer parent is NOT the relation
    def test_5_same_value_different_input_and_timestamp_twins(self):
        A, C = self.A, self.C; da, dc_ = A.derive(), C.derive()
        self.assertEqual((A.evaluate(da)[0], C.evaluate(dc_)[0]), (113.0, 113.0)); self.assertNotEqual(da.binding_hash, dc_.binding_hash); self.assertNotEqual(da.input_hash(b"p", bits(113.0)), dc_.input_hash(b"p", bits(113.0)))
        self.assertEqual(code(lambda: A.consume_checked("B", "tw", 0, da, 113.0, snapshot=snap(C, 22))), "SIM_SNAPSHOT_FROM_ANOTHER_CORE")                     # same value, other store: refused
        A.admit("P1", 111.0, 3.0, 8); self.assertFalse(A.obs.observation_usable(da.selected.key))                                                         # a same-key, same-availability, different-payload twin makes the key AMBIGUOUS
        self.assertIsNotNone(code(lambda: A.derive())); self.assertEqual(code(lambda: A.evaluate(da)), "SIM_OBSERVATION_NOT_USABLE")                          # and the held derivation is refused at use too
    def test_6_rights_revoked_after_derivation_refuse_evaluation_and_new_consumption_but_not_the_saved_decision_replay(self):
        w = self.A; d = w.derive(); out, probs = w.consume_checked("B", "s", 0, d, 113.0, snapshot=snap(w, 22)); self.assertEqual(probs, {"fw": (), "ml": ()}); n = kinds(w)
        w.rights = lambda *a: V.RightsEvidence("REVOKED", 0, "REV")
        self.assertEqual(code(lambda: w.evaluate(d)), "SIM_RIGHTS_REVOKED"); self.assertEqual(code(lambda: w.consume_checked("B", "n", 0, d, 113.0, snapshot=snap(w, 22))), "SIM_RIGHTS_REVOKED"); self.assertEqual(kinds(w), n)    # no new decision written
        rep = w.consume("B", "s", 0, pending=False); self.assertEqual((rep["fw"], rep["ml"]), (out["fw"], out["ml"]))                                     # SAVED terminal decisions replay unchanged: they are NOT re-judged
        for bad in (lambda *a: None, lambda *a: (_ for _ in ()).throw(RuntimeError("down")), lambda *a: V.RightsEvidence("ALLOWED", 0, "")):
            w.rights = bad; self.assertIn(code(lambda: w.evaluate(d)), ("SIM_RIGHTS_EVIDENCE_MALFORMED", "SIM_RIGHTS_EVIDENCE_CALLBACK_RAISED"))
        w.rights = lambda *a: V.RightsEvidence("ALLOWED", 99, "late"); self.assertEqual(code(lambda: w.evaluate(d)), "SIM_RIGHTS_NOT_YET_EFFECTIVE")             # evidence effective after the decision as-of: no retroactive eligibility
    def test_7_late_admission_cannot_change_a_decided_view_pinned_rederivation_is_exact_and_a_fresh_view_is_held(self):
        w = self.B; d = w.derive(); ch = w.chain_obj(); ch.freeze(d); out, probs = w.consume_checked("B", "f", 0, d, 993.0, snapshot=snap(w, 22)); self.assertEqual(probs, {"fw": (), "ml": ()})
        w.admit("NEW", 123.0, 5.0, 10)
        self.assertEqual(w.chain_obj().derive(20).selected.bar_identity, "NEW")                                                                               # R81 behaviour reproduced: a FRESH view now selects NEW (128 vs 993) ...
        ch.frozen = dict(ch.frozen); self.assertEqual(code(lambda: (ch.freeze(d), ch.derive(20))), "SIM_HISTORICAL_VIEW_CHANGED_HELD")                       # ... the SIM chain HOLDS it (never silently re-selects; no admission timestamp is invented)
        pin, i = V.parse_pin_id(V.pin_id(d, 0)); again = V.rederive_pinned(w.obs, w.obs, pin, decoder=W.decoder, rights_port=W.rights_allowed, input_names=("x", "y")); self.assertEqual((again, w.evaluate(again)[0]), (d, 993.0))   # the exact pinned member
        self.assertEqual(ch.derive(20, new_view=True).selected.bar_identity, "NEW")                                                                        # an EXPLICIT new view is allowed and is a different derivation
        rep = w.consume("B", "f", 0, pending=False); self.assertEqual((rep["fw"], rep["ml"]), (out["fw"], out["ml"]))
    def test_8_declared_h4_dependency_is_held_when_missing_and_h1_only_is_the_positive(self):
        w = W.Chain(); w.setUp(); w.admit("P1", 110.0, 3.0, 8)                                                                                              # no H4 parent admitted
        self.assertEqual(w.chain_obj(required=("H1",)).derive(20).inputs[0], ("x", 110.0))                                                                   # H1-only positive
        self.assertEqual(code(lambda: w.chain_obj(required=("H1", "H4")).derive(20)), "SIM_REQUIRED_TIMEFRAME_VIEW_MISSING_HELD")
        w.admit("P4", 1.0, 1.0, 5, "H4"); self.assertEqual(w.chain_obj(required=("H1", "H4")).derive(20).required, ("H1", "H4"))
    def test_9_selection_changing_during_the_read_is_refused_not_mixed(self):
        w = self.A; ad = w.adapter(); real = ad.resolve
        def resolve(**kw):
            r = real(**kw); w.admit("P1", 4242.0, 3.0, 8); return r                                                                                          # an ambiguity is admitted AFTER the snapshot is sealed and BEFORE the payload is read
        ad.resolve = resolve
        self.assertEqual(code(lambda: V.derive_inputs(w.obs, ad, instrument="XAUUSD", timeframe="H1", query_asof=20, fence=20, held_inputs=W.HI, decoder=W.decoder, rights_port=W.rights_allowed, input_names=("x", "y"))), "SIM_OBSERVATION_NOT_USABLE")

    def test_10_rights_evidence_for_another_scope_or_that_changes_over_time_is_refused_at_every_fresh_use(self):
        w = mk(110., 3.); d = w.derive()
        w.rights = lambda *a: V.RightsEvidence("ALLOWED", 0, "ev", ("EURUSD", "H1")); self.assertEqual(code(lambda: w.evaluate(d)), "SIM_RIGHTS_WRONG_SCOPE"); self.assertEqual(code(lambda: w.derive()), "SIM_RIGHTS_WRONG_SCOPE")
        w.rights = lambda *a: V.RightsEvidence("ALLOWED", 0, "ev", ("XAUUSD", "H1")); self.assertEqual(w.evaluate(w.derive())[0], 113.0)                            # positive: the right scope
        w.rights = lambda *a: V.RightsEvidence("ALLOWED", 0, "ev-2", ("XAUUSD", "H1")); self.assertEqual(code(lambda: w.evaluate(d)), "SIM_DERIVED_DIFFERS_FROM_PINNED_RECHECK")   # a DIFFERENT evidence id than the one the derivation was pinned to is a change, refused at recheck
        w.rights = lambda *a: V.RightsEvidence("DENIED", 0, "ev", ("XAUUSD", "H1")); self.assertEqual(code(lambda: w.evaluate(d)), "SIM_RIGHTS_DENIED")
