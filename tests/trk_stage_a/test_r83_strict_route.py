"""R83 items 8-10 (SIM; CODER_AUTHORED_EXECUTION): the opt-in strict route `stage_a/candidate_s3a/sim_route.py` driven end to end (raw observation -> Core -> pinned derivation -> evaluation -> committed row -> acceptance -> publication -> actual Composition/Gateway) and its VALIDATION BEFORE EFFECT: required snapshot, wrong-row/transition-ref, decided-view pin (persisted), no outcome/pin/row writes on any refusal. Legacy unguarded routes are exercised as labelled characterizations."""
import copy, dataclasses as dc, struct, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.candidate_s3a import sim_route as SR
from stage_a.storage import object_store as OS, authority_class as AC
from stage_a.tracker import sim_value_chain as V
from . import r83_world as RW, test_r81_fw_ml_matrix as MX, test_r79_binding_snapshots as B79

class RouteWorld(RW.RouteWorld): pass
for _n in [n for n in dir(RW.RouteWorld) if n.startswith("test_")]: setattr(RouteWorld, _n, None)

KEY = "XAUUSD|H1|20|20"
AUD = {"audit_id": "A1", "purpose": "review", "scope": "XAUUSD|H1", "operation": "OP-NEW"}
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None
def world(x=110.0, y=3.0):
    w = RouteWorld(); w.setUp(); r, out = w.go_route((("P1", x, y, 8, 20),)); return w, r, out[0]
def counts(w): return (len(w.a.raws["B"]._d), len(w.a.rig.store._i._d), len(w.c._j._s._i._d))      # outcomes, rows/publication, Core journal (sealing a snapshot is a Core journal write: take the snapshot BEFORE the baseline)
def snap(w, f=22): return MX.snap(w, f)
PD = B79.Z.program_digest_of_bytes(B79.PA)[1]

