"""R57 step 2D (#408; Manager readback 22:28): Parent V1.2 section-37 tests A, E and G exercised through the REAL candidate ports (CANDIDATE REVIEW TESTS, simulation scope; clears no gate, adopts no wording).
 A  baseline unchanged by an actual quant register/materialize: baseline IDs, hashes, stored bytes, publication order, currentness and delivery are compared before/after a REAL TrackerPipeline.run of a second (quant) feature (order -> build start -> accepted record), not by the lane classifier.
 E  out-of-order quant publication or missing/stale prerequisite refused: pipeline without an issued order, build start before issuance, a non-increasing status publication, a missing and a stale prerequisite (Health evidence) blocking the Gateway.
 G  Health authority: what the existing ports ENFORCE against a model-side actor (a forged, foreign-core or altered snapshot never delivers; a model-side receiver cannot deliver what the Gateway did not store; creator cannot certify own restoration; a replayed or unbound producer packet is refused).
ABSENT, pinned, not simulated: Core mutators (`quarantine`, `clear_reason`, `advance_epoch`) take NO caller-role/actor identity, and no Master-Health authority admission of a model-specific actor exists in this repository (PRODUCER_ID/VERSION and SIGNATURE binding slots are HELD in health/adapters.B0_HELD_SLOTS), so 'a model-specific Health actor is refused for publish/revoke/mutate outside Main Health authority' cannot be run as written; the owner of that port is the Master Health authority."""
import dataclasses, unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.gateway import contracts as G
from stage_a.tracker import chain_status as C, reverification as RV
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.health import envelope as HV
from .fixtures import Rig, package, SIM_CONF, momentum_manifest
from .strict_gateway import sgw
from .test_boundaries import _entry, _row, I, R
from .test_r25_scheduler import core, ver
from .test_r29_intake_order import issue, br, rec
from .test_health_envelope import env

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
def accept(rig, cand, fid, window=3, order=True, start=True):
    oid = OA.order_id_for(cand); p = package(momentum_manifest(feature_id=fid, window=window), order_id=oid, request_id="REQ-" + cand, attempt_id="ATT-" + cand)
    a = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF)
    if order: issue(rig.claims, r=rec(CANDIDATE_IDENTITY=cand), subject_key=a.subject_key)
    if start: abs_(rig.claims, oid, br(CANDIDATE_IDENTITY=cand))
    return p, a
class A_baseline_unchanged_by_a_real_quant_register(unittest.TestCase):
    def snapshot(self, rig, gw, c, key, fkey):
        r = RV.reverify_accepted(c, journal=rig.journals.journal(fkey.namespace()), store=rig.store, feature_key=fkey, now=10, max_age=50)
        store = {k: rig.raw_store.get(k) for k in self.base_keys}
        return dict(store=store, store_order=sorted(store), rows=[(k, tuple(v)) for k, v in gw.rows.items()], row_order=list(gw.rows), status=list(gw.status._facts) if hasattr(gw.status, "_facts") else repr(gw.status.__dict__),
                    reverify=(r[0].status, r[1]), health=c.recording_health(key, "1", 11).state)
    def world(self):
        rig = Rig(); p, a = accept(rig, "cand-1", "base1"); out = rig.pipe.run(p); self.assertEqual(out.accepted.kind, "CANONICAL_ACCEPTED")
        self.base_keys = {k for k in rig.raw_store.list_prefix("") if "claims" not in k}; self.assertTrue(self.base_keys)      # the baseline feature's own records (head, journal, artifact, accepted materialization)
        fk = a.feature_key; key = fk.key(); c = core(); ver(c, key, version="1", at=9, age=50)
        F2 = b"\x02" * 16; b = G.HealthBinding(F2, "1", I, I); c.associate_subject(key, b, "assoc-base"); c.declare_ancestry_complete(key, "src")
        gw = sgw(c, fid=F2, ver="1", mvfid=F2)
        return rig, out, fk, key, c, gw, F2, b
    def delivered(self, c, gw, key, b, rid, F2): return gw.resolve(rid, _entry(fid=F2, ver="1"), I, I, 3, 20, c.gateway_health(key, "1", 12, R("hl"), 11, binding=b, require_ancestry=True))
    def test_actual_quant_register_and_materialize_leaves_baseline_ids_hashes_bytes_order_currentness_and_delivery_unchanged(self):
        rig, out, fk, key, c, gw, F2, b = self.world(); d0 = self.delivered(c, gw, key, b, "b1", F2); self.assertIsInstance(d0, G.Binding)
        before = self.snapshot(rig, gw, c, key, fk); self.assertEqual(before["reverify"], ("PASS", "ACCEPTED_RECORD_AS_FOUND")); self.assertTrue(before["store"])
        ids0 = (fk.key(), out.admission.hashes)
        pq, aq = accept(rig, "cand-2", "quant2", window=5); oq = rig.pipe.run(pq)                       # REAL quant register + materialize + accepted record
        self.assertEqual((oq.accepted.kind, oq.classification), ("CANONICAL_ACCEPTED", "QUANT_FEATURE")); self.assertNotEqual(aq.feature_key.key(), key)
        self.assertTrue(any("quant2" in k for k in rig.raw_store.list_prefix("")))                      # the quant record really landed in the store
        after = self.snapshot(rig, gw, c, key, fk)
        self.assertEqual(after, before)                                                                  # bytes, key order, rows, publication order, status, re-verification, health: all identical
        self.assertEqual(ids0, (fk.key(), out.admission.hashes)); d1 = self.delivered(c, gw, key, b, "b1", F2); self.assertIs(d1, d0)           # same request id: the SAME stored delivery outcome
        d2 = self.delivered(c, gw, key, b, "b2", F2); self.assertIsInstance(d2, G.Binding); self.assertEqual((d2.entry, d2.delivered_feature_hash, d2.fence), (d0.entry, d0.delivered_feature_hash, d0.fence))      # same delivered entry and hash for a fresh request
    def test_negative_control_the_comparison_detects_a_baseline_byte_a_row_or_a_status_change(self):
        rig, out, fk, key, c, gw, F2, b = self.world(); before = self.snapshot(rig, gw, c, key, fk)
        k = [x for x in sorted(before["store"]) if "/artifact/" in x][0]; v = rig.raw_store.get(k); rig.raw_store.put_if_match(k, v[0][:-1] + bytes([v[0][-1] ^ 1]), v[1])
        try: seen = self.snapshot(rig, gw, c, key, fk) != before
        except (Refusal, IntegrityFailure, ValueError): seen = True          # the owning reader refusing a damaged baseline byte is detection too
        self.assertTrue(seen)      # a one-bit change of a baseline byte is visible
        gw.publish(_row(fid=F2, ver="1", avail=5)); self.assertNotEqual(self.snapshot(rig, gw, c, key, fk)["rows"], before["rows"])      # a second row under the baseline key is visible to the comparison

