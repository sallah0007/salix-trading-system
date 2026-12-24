"""R81 priority: ONE executable opt-in SIM chain through real boundaries, from bytes admitted into the Core to the value delivered to BOTH consumers on the strict-settlement route (legacy shortcut OFF; R80 synthetic 54/60/2/1/62). SIMULATION ONLY; CODER_AUTHORED_EXECUTION.
DERIVED: observation selection, exact payload bytes, decoded x and y, program output (the existing R80 joint-bound candidate evaluator), the row input hash, the row, its verification (re-derived at verification time), acceptance, publication, and both consumer outputs.
SUPPLIED (stay supplied): the decoder (`r81_world.decoder`, SYNTHETIC, not a wire format), rights evidence, completeness/watermark ports, program bytes (`x+y`), ceiling, SimJointAuthority, row profile/codec/step function (`acc += x`), clocks.
EXPECTED VALUES are literals written here (113.0, 993.0 as big-endian doubles via struct); the materializer never computes them. Superseded as current: R80 S3 `test_1` (kept as history; it compared only identity fields and different steps)."""
import struct, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.tracker import sim_value_chain as V
from stage_a.core.tracker_core import NEW, REPEAT, CONFLICT
from . import r81_world as W, test_r79_binding_snapshots as B79
from .test_r53_row_route_delivery import code

def bits(x): return struct.pack(">d", x)
class _Base(W.Chain): pass
for _n in [n for n in dir(W.Chain) if n.startswith("test_")]: setattr(_Base, _n, None)