class T(unittest.TestCase):
    def test_1_end_to_end_positive_delivers_both_consumers_with_oracle_bits_and_pins_the_decided_view(self):
        w, r, (d, v, h) = world(); self.assertEqual(v, 113.0); self.assertIsNone(r.ledger.get(KEY))
        o = r.use(d, v, 0, h, snapshot=snap(w)); self.assertIsInstance(o["FW"], G.Binding); self.assertTrue(o["ML"].included)
        want = struct.pack(">d", 110.0 + 3.0); self.assertEqual((o["FW"].entry.published_projection_bits, o["ML"].bindings[0].entry.published_projection_bits), (want, want))          # literal oracle
        p = r.ledger.get(KEY); self.assertEqual((p["state"], p["binding_hash"]), ("DECIDED", d.binding_hash))
    def test_2_missing_snapshot_is_refused_before_any_effect_unlike_the_unguarded_consume(self):
        w, r, (d, v, h) = world(); before = counts(w)
        self.assertEqual(code(r.use, d, v, 0, h, snapshot=None), "SIM_STRICT_SNAPSHOT_REQUIRED_HELD"); self.assertEqual(counts(w), before); self.assertIsNone(r.ledger.get(KEY))
        w2, r2, _ = world(); b2 = counts(w2)[0]; o = w2.consume("B", "a", 0); self.assertIsInstance(o["fw"], G.Binding); self.assertGreater(counts(w2)[0], b2)      # UNGUARDED legacy route (labelled): no snapshot, still delivers and adds records
    def test_3_wrong_row_value_step_or_unknown_row_is_refused_before_any_consumer_call(self):
        w, r, (d, v, h) = world(); sn = snap(w); before = counts(w)
        self.assertEqual(code(r.use, d, 114.0, 0, h, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:SIM_USE_VALUE_BITS_DIFFER_HELD")
        self.assertEqual(code(r.use, d, v, 1, h, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:SIM_STRICT_PUBLISHED_ROW_REFUSED:SIM_DELIVERED_STEP_DIFFERS")
        self.assertEqual(code(r.use, d, v, 0, "00" * 32, snapshot=sn), "SIM_STRICT_FRESH_EFFECT_HELD:PREDECESSOR_NOT_COMMITTED")                                                                              # the owning row store refuses an unknown row
        self.assertEqual(counts(w), before); self.assertIsNone(r.ledger.get(KEY))                                                                                                  # nothing written, no pin
        self.assertIsInstance(r.use(d, v, 0, h, snapshot=sn)["FW"], G.Binding)                                                                                                     # positive control: the same call with the right row delivers
    def test_4_manager_probe_equal_value_row_from_another_world_differs_in_the_transition_ref_and_is_detected(self):
        wa, ra, (da, va, ha) = world(110.0, 3.0); wc, rc, (dc_, vc, hc) = world(100.0, 13.0); self.assertEqual((va, vc), (113.0, 113.0))
        oa = ra.use(da, va, 0, ha, snapshot=snap(wa)); oc = rc.use(dc_, vc, 0, hc, snapshot=snap(wc)); self.assertNotEqual(oa["FW"].entry.canonical_transition_ref, oc["FW"].entry.canonical_transition_ref)
        pa, aa, rowa = ra.ports["published"](ha); pc, ac, rowc = rc.ports["published"](hc); ref = "SIM_DELIVERED_ENTRY_DIFFERS_FROM_PUBLISHED:canonical_transition_ref"
        self.assertEqual(V.consumed_row_problems(oc["FW"].entry, da, 113.0, step_index=0, program_digest=PD, row=rowa), ())            # the OLD partial bridge returns () for the other world's entry (labelled historical, unchanged)
        self.assertIn(ref, V.delivered_entry_problems(oc["FW"].entry, pa)); self.assertIn(ref, V.delivered_entry_problems(oc["ML"].bindings[0].entry, pa))
        self.assertEqual((V.delivered_entry_problems(oa["FW"].entry, pa), V.delivered_entry_problems(oa["ML"].bindings[0].entry, pa)), ((), ()))                                      # positive control
        swapped = dc.replace(oa["FW"].entry, canonical_transition_ref=oc["FW"].entry.canonical_transition_ref); self.assertEqual(V.delivered_entry_problems(swapped, pa), (ref,))          # replacing ONLY the ref is detected
        self.assertIn("SIM_PUBLISHED_ROW_DIFFERS_FROM_ACCEPTED_RECORD:canonical_transition_ref", V.published_row_problems(pc, aa, da, 113.0, step_index=0, program_digest=PD, row=rowa))   # the other world's published row against THIS accepted record
        self.assertEqual(V.published_row_problems(pa, aa, da, 113.0, step_index=0, program_digest=PD, row=rowa), ())
    def test_5_late_admission_never_changes_a_decided_view_on_the_route_and_the_pin_survives_a_fresh_service_and_a_copy(self):
        w, r, (d, v, h) = world(); sn0 = snap(w); r.use(d, v, 0, h, snapshot=sn0)
        w.admit("NEW", 123.0, 5.0, 10); fresh = w.derive(20); self.assertEqual((fresh.selected.bar_identity, w.evaluate(fresh)[0]), ("NEW", 128.0))                          # the UNGUARDED fresh selection changed to NEW (labelled)
        sn = snap(w); before = counts(w)
        self.assertEqual(code(r.use, fresh, 128.0, 0, h, snapshot=sn), "SIM_DECIDED_VIEW_CHANGED_HELD"); self.assertEqual(counts(w), before)                                         # refused BEFORE any record
        d2 = r.derive(20); self.assertEqual((d2.selected.bar_identity, d2.binding_hash, r.chain.evaluate_strict(d2)[0]), ("P1", d.binding_hash, 113.0))                                   # the route re-derives the PINNED members
        self.assertEqual(SR.PinLedger(w.ledger._s).get(KEY)["binding_hash"], d.binding_hash)                                                                                        # a fresh service over the same store
        s2 = OS.InMemoryObjectStore(); s2._d = copy.deepcopy(w.ledger._s._i._d); self.assertEqual(SR.PinLedger(AC.SimulationStore(s2)).get(KEY)["state"], "DECIDED")               # a copied/restored store
        self.assertEqual(code(r.use, d2, 113.0, 0, h, snapshot=sn, operation="OP-2"), "SIM_STRICT_FRESH_EFFECT_HELD:SIM_SNAPSHOT_MEMBER_DIFFERS_FROM_DERIVATION")                                                              # a snapshot sealed AFTER the late bar no longer contains the decided member: refused
        self.assertIsInstance(r.use(d2, 113.0, 0, h, snapshot=sn0)["FW"], G.Binding)                                                                                                # the pinned derivation still serves the decided window with its own snapshot
    def test_6_explicit_authorized_new_view_is_separate_auditable_and_cannot_overwrite_the_decision(self):
        w, r, (d, v, h) = world(); r.use(d, v, 0, h, snapshot=snap(w)); w.admit("NEW", 123.0, 5.0, 10); fresh = w.derive(20)
        self.assertEqual(code(r.derive, 20, new_view_audit=AUD), "SIM_VIEW_AUTHORIZATION_NOT_MATCHED_HELD")                                                                                            # no authorization recorded yet: still the pinned view
        rec = r.ledger.authorize_new_view(KEY, fresh.binding_hash, "A1", "late bar NEW reviewed", purpose="review", scope="XAUUSD|H1", operation="OP-NEW"); self.assertEqual(rec["from"], d.binding_hash)
        self.assertEqual(r.ledger.authorize_new_view(KEY, fresh.binding_hash, "A1", "late bar NEW reviewed", purpose="review", scope="XAUUSD|H1", operation="OP-NEW"), rec); self.assertEqual(code(r.ledger.authorize_new_view, KEY, fresh.binding_hash, "A1", "different", purpose="review", scope="XAUUSD|H1", operation="OP-NEW"), "SIM_VIEW_AUTHORIZATION_AUDIT_ID_REUSED")
        nv = r.derive(20, new_view_audit=AUD); self.assertEqual(nv.selected.bar_identity, "NEW")                                                                                    # separate, authorized derivation
        self.assertEqual(code(r.use, nv, 128.0, 0, h, snapshot=snap(w)), "SIM_DECIDED_VIEW_CHANGED_HELD"); self.assertEqual(r.ledger.get(KEY)["binding_hash"], d.binding_hash)          # it cannot produce a decision for the decided window; the pin is untouched
        self.assertEqual(code(r.ledger.authorize_new_view, "ABSENT", "x", "A", "r", purpose="p", scope="s", operation="o"), "SIM_NO_DECIDED_VIEW_TO_REPLACE")
    def test_7_pin_races_retries_malformed_records_and_independent_scopes(self):
        w, r, (d, v, h) = world(); L = r.ledger; L.pin("K", "h1", "p1"); self.assertEqual(L.pin("K", "h1", "p1")["state"], "PENDING"); self.assertEqual(code(L.pin, "K", "h2", "p2"), "SIM_DECIDED_VIEW_CHANGED_HELD")
        L.pin("K2", "h9", "p9"); self.assertEqual(L.decided("K2")["state"], "DECIDED"); self.assertEqual(L.decided("K2")["state"], "DECIDED")                                      # idempotent; another scope is independent
        L._s.put_if_absent(L._pk("BAD"), b"{bad"); self.assertEqual(code(L.get, "BAD"), "SIM_PIN_RECORD_MALFORMED_HELD")
        L._s.put_if_absent(L._pk("BAD2"), b'{"key":"BAD2","binding_hash":1,"pin":"x","state":"DECIDED"}'); self.assertEqual(code(L.get, "BAD2"), "SIM_PIN_RECORD_MALFORMED_HELD")
        sn = snap(w); r.use(d, v, 0, h, snapshot=sn); n = counts(w); self.assertIsInstance(r.use(d, v, 0, h, snapshot=sn)["FW"], G.Binding)                                                  # a retried use after success is idempotent on the pin
        self.assertEqual(L.get(KEY)["state"], "DECIDED")