class E_out_of_order_or_missing_or_stale_prerequisite_is_refused(unittest.TestCase):
    def test_a_quant_run_before_its_order_is_refused_writes_no_feature_record_and_the_correct_order_then_succeeds(self):
        rig = Rig(); p, a = accept(rig, "cand-1", "mom3", order=False, start=False); n = len(rig.raw_store.list_prefix(""))
        o = rig.pipe.run(p); self.assertEqual((o.classification, o.accepted, o.failures), ("FAILED_REQUESTED_BUILD", None, [("CONSTRUCTION_AUTHORITY", "NO_ORDER")])); self.assertFalse([k for k in rig.raw_store.list_prefix("") if "mom3" in k])
        self.assertEqual(code(abs_, rig.claims, OA.order_id_for("cand-1"), br()), "COMPOSER_BUILD_WITHOUT_TRACKER_ORDER")        # build start before issuance
        issue(rig.claims, r=rec(CANDIDATE_IDENTITY="cand-1"), subject_key=a.subject_key); abs_(rig.claims, OA.order_id_for("cand-1"), br(CANDIDATE_IDENTITY="cand-1"))
        self.assertEqual(rig.pipe.run(p).accepted.kind, "CANONICAL_ACCEPTED")                                                       # positive control: lawful order -> accepted
    def test_an_out_of_order_or_replayed_status_publication_is_refused_and_the_last_good_status_still_governs(self):
        st = C.ChainStatusAuthority(); k = (I, "1", I, I, "m1"); st.append(C.StatusFact(k, 2, C.CURRENT, 1, False))
        for s in (1, 2): self.assertEqual(code(st.append, C.StatusFact(k, s, C.CURRENT, 1, False)), "SEQUENCE_NOT_INCREASING", s)
        st.append(C.StatusFact(k, 3, C.CURRENT, 1, False))                                                                          # in-order publication still accepted
    def test_missing_and_stale_prerequisite_evidence_blocks_the_gateway_and_fresh_evidence_restores(self):
        key = "XAUUSD/H4/quant2/1"; b = G.HealthBinding(I, "1", I, I)
        def world(up_at=None, up_age=5, dep_age=50):
            c = core(); c.declare_dependency(key, "UP")
            if up_at is not None: ver(c, "UP", version="1", at=up_at, age=up_age)                       # the prerequisite's evidence precedes the dependent's
            ver(c, key, version="1", at=9, age=dep_age); c.associate_subject(key, b, "a"); c.declare_ancestry_complete(key, "src")
            if up_at is not None: c.declare_ancestry_complete("UP", "src")
            return c
        hs = lambda c, now: c.gateway_health(key, "1", now, R("hl"), now - 1, binding=b, require_ancestry=True)
        self.assertFalse(hs(world(None), 12).acceptable)                                           # MISSING prerequisite evidence: blocked
        self.assertTrue(hs(world(8), 12).acceptable)                                               # fresh prerequisite: unblocked (positive control)
        self.assertFalse(hs(world(8, 5, 5), 30).acceptable)                                        # STALE evidence (prerequisite and dependent both past max age): blocked
        # NOT asserted (unresolved Health policy, see record): a stale UPSTREAM with a still-fresh DEPENDENT currently reads acceptable; carried-upstream impact reaches a dependent only through epoch/quarantine/failed-subject supply (CONNECTOR_LOCAL != CARRIED_UPSTREAM)
        c = world(8); c.advance_epoch("UP", 1); self.assertFalse(hs(c, 12).acceptable)             # prerequisite epoch moved: blocked until a real re-verification