def refuses(case, c, f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: case.assertEqual(e.code, c); return
    case.fail("no refusal, wanted " + c)

class Chain(_Base):
    def run_one(self, x, y=3.0, tag=None):
        w = type(self)(); w.setUp(); w.go([("P1", x, y, 8, 20)]); return w, w.consume("B", "a", 0)
    def test_1_x_plus_y_110_vs_990_gives_113_vs_993_through_both_consumers_with_identical_program_and_step(self):
        w1, o1 = self.run_one(110.0); w2, o2 = self.run_one(990.0)
        for w, o, want, lit in ((w1, o1, bits(113.0), 113.0), (w2, o2, bits(993.0), 993.0)):
            self.assertEqual(w.values, [lit]); fw, ml = o["fw"], o["ml"]; self.assertIsInstance(fw, G.Binding); self.assertTrue(ml.included)
            self.assertEqual(fw.entry.published_projection_bits, want); self.assertEqual(ml.bindings[0].entry.published_projection_bits, want)        # the literal expected bits, never computed by the materializer
            self.assertEqual((fw.entry.step_index, ml.bindings[0].entry.step_index, fw.entry.published_projection_name), (0, 0, "acc"))
            pd = B79.Z.program_digest_of_bytes(B79.PA)[1]; row = w.chain["B"][0][0]      # R82: the bridge now also needs the program digest and the stored row
            self.assertEqual(V.consumed_row_problems(fw.entry, w.derive(20), lit, step_index=0, program_digest=pd, row=row), ()); self.assertEqual(V.consumed_row_problems(ml.bindings[0].entry, w.derive(20), lit, step_index=0, program_digest=pd, row=row), ())
        self.assertNotEqual(o1["fw"].delivered_feature_hash, o2["fw"].delivered_feature_hash); self.assertNotEqual(o1["fw"].entry.canonical_transition_ref, o2["fw"].entry.canonical_transition_ref)
        self.assertEqual((o1["fw"].entry.feature_id, o1["fw"].entry.quant_manifest_hash, o1["fw"].entry.materialization_version, o1["fw"].entry.step_index), (o2["fw"].entry.feature_id, o2["fw"].entry.quant_manifest_hash, o2["fw"].entry.materialization_version, o2["fw"].entry.step_index))   # identical program/feature identity and step
        self.assertEqual(B79.Z.program_digest_of_bytes(B79.PA)[1], B79.Z.program_digest_of_bytes(B79.PA)[1])
        self.assertEqual(V.consumed_row_problems(o1["fw"].entry, w2.derive(20), 993.0, step_index=0, program_digest=pd, row=w2.chain["B"][0][0]), ("SIM_DELIVERED_PROJECTION_DIFFERS_FROM_DERIVED_VALUE",))         # control: the bridge DETECTS a different world's value
    def test_2_different_data_with_equal_outputs_give_equal_values_but_different_provenance(self):
        wa, oa = self.run_one(110.0, 3.0); wb, ob = self.run_one(100.0, 13.0)                                   # 110+3 == 100+13 == 113
        self.assertEqual((wa.values, wb.values), ([113.0], [113.0])); self.assertEqual(oa["fw"].entry.published_projection_bits, ob["fw"].entry.published_projection_bits)
        ra, rb = wa.chain["B"][0][0], wb.chain["B"][0][0]; self.assertEqual(ra.state_tuple, rb.state_tuple); self.assertNotEqual(ra.input_refs_and_hashes[0][1], rb.input_refs_and_hashes[0][1])      # provenance (payload digest) differs, value equal
        self.assertNotEqual(wa.derive(20).selected.payload_digest, wb.derive(20).selected.payload_digest)
    def test_3_irrelevant_future_data_and_a_late_bar_change_nothing(self):
        w, o = self.run_one(110.0); before = (w.chain["B"][0][1].row_hash, o["fw"].delivered_feature_hash)
        w.admit("PF", 5000.0, 7.0, 40); w.admit("PL", 6000.0, 7.0, 20)                                           # available at 40 > fence 20 (future) and AT the fence (half-open: excluded)
        d = w.derive(20); self.assertEqual((d.selected.bar_identity, d.inputs), ("P1", (("x", 110.0), ("y", 3.0)))); self.assertEqual(w.evaluate(d)[0], 113.0)
        w2 = type(self)(); w2.setUp(); w2.admit("PF", 5000.0, 7.0, 40); w2.admit("PL", 6000.0, 7.0, 20); w2.go([("P1", 110.0, 3.0, 8, 20)]); self.assertEqual(w2.chain["B"][0][1].row_hash, before[0])         # a world that ALSO holds the future data builds the identical row
        self.assertEqual(w2.consume("B", "a", 0)["fw"].delivered_feature_hash, before[1])
    def test_4_row_provenance_cites_the_exact_admitted_bytes_and_snapshot(self):
        w, o = self.run_one(110.0); row = w.chain["B"][0][0]; d = w.derive(20); (ref, hh), = row.input_refs_and_hashes
        self.assertEqual(ref.target_id, V.pin_id(d, 0)); self.assertEqual(d.selected.payload, W.payload(110.0, 3.0))                      # the exact bytes admitted
        self.assertEqual(hh, d.input_hash(B79.Z.program_digest_of_bytes(B79.PA)[1], bits(113.0))); self.assertNotEqual(hh, d.input_hash(B79.Z.program_digest_of_bytes(B79.PA)[1], bits(114.0)))
        self.assertTrue(d.snapshot_hash); self.assertEqual(d.watermarks, (("H1", 20), ("H4", 9)))
    # ---- joint approval, rights, timeframe and source controls: each refuses BEFORE any row and with no evaluation ----
    def test_5_joint_approval_failures_hold_and_produce_no_value_or_row(self):
        w = type(self)(); w.setUp(); w.admit("P1", 110.0, 3.0, 8); w.admit("P4", 1.0, 1.0, 5, "H4"); d = w.derive(20); evals = []
        from stage_a.composer.expression import evaluator as EV; orig = EV.evaluate; EV.evaluate = lambda *a, **k: evals.append(1) or orig(*a, **k)
        try:
            self.assertEqual(w.evaluate(d)[0], 113.0); n0 = len(evals)
            w.auth.mutate_program(B79.RA, revoked=True); self.assertEqual(code(w.evaluate, d), "CAND_BOUND_ARTIFACT_REVOKED"); self.assertEqual(len(evals), n0)            # revoked: refused, no evaluation
            w.auth.mutate_program(B79.RA, revoked=False); self.assertEqual(w.evaluate(d)[0], 113.0)                         # restored pass
            w.auth.mutate_ceiling(B79.RC, current=False); self.assertEqual(code(w.evaluate, d), "CAND_BOUND_CEILING_ARTIFACT_NOT_CURRENT"); w.auth.mutate_ceiling(B79.RC, current=True); self.assertEqual(w.evaluate(d)[0], 113.0)
            class NoAuth:
                def resolve(self, *a): return None
            self.assertEqual(code(w.evaluate, d, auth=NoAuth()), "CAND_JOINT_RESOLVED_MALFORMED"); self.assertEqual(code(lambda: w.evaluate(d, auth=type("X", (), {"resolve": None})())), "CAND_JOINT_RESOLVER_MISSING")    # no coherent proof: held; no fallback to separate reads
        finally: EV.evaluate = orig
    def test_6_rights_absent_denied_revoked_not_yet_effective_and_malformed_hold_before_a_value(self):
        w = type(self)(); w.setUp(); w.admit("P1", 110.0, 3.0, 8); w.admit("P4", 1.0, 1.0, 5, "H4")
        R_ = V.RightsEvidence
        for state, c in (("DENIED", "SIM_RIGHTS_DENIED"), ("REVOKED", "SIM_RIGHTS_REVOKED")): refuses(self, c, w.derive, 20, rights=lambda k, f, a, s, st=state: R_(st, 0, "r"))
        refuses(self, "SIM_RIGHTS_NOT_YET_EFFECTIVE", w.derive, 20, rights=lambda k, f, a, s: R_("ALLOWED", 21, "r"))              # granted AFTER the decision as-of: no retroactive eligibility
        self.assertEqual(w.derive(20, rights=lambda k, f, a, s: R_("ALLOWED", 20, "r")).rights.effective_at, 20)                    # control: effective at the as-of is eligible
        for bad in (None, "ALLOWED", R_("MAYBE", 0, "r"), R_("ALLOWED", True, "r"), R_("ALLOWED", 0, "")): refuses(self, "SIM_RIGHTS_EVIDENCE_MALFORMED", w.derive, 20, rights=lambda k, f, a, s, b=bad: b)
        refuses(self, "SIM_RIGHTS_EVIDENCE_UNBOUND_HELD", V.derive_inputs, w.obs, w.adapter(), instrument="XAUUSD", timeframe="H1", query_asof=20, fence=20, held_inputs=W.HI, decoder=W.decoder, rights_port=None, input_names=("x", "y"))
        refuses(self, "SIM_PAYLOAD_DECODER_UNBOUND_HELD", V.derive_inputs, w.obs, w.adapter(), instrument="XAUUSD", timeframe="H1", query_asof=20, fence=20, held_inputs=W.HI, decoder=None, rights_port=w.rights, input_names=("x", "y"))
        for bad in ({"x": 1.0}, {"x": 1.0, "y": 2}, {"x": 1.0, "y": 2.0, "z": 3.0}, None): refuses(self, "SIM_DECODED_INPUTS_NOT_EXACT", w.derive, 20, decoder=lambda b, f, r=bad: r)
        try: w.go([("P1", 110.0, 3.0, 8, 20)], publish=())                                                                      # a row IS built for the allowed world (control)
        except Refusal: self.fail("control failed")
    def test_7_source_and_timeframe_controls_replay_conflict_missing_wrong_scope_incomplete_half_open(self):
        w = type(self)(); w.setUp(); r, k1 = w.admit("P1", 110.0, 3.0, 8); self.assertEqual(r, NEW); self.assertEqual(w.admit("P1", 110.0, 3.0, 8)[0], REPEAT)           # replay: same bytes, availability and vintage
        w.admit("P4", 1.0, 1.0, 5, "H4"); self.assertEqual(w.derive(20).inputs, (("x", 110.0), ("y", 3.0)))
        self.assertEqual(w.admit("P1", 990.0, 3.0, 8)[0], CONFLICT)                                                                  # same identity, different bytes
        self.assertEqual(code(w.derive, 20), "SNAPSHOT_FIELD_DISAGREES_WITH_OWNING_OBSERVATIONS")                         # held: ambiguous key, the conflicting bytes never reach a value
        w3 = type(self)(); w3.setUp(); w3.admit("P1", 110.0, 3.0, 8); w3.admit("P4", 1.0, 1.0, 5, "H4")
        self.assertEqual(code(V.derive_inputs, w3.obs, w3.adapter(pc=lambda k, f: False), instrument="XAUUSD", timeframe="H1", query_asof=20, fence=20, held_inputs=W.HI, decoder=W.decoder, rights_port=w3.rights, input_names=("x", "y")), "SIM_SNAPSHOT_NOT_RESOLVED_HELD")      # incomplete parent: held
        refuses(self, "SIM_SNAPSHOT_NOT_RESOLVED_HELD", V.derive_inputs, w3.obs, w3.adapter(), instrument="EURUSD", timeframe="H1", query_asof=20, fence=20, held_inputs=W.HI, decoder=W.decoder, rights_port=w3.rights, input_names=("x", "y"))      # wrong instrument: zero rows is not a completed search
        w3.admit("PE", 7.0, 1.0, 8, instrument="EURUSD"); self.assertEqual(w3.derive(20).inputs, (("x", 110.0), ("y", 3.0)))         # another instrument's bar is a different scope: never selected for XAUUSD
        self.assertEqual(code(w3.derive, 8), "SNAPSHOT_FIELD_DISAGREES_WITH_OWNING_OBSERVATIONS")                                # fence 8: the bar available at 8 is excluded (half-open)
        w4 = type(self)(); w4.setUp(); w4.admit("P4", 1.0, 1.0, 5, "H4"); w4.admit("P1", 110.0, 3.0, 25); self.assertEqual(code(w4.derive, 20), "SNAPSHOT_FIELD_DISAGREES_WITH_OWNING_OBSERVATIONS"); self.assertEqual(w4.derive(26, asof=26).inputs, (("x", 110.0), ("y", 3.0)))    # late arrival is invisible before 25
    def test_7b_a_missing_H4_parent_does_not_hold_a_resolved_H1_snapshot_REPORTED_GAP(self):
        w = type(self)(); w.setUp(); w.admit("P1", 110.0, 3.0, 8); d = w.derive(20); self.assertEqual(d.inputs, (("x", 110.0), ("y", 3.0)))          # OBSERVED: the snapshot needs only the requested timeframe's parent; the H4 watermark port is supplied, not proved. First broken edge for multi-timeframe completeness.
    def test_8_the_verifier_rederives_from_admitted_bytes_so_a_revoked_program_or_missing_source_blocks_acceptance(self):
        w = type(self)(); w.setUp(); w.build_chain("B", [("P1", 110.0, 3.0, 8, 20)]); h = w.chain["B"][0][1].row_hash
        w.auth.mutate_program(B79.RA, revoked=True)
        with self.assertRaises(Refusal): w.accept(h)                                                                                # verification could not re-derive: NOT accepted
        w.auth.mutate_program(B79.RA, revoked=False); res, rec = w.accept(h); self.assertEqual(res.status, "PASS")                  # restored pass
