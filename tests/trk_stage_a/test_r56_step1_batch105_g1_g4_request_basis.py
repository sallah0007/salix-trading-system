"""BATCH 105 - Step 1 G1 + G4 (Trading Change Register decision of 8 Dec 2026), through the ORDINARY entry points `Composition.deliver` (FW) and `Composition.deliver_ml` (ML), the durable final store and the V0.38 completion.
G1: a non-delivery with no selected row (a proven late request, an established required absence) records the causal policy the exact request/manifest pins - one admitted, role-bound, full versioned reference read back at the decision - and keeps REQUEST origin apart from EVALUATED-ROW provenance.
G4: each dependency's exact data-vintage mode and source/vintage basis travel from both entry points to the decision; missing/conflicting mappings hold; AS_KNOWN(F) cannot borrow corrected/recomputed rows; mixed views need an explicit policy and per-feature lineage.
EVERY registry entry, reference, clock, S, lag, Health value and manifest is a labelled SYNTHETIC fixture. Nothing here qualifies a registry, clock, provider or grant, clears a gate or awards an A07 qualifier."""
import unittest
from dataclasses import replace
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.gateway import contracts as G, resolver_policy as RP, request_basis as RB, consumer_request as CR
from .test_r56_step1_batch103_composition_admission_order import Rig103, FENCE, DUE, S
from .test_boundaries import R

POL = Ref(RP.RESOLVER_POLICY_REF_TYPE, b"tracker.gateway.resolver", b"1", b"\x11" * 32)      # FIXTURE reference (no real hash)
CP = Ref("CAUSAL_POLICY_REF", b"causal-request-fixture", b"1", b"\xaa" * 32)                  # FIXTURE causal policy pinned by the request
CALLS = (("fw", "FW"), ("ml", "ML"))
ORIG, CORR, RECO = RB.MODES

class Reg14:
    """FIXTURE registry port: answers every entry it holds; `boom` = unavailable."""
    def __init__(self, rg):
        self.rg, self.boom = rg, False; self.entries = [RP.GovernedEntry(POL, "tracker.gateway.resolver", RP.CURRENT), RP.GovernedEntry(rg.e.temporal_ref, "temporal-contract-fixture", RP.CURRENT)]; self.calls = 0
    def entries_for(self, t, i, v):
        self.calls += 1
        if self.boom: raise OSError("registry down")
        return list(self.entries)
    def sub(self, kind, n): return RP.causal_subject(kind, self.rg.e.feature_id, self.rg.e.feature_version, "XAUUSD", n, "M-A" if kind == "FW" else "D-" + n)      # O-12: the governed manifest/dataset binding id is part of the subject
    def bind(self, kind, n, ref=CP, *, role=RP.CAUSAL_POLICY_ROLE, state=RP.CURRENT, binds="SUBJECT", idstr="causal-request-fixture"):
        self.entries.append(RP.GovernedEntry(ref, idstr, state, role=role, binds=self.sub(kind, n) if binds == "SUBJECT" else binds))
    def set_state(self, ref, state): self.entries = [replace(e, state=state) if e.ref == ref else e for e in self.entries]

def wire(rg, reg=None):
    reg = reg or Reg14(rg)
    def gf(proj, _o=rg.co._gf):
        g = _o(proj); g.set_policy_authority(reg, POL); g.request_manifests = rg.mr; return g
    rg.reg = reg; rg.mr = CR.ManifestRegistry(label_access_classes=frozenset({"LA"}), missingness_behaviors=frozenset({"MB"}), feature_key_of=lambda e: ("F", 1), instrument_of=lambda b: "XAUUSD", timeframe_of=lambda b: "H4")
    rg.co.gateway.set_policy_authority(reg, POL); rg.co.gateway.request_manifests = rg.mr; rg.co._gf = gf
    return rg
def manifest(kind, reqs=(), purpose="AS_KNOWN_REPLAY"):
    return CR.ConsumerRequestManifest(kind, "b", "p", purpose, "r", "a", "XAUUSD", ("H4",), "h", (0, 100), (("F", 1, "REQUIRED"),), tuple(reqs), (), (), "MB", False, "LA")
def call(rg, which, rid, n, *, basis=None, reqs=None, vintage="ORIGINAL_AS_OBSERVED", fence=FENCE, mpurpose="AS_KNOWN_REPLAY", **over):
    kind = dict(CALLS)[which]
    if getattr(rg, "mr", None) is not None and (reqs is not None or rid not in rg.mr._m): rg.mr.register(rid, manifest(kind, reqs or (), mpurpose))
    kw = dict(rg.kw); kw.update(over)
    if which == "fw": return rg.co.deliver(rid, rg.idn("FW", n), rg.e, __import__("tests.trk_stage_a.test_boundaries", fromlist=["I"]).I, __import__("tests.trk_stage_a.test_boundaries", fromlist=["I"]).I, 3, fence, rg.r, health=rg.impact, consumer_manifest_id="MF1", request_basis=basis, **kw)
    from .test_r43_ml_integration import NONE_
    I = __import__("tests.trk_stage_a.test_boundaries", fromlist=["I"]).I
    return rg.co.deliver_ml(rid, rg.idn("ML", n), rg.e, I, I, 3, fence, rg.r, row_id="row-" + n, generation_ref=R("gen"), vintage_mode=vintage, omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "REQUIRED_DEPENDENCY_ABSENT"), health=rg.impact, consumer_manifest_id="MF1", request_basis=basis, **kw)
def go(rg, which, rid, n, **kw):
    """The consumer's actual result: ('DELIVERED', out) | (code, None) for a refusal; ML: ('DELIVERED'|'EXCLUDED', row)."""
    try: out = call(rg, which, rid, n, **kw)
    except Refusal as e: return (e.code, None)
    if which == "ml": return ("DELIVERED" if out.included else "EXCLUDED", out)
    return ("DELIVERED", out)
def late(rg, which, rid, n, **kw):
    """First admission AT F (late), then decided at T: returns the consumer's result."""
    rg.clock.t = FENCE; assert go(rg, which, rid, n, **kw)[0] == "RESOLUTION_BEFORE_SETTLEMENT"; rg.clock.t = DUE; return go(rg, which, rid, n, **kw)
def timely(rg, which, rid, n, **kw):
    rg.clock.t = FENCE - 1; assert go(rg, which, rid, n, **kw)[0] == "RESOLUTION_BEFORE_SETTLEMENT"; rg.clock.t = DUE; return go(rg, which, rid, n, **kw)
def restart(rg):
    old = rg.co.gateway; gw = rg.co._gf(old.status); rg.co._path.feed(gw)
    from stage_a.gateway import durable_final_store as D
    gw.final_store = D.DurableFinalResolutionStore(old.final_store._o, time_port=rg.clock); gw.final_store.recover(); rg.co.gateway = gw; return gw
def basis(**kw): return RB.RequestBasis(**dict(dict(mode=ORIG, causal_policy_ref=CP), **kw))
def stored(rg, kind, n): return rg.stored(kind, n)

