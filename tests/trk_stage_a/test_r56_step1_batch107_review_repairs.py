"""BATCH 107 - repairs of the independent re-review of Step 1 (head e88c69c2), each as a regression through the ordinary entry points (FW `deliver`, ML `deliver_ml`) or the aggregate `ResponseIssuer`.
HIGH-1 O-10 join survives a restart; HIGH-2 the manifest purpose binds a caller that names no mode / an unclassified purpose; MEDIUM-1 sub-requests bound to the parent; MEDIUM-2 manifest decode keeps non-structured entries; MEDIUM-3 a caller cannot claim the manifest-purpose origin; MEDIUM-4 first-arrival basis pinned despite a transient hold; LOW-1 an unreceipted earlier attempt marks the basis unproven.
Every registry, clock and manifest is a labelled SYNTHETIC fixture. Nothing here qualifies a source, clears a gate or awards an A07 qualifier."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, resolver_policy as RP, request_basis as RB, response_issue as RI
from .test_r56_step1_batch105_g1_g4_request_basis import *
from .test_r56_step1_batch105_g1_g4_request_basis import SourceJoinAndPrecedence as _SJC, CPB
from .test_r56_step1_batch103_composition_admission_order import FENCE, DUE

_H = {"SJ": _SJC}      # the helper class is kept out of the module namespace so pytest does not collect (and re-run) it here
for _n in [k for k, v in list(globals().items()) if isinstance(v, type) and issubclass(v, unittest.TestCase) and k != 'Repairs']: del globals()[_n]
SJ = lambda name: _H["SJ"](name); SJ.SV1, SJ.SV2 = _H["SJ"].SV1, _H["SJ"].SV2

def auth(rg, kind, rid):
    try: return "AUTHORITATIVE" if rg.co.gateway.complete_non_delivery_authoritative(rid, kind).authoritative else "NOT_AUTHORITATIVE"
    except Refusal as e: return e.code

class Repairs(unittest.TestCase):
    def test_H1_the_source_basis_join_is_read_from_the_durable_record_so_a_fresh_process_still_holds_an_ambiguous_join(self):
        t = SJ("test_O6_a_status_source_authority_failure_is_not_explained_away_as_late_visibility_but_row_content_cannot_prove_a_prefence_fault")
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "J1"); t.src(rg, kind, "J1", SJ.SV1); late(rg, which, "rj1", "J1", basis=basis(source_vintage_ref=SJ.SV1))
            rg.reg.entries.append(RP.GovernedEntry(CPB, "causal-request-fixture-b", RP.CURRENT, role=RP.CAUSAL_POLICY_ROLE, binds=rg.reg.sub(kind, "J2"))); t.src(rg, kind, "J2", SJ.SV2); late(rg, which, "rj2", "J2", basis=basis(causal_policy_ref=CPB, source_vintage_ref=SJ.SV2))
            gw = restart(rg)
            with self.assertRaises(Refusal) as c: gw.complete_non_delivery_authoritative("rj1", kind)
            self.assertEqual(c.exception.code, "AUTHORITATIVE_COMPLETION_SOURCE_BASIS_JOIN_AMBIGUOUS_HELD", which)
    def test_H1_control_a_single_basis_for_the_key_completes_after_a_restart(self):
        t = SJ("test_O6_a_status_source_authority_failure_is_not_explained_away_as_late_visibility_but_row_content_cannot_prove_a_prefence_fault")
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "J1"); t.src(rg, kind, "J1", SJ.SV1); late(rg, which, "rj1", "J1", basis=basis(source_vintage_ref=SJ.SV1))
            gw = restart(rg); self.assertEqual(gw.complete_non_delivery_authoritative("rj1", kind).authoritative, True, which)
    def test_H2_an_as_known_manifest_with_a_caller_that_names_no_mode_never_delivers_a_corrected_row(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "E1", ref=R("pol")); set_row_mode(rg, CORR)
            got = timely(rg, which, "re1", "E1", mpurpose="AS_KNOWN_REPLAY", **({"vintage": CORR} if False else {}))
            self.assertNotEqual(got[0], "DELIVERED", which)
    def test_H2_an_unclassified_purpose_with_a_named_corrected_mode_never_delivers(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "E2", ref=R("pol")); set_row_mode(rg, CORR)
            got = timely(rg, which, "re2", "E2", mpurpose="odd-purpose", **({"vintage": CORR} if which == "ml" else {"data_vintage_mode": CORR}))
            self.assertNotEqual(got[0], "DELIVERED", which)
    def test_M3_a_caller_cannot_claim_the_manifest_purpose_origin(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); got = timely(rg, which, "ro1", "O1", basis=RB.RequestBasis(mode=ORIG, origin="MANIFEST_PURPOSE")); st = stored(rg, kind, "O1")
            self.assertNotEqual(got[0], "DELIVERED"); self.assertEqual(auth(rg, kind, "ro1"), "AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD", which)
    def test_M3_unit_merge_rejects_the_caller_origin_but_accepts_the_two_caller_origins(self):
        self.assertEqual(RB.merge(RB.RequestBasis(mode=ORIG, origin="MANIFEST_PURPOSE"), None, (), "AS_KNOWN_REPLAY").held, "REQUEST_BASIS_ORIGIN_NOT_ALLOWED")
        self.assertIsNone(RB.merge(RB.RequestBasis(mode=ORIG, origin="REQUEST_BINDING"), None, (), "AS_KNOWN_REPLAY").held)
    def test_M4_a_first_arrival_at_T_with_a_registry_blip_keeps_the_first_basis_at_the_retry(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "T1", ref=R("pol")); rg.clock.t = DUE; rg.reg.boom = True
            go(rg, which, "rt1", "T1", basis=basis(causal_policy_ref=R("pol"))); rg.reg.boom = False; go(rg, which, "rt1", "T1", basis=basis(causal_policy_ref=R("pol")))
            self.assertIsNotNone(stored(rg, kind, "T1").request_semantics.request_causal_policy_ref, which); self.assertIsNone(stored(rg, kind, "T1").request_semantics.basis_held, which)
    def test_L1_an_unreceipted_earlier_attempt_never_lets_a_second_policy_attach_to_the_first_receipt(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "U1", ref=R("pol")); rg.reg.bind(kind, "U1", ref=CPB, idstr="causal-request-fixture-b")
            def boom(): raise OSError("clock down")
            rg.clock.mint = boom; rg.clock.t = FENCE - 1; go(rg, which, "ru1", "U1", basis=basis(causal_policy_ref=R("pol"))); del rg.clock.mint
            rg.clock.t = FENCE - 1; go(rg, which, "ru1", "U1", basis=basis(causal_policy_ref=CPB)); rg.clock.t = DUE; go(rg, which, "ru1", "U1", basis=basis(causal_policy_ref=CPB))
            self.assertIsNone(getattr(stored(rg, kind, "U1").request_semantics, "request_causal_policy_ref", None), which)
    def test_M2_manifest_decode_keeps_non_structured_requirement_entries(self):
        from .test_r56_consumer_request import req
        m = req()
        for vr in (("ORIGINAL_AS_OBSERVED",), (("F", 1, "ORIGINAL"),)):
            mm = dataclasses.replace(m, vintage_requirements=vr); old = RI._enc(dataclasses.asdict(mm)); self.assertEqual(old, RI._enc(RI._manifest_enc(mm))); import json; self.assertEqual(RI._manifest_dec(json.loads(old)), mm, vr)

    def test_R2_1_a_registry_blip_at_a_first_arrival_BEFORE_T_keeps_the_first_basis_and_refuses_a_second_policy(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "T4", ref=R("pol")); rg.reg.bind(kind, "T4", ref=CPB, idstr="causal-request-fixture-b"); rg.clock.t = FENCE - 1; rg.reg.boom = True
            self.assertEqual(go(rg, which, "rt4", "T4", basis=basis(causal_policy_ref=R("pol")))[0], "GOVERNED_REF_UNVERIFIABLE", which); rg.reg.boom = False
            self.assertEqual(go(rg, which, "rt4", "T4", basis=basis(causal_policy_ref=CPB))[0], "RESOLUTION_IDENTITY_PARAMETERS_DIFFER", which)      # policy B never attaches to the policy-A receipt
            go(rg, which, "rt4", "T4", basis=basis(causal_policy_ref=R("pol"))); rg.clock.t = DUE; go(rg, which, "rt4", "T4", basis=basis(causal_policy_ref=R("pol"))); sem = stored(rg, kind, "T4").request_semantics
            self.assertIsNone(sem.basis_held, which); self.assertIsNotNone(sem.request_causal_policy_ref, which)      # the unchanged policy completes with its own basis
    def test_R2_2_a_manifest_requirement_entry_that_shares_a_key_name_is_kept_as_it_was_written(self):
        import json
        from .test_r56_consumer_request import req
        m = req()
        for vr in (({"mode": "free-text alias entry"},), ({"feature_id": "F"},), ({"mode": "a", "extra": 1},)):
            mm = dataclasses.replace(m, vintage_requirements=vr); old = RI._enc(dataclasses.asdict(mm)); self.assertEqual(old, RI._enc(RI._manifest_enc(mm)), vr); self.assertEqual(RI._enc(RI._manifest_enc(RI._manifest_dec(json.loads(old)))), old, vr)
    def test_R2_3_the_issuer_refuses_a_purpose_conflict_at_issue_and_at_recover_not_only_in_the_private_helper(self):
        from .test_r56_step1_batch106_g4_aggregate_issue import Agg, KINDS, CTX, code as c2
        from stage_a.storage.object_store import InMemoryObjectStore
        for kind in KINDS:
            a = Agg(kind, i_mode=CORR, j_mode=CORR); a.reg._m["rqM"] = dataclasses.replace(a.reg._m["rqM"], purpose="AS_KNOWN_REPLAY")
            self.assertEqual(c2(a.issue, a.issuer(mixed_view_registry=None)), "RESPONSE_ISSUE_OUTCOME_PURPOSE_CONFLICTS_WITH_MANIFEST", kind)      # issue
            store = InMemoryObjectStore(); b = Agg(kind, i_mode=CORR, j_mode=CORR, durable=store); b.reg._m["rqM"] = dataclasses.replace(b.reg._m["rqM"], purpose="AS_KNOWN_REPLAY"); iss = b.issuer(mixed_view_registry=None); iss._check_purpose = lambda *x: None; b.issue(iss)      # a record written WITHOUT the check
            self.assertEqual(c2(b.issuer(mixed_view_registry=None).recover, "rqM"), "RESPONSE_ISSUE_OUTCOME_PURPOSE_CONFLICTS_WITH_MANIFEST", kind)      # recover
    def test_R2_4_an_unreadable_unreceipted_marker_fails_closed_so_a_second_policy_is_not_attached(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "U2", ref=R("pol")); rg.reg.bind(kind, "U2", ref=CPB, idstr="causal-request-fixture-b")
            def boom(): raise OSError("clock down")
            rg.clock.mint = boom; rg.clock.t = FENCE - 1; go(rg, which, "ru2", "U2", basis=basis(causal_policy_ref=R("pol"))); del rg.clock.mint
            def bad(i): raise OSError("marker unreadable")
            rg.co.gateway.final_store.was_unreceipted = bad; rg.clock.t = FENCE - 1; go(rg, which, "ru2", "U2", basis=basis(causal_policy_ref=CPB)); rg.clock.t = DUE; go(rg, which, "ru2", "U2", basis=basis(causal_policy_ref=CPB))
            self.assertIsNone(getattr(stored(rg, kind, "U2").request_semantics, "request_causal_policy_ref", None), which)
    def test_O20c_another_dependencys_row_and_an_after_fence_row_never_prove_absence_or_fill_the_request(self):      # Manager 8 Dec: no universal traversal order; the distinctions hold
        from . import test_boundaries as TB
        g = TB._gw(fid=TB.J, mvfid=TB.J)      # the ONLY published row belongs to ANOTHER dependency (J)
        r = g.resolve("o20c1", TB._entry(), TB.I, TB.I, 3, 10, TB._health(), True, consumer_id="FW")
        self.assertIsInstance(r, G.NonDeliveryResolution); self.assertEqual(r.reason, "REQUIRED_DEPENDENCY_ABSENT"); self.assertIsNone(getattr(r, "delivered_feature_hash", None))      # J's row neither fills I nor is cited as evidence for I
        g2 = TB._gw(avail=50, visible=50)      # a row exists but became available AFTER the fence
        r2 = g2.resolve("o20c2", TB._entry(), TB.I, TB.I, 3, 10, TB._health(), True, consumer_id="FW")
        self.assertIsInstance(r2, G.NonDeliveryResolution); self.assertNotEqual(r2.reason, "REQUIRED_DEPENDENCY_ABSENT"); self.assertNotIsInstance(r2, G.Binding)      # a post-fence row is not-yet-available, never "absent" and never delivered
    def test_O23_F1_a_window_decided_before_the_unclassified_purpose_hold_still_replays_its_stored_outcome_on_both_consumers(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); self.assertEqual(timely(rg, which, "rr1", "R1", mpurpose="RESEARCH_CORRECTED")[0], "DELIVERED", which); self.assertIsInstance(stored(rg, kind, "R1"), G.Binding)      # decided under a legacy pin (no basis recorded)
            rg.mr._m["rr1"] = dataclasses.replace(rg.mr._m["rr1"], purpose="odd-purpose")      # the admitted purpose is now one this component cannot classify (as for a window decided before the hold existed)
            self.assertEqual(go(rg, which, "rr1", "R1")[0], "DELIVERED", which); self.assertIsInstance(stored(rg, kind, "R1"), G.Binding)      # REPLAY of the stored outcome, never PARAMETERS_DIFFER
            fresh = wire(Rig103()); self.assertNotEqual(timely(fresh, which, "rr2", "R2", mpurpose="odd-purpose")[0], "DELIVERED", which)      # control: a FRESH window under that purpose still holds
    def _absent_rig(self, *, head, unreadable=False, rows="none"):
        import types
        rg = wire(Rig103()); gw = rg.co.gateway; orig = {k: list(v) for k, v in gw.rows.items()}
        if not head:
            class NoHead:
                def __init__(s, inner): s._i = inner; s.authoritative = False; s.built_head = None
                def __getattr__(s, k): return getattr(s._i, k)
            gw.status = NoHead(gw.status)
        if unreadable:
            class Boom(dict):
                def get(self, *a, **k): raise OSError("population store unreadable")
            gw.rows = Boom()
        elif rows == "none": gw.rows = {}
        elif rows == "late": gw.rows = {k: [dataclasses.replace(r, available_asof=FENCE + 50, visible_at=FENCE + 50) for r in v] for k, v in orig.items()}
        elif rows == "other": gw.rows = {("OTHER-DEPENDENCY",) + k[1:]: v for k, v in orig.items()}      # a row of ANOTHER dependency only
        return rg
    def test_O24a_a_definitive_absence_needs_the_population_proof_on_both_consumers(self):      # Manager 8 Dec: proven empty / incomplete / unreadable
        for which, kind in CALLS:
            rg = self._absent_rig(head=True); got = timely(rg, which, "ra1", "A1")      # PROVEN EMPTY: settled, certified S, authoritative status-log head at T
            st = stored(rg, kind, "A1"); self.assertIsInstance(st, G.NonDeliveryResolution, which); self.assertEqual(st.reason, "REQUIRED_DEPENDENCY_ABSENT", which); self.assertIsNotNone(st.status_log_position, which)      # the store commits the FINAL claim with its visibility watermark
            self.assertNotEqual(got[0], "DELIVERED", which)      # FW receives a non-delivery; ML excludes the row
            rg = self._absent_rig(head=False); rg.clock.t = FENCE - 1; go(rg, which, "ra2", "A2"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "ra2", "A2")[0], "REQUIRED_DEPENDENCY_ABSENCE_POPULATION_UNPROVEN_HELD", which); self.assertIsNone(stored(rg, kind, "A2"), which)      # INCOMPLETE proof: a technical hold, NOTHING committed (a diagnostic, not a claim)
            rg.co.gateway.status = rg.co.gateway.status._i; go(rg, which, "ra2", "A2"); self.assertEqual(stored(rg, kind, "A2").reason, "REQUIRED_DEPENDENCY_ABSENT", which)      # retry once the proof exists: the final claim
            rg = self._absent_rig(head=True, unreadable=True); rg.clock.t = FENCE - 1; go(rg, which, "ra3", "A3"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "ra3", "A3")[0], "REQUIRED_DEPENDENCY_POPULATION_UNREADABLE_HELD", which); self.assertIsNone(stored(rg, kind, "A3"), which)      # an UNREADABLE population is never an empty one
    def test_O24a_an_unrelated_or_late_row_is_not_an_absence_claim_and_never_fills_the_request(self):
        for which, kind in CALLS:
            rg = self._absent_rig(head=True, rows="other"); got = timely(rg, which, "ra4", "A4")      # only ANOTHER dependency has a row: nothing fills THIS request
            self.assertNotEqual(got[0], "DELIVERED", which); self.assertEqual(stored(rg, kind, "A4").reason, "REQUIRED_DEPENDENCY_ABSENT", which)
            rg = self._absent_rig(head=True, rows="late"); got = timely(rg, which, "ra5", "A5")      # the row became available AFTER the fence
            self.assertNotEqual(got[0], "DELIVERED", which); self.assertNotEqual(stored(rg, kind, "A5").reason, "REQUIRED_DEPENDENCY_ABSENT", which)      # not-yet-available is not absence
            rg = self._absent_rig(head=False, rows="late"); rg.clock.t = FENCE - 1; go(rg, which, "ra6", "A6"); rg.clock.t = DUE; go(rg, which, "ra6", "A6"); self.assertNotEqual(getattr(stored(rg, kind, "A6"), "reason", None), "REQUIRED_DEPENDENCY_ABSENT", which)      # and without the proof it is still never an absence claim
    def test_O24c_registry_corruption_is_definitive_not_a_retryable_hold(self):      # independent review 9 Dec L2
        from stage_a.errors import IntegrityFailure
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "M1", ref=R("pol")); rg.clock.t = FENCE - 1
            def corrupt(*a, **k): raise IntegrityFailure("registry record corrupt")
            rg.mr.check = corrupt
            with self.assertRaises(IntegrityFailure): go(rg, which, "rmc", "M1")
            self.assertIsNone(stored(rg, kind, "M1"), which)
    def test_the_ml_excluded_row_path_is_era_classified_before_it_returns(self):      # independent review 9 Dec L3
        from stage_a.ml import receiver as RX
        from stage_a.gateway.contracts import Binding
        b = lambda e: dataclasses.replace(Binding.__new__(Binding), era=e) if False else type("B", (), {"era": e})()
        for eras, want in ((("LIVE", "BACKFILL"), "ERA_MIXED_ROW_NOT_DECLARED"), (("LIVE", None), "ERA_LINEAGE_MISSING_HELD"), (("LIVE", "LIVE"), None)):
            try: RX._era_guard([b(e) for e in eras]); got = None
            except Refusal as r: got = r.code
            self.assertEqual(got, want, eras)
    def test_O24b_a_transient_manifest_lookup_is_a_typed_retryable_hold_a_definitive_rejection_is_final_and_a_missing_manifest_is_distinct(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "M1", ref=R("pol")); reg = rg.mr; orig = reg.check; down = {"on": True}
            def flaky(*a, **k):
                if down["on"]: raise OSError("manifest registry down")
                return orig(*a, **k)
            reg.check = flaky; rg.clock.t = FENCE - 1
            self.assertEqual(go(rg, which, "rm1", "M1")[0], "CONSUMER_REQUEST_MANIFEST_LOOKUP_UNAVAILABLE_HELD", which); self.assertIsNone(stored(rg, kind, "M1"), which)      # typed technical hold on BOTH consumers; nothing committed, no absence/purpose claim
            down["on"] = False; self.assertEqual(go(rg, which, "rm1", "M1")[0], "RESOLUTION_BEFORE_SETTLEMENT", which); rg.clock.t = DUE      # the retry is decided normally (the hold was not permanent)
            self.assertEqual(go(rg, which, "rm1", "M1")[0], "DELIVERED", which)
            rg = wire(Rig103()); rg.reg.bind(kind, "M2", ref=R("pol")); rg.clock.t = FENCE - 1; go(rg, which, "rm2", "M2"); rg.mr._m["rm2"] = dataclasses.replace(rg.mr._m["rm2"], features=(("OTHER", 1, "REQUIRED"),))
            self.assertEqual(go(rg, which, "rm2", "M2")[0], "CONSUMER_REQUEST_FEATURE_NOT_IN_MANIFEST", which); self.assertIsNone(stored(rg, kind, "M2"), which)      # DEFINITIVE rejection by valid authority: a refusal before any pin/outcome (never an ML absence row)
            rg = wire(Rig103()); rg.mr._req = True; reg2 = rg.mr; rg.mr = None; rg.clock.t = FENCE - 1      # ordinary missing-manifest wiring: the registry REQUIRES a manifest and none is registered
            self.assertEqual(go(rg, which, "rm3", "M3")[0], "CONSUMER_REQUEST_MANIFEST_MISSING", which); self.assertIsNone(stored(rg, kind, "M3"), which)