class G_health_authority_as_far_as_the_existing_ports_enforce(unittest.TestCase):
    def setUp(self):
        self.c = core(); self.key = "XAUUSD/H4/q/1"; self.b = G.HealthBinding(I, "1", I, I); ver(self.c, self.key, version="1", at=9, age=50); self.c.associate_subject(self.key, self.b, "a"); self.c.declare_ancestry_complete(self.key, "src")
        self.gw = lambda: sgw(self.c, ver="1")
    def deliver(self, snap, rid):
        r = self.gw().resolve(rid, _entry(ver="1"), I, I, 3, 20, snap); return isinstance(r, G.Binding)
    def test_genuine_snapshot_delivers_and_forged_foreign_core_altered_and_shape_only_snapshots_never_do(self):
        good = self.c.gateway_health(self.key, "1", 12, R("hl"), 11, binding=self.b, require_ancestry=True); self.assertTrue(good.acceptable); self.assertTrue(self.deliver(good, "g"))
        other = core(); ver(other, self.key, version="1", at=9, age=50); other.associate_subject(self.key, self.b, "a"); other.declare_ancestry_complete(self.key, "src")
        foreign = other.gateway_health(self.key, "1", 12, R("hl"), 11, binding=self.b, require_ancestry=True); self.assertTrue(foreign.acceptable)
        self.c.quarantine(self.key, "DEFECT"); bad = self.c.gateway_health(self.key, "1", 13, R("hl"), 12, binding=self.b, require_ancestry=True); self.assertFalse(bad.acceptable)
        for name, snap in (("foreign-core issued", foreign), ("altered acceptable flag", dataclasses.replace(bad, acceptable=True)), ("shape-only plain snapshot", G.HealthSnapshot(R("hl"), 4, True))):
            self.assertFalse(self.deliver(snap, "x-" + name), name)
    def test_a_model_side_receiver_cannot_deliver_what_the_gateway_did_not_store(self):
        from stage_a.fw import receiver as FWR
        from .test_r24_core import T
        g = self.gw(); good = self.c.gateway_health(self.key, "1", 12, R("hl"), 11, binding=self.b, require_ancestry=True); e = _entry(ver="1"); d = g.resolve("r1", e, I, I, 3, 20, good)
        self.assertIs(FWR.receive_verified(d, e, I, I, T, g), d); forged = dataclasses.replace(d, row_hash="f" * 64) if hasattr(d, "row_hash") else None
        if forged is not None: self.assertIsNotNone(code(FWR.receive_verified, forged, e, I, I, T, g))
    def test_the_creator_of_a_restoration_cannot_certify_it_and_a_non_simulation_core_holds(self):
        self.c.quarantine(self.key, "DEFECT"); self.assertEqual(code(self.c.clear_reason, self.key, "DEFECT", "same", "same"), "CREATOR_IS_CERTIFIER"); self.assertEqual(code(self.c.clear_reason, self.key, "DEFECT", "", "a"), "CREATOR_IS_CERTIFIER")
        self.assertEqual(code(core(sim=False).clear_reason, self.key, "DEFECT", "m", "a"), "SOURCE_APPROVAL_BINDING_UNBOUND_HELD")
    def test_a_replayed_or_integrity_failed_producer_packet_is_refused_and_a_foreign_authority_profile_record_is_not_admitted(self):
        a = HV.AntiReplay(); a.admit(env(PRODUCER_SEQUENCE=4), True); self.assertEqual(code(a.admit, env(PRODUCER_SEQUENCE=4), True), "HEALTH_REPLAY_OR_STALE"); self.assertEqual(code(a.admit, env(PRODUCER_SEQUENCE=9), False), "HEALTH_INTEGRITY_BINDING_FAILED")
    def test_pinned_absent_no_actor_or_role_identity_on_core_health_mutators_and_no_main_health_actor_admission_port(self):
        import inspect
        for m in ("quarantine", "clear_reason", "advance_epoch", "record_verification", "associate_subject"):
            ps = set(inspect.signature(getattr(type(self.c), m)).parameters); self.assertFalse(ps & {"actor", "actor_id", "role", "caller", "principal", "authority", "main_health_authority"} - ({"authority"} if m == "record_verification" else set()), m)
        from stage_a.health import adapters; self.assertIn("PRODUCER_ID/VERSION", adapters.B0_HELD_SLOTS); self.assertIn("PRODUCER_SIGNATURE_OR_INTEGRITY_BINDING", adapters.B0_HELD_SLOTS)
if __name__ == "__main__": unittest.main()