class G1Causal(unittest.TestCase):
    def rig(self, kind, n):
        rg = wire(Rig103()); rg.reg.bind(kind, n); return rg
    # ---- positive: late request, request-pinned causal policy ----
    def test_late_request_records_the_pinned_causal_policy_with_zero_dependency_work_and_completes_authoritatively(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "L1"); got = late(rg, which, "r1", "L1", basis=basis()); st = stored(rg, kind, "L1")
            self.assertEqual(got[0], "NON_DELIVERY" if which == "fw" else "EXCLUDED"); self.assertEqual(st.reason, G.LATE_ADMISSION_REASON); self.assertEqual(rg.touched(), (0, 0), which)
            sem = st.request_semantics
            self.assertEqual((sem.causal_origin, sem.request_causal_policy_ref, sem.mode, sem.causal_hold, sem.basis_held, sem.revision), ("REQUEST", CP, ORIG, None, None, RB.SEMANTICS_REVISION))
            self.assertEqual((st.source_or_causal_policy_ref, st.data_vintage_mode, st.target_consumer), (CP, ORIG, kind))      # target consumer from the governed manifest (no H1 on this route)
            a = rg.co.gateway.complete_non_delivery_authoritative("r1", kind)
            self.assertTrue(a.authoritative); self.assertEqual((a.status, a.causal_policy_id, a.causal_policy_ref), ("REQUEST_AFTER_CUTOFF", "causal-request-fixture", CP)); self.assertIn(("CAUSAL_POLICY_ORIGIN", "REQUEST"), a.verification)
            self.assertEqual(a.omissions[0].expected_key.data_vintage_mode, ORIG)      # the expected dependency key carries the request's own mode
    def test_manifest_vintage_requirement_alone_supplies_the_basis(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "M1"); req = RB.VintageRequirement("F", 1, ORIG, None, CP)
            late(rg, which, "r2", "M1", reqs=(req,)); st = stored(rg, kind, "M1")
            self.assertEqual((st.request_semantics.basis_origin, st.request_semantics.causal_ref_origin, st.request_semantics.request_causal_policy_ref), ("MANIFEST_VINTAGE_REQUIREMENT", "MANIFEST_VINTAGE_REQUIREMENT", CP)); self.assertEqual(rg.touched(), (0, 0))
            self.assertTrue(rg.co.gateway.complete_non_delivery_authoritative("r2", kind).authoritative)
    def test_a_second_agreeing_representation_is_accepted_and_a_disagreeing_one_holds(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "A1"); req = RB.VintageRequirement("F", 1, ORIG, None, CP); late(rg, which, "r3", "A1", basis=basis(), reqs=(req,)); self.assertEqual(stored(rg, kind, "A1").request_semantics.request_causal_policy_ref, CP)
            rg = self.rig(kind, "A2"); bad = RB.VintageRequirement("F", 1, CORR, None, CP); late(rg, which, "r4", "A2", basis=basis(), reqs=(bad,)); st = stored(rg, kind, "A2")
            self.assertEqual(st.reason, G.LATE_ADMISSION_REASON); self.assertEqual((st.request_semantics.basis_held, st.request_semantics.request_causal_policy_ref, st.data_vintage_mode), ("REQUEST_BASIS_REPRESENTATIONS_DISAGREE", None, None)); self.assertEqual(rg.touched(), (0, 0))
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("r4", kind)
            self.assertEqual(e.exception.code, "AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD")
    def test_ML_requested_mode_is_a_second_representation_that_must_agree(self):
        rg = self.rig("ML", "V1"); late(rg, "ml", "r5", "V1", basis=basis(), vintage=CORR); st = stored(rg, "ML", "V1")
        self.assertEqual(st.request_semantics.basis_held, "REQUEST_BASIS_MODE_REPRESENTATIONS_DISAGREE"); self.assertIsNone(st.data_vintage_mode)
    # ---- refusal matrix: the compact refusal is preserved and authority is held ----
    def test_unqualified_causal_references_keep_the_compact_refusal_and_hold_authority(self):
        cases = {"wrong_role": (dict(role=None), None, "CAUSAL_POLICY_WRONG_ROLE"), "resolver_role_text": (dict(role="RESOLVER_POLICY"), None, "CAUSAL_POLICY_WRONG_ROLE"),
                 "unbound_subject": (dict(binds=("FW", "x", "1", "XAUUSD", "OTHER-WINDOW")), None, "CAUSAL_POLICY_NOT_BOUND_TO_SUBJECT"), "no_binding": (dict(binds=None), None, "CAUSAL_POLICY_NOT_BOUND_TO_SUBJECT"),
                 "revoked": (dict(state=RP.REVOKED), None, "GOVERNED_REF_REVOKED"), "stale_for_new_decision": (dict(state=RP.SUPERSEDED), None, "GOVERNED_REF_STALE")}
        for name, (kw, _x, code) in cases.items():
            for which, kind in CALLS:
                rg = wire(Rig103()); kw2 = dict(kw)
                if "binds" in kw2 and kw2["binds"] is not None and kw2["binds"][0] == "FW": kw2["binds"] = (kind,) + kw2["binds"][1:]
                rg.reg.bind(kind, "X1", **kw2); late(rg, which, "rx", "X1", basis=basis()); st = stored(rg, kind, "X1"); sem = st.request_semantics
                self.assertEqual((st.reason, sem.causal_hold, sem.request_causal_policy_ref, st.source_or_causal_policy_ref), (G.LATE_ADMISSION_REASON, code, None, None), (name, which)); self.assertEqual(rg.touched(), (0, 0))
                with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rx", kind)
                self.assertEqual(e.exception.code, "AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD", (name, which))
    def test_missing_unknown_ambiguous_and_unavailable_authority_hold(self):
        for which, kind in CALLS:
            for name, code in (("absent_ref", "CAUSAL_POLICY_REQUEST_REFERENCE_ABSENT_HELD"), ("unknown", "GOVERNED_REF_NOT_FOUND"), ("ambiguous", "GOVERNED_REF_AMBIGUOUS"), ("no_registry", "GOVERNED_REF_PORT_NOT_SUPPLIED_HELD")):
                rg = wire(Rig103()); b = basis()
                if name == "absent_ref": b = basis(causal_policy_ref=None)
                elif name == "ambiguous": rg.reg.bind(kind, "X2"); rg.reg.bind(kind, "X2")
                elif name == "no_registry": rg.reg.bind(kind, "X2"); rg.co.gateway.policy_registry = None
                late(rg, which, "ry", "X2", basis=b); st = stored(rg, kind, "X2")
                self.assertEqual((st.reason, st.request_semantics.request_causal_policy_ref, st.request_semantics.causal_hold), (G.LATE_ADMISSION_REASON, None, code), (name, which))
            rg = wire(Rig103()); rg.reg.bind(kind, "X3"); rg.clock.t = FENCE; go(rg, which, "rz", "X3", basis=basis()); rg.reg.boom = True; rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rz", "X3", basis=basis())[0], "GOVERNED_REF_UNVERIFIABLE"); self.assertIsNone(stored(rg, kind, "X3"))      # the registry itself is down at the decision: the NEW decision is refused and nothing is recorded (the window stays undecided)
            rg.reg.boom = False; self.assertEqual(go(rg, which, "rz", "X3", basis=basis())[0], "NON_DELIVERY" if which == "fw" else "EXCLUDED")      # recovery: decided once, with the original admission
    def test_a_mode_word_or_a_vintage_artifact_or_the_resolver_policy_is_never_a_causal_policy(self):
        for which, kind in CALLS:
            rg = wire(Rig103())      # the resolver-policy reference offered as the causal policy: no causal role -> refused
            late(rg, which, "rp", "P1", basis=basis(causal_policy_ref=POL)); self.assertEqual(stored(rg, kind, "P1").request_semantics.causal_hold, "CAUSAL_POLICY_WRONG_ROLE")
            rg = wire(Rig103()); late(rg, which, "rv", "P2", basis=basis(causal_policy_ref=rg.e.vintage_ref, causal_origin="ENTRY_VINTAGE_REF"))      # an arbitrary vintage artifact the registry does not bind to the role
            self.assertIn(stored(rg, kind, "P2").request_semantics.causal_hold, ("GOVERNED_REF_NOT_FOUND", "CAUSAL_POLICY_WRONG_ROLE", "CAUSAL_POLICY_NOT_BOUND_TO_SUBJECT"))
            rg = wire(Rig103()); b = RB.RequestBasis(mode="ORIGINAL", causal_policy_ref=CP); late(rg, which, "rw", "P3", basis=b); self.assertEqual(stored(rg, kind, "P3").request_semantics.basis_held, "REQUEST_BASIS_MODE_UNKNOWN")      # a free-text mode alias has no authority
    def test_entry_vintage_ref_and_temporal_link_qualify_only_when_the_registry_binds_them_to_the_role(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "E1", ref=rg.e.vintage_ref)
            late(rg, which, "re", "E1", basis=RB.RequestBasis(mode=ORIG, causal_origin="ENTRY_VINTAGE_REF")); sem = stored(rg, kind, "E1").request_semantics
            self.assertEqual((sem.request_causal_policy_ref, sem.causal_ref_origin), (rg.e.vintage_ref, "ENTRY_VINTAGE_REF"))
            rg = wire(Rig103()); rg.reg.bind(kind, "E2")      # a link held on the temporal-contract entry
            rg.reg.entries = [replace(e, causal_link=CP) if e.ref == rg.e.temporal_ref else e for e in rg.reg.entries]
            late(rg, which, "rt", "E2", basis=RB.RequestBasis(mode=ORIG, causal_origin="TEMPORAL_CONTRACT_LINK")); sem = stored(rg, kind, "E2").request_semantics
            self.assertEqual((sem.request_causal_policy_ref, sem.causal_ref_origin), (CP, "TEMPORAL_CONTRACT_LINK"))
            rg = wire(Rig103()); late(rg, which, "rn", "E3", basis=RB.RequestBasis(mode=ORIG, causal_origin="TEMPORAL_CONTRACT_LINK")); self.assertEqual(stored(rg, kind, "E3").request_semantics.causal_hold, "CAUSAL_POLICY_REQUEST_REFERENCE_ABSENT_HELD")      # the registry states no link
    # ---- evaluated row: own provenance, compatible with the request ----
    def test_an_evaluated_row_keeps_its_own_causal_reference_and_must_be_compatible_with_the_request(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "R1", ref=R("pol")); ok = timely(rg, which, "ro", "R1", basis=basis(causal_policy_ref=R("pol")))
            self.assertEqual(ok[0], "DELIVERED", which)      # the row's own reference equals the pinned request policy: the delivery stands
            rg = wire(Rig103()); rg.reg.bind(kind, "R2"); bad = timely(rg, which, "rb", "R2", basis=basis())      # the request pins CP, the row carries R("pol")
            st = stored(rg, kind, "R2"); self.assertEqual(st.reason, "ROW_CAUSAL_POLICY_INCOMPATIBLE_WITH_REQUEST"); self.assertEqual(st.request_semantics.request_causal_policy_ref, CP)
            self.assertEqual(rg.co.gateway.complete_non_delivery("rb", kind, causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t").status, "REJECTED_FAIL_CLOSED")
    def test_a_selected_row_replaces_the_request_origin_with_row_provenance_on_a_later_refusal(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "R3", ref=R("pol")); rg.impact.use = "BLOCK_PROVEN_DEPENDENCY"
            # an eligible, compatible row that is then refused by a LATER gate keeps the ROW's provenance
            rg.clock.t = FENCE - 1; go(rg, which, "rr", "R3", basis=basis(causal_policy_ref=R("pol"))); rg.clock.t = DUE; r = go(rg, which, "rr", "R3", basis=basis(causal_policy_ref=R("pol")))
            self.assertEqual(r[0], "HEALTH_IMPACT_AT_SETTLEMENT_UNPROVEN_HELD")      # O-9: a post-T impact block with no provider attestation for T is HELD and escalated, no final outcome (the attested case is in HealthImpactAtSettlement)
            self.assertIsNone(stored(rg, kind, "R3"))
    # ---- G4 modes ----
    def test_corrected_or_recomputed_substitution_and_non_as_known_queries_are_rejected(self):
        for which, kind in CALLS:
            for mode in (CORR, RECO):
                rg = wire(Rig103()); rg.reg.bind(kind, "Q1"); timely(rg, which, "rq", "Q1", basis=basis(mode=mode), vintage=mode); st = stored(rg, kind, "Q1")
                self.assertEqual(st.reason, "AS_KNOWN_REQUIRES_ORIGINAL_AS_OBSERVED", (mode, which)); self.assertEqual(st.request_semantics.mode, mode); self.assertEqual(rg.touched(), (0, 0))
            for q in ("EVENTUAL", "LATENESS", "LATEST"):
                rg = wire(Rig103()); rg.reg.bind(kind, "Q2"); timely(rg, which, "rq", "Q2", basis=basis(query=q)); self.assertEqual(stored(rg, kind, "Q2").reason, "QUERY_SEMANTICS_NOT_AS_KNOWN_AT_FENCE", (q, which))
    def test_explicit_research_purpose_with_a_corrected_mode_cannot_borrow_the_original_row(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "Q3", ref=R("pol")); timely(rg, which, "rq", "Q3", basis=basis(mode=CORR, purpose="RESEARCH_CORRECTED", causal_policy_ref=R("pol")), vintage=CORR, mpurpose="RESEARCH_CORRECTED"); st = stored(rg, kind, "Q3")
            self.assertEqual((st.reason, st.request_semantics.purpose, st.request_semantics.mode), ("DATA_VINTAGE_MODE_MISMATCH", "RESEARCH_CORRECTED", CORR))      # the manifest IS a research manifest, but the published row is ORIGINAL_AS_OBSERVED: no substitution
    def test_manifest_with_structured_requirements_for_other_dependencies_only_holds_this_one(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); other = RB.VintageRequirement("OTHER", 9, ORIG, None, CP); late(rg, which, "rm", "Z1", reqs=(other,)); self.assertEqual(stored(rg, kind, "Z1").request_semantics.basis_held, "MANIFEST_VINTAGE_REQUIREMENT_MISSING_FOR_DEPENDENCY")
            rg = wire(Rig103()); late(rg, which, "rl", "Z2", reqs=("free text: original as observed",)); self.assertIsNone(stored(rg, kind, "Z2").request_semantics)      # a legacy manifest (no structured entry) claims NO basis: legacy behaviour, no authority
    def test_a_held_basis_on_a_timely_window_is_a_fail_closed_refusal_with_no_evaluation(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); bad = RB.VintageRequirement("F", 1, "LATEST", None, CP); timely(rg, which, "rh", "H1", reqs=(bad,)); st = stored(rg, kind, "H1")
            self.assertEqual((st.reason, st.request_semantics.basis_held), ("REQUEST_VINTAGE_BASIS_UNRESOLVED", "REQUEST_BASIS_MODE_UNKNOWN")); self.assertEqual(rg.touched(), (0, 0))
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery("rh", kind, causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t", target_consumer=kind)
            self.assertEqual(e.exception.code, "TO_V038_HELD_INPUT_NOT_SUPPLIED")      # no usable mode was recorded: the expected key cannot be completed
    # ---- mixed views ----
    def test_mixed_view_needs_declaration_policy_and_per_feature_lineage(self):
        two = {"a": ORIG, "b": CORR}
        self.assertEqual(RB.check_view({"a": ORIG, "b": ORIG}, None, None, None), ORIG)
        with self.assertRaises(Refusal) as e: RB.check_view({"a": ORIG, "b": ORIG}, CORR, None, None)
        self.assertEqual(e.exception.code, "CLAIMED_MODE_NOT_HOMOGENEOUS_MODE")
        for args, code in (((two, ORIG, True, {"a": "L", "b": "L"}), "MIXED_VINTAGE_NOT_DECLARED"), ((two, "MIXED_DECLARED", None, {"a": "L", "b": "L"}), "MIXED_VINTAGE_POLICY_UNSET"), ((two, "MIXED_DECLARED", True, {"a": "L"}), "MIXED_VINTAGE_LINEAGE_MISSING"), ((two, "MIXED_DECLARED", True, {"a": "L", "b": ""}), "MIXED_VINTAGE_LINEAGE_MISSING")):
            with self.assertRaises(Refusal) as e: RB.check_view(*args)
            self.assertEqual(e.exception.code, code)
        self.assertEqual(RB.check_view(two, "MIXED_DECLARED", True, {"a": "L", "b": "L"}), "MIXED_DECLARED")
    # ---- retries, concurrency, restart, replay after a policy change ----
    def test_retry_and_fresh_process_return_the_stored_record_and_a_policy_change_does_not_rewrite_history(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "P9"); late(rg, which, "rp9", "P9", basis=basis()); st = stored(rg, kind, "P9"); n = rg.reg.calls
            self.assertEqual(go(rg, which, "rp9", "P9", basis=basis())[0], "NON_DELIVERY" if which == "fw" else "EXCLUDED"); self.assertEqual(rg.reg.calls, n)      # retry: stored outcome, no registry read
            restart(rg); rg.reg.set_state(CP, RP.SUPERSEDED)      # the policy changes AFTER the decision
            go(rg, which, "rp9", "P9", basis=basis()); self.assertEqual(stored(rg, kind, "P9"), st)      # immutable replay in a fresh process
            a = rg.co.gateway.complete_non_delivery_authoritative("rp9", kind); self.assertTrue(a.authoritative); self.assertIn(("REQUEST_CAUSAL_POLICY_ROLE", RP.HISTORICAL_SUPERSEDED), a.verification)
            rg.reg.set_state(CP, RP.REVOKED)
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rp9", kind)
            self.assertEqual(e.exception.code, "GOVERNED_REF_REVOKED"); self.assertEqual(stored(rg, kind, "P9"), st)
    def test_completion_re_verifies_the_role_binding_historically(self):
        for which, kind in CALLS:
            for name, mut in (("role_removed", lambda e: replace(e, role=None)), ("rebound_elsewhere", lambda e: replace(e, binds=(kind, "x", "1", "XAUUSD", "ELSEWHERE")))):
                rg = self.rig(kind, "H9"); late(rg, which, "rh9", "H9", basis=basis()); self.assertTrue(rg.co.gateway.complete_non_delivery_authoritative("rh9", kind).authoritative)
                rg.reg.entries = [mut(e) if e.ref == CP else e for e in rg.reg.entries]
                with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rh9", kind)
                self.assertEqual(e.exception.code, "CAUSAL_POLICY_WRONG_ROLE" if name == "role_removed" else "CAUSAL_POLICY_NOT_BOUND_TO_SUBJECT", (name, which))
    def test_a_selected_row_that_is_then_refused_by_health_records_ROW_provenance_beside_the_request(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "W1", ref=R("pol")); B = basis(causal_policy_ref=R("pol")); rg.clock.t = FENCE - 1; go(rg, which, "rw", "W1", basis=B, now=10 ** 6); rg.clock.t = DUE; go(rg, which, "rw", "W1", basis=B, now=10 ** 6); st = stored(rg, kind, "W1")
            self.assertIn(st.reason, ("HEALTH_UNACCEPTABLE", "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE")); self.assertEqual((st.request_semantics.causal_origin, st.source_or_causal_policy_ref, st.request_semantics.request_causal_policy_ref), ("EVALUATED_ROW", R("pol"), R("pol")))
            self.assertIsNotNone(st.bound_health_resolution_ref)      # the Health pair is still recorded with the Health refusal
    def test_second_causal_representation_must_agree(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "S9"); late(rg, which, "rs9", "S9", basis=basis(second_causal_policy_ref=CP)); self.assertEqual(stored(rg, kind, "S9").request_semantics.request_causal_policy_ref, CP)
            rg = self.rig(kind, "S8"); late(rg, which, "rs8", "S8", basis=basis(second_causal_policy_ref=R("other"))); self.assertEqual(stored(rg, kind, "S8").request_semantics.causal_hold, "CAUSAL_POLICY_REPRESENTATIONS_DISAGREE")
    def test_rule1_a_row_available_only_at_the_fence_is_NOT_READY_with_the_request_policy_through_both_entry_points(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "N1"); rg.clock.t = 3      # window fence 4 = the published row's availability: equality at the fence is excluded
            self.assertEqual(go(rg, which, "rn1", "N1", basis=basis(), fence=4)[0], "RESOLUTION_BEFORE_SETTLEMENT"); rg.clock.t = 4 + S
            got = go(rg, which, "rn1", "N1", basis=basis(), fence=4); st = stored(rg, kind, "N1")
            self.assertEqual((st.reason, got[0]), ("NOT_AVAILABLE_BEFORE_FENCE", "NON_DELIVERY" if which == "fw" else "EXCLUDED"))
            self.assertEqual((st.request_semantics.causal_origin, st.source_or_causal_policy_ref), ("REQUEST", CP))      # the ineligible row was never SELECTED: the REQUEST policy is the recorded one, with no claim that the row was read
            a = rg.co.gateway.complete_non_delivery_authoritative("rn1", kind); self.assertEqual((a.status, a.causal_policy_id), ("NOT_READY_REQUIRED_DEPENDENCY", "causal-request-fixture"))
    def test_a_different_basis_for_the_same_window_is_refused_not_re_decided(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "P8"); late(rg, which, "rq1", "P8", basis=basis())
            self.assertEqual(go(rg, which, "rq2", "P8", basis=basis(mode=CORR))[0], "RESOLUTION_IDENTITY_PARAMETERS_DIFFER")
    def test_legacy_call_without_a_basis_is_unchanged_and_records_no_request_semantics(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); late(rg, which, "rlg", "G1"); st = stored(rg, kind, "G1"); self.assertIsNone(st.request_semantics)
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rlg", kind)      # no causal reference was ever held: authoritative completion stays held (never backfilled)
            self.assertIn(e.exception.code, ("AUTHORITATIVE_COMPLETION_REF_NOT_HELD", "TO_V038_HELD_INPUT_NOT_SUPPLIED"))
    def test_distinct_request_ids_for_one_identity_make_one_decision(self):
        import threading
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "C1", ref=R("pol")); B = basis(causal_policy_ref=R("pol")); rg.clock.t = FENCE - 1; go(rg, which, "c0", "C1", basis=B); rg.clock.t = DUE; out = []
            def run(i): out.append(go(rg, which, "c%d" % (i + 1), "C1", basis=B)[0])
            th = [threading.Thread(target=run, args=(i,)) for i in range(8)]; [t.start() for t in th]; [t.join() for t in th]
            self.assertEqual(set(out), {"DELIVERED"}); self.assertEqual(rg.touched(), (1, 1), which)

class ReviewFindings(unittest.TestCase):
    """Second independent review (b5c09c5): F1-F7 each as a regression."""
    def test_F1_a_pinned_causal_reference_that_does_not_verify_never_delivers_a_row(self):
        for which, kind in CALLS:
            for name, kw in (("revoked", dict(state=RP.REVOKED)), ("wrong_role", dict(role=None)), ("unbound", dict(binds=(kind, "x", "1", "XAUUSD", "ELSEWHERE")))):
                rg = wire(Rig103()); rg.reg.bind(kind, "F1", ref=R("pol"), **kw)
                got = timely(rg, which, "rf1", "F1", basis=basis(causal_policy_ref=R("pol"))); st = stored(rg, kind, "F1")
                self.assertNotEqual(got[0], "DELIVERED", (name, which)); self.assertEqual(st.reason, "REQUEST_CAUSAL_POLICY_UNVERIFIED", (name, which)); self.assertEqual(rg.touched(), (1, 1))      # the row/Health were evaluated (a row exists); delivery is refused
    def test_F1_a_basis_that_pins_no_causal_reference_has_nothing_to_be_incompatible_with(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); got = timely(rg, which, "rf1b", "F1B", basis=basis(causal_policy_ref=None)); self.assertNotEqual(got[0], "DELIVERED", which)      # O-13: missing REQUIRED causal evidence cannot authorize delivery
            self.assertEqual(stored(rg, kind, "F1B").reason, "REQUEST_CAUSAL_POLICY_REFERENCE_ABSENT")
    def test_F2_two_representations_of_the_causal_reference_must_agree(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "F2", ref=rg.e.vintage_ref); rg.reg.bind(kind, "F2")
            late(rg, which, "rf2", "F2", basis=RB.RequestBasis(mode=ORIG, causal_origin="ENTRY_VINTAGE_REF"), reqs=(RB.VintageRequirement("F", 1, ORIG, None, CP),))
            self.assertEqual(stored(rg, kind, "F2").request_semantics.causal_hold, "CAUSAL_POLICY_REPRESENTATIONS_DISAGREE", which)      # entry vintage ref vs the manifest's own pinned ref, both role-bound: no silent pick
            rg = wire(Rig103()); rg.reg.bind(kind, "F2b"); rg.reg.bind(kind, "F2b", ref=R("cp2")); late(rg, which, "rf2b", "F2b", basis=basis(), reqs=(RB.VintageRequirement("F", 1, ORIG, None, R("cp2")),))
            self.assertEqual(stored(rg, kind, "F2b").request_semantics.basis_held, "REQUEST_BASIS_REPRESENTATIONS_DISAGREE", which)      # explicit vs manifest reference differ
            rg = wire(Rig103()); rg.reg.bind(kind, "F2c", ref=rg.e.vintage_ref)
            late(rg, which, "rf2c", "F2c", basis=RB.RequestBasis(mode=ORIG, causal_origin="ENTRY_VINTAGE_REF", causal_policy_ref=rg.e.vintage_ref)); self.assertEqual(stored(rg, kind, "F2c").request_semantics.request_causal_policy_ref, rg.e.vintage_ref)      # agreeing representations pass
    def test_F3_the_source_vintage_basis_is_verified_recorded_and_re_verified(self):
        SV = Ref("SOURCE_VINTAGE_REF", b"source-vintage-fixture", b"1", b"\xbb" * 32)
        for which, kind in CALLS:
            rg = self.rig(kind, "F3"); late(rg, which, "rf3", "F3", basis=basis(source_vintage_ref=Ref("SOURCE_VINTAGE_REF", b"fabricated", b"9", b"\0" * 32))); sem = stored(rg, kind, "F3").request_semantics
            self.assertEqual((sem.source_vintage_ref, sem.source_hold), (None, "GOVERNED_REF_NOT_FOUND"), which)
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rf3", kind)
            self.assertEqual(e.exception.code, "AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD")
            rg = self.rig(kind, "F3b"); rg.reg.entries.append(RP.GovernedEntry(SV, "source-vintage-fixture", RP.CURRENT, role=RP.SOURCE_VINTAGE_ROLE, binds=rg.reg.sub(kind, "F3b"))); late(rg, which, "rf3b", "F3b", basis=basis(source_vintage_ref=SV))
            self.assertEqual(stored(rg, kind, "F3b").request_semantics.source_vintage_ref, SV); self.assertTrue(rg.co.gateway.complete_non_delivery_authoritative("rf3b", kind).authoritative)
            rg.reg.set_state(SV, RP.REVOKED)
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rf3b", kind)
            self.assertEqual(e.exception.code, "GOVERNED_REF_REVOKED")
    def rig(self, kind, n):
        rg = wire(Rig103()); rg.reg.bind(kind, n); return rg
    def test_F4_O20e_a_fresh_governed_request_with_an_unclassified_purpose_holds_for_every_row_mode_and_either_consumer(self):
        # Manager 8 Dec (O-20e): neither a mode nor a basis, a named mode, and every stored row mode: HELD - no row of any mode fills the gap, and no absence/lateness is claimed
        for which, kind in CALLS:
            for rowmode in (ORIG, CORR, RECO):
                for kw in ({}, dict(data_vintage_mode=CORR) if which == "fw" else dict(vintage=CORR)):
                    n = "F4" + which + rowmode[8:11] + str(len(kw)); rg = wire(Rig103()); set_row_mode(rg, rowmode); got = timely(rg, which, "r" + n, n, mpurpose="odd-purpose", **kw)
                    self.assertNotEqual(got[0], "DELIVERED", (which, rowmode, kw)); st = stored(rg, kind, n); self.assertNotIsInstance(st, G.Binding, (which, rowmode, kw))
                    if not kw: self.assertEqual(st.request_semantics.basis_held, "REQUEST_PURPOSE_UNCLASSIFIED_HELD", (which, rowmode, kw)); self.assertEqual(st.reason, "REQUEST_VINTAGE_BASIS_UNRESOLVED")      # neither mode nor basis: the controlled hold
                    else: self.assertEqual(st.request_semantics.purpose, "odd-purpose", (which, rowmode, kw)); self.assertIn("PURPOSE", st.reason)      # a named mode: the existing compact refusal of an unknown purpose
                    with self.assertRaises(Refusal) as c: rg.co.gateway.complete_non_delivery_authoritative("r" + n, kind)
                    self.assertEqual(c.exception.code, "AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD")      # authority is held, not claimed
    def test_F4_O20e_controls_as_known_original_delivers_substitutions_refuse_research_with_explicit_mode_delivers_and_the_legacy_scope_is_unchanged(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "C1", ref=R("pol")); self.assertEqual(timely(rg, which, "rc1", "C1", mpurpose="AS_KNOWN_REPLAY")[0], "DELIVERED", which)      # as-known + original row delivers
            for rowmode in (CORR, RECO):
                rg = wire(Rig103()); set_row_mode(rg, rowmode); self.assertNotEqual(timely(rg, which, "rc2", "C2", mpurpose="AS_KNOWN_REPLAY")[0], "DELIVERED", (which, rowmode))      # a substitution never fills an as-known request
                rg = wire(Rig103()); rg.reg.bind(kind, "C3", ref=R("pol")); set_row_mode(rg, rowmode); mode = CORR if rowmode == CORR else RECO
                self.assertEqual(timely(rg, which, "rc3", "C3", mpurpose="RESEARCH_CORRECTED" if rowmode == CORR else "RESEARCH_RECOMPUTED", basis=basis(mode=mode, purpose="RESEARCH_CORRECTED" if rowmode == CORR else "RESEARCH_RECOMPUTED", causal_policy_ref=R("pol")), vintage=mode)[0] if which == "ml" else timely(rg, which, "rc3", "C3", mpurpose="RESEARCH_CORRECTED" if rowmode == CORR else "RESEARCH_RECOMPUTED", basis=basis(mode=mode, purpose="RESEARCH_CORRECTED" if rowmode == CORR else "RESEARCH_RECOMPUTED", causal_policy_ref=R("pol")))[0], "DELIVERED", (which, rowmode))      # legitimate research with explicit purpose and provenance delivers
    def test_F4_O20e_near_miss_purposes_are_never_normalised_into_a_classified_one(self):
        for which, kind in CALLS:
            for i, mp in enumerate(("as_known_replay", " AS_KNOWN_REPLAY", "AS_KNOWN_REPLAY ", "research_corrected", "RESEARCH_CORRECTED\n", "\u0410S_KNOWN_REPLAY")):
                n = "N" + which + str(i); rg = wire(Rig103()); set_row_mode(rg, CORR); got = timely(rg, which, "r" + n, n, mpurpose=mp)
                self.assertNotEqual(got[0], "DELIVERED", (which, mp)); self.assertEqual(stored(rg, kind, n).request_semantics.basis_held, "REQUEST_PURPOSE_UNCLASSIFIED_HELD", (which, mp))
    def test_F5_the_basis_supplied_at_first_arrival_is_pinned_before_T(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "F5"); rg.clock.t = FENCE - 1; self.assertEqual(go(rg, which, "rf5", "F5", basis=basis(mode=CORR, purpose="RESEARCH_CORRECTED"), vintage=CORR)[0], "RESOLUTION_BEFORE_SETTLEMENT")
            self.assertEqual(go(rg, which, "rf5b", "F5", basis=basis())[0], "RESOLUTION_IDENTITY_PARAMETERS_DIFFER", which)      # a different basis before T is refused, never accepted at the decision
            rg.clock.t = DUE; self.assertNotEqual(go(rg, which, "rf5c", "F5", basis=basis())[0], "DELIVERED")
    def test_F6_a_malformed_registry_answer_is_a_recorded_hold_not_a_raw_exception(self):
        for which, kind in CALLS:
            for name, kw in (("binds_not_tuple", dict(binds=5)), ("role_not_str", dict(role=5))):
                rg = wire(Rig103()); rg.reg.bind(kind, "F6", **kw); late(rg, which, "rf6", "F6", basis=basis()); st = stored(rg, kind, "F6")
                self.assertEqual((st.reason, st.request_semantics.causal_hold), (G.LATE_ADMISSION_REASON, "GOVERNED_REF_UNVERIFIABLE"), (name, which))
    def test_F6b_any_unexpected_exception_from_the_registry_lookup_is_a_recorded_hold(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "F6b"); orig = RP.lookup_causal
            def boom(*a, **k): raise RuntimeError("port contract broken")
            RP.lookup_causal = boom
            try: late(rg, which, "rf6b", "F6b", basis=basis())
            finally: RP.lookup_causal = orig
            st = stored(rg, kind, "F6b"); self.assertEqual((st.reason, st.request_semantics.causal_hold), (G.LATE_ADMISSION_REASON, "CAUSAL_POLICY_VERIFICATION_RAISED_HELD"), which)
    def test_R1_a_failed_policy_or_H1_check_at_the_pending_stage_leaves_no_pin_and_never_wedges_the_identity(self):
        from .test_r50_h1_augmented import h1 as H1
        from stage_a.gateway.v038 import FinalResolutionIdentity as FI
        I_ = __import__("tests.trk_stage_a.test_boundaries", fromlist=["I"]).I
        rg = wire(Rig103()); rg.reg.bind("FW", "H", ref=R("pol")); ident = FI("FW", "M1", "XAUUSD", "H"); rg.mr.register("rqh", manifest("FW"))
        def call_h1(h1):
            return rg.co.gateway.resolve_window("rqh", ident, rg.e, I_, I_, 3, FENCE, G.HealthSupplier(lambda: None), consumer_h1=h1, request_basis=basis(causal_policy_ref=R("pol")))
        bad = H1(ELIGIBILITY_AS_OF_T=FENCE, REQUEST_ID="rqh", RESOLVER_POLICY_ID="x"); good = H1(ELIGIBILITY_AS_OF_T=FENCE, REQUEST_ID="rqh", RESOLVER_POLICY_ID=RP.RESOLVER_POLICY_ID)
        rg.clock.t = FENCE - 1
        with self.assertRaises(Refusal) as e: call_h1(bad)
        self.assertEqual(e.exception.code, "H1_RESOLVER_POLICY_ID_DIFFERS_FROM_SELECTED_POLICY"); self.assertIsNone(rg.co.gateway.final_store.pin_of(ident))      # no pin was written by the failed attempt
        with self.assertRaises(Refusal) as e: call_h1(good)
        self.assertEqual(e.exception.code, "RESOLUTION_BEFORE_SETTLEMENT"); self.assertIsNotNone(rg.co.gateway.final_store.pin_of(ident))      # the corrected H1 is admitted and pinned
    def test_R2_a_registry_that_cannot_answer_is_a_retryable_hold_not_a_final_refusal_when_a_row_would_be_delivered(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "T2", ref=R("pol")); B = basis(causal_policy_ref=R("pol")); rg.clock.t = FENCE - 1; go(rg, which, "rt2", "T2", basis=B); rg.clock.t = DUE
            orig = RP.lookup_causal
            def blip(*a, **k): raise OSError("registry blip")
            RP.lookup_causal = blip
            try: got = go(rg, which, "rt2", "T2", basis=B)
            finally: RP.lookup_causal = orig
            self.assertEqual(got[0], "REQUEST_CAUSAL_POLICY_VERIFICATION_UNAVAILABLE_HELD", which); self.assertIsNone(stored(rg, kind, "T2"))      # nothing final was recorded
            self.assertEqual(go(rg, which, "rt2b", "T2", basis=B)[0], "DELIVERED", which)      # the registry recovered: the legitimate delivery is still available
    def test_R3_a_source_vintage_failure_alone_blocks_delivery_and_is_re_checked_at_completion(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "T3", ref=R("pol")); bad = basis(causal_policy_ref=R("pol"), source_vintage_ref=Ref("SOURCE_VINTAGE_REF", b"fabricated", b"9", b"\0" * 32))
            got = timely(rg, which, "rt3", "T3", basis=bad); self.assertNotEqual(got[0], "DELIVERED"); self.assertEqual(stored(rg, kind, "T3").reason, "REQUEST_CAUSAL_POLICY_UNVERIFIED")      # causal ref fine; ONLY the source/vintage ref failed
    def test_R4_a_pin_write_failure_at_the_pending_stage_leaves_the_arrival_pending(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "T4"); fs = rg.co.gateway.final_store; orig = fs.set_pin
            def fail(*a, **k): raise OSError("pin store down")
            fs.set_pin = fail; rg.clock.t = FENCE - 1
            try: self.assertEqual(go(rg, which, "rt4", "T4", basis=basis())[0], "RESOLUTION_BEFORE_SETTLEMENT", which)      # typed pending, not a raw OSError
            finally: fs.set_pin = orig
            rg.clock.t = DUE; self.assertNotEqual(go(rg, which, "rt4", "T4", basis=basis())[0], "RESOLUTION_BEFORE_SETTLEMENT")      # decided at T
    def test_R5_a_basis_first_supplied_at_T_after_a_no_basis_first_arrival_is_the_documented_legacy_path(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "T5"); rg.clock.t = FENCE - 1; go(rg, which, "rt5", "T5"); rg.clock.t = DUE      # first arrival carried NO basis: nothing was pinned (legacy)
            self.assertIsNone(rg.co.gateway.final_store.pin_of(rg.idn(kind, "T5"))); self.assertNotEqual(go(rg, which, "rt5", "T5", basis=basis())[0], "RESOLUTION_BEFORE_SETTLEMENT")      # O-14: F5 pins only a basis supplied at first arrival

    def test_F7_a_record_in_the_previous_layout_without_request_semantics_replays_unchanged(self):
        import json
        from stage_a.gateway import durable_final_store as D
        for which, kind in CALLS:
            rg = self.rig(kind, "F7"); late(rg, which, "rf7", "F7", basis=basis()); fs = rg.co.gateway.final_store; raw = fs._o; k = D._ident_key(rg.idn(kind, "F7")); d = json.loads(raw.get(k)[0])
            self.assertIn("request_semantics", d["outcome"]["f"]); d["outcome"]["f"].pop("request_semantics"); d["outcome"]["f"]["source_or_causal_policy_ref"] = None; d["outcome"]["f"]["data_vintage_mode"] = None; raw._d[k] = (D._dump(d), raw.get(k)[1])      # exactly the da04d1f layout: due_point present, request_semantics absent
            restart(rg); got = go(rg, which, "rf7", "F7", basis=basis())[0]; self.assertEqual(got, "NON_DELIVERY" if which == "fw" else "EXCLUDED"); st = stored(rg, kind, "F7")
            self.assertIsNone(st.request_semantics); self.assertEqual(st.due_point, DUE)      # decodes with the new fields NOT RECORDED; never relabelled
            with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rf7", kind)
            self.assertIn(e.exception.code, ("AUTHORITATIVE_COMPLETION_REF_NOT_HELD", "TO_V038_HELD_INPUT_NOT_SUPPLIED"))      # no causal reference was recorded then: authority stays held

class MediumOne(unittest.TestCase):
    """Review MEDIUM-1: a Health source that signals 'unavailable' from the FIRST Health read (the lazy supplier's Core read) is judged at T like any other outage signal."""
    def test_supplier_outage_at_T_is_a_distinct_fail_closed_refusal_with_one_escalation_and_no_pair(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = FENCE - 1; go(rg, which, "o1", "OU")
            def down(*a, **k): raise G.HealthSourceUnavailable("down")
            rg.c.gateway_health = down; rg.clock.t = DUE; got = go(rg, which, "o1", "OU"); st = stored(rg, kind, "OU")
            self.assertEqual(st.reason, G.HEALTH_OUTAGE_REASON, which); self.assertIsNone(st.bound_health_resolution_ref); self.assertEqual(len(rg.esc.ev), 1)
            go(rg, which, "o1", "OU"); self.assertEqual(len(rg.esc.ev), 1); self.assertEqual(stored(rg, kind, "OU"), st)
    def test_a_late_unattested_report_is_a_hold_and_other_exceptions_are_technical_holds(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.clock.t = FENCE - 1; go(rg, which, "o2", "OV")
            def down(*a, **k): raise G.HealthSourceUnavailable("down")
            rg.c.gateway_health = down; rg.clock.t = DUE + 5; got = go(rg, which, "o2", "OV"); self.assertIsNone(stored(rg, kind, "OV")); self.assertEqual(got[0], "HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD")
            rg2 = Rig103(); rg2.clock.t = FENCE - 1; go(rg2, which, "o3", "OW")
            def boom(*a, **k): raise OSError("programming fault")
            rg2.c.gateway_health = boom; rg2.clock.t = DUE; self.assertEqual(go(rg2, which, "o3", "OW")[0], "HEALTH_SOURCE_PORT_RAISED_HELD"); self.assertIsNone(stored(rg2, kind, "OW"))

class SettlementZero(unittest.TestCase):
    """Review LOW-3: S may be zero (Register rule 3)."""
    def test_S_zero_admit_before_F_is_decided_at_F_and_admit_at_F_is_a_late_refusal(self):
        for which, kind in CALLS:
            rg = Rig103(); rg.co.gateway.set_settlement_authority(G.SettlementPolicy(0, 0)); rg.clock.t = FENCE - 1; self.assertEqual(go(rg, which, "s1", "S1")[0], "RESOLUTION_BEFORE_SETTLEMENT")
            rg.clock.t = FENCE; self.assertEqual(go(rg, which, "s1", "S1")[0], "DELIVERED")
            rg2 = Rig103(); rg2.co.gateway.set_settlement_authority(G.SettlementPolicy(0, 0)); rg2.clock.t = FENCE; got = go(rg2, which, "s2", "S2"); self.assertEqual(got[0], "NON_DELIVERY" if which == "fw" else "EXCLUDED"); self.assertEqual(stored(rg2, kind, "S2").reason, G.LATE_ADMISSION_REASON)

if __name__ == "__main__": unittest.main()


def set_row_mode(rg, mode):
    """FIXTURE: re-label every published row with `mode` (the rig publishes ORIGINAL rows only). Rows are frozen: replaced, never mutated."""
    import dataclasses
    from stage_a.schema.encoding import CodeTables
    from .test_boundaries import ENUMS
    g = rg.co.gateway; g.scope_unverified_rows_fixture("TEST_ROWMODE_RELABEL_FIXTURE_BATCH105"); t = CodeTables(enums=dict(ENUMS, DATA_VINTAGE_MODE=dict(ENUMS["DATA_VINTAGE_MODE"], CURRENT_CORRECTED=7, CURRENT_RECOMPUTED=8)), ref_types={"R": 1}); g.t = t; rg.kw = dict(rg.kw, tables=t)      # FIXTURE code table that also knows the two current modes
    for k, rows in list(g.rows.items()): g.rows[k] = [dataclasses.replace(r, data_vintage_mode=mode) for r in rows]

class ManifestPurposeBinding(unittest.TestCase):
    """Manager item 1 (Batch 105 follow-up): the caller is bound to the ADMITTED manifest's purpose on every route, with or without a structured vintage requirement; matching authorized research is accepted; both ordinary consumers through their actual receivers."""
    def rg(self, kind, n):
        rg = wire(Rig103()); rg.reg.bind(kind, n, ref=R("pol")); return rg
    def test_an_as_known_manifest_cannot_be_turned_into_corrected_research_by_a_caller_override(self):
        for which, kind in CALLS:
            for mode in (CORR, RECO):
                n = "P1" + mode[8]; rg = self.rg(kind, n); set_row_mode(rg, mode)
                got = timely(rg, which, "rp1" + n, n, basis=basis(mode=mode, purpose="RESEARCH_CORRECTED", causal_policy_ref=R("pol")), vintage=mode)      # the manifest (no structured requirement) is AS_KNOWN_REPLAY
                self.assertNotEqual(got[0], "DELIVERED", (which, mode)); st = stored(rg, kind, n)
                self.assertEqual((st.reason, st.request_semantics.basis_held), ("REQUEST_VINTAGE_BASIS_UNRESOLVED", "REQUEST_BASIS_PURPOSE_DISAGREES_WITH_MANIFEST"), (which, mode))
    def test_a_mode_override_with_no_basis_at_all_is_also_refused_under_an_as_known_manifest(self):
        for which, kind in CALLS:
            rg = self.rg(kind, "P2"); set_row_mode(rg, CORR); kw = dict(data_vintage_mode=CORR) if which == "fw" else dict(vintage=CORR)
            got = timely(rg, which, "rp2", "P2", **kw); self.assertNotEqual(got[0], "DELIVERED", which)
            self.assertEqual(stored(rg, kind, "P2").reason, "AS_KNOWN_REQUIRES_ORIGINAL_AS_OBSERVED", which)
    def test_the_original_as_observed_control_still_delivers_under_the_as_known_manifest(self):
        for which, kind in CALLS:
            rg = self.rg(kind, "P3"); self.assertEqual(timely(rg, which, "rp3", "P3", basis=basis(purpose="AS_KNOWN_REPLAY", causal_policy_ref=R("pol")))[0], "DELIVERED", which)
            rg = self.rg(kind, "P3b"); self.assertEqual(timely(rg, which, "rp3b", "P3b", basis=basis(causal_policy_ref=R("pol")))[0], "DELIVERED", which)      # a caller that names no purpose adopts the manifest's
    def test_matching_authorized_research_on_a_research_manifest_delivers_corrected_and_recomputed_rows_with_and_without_a_structured_requirement(self):
        for which, kind in CALLS:
            for mode in (CORR, RECO):
                for structured in (False, True):
                    n = "P4" + mode[8] + str(int(structured)); rg = self.rg(kind, n); set_row_mode(rg, mode)
                    reqs = (RB.VintageRequirement("F", 1, mode, None, R("pol")),) if structured else None
                    got = timely(rg, which, "rp4" + n, n, basis=basis(mode=mode, purpose="RESEARCH_CORRECTED", causal_policy_ref=R("pol")), vintage=mode, mpurpose="RESEARCH_CORRECTED", reqs=reqs)
                    self.assertEqual(got[0], "DELIVERED", (which, mode, structured)); self.assertEqual(rg.co.gateway.final_store.outcome_for(rg.idn(kind, n)).entry.data_vintage_mode, mode)
    def test_research_manifest_does_not_authorize_a_different_purpose_or_an_unclassified_one(self):
        for which, kind in CALLS:
            rg = self.rg(kind, "P5"); set_row_mode(rg, CORR); timely(rg, which, "rp5", "P5", basis=basis(mode=CORR, purpose="AS_KNOWN_REPLAY", causal_policy_ref=R("pol")), vintage=CORR, mpurpose="RESEARCH_CORRECTED")
            self.assertEqual(stored(rg, kind, "P5").request_semantics.basis_held, "REQUEST_BASIS_PURPOSE_DISAGREES_WITH_MANIFEST", which)      # the caller cannot downgrade the owner's purpose either
            rg = self.rg(kind, "P5b"); timely(rg, which, "rp5b", "P5b", basis=basis(causal_policy_ref=R("pol")), mpurpose="odd-purpose"); self.assertEqual(stored(rg, kind, "P5b").reason, "REQUEST_PURPOSE_UNKNOWN", which)      # fail closed on a purpose nothing classifies
    def test_manifest_requirement_mode_and_the_callers_mode_must_still_agree_on_a_research_manifest(self):
        for which, kind in CALLS:
            rg = self.rg(kind, "P6"); set_row_mode(rg, CORR); timely(rg, which, "rp6", "P6", basis=basis(mode=RECO, purpose="RESEARCH_CORRECTED", causal_policy_ref=R("pol")), vintage=RECO, mpurpose="RESEARCH_CORRECTED", reqs=(RB.VintageRequirement("F", 1, CORR, None, R("pol")),))
            self.assertEqual(stored(rg, kind, "P6").request_semantics.basis_held, "REQUEST_BASIS_REPRESENTATIONS_DISAGREE", which)
    def test_O16_every_supplied_mode_representation_must_agree_whatever_the_argument_order(self):
        b = basis(mode=CORR, purpose="RESEARCH_CORRECTED")
        for order in ((CORR, ORIG), (ORIG, CORR), (None, ORIG), (ORIG, None), (RECO, CORR), (CORR, RECO)):
            self.assertEqual(RB.merge(b, None, order, "RESEARCH_CORRECTED").held, "REQUEST_BASIS_MODE_REPRESENTATIONS_DISAGREE", order)
        for order in ((CORR, CORR), (None, CORR), (CORR, None), (None, None)): self.assertIsNone(RB.merge(b, None, order, "RESEARCH_CORRECTED").held, order)


CPB = Ref("CAUSAL_POLICY_REF", b"causal-request-fixture-b", b"1", b"\xcc" * 32)      # FIXTURE second, genuinely valid causal policy (policy B)
HIST = lambda: G.SettlementPolicy(3, 1, lambda t: (S, 5, G.RULESET_REVISION))      # FIXTURE owning-source history for the recorded receipt time (lag as the rig certifies)

class FirstBasisContinuity(unittest.TestCase):
    """Manager item 2: the FIRST admitted request basis stays associated with its original receipt across missing certification, failed first pin writes, retries and fresh-process recovery; a basis first supplied by a later attempt (policy B) is NEVER attached to the earlier receipt (policy A); otherwise authoritative use is held until the original is proved."""
    def rig(self, kind, n):
        rg = wire(Rig103()); rg.reg.bind(kind, n, ref=R("pol")); rg.reg.bind(kind, n, ref=CPB, idstr="causal-request-fixture-b"); return rg
    A = staticmethod(lambda: basis(causal_policy_ref=R("pol")))
    B = staticmethod(lambda: basis(causal_policy_ref=CPB))
    def gap(self, rg):
        rg.co.gateway.set_settlement_authority(G.SettlementPolicy(S, None)); rg.clock.t = FENCE - 1
    def test_a_certification_hold_at_first_arrival_pins_policy_A_with_the_receipt_and_B_is_refused_after_recovery(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "C1"); idn = rg.idn(kind, "C1"); self.gap(rg)
            self.assertEqual(go(rg, which, "rc1", "C1", basis=self.A())[0], "SETTLEMENT_BOUND_UNAVAILABLE", which); self.assertIsNotNone(rg.co.gateway.final_store.pin_of(idn), which)      # the basis is recorded WITH the receipt although no decision was possible
            gw = restart(rg); gw.set_settlement_authority(HIST()); rg.clock.t = DUE      # fresh process, the owning source now establishes the original basis
            self.assertEqual(go(rg, which, "rc1", "C1", basis=self.B())[0], "RESOLUTION_IDENTITY_PARAMETERS_DIFFER", which); self.assertIsNone(stored(rg, kind, "C1"))      # valid policy B is never attached to the receipt made under A
            self.assertEqual(go(rg, which, "rc1", "C1", basis=self.A())[0], "DELIVERED", which)      # unchanged-policy control: the same basis completes the window
            self.assertEqual(rg.co.gateway.final_store.facts_of(idn).get("basis_unproven"), None, which)
    def test_a_failed_first_pin_write_never_lets_a_later_policy_B_attach_to_the_receipt_made_under_A(self):
        for which, kind in CALLS:
            for fresh in (False, True):
                n = "C2" + str(int(fresh)); rg = self.rig(kind, n); fs = rg.co.gateway.final_store; orig = fs.set_pin
                def boom(*a, **k): raise OSError("pin store down")
                fs.set_pin = boom; rg.clock.t = FENCE - 1
                try: self.assertEqual(go(rg, which, "rc2" + n, n, basis=self.A())[0], "RESOLUTION_BEFORE_SETTLEMENT", which)
                finally: fs.set_pin = orig
                self.assertIsNone(fs.pin_of(rg.idn(kind, n)))      # the receipt exists, the original basis is NOT proved
                if fresh: restart(rg)
                rg.clock.t = DUE; go(rg, which, "rc2" + n, n, basis=self.B()); st = stored(rg, kind, n)
                self.assertEqual((st.reason, st.request_semantics.basis_held, st.request_semantics.request_causal_policy_ref), ("REQUEST_VINTAGE_BASIS_UNRESOLVED", "REQUEST_BASIS_FIRST_ARRIVAL_UNPROVEN", None), (which, fresh))      # held, not delivered, B NOT recorded
                with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative("rc2" + n, kind)
                self.assertEqual(e.exception.code, "AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD", (which, fresh))      # authoritative use is held; the compact refusal stays
    def test_the_same_policy_after_a_failed_pin_is_also_held_because_the_original_cannot_be_proved(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "C3"); fs = rg.co.gateway.final_store; orig = fs.set_pin
            def boom(*a, **k): raise OSError("pin store down")
            fs.set_pin = boom; rg.clock.t = FENCE - 1
            try: go(rg, which, "rc3", "C3", basis=self.A())
            finally: fs.set_pin = orig
            rg.clock.t = DUE; go(rg, which, "rc3", "C3", basis=self.A()); self.assertEqual(stored(rg, kind, "C3").request_semantics.basis_held, "REQUEST_BASIS_FIRST_ARRIVAL_UNPROVEN", which)
    def test_a_later_attempt_that_pins_before_T_is_flagged_so_the_flag_survives_to_the_decision_and_a_restart(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "C4"); fs = rg.co.gateway.final_store; orig = fs.set_pin
            def boom(*a, **k): raise OSError("pin store down")
            fs.set_pin = boom; rg.clock.t = FENCE - 1
            try: go(rg, which, "rc4", "C4", basis=self.A())
            finally: fs.set_pin = orig
            self.assertEqual(go(rg, which, "rc4", "C4", basis=self.B())[0], "RESOLUTION_BEFORE_SETTLEMENT", which)      # a LATER attempt (B) pins while still pending ...
            self.assertTrue(fs.facts_of(rg.idn(kind, "C4")).get("basis_unproven"), which)      # ... flagged: B is not the first basis
            restart(rg); rg.clock.t = DUE; go(rg, which, "rc4", "C4", basis=self.B()); self.assertEqual(stored(rg, kind, "C4").request_semantics.basis_held, "REQUEST_BASIS_FIRST_ARRIVAL_UNPROVEN", which)
    def test_first_arrival_without_a_basis_never_lets_a_basis_first_supplied_at_T_attach_to_that_receipt(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "C5"); rg.clock.t = FENCE - 1; go(rg, which, "rc5", "C5"); rg.clock.t = DUE      # first arrival carried no basis
            go(rg, which, "rc5", "C5", basis=self.B()); st = stored(rg, kind, "C5")
            self.assertEqual((st.reason, st.request_semantics.basis_held), ("REQUEST_VINTAGE_BASIS_UNRESOLVED", "REQUEST_BASIS_FIRST_ARRIVAL_UNPROVEN"), which)
    def test_controls_a_basis_pinned_at_the_first_arrival_and_repeated_unchanged_completes_after_restart(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "C6"); rg.clock.t = FENCE - 1; self.assertEqual(go(rg, which, "rc6", "C6", basis=self.A())[0], "RESOLUTION_BEFORE_SETTLEMENT", which); restart(rg); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rc6", "C6", basis=self.A())[0], "DELIVERED", which); self.assertIsInstance(stored(rg, kind, "C6"), G.Binding)
    def test_an_unreadable_receipt_store_fails_closed_for_the_continuity_decision(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "C7"); gw = rg.co.gateway; fs = gw.final_store; orig = fs.admission_fence_of
            def boom(*a, **k): raise OSError("store unreadable")
            fs.admission_fence_of = boom
            try: self.assertTrue(gw._receipt_known(rg.idn(kind, "C7")), which)
            finally: fs.admission_fence_of = orig
            self.assertFalse(gw._receipt_known(rg.idn(kind, "C7")), which)


class HealthImpactAtSettlement(unittest.TestCase):
    """O-9 (Manager 8 Dec): the adopted Health refusal rule is applied to a consumer-closure IMPACT decision only when evidence proves the condition for the DUE POINT; missing, contradictory or indeterminate proof stays held and escalated; an unrelated dependency is untouched."""
    def rig(self, kind, n):
        rg = wire(Rig103()); rg.reg.bind(kind, n, ref=R("pol")); return rg
    def block(self, rg, use="BLOCK_PROVEN_DEPENDENCY", attest=True):
        rg.impact.use = use
        if attest is not None: rg.c.impact_attested_at = (lambda due, subject: attest) if not callable(attest) else attest
    def test_a_proven_block_attested_for_T_is_a_final_refusal_for_this_dependency_only_after_its_escalation(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "H1"); self.block(rg); got = timely(rg, which, "rh1", "H1", basis=bp()); st = stored(rg, kind, "H1")
            self.assertNotEqual(got[0], "DELIVERED", which); self.assertEqual((st.reason, st.outage_basis, st.bound_health_resolution_ref), (G.HEALTH_IMPACT_REASON, "ATTESTED_AT_SETTLEMENT_POINT", None), which)
            self.assertEqual([e.kind for e in rg.esc.ev], ["IMPACT_FINAL_REFUSAL"], which)
            a = rg.co.gateway.complete_non_delivery_authoritative("rh1", kind); self.assertTrue(a.authoritative); self.assertEqual(a.status, "REJECTED_FAIL_CLOSED", which)
            rg.impact.use = "ALLOW_PROVEN_INDEPENDENT"; rg.reg.entries = [replace(e, binds=frozenset({rg.reg.sub(kind, "H1"), rg.reg.sub(kind, "H1b")})) if e.ref == R("pol") else e for e in rg.reg.entries]      # ONE shared causal policy, bound by the registry to each affected request (O-12)
            self.assertEqual(timely(rg, which, "rh1b", "H1b", basis=bp())[0], "DELIVERED", which)      # an unrelated dependency window is protected
    def test_missing_contradictory_or_raising_proof_is_held_and_escalated_with_no_final_outcome(self):
        def raising(due, subject=None): raise OSError("provider down")
        for which, kind in CALLS:
            for name, attest in (("none", None), ("false", False), ("raises", raising)):
                n = "H2" + name; rg = self.rig(kind, n); self.block(rg, attest=attest); rg.clock.t = FENCE - 1; go(rg, which, "rh2" + n, n, basis=bp()); rg.clock.t = DUE
                self.assertEqual(go(rg, which, "rh2" + n, n, basis=bp())[0], "HEALTH_IMPACT_AT_SETTLEMENT_UNPROVEN_HELD", (which, name)); self.assertIsNone(stored(rg, kind, n)); self.assertEqual([e.kind for e in rg.esc.ev], ["IMPACT_UNPROVEN_HOLD"], (which, name))
                self.block(rg, attest=True); self.assertNotEqual(go(rg, which, "rh2" + n, n, basis=bp())[0], "DELIVERED", (which, name)); self.assertEqual(stored(rg, kind, n).reason, G.HEALTH_IMPACT_REASON)      # once the proof exists the window completes
    def test_O20b_the_attestation_must_prove_the_exact_dependency_and_window_at_T(self):      # Manager 8 Dec: Health proof must cover the exact dependency/window at T
        for which, kind in CALLS:
            seen = []
            def exact(n):
                def f(due, subject): seen.append((due, subject)); return subject[4] == n
                return f
            for name, attest, final in (("other_window", exact("NOT-THIS-WINDOW"), False), ("legacy_one_arg", lambda due: True, False), ("this_window", exact("H3c"), True)):
                n = "H3" + name[0]; rg = self.rig(kind, n); self.block(rg, attest=exact(n) if name == "this_window" else attest); rg.clock.t = FENCE - 1; go(rg, which, "rh3" + n, n, basis=bp()); rg.clock.t = DUE; got = go(rg, which, "rh3" + n, n, basis=bp())
                if final: self.assertEqual(stored(rg, kind, n).reason, G.HEALTH_IMPACT_REASON, (which, name)); due, subj = seen[-1]; self.assertEqual((due, subj[0], subj[1], subj[2], subj[4]), (DUE, kind, rg.e.feature_id, rg.e.feature_version, n), which); self.assertEqual((subj[3], subj[5]), ("XAUUSD", "M-A" if kind == "FW" else "D-" + n), which)      # the provider was asked about THIS consumer/dependency/window at T
                else: self.assertEqual(got[0], "HEALTH_IMPACT_AT_SETTLEMENT_UNPROVEN_HELD", (which, name)); self.assertIsNone(stored(rg, kind, n), (which, name))      # held, no final record, no claim of absence
    def test_O20b_only_an_exact_True_is_proof_not_a_truthy_value(self):
        for which, kind in CALLS:
            for name, val in (("one", 1), ("str", "yes"), ("none", None)):
                n = "H4" + name; rg = self.rig(kind, n); self.block(rg, attest=lambda due, subject, v=val: v); rg.clock.t = FENCE - 1; go(rg, which, "rh4" + n, n, basis=bp()); rg.clock.t = DUE
                self.assertEqual(go(rg, which, "rh4" + n, n, basis=bp())[0], "HEALTH_IMPACT_AT_SETTLEMENT_UNPROVEN_HELD", (which, name))
    def test_every_refuse_use_stays_a_hold_even_with_an_attestation(self):
        for which, kind in CALLS:
            for use in ("REFUSE_UNPROVEN_INDEPENDENCE", "REFUSE_CONSUMER_UNBOUND", "REFUSE_HEALTH_UNREADABLE", "REFUSE_ENTRY_NOT_IN_CONSUMER_CLOSURE"):
                n = "H3" + use[-4:]; rg = self.rig(kind, n); self.block(rg, use=use, attest=True); rg.clock.t = FENCE - 1; go(rg, which, "rh3" + n, n, basis=bp()); rg.clock.t = DUE
                self.assertEqual(go(rg, which, "rh3" + n, n, basis=bp())[0], "HEALTH_IMPACT_AT_SETTLEMENT_UNPROVEN_HELD", (which, use)); self.assertIsNone(stored(rg, kind, n))
    def test_a_recorded_impact_refusal_needs_its_escalation_to_have_been_sent(self):
        for which, kind in CALLS:
            rg = self.rig(kind, "H4"); self.block(rg)
            def boom(e): raise OSError("escalation down")
            rg.esc.emit = boom; rg.clock.t = FENCE - 1; go(rg, which, "rh4", "H4", basis=bp()); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "rh4", "H4", basis=bp())[0], "HEALTH_ESCALATION_PORT_RAISED_HELD", which); self.assertIsNone(stored(rg, kind, "H4"))
    def test_the_legacy_route_keeps_the_earlier_technical_hold(self):
        for which, kind in CALLS:
            rg = Rig103(wired=False, scoped=True); rg.impact.use = "BLOCK_PROVEN_DEPENDENCY"; rg.clock.t = DUE
            self.assertEqual(code_of(lambda: getattr(rg, which)("rh5", "H5")), "HEALTH_IMPACT_BLOCK_PROVEN_DEPENDENCY", which)
def bp(): return basis(causal_policy_ref=R("pol"))
def code_of(f):
    try: f()
    except Refusal as e: return e.code


class SourceJoinAndPrecedence(unittest.TestCase):
    """O-10 (join of the expected dependency to its governed source/vintage basis from the immutable record) and O-6 (authority failures proven by the status source outrank delay classification; post-fence data cannot prove a pre-fence fault)."""
    SV1 = Ref("SOURCE_VINTAGE_REF", b"sv-one", b"1", b"\xb1" * 32); SV2 = Ref("SOURCE_VINTAGE_REF", b"sv-two", b"1", b"\xb2" * 32)
    def src(self, rg, kind, n, ref): rg.reg.entries.append(RP.GovernedEntry(ref, ref.target_id.decode(), RP.CURRENT, role=RP.SOURCE_VINTAGE_ROLE, binds=rg.reg.sub(kind, n)))
    def test_the_verified_source_basis_is_joined_from_the_record_and_listed_in_the_authoritative_verification(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "J1"); self.src(rg, kind, "J1", self.SV1); late(rg, which, "rj1", "J1", basis=basis(source_vintage_ref=self.SV1))
            a = rg.co.gateway.complete_non_delivery_authoritative("rj1", kind); self.assertIn(("SOURCE_VINTAGE_BASIS_JOIN", "sv-one@1"), a.verification, which)
    def test_two_outcomes_with_the_same_key_but_different_source_bases_hold_authoritative_completion(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "J1"); self.src(rg, kind, "J1", self.SV1)
            late(rg, which, "rj1", "J1", basis=basis(source_vintage_ref=self.SV1))
            self.assertTrue(rg.co.gateway.complete_non_delivery_authoritative("rj1", kind).authoritative, which)      # alone it joins unambiguously
            rg.reg.entries.append(RP.GovernedEntry(CPB, "causal-request-fixture-b", RP.CURRENT, role=RP.CAUSAL_POLICY_ROLE, binds=rg.reg.sub(kind, "J2"))); self.src(rg, kind, "J2", self.SV2)
            late(rg, which, "rj2", "J2", basis=basis(causal_policy_ref=CPB, source_vintage_ref=self.SV2))
            for rid in ("rj1", "rj2"):
                with self.assertRaises(Refusal) as e: rg.co.gateway.complete_non_delivery_authoritative(rid, kind)
                self.assertEqual(e.exception.code, "AUTHORITATIVE_COMPLETION_SOURCE_BASIS_JOIN_AMBIGUOUS_HELD", (which, rid))
                self.assertIsNotNone(stored(rg, kind, "J1" if rid == "rj1" else "J2"))      # the stored decisions are untouched; the synthetic projection stays available
    def test_O6_a_status_source_authority_failure_is_not_explained_away_as_late_visibility_but_row_content_cannot_prove_a_prefence_fault(self):
        from . import test_boundaries as TB
        gw = TB._gw(avail=4, visible=12); gw.allow_uncommitted_status = False
        self.assertEqual(gw.resolve("a", TB._entry(), TB.I, TB.I, 3, 10, TB._health()).reason, "STATUS_SOURCE_NOT_COMMITTED_PROJECTION")      # proven by the SOURCE itself: outranks the delay
        gw2 = TB._gw(avail=4, visible=12, vint="EVENTUAL"); self.assertEqual(gw2.resolve("b", TB._entry(), TB.I, TB.I, 3, 10, TB._health(), data_vintage_mode="ORIGINAL_AS_OBSERVED").reason, "LATE_VISIBILITY")      # a row not yet visible is post-fence data: its own mode cannot prove a fault
        gw3 = TB._gw(avail=4, visible=4, vint="EVENTUAL"); self.assertEqual(gw3.resolve("c", TB._entry(), TB.I, TB.I, 3, 10, TB._health(), data_vintage_mode="ORIGINAL_AS_OBSERVED").reason, "DATA_VINTAGE_MODE_MISMATCH")      # visible: the mismatch stands
        gw4 = TB._gw(avail=4, visible=12); self.assertEqual(gw4.resolve("d", TB._entry(), TB.I, TB.I, 3, 10, TB._health()).reason, "LATE_VISIBILITY")      # authority fine: ordinary delay is still delay

    def test_O12_a_shared_policy_or_a_policy_bound_to_another_manifest_binding_is_not_usable_for_this_request(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); other = RP.causal_subject(kind, rg.e.feature_id, rg.e.feature_version, "XAUUSD", "OTHER", "M-A" if kind == "FW" else "D-OTHER")
            rg.reg.bind(kind, "S1", ref=R("pol"), binds=frozenset({other}))      # a shared policy whose registry binding does NOT list this request
            got = timely(rg, which, "rs1", "S1", basis=basis(causal_policy_ref=R("pol"))); self.assertNotEqual(got[0], "DELIVERED", which); self.assertEqual(stored(rg, kind, "S1").reason, "REQUEST_CAUSAL_POLICY_UNVERIFIED", which)
            rg2 = wire(Rig103()); wrong_binding = RP.causal_subject(kind, rg2.e.feature_id, rg2.e.feature_version, "XAUUSD", "S2", "OTHER-BINDING")      # right consumer/dependency/scope/window, another governed manifest/dataset binding
            rg2.reg.bind(kind, "S2", ref=R("pol"), binds=wrong_binding); timely(rg2, which, "rs2", "S2", basis=basis(causal_policy_ref=R("pol"))); self.assertEqual(stored(rg2, kind, "S2").reason, "REQUEST_CAUSAL_POLICY_UNVERIFIED", which)
            rg3 = wire(Rig103()); rg3.reg.bind(kind, "S3", ref=R("pol"), binds=frozenset({rg3.reg.sub(kind, "S3"), other})); self.assertEqual(timely(rg3, which, "rs3", "S3", basis=basis(causal_policy_ref=R("pol")))[0], "DELIVERED", which)      # control: the shared binding lists this exact request
