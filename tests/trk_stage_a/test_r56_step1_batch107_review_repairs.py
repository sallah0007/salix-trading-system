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
for _n in [k for k, v in list(globals().items()) if isinstance(v, type) and issubclass(v, unittest.TestCase)]: del globals()[_n]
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

