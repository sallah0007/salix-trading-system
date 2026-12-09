"""BATCH 106 item 3 (Manager follow-up on ed5c739e): G4 is enforced at the ACTUAL aggregate boundary `ResponseIssuer.issue` for a registered parent manifest and its bound sub-requests, for BOTH consumers (FW and ML manifests).
A view whose dependencies were decided under DIFFERENT data-vintage modes is issued only with an explicit declaration naming the exact per-feature lineage and an allow-policy the registry binds to THIS consumer as CURRENT; homogeneous views are unchanged; recovery/readback keep legitimate history immutable and refuse a mixed package that cannot show its declaration.
EVERY registry entry, reference, row, code table and clock is a labelled SYNTHETIC fixture. Nothing here qualifies a registry, provider or grant, clears a gate or awards an A07 qualifier."""
import dataclasses, unittest
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref, CodeTables
from stage_a.gateway import contracts as G, resolver_policy as RP, request_basis as RB, response_issue as RI, consumer_request as CR
from stage_a.gateway.v038 import FinalResolutionStore, FinalResolutionIdentity as FI
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_boundaries as TB
from .test_boundaries import R
from .test_r56_consumer_request import LA, MB, H, content, req
from .test_r56_response_issue import registry, CTX

ORIG, CORR, RECO = RB.MODES
POL = Ref(RP.RESOLVER_POLICY_REF_TYPE, b"tracker.gateway.resolver", b"1", b"\x11" * 32)
ALLOW = {k: Ref("MIXED_ALLOW_REF", b"mixed-allow-" + k.lower().encode(), b"1", bytes([n]) * 32) for n, k in ((0x31, "FW"), (0x32, "ML"))}      # FIXTURE per-consumer allow-policy references
SV = Ref("SOURCE_VINTAGE_REF", b"source-vintage-agg", b"1", b"\xbb" * 32)
KI, KJ = (TB.I.hex(), 1), (TB.J.hex(), 1)

class AggReg:
    """FIXTURE registry port answering every entry it holds."""
    def __init__(self): self.entries = []
    def entries_for(self, t, i, v): return list(self.entries)

def tables():
    return CodeTables(enums=dict(TB.ENUMS, DATA_VINTAGE_MODE=dict(TB.ENUMS["DATA_VINTAGE_MODE"], CURRENT_CORRECTED=7, CURRENT_RECOMPUTED=8)), ref_types={"R": 1})

class Agg:
    """One governed parent manifest with two REQUIRED dependencies (I, J), each resolved through its own sub-request window under the REAL Gateway; the J row is published under `j_mode`."""
    def __init__(self, kind, i_mode=ORIG, j_mode=CORR, *, sv=False, durable=None, mx=True, structured=False, eras=(None, None)):
        self.kind = kind; g = TB._gw(vint=i_mode); g.scope_unverified_rows_fixture("TEST_LITERAL_ROWS_FIXTURE_AGG"); self.g = g; g.t = tables()
        g.status.append(TB.C.StatusFact((TB.J, "f1", TB.I, TB.I, "m1"), 1, TB.C.CURRENT, 1, False))      # the J dependency's own status fact
        g.publish(TB._row(fid=TB.J, vint=j_mode)); g.final_store = FinalResolutionStore()
        for _fid, _era in ((TB.I, eras[0]), (TB.J, eras[1])):      # per-row ERA marking (Contract V0.38 Backfill / Live Era Disclosure); None = unmarked (the earlier rows)
            for _k, _v in list(g.rows.items()):
                if _k[0] == _fid: g.rows[_k] = [dataclasses.replace(_r, era=_era) for _r in _v]
        self.reg = registry(); g.request_manifests = self.reg; self.pr = AggReg(); self.mixreg = AggReg() if mx else None
        subs = {"a": (TB.I, "Wa"), "b": (TB.J, "Wb")}; self.subjects = {n: RP.causal_subject(kind, f.hex(), "f1", "XAUUSD", w, "M1") for n, (f, w) in subs.items()}
        self.pr.entries = [RP.GovernedEntry(POL, "tracker.gateway.resolver", RP.CURRENT), RP.GovernedEntry(R("tc"), "temporal-fixture", RP.CURRENT), RP.GovernedEntry(R("pol"), "causal-fixture", RP.CURRENT, role=RP.CAUSAL_POLICY_ROLE, binds=frozenset(self.subjects.values()))]      # one SHARED causal policy bound explicitly to each affected request (O-12)
        if sv: self.pr.entries.append(RP.GovernedEntry(SV, "sv-fixture", RP.CURRENT, role=RP.SOURCE_VINTAGE_ROLE, binds=self.subjects["b"]))
        g.set_policy_authority(self.pr, POL)
        if mx: self.mixreg.entries = [RP.GovernedEntry(r, r.target_id.decode(), RP.CURRENT, role=RP.MIXED_VINTAGE_ALLOW_ROLE, binds=(k,)) for k, r in ALLOW.items()]
        self.reg.register("rqM", req(consumer=kind, features=((KI[0], 1, "REQUIRED"), (KJ[0], 1, "REQUIRED")), timeframes=("H4",), purpose="RESEARCH_CORRECTED", instrument="XAUUSD", asof_interval=(10, 20), vintage_requirements=((RB.VintageRequirement(KI[0], 1, i_mode, None, R("pol")), RB.VintageRequirement(KJ[0], 1, j_mode, SV if sv else None, R("pol"))) if structured else ())))
        for sid in ("rqM-a", "rqM-b"): self.reg.bind_sub(sid, "rqM")
        self.out = {}
        for n, f, mode, sref in (("a", TB.I, i_mode, None), ("b", TB.J, j_mode, SV if sv else None)):
            self.out[n] = g.resolve_window("rqM-" + n, FI(kind, "M1", "XAUUSD", subs[n][1]), TB._entry(fid=f), TB.I, TB.I, 3, 10, TB._health(), request_basis=RB.RequestBasis(mode=mode, causal_policy_ref=R("pol"), source_vintage_ref=sref))
            assert isinstance(self.out[n], G.Binding), self.out[n]
        self.durable = durable
    def issuer(self, **k):
        kw = dict(gateway=self.g, registry=self.reg, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=lambda e: "FORMULA-" + e.feature_id.hex() + e.feature_version, resolver_policy=RP.RESOLVER_POLICY_ID, label_access_classes=LA, missingness_behaviors=MB, mixed_view_registry=self.mixreg, durable=self.durable); kw.update(k); return RI.ResponseIssuer(**kw)
    SUBS = {KI: "rqM-a", KJ: "rqM-b"}
    def decl(self, kind=None, **o):
        d = dict(policy_ref=ALLOW[kind or self.kind], lineage=((KI[0], 1, ORIG, None), (KJ[0], 1, CORR, None))); d.update(o); return RI.MixedViewDeclaration(**d)
    def issue(self, iss, decl=None): return iss.issue("rqM", self.SUBS, query_asof=15, mixed_declaration=decl)

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
KINDS = ("FW", "ML")

class AggregateG4(unittest.TestCase):
    def test_a_mixed_view_without_a_declaration_is_never_issued_on_either_consumer(self):
        for kind in KINDS:
            a = Agg(kind); iss = a.issuer(); self.assertEqual(code(a.issue, iss), "MIXED_VINTAGE_NOT_DECLARED", kind)
            self.assertEqual(code(iss.readback, "rqM", kind, None, CTX), "CONSUMER_RESPONSE_NOT_ISSUED", kind)      # nothing was stored or pinned by the refused attempt
    def test_default_deny_without_a_registry_or_with_a_policy_not_bound_to_this_consumer(self):
        for kind in KINDS:
            a = Agg(kind, mx=False); self.assertEqual(code(a.issue, a.issuer(), a.decl()), "MIXED_VINTAGE_POLICY_UNSET", kind)      # no allow-policy source at all
            a = Agg(kind); other = "ML" if kind == "FW" else "FW"
            self.assertEqual(code(a.issue, a.issuer(), a.decl(policy_ref=ALLOW[other])), "MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER", kind)      # a real policy, but for the OTHER consumer
            self.assertEqual(code(a.issue, a.issuer(), a.decl(policy_ref=Ref("MIXED_ALLOW_REF", b"unknown", b"1", b"\x77" * 32))), "MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER", kind)
            self.assertEqual(code(a.issue, a.issuer(), a.decl(policy_ref=None)), "MIXED_VINTAGE_POLICY_UNSET", kind)
            a.mixreg.entries.append(RP.GovernedEntry(Ref("MIXED_ALLOW_REF", b"wrongrole", b"1", b"\x78" * 32), "wr", RP.CURRENT, role=RP.CAUSAL_POLICY_ROLE, binds=(kind,)))
            self.assertEqual(code(a.issue, a.issuer(), a.decl(policy_ref=Ref("MIXED_ALLOW_REF", b"wrongrole", b"1", b"\x78" * 32))), "MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER", kind)      # wrong role
    def test_a_revoked_or_unreadable_allow_policy_refuses_a_fresh_issue(self):
        for kind in KINDS:
            a = Agg(kind); a.mixreg.entries = [dataclasses.replace(e, state=RP.REVOKED) for e in a.mixreg.entries]
            self.assertEqual(code(a.issue, a.issuer(), a.decl()), "MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER", kind)
            b = Agg(kind)
            def boom(*x): raise OSError("registry down")
            b.mixreg.entries_for = boom; self.assertIn(code(b.issue, b.issuer(), b.decl()), ("MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER", "MIXED_VINTAGE_POLICY_VERIFICATION_RAISED_HELD"), kind)      # never an allow
    def test_wrong_or_incomplete_lineage_refuses_even_with_a_current_policy(self):
        for kind in KINDS:
            a = Agg(kind, sv=True); iss = a.issuer()
            self.assertEqual(code(a.issue, iss, a.decl(lineage=((KI[0], 1, ORIG, None), (KJ[0], 1, CORR, None)))), "MIXED_VINTAGE_LINEAGE_MISMATCH", kind)      # J was decided under a source/vintage basis the declaration omits
            ok = ((KI[0], 1, ORIG, None), (KJ[0], 1, CORR, SV))
            self.assertEqual(code(a.issue, iss, a.decl(lineage=((KI[0], 1, ORIG, None), (KJ[0], 1, RECO, SV)))), "MIXED_VINTAGE_LINEAGE_MISMATCH", kind)      # wrong mode for J
            self.assertEqual(code(a.issue, iss, a.decl(lineage=((KI[0], 1, ORIG, None),))), "MIXED_VINTAGE_LINEAGE_MISSING", kind)      # J missing
            self.assertEqual(code(a.issue, iss, a.decl(lineage=ok + ((KI[0], 1, ORIG, None),))), "MIXED_VINTAGE_LINEAGE_MISSING", kind)      # duplicate key
            self.assertEqual(code(a.issue, iss, a.decl(lineage=())), "MIXED_VINTAGE_LINEAGE_MISSING", kind)
            self.assertEqual(code(a.issue, iss, a.decl(lineage=((KI[0], 1, ORIG, None), (KJ[0], 1, CORR, Ref("SOURCE_VINTAGE_REF", b"other", b"1", b"\xbc" * 32))))), "MIXED_VINTAGE_LINEAGE_MISMATCH", kind)      # a different source/vintage basis
            p = a.issue(iss, a.decl(lineage=ok)); self.assertEqual({e[0] for e in p.features}, {KI[0], KJ[0]}, kind)      # the exact lineage with the current policy issues
    def test_a_properly_allowed_mixed_view_issues_reads_back_and_survives_recovery_and_later_revocation(self):
        for kind in KINDS:
            store = InMemoryObjectStore(); a = Agg(kind, durable=store); iss = a.issuer(); p = a.issue(iss, a.decl())
            self.assertIs(iss.readback("rqM", kind, p, CTX), p); self.assertIs(a.issue(iss, a.decl()), p)      # legitimate readback and genuine retry
            self.assertEqual(code(a.issue, iss, a.decl(lineage=((KI[0], 1, ORIG, None), (KJ[0], 1, CORR, None)), policy_ref=ALLOW["ML" if kind == "FW" else "FW"])), "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY", kind)      # a different declaration is a different request
            self.assertEqual(code(a.issue, iss, None), "RESPONSE_ISSUE_CHANGED_REQUEST_UNDER_SAME_IDENTITY", kind)
            a.mixreg.entries = [dataclasses.replace(e, state=RP.REVOKED) for e in a.mixreg.entries]      # revoked AFTER the legitimate issue: history is immutable
            fresh = a.issuer(); self.assertEqual(fresh.recover("rqM").package_hash, p.package_hash, kind); self.assertEqual(fresh.readback("rqM", kind, fresh.recover("rqM"), CTX).package_hash, p.package_hash)
            self.assertEqual(code(Agg(kind).issuer(mixed_view_registry=a.mixreg).issue, "rqM", a.SUBS, query_asof=15, mixed_declaration=a.decl()), "MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER", kind)      # while a NEW issue under the now-revoked policy is refused
    def test_a_mixed_package_cannot_be_recovered_or_read_back_without_its_declaration(self):
        import json
        for kind in KINDS:
            store = InMemoryObjectStore(); a = Agg(kind, durable=store); iss = a.issuer(); p = a.issue(iss, a.decl())
            iss._mixed["rqM"] = None; self.assertEqual(code(iss.readback, "rqM", kind, p, CTX), "MIXED_VINTAGE_NOT_DECLARED", kind)      # the in-process record lost its declaration
            raw, = store.get("issue/package/rqM")[:1]; rec = RI._dec(raw, "x"); rec.pop("check"); self.assertIn("mixed_view", rec)
            rec.pop("mixed_view"); rec["check"] = H(rec); store2 = InMemoryObjectStore(); store2.put_if_absent("issue/package/rqM", RI._enc(rec))      # a record written WITHOUT the declaration (an earlier layout / a bypass)
            self.assertEqual(code(a.issuer(durable=store2).recover, "rqM"), "MIXED_VINTAGE_NOT_DECLARED", kind)
            rec2 = RI._dec(raw, "x"); rec2.pop("check"); rec2["mixed_view"]["lineage"][0][2] = RECO; rec2["check"] = H(rec2); store3 = InMemoryObjectStore(); store3.put_if_absent("issue/package/rqM", RI._enc(rec2))
            self.assertEqual(code(a.issuer(durable=store3).recover, "rqM"), "MIXED_VINTAGE_LINEAGE_MISMATCH", kind)      # a declaration that no longer matches the pinned outcomes
    def test_homogeneous_controls_are_unchanged_and_cannot_claim_mixing(self):
        for kind in KINDS:
            for mode in (ORIG, CORR):
                a = Agg(kind, i_mode=mode, j_mode=mode); iss = a.issuer(mixed_view_registry=None); p = a.issue(iss); self.assertIs(iss.readback("rqM", kind, p, CTX), p, (kind, mode))      # no declaration, no registry needed
                b = Agg(kind, i_mode=mode, j_mode=mode); self.assertEqual(code(b.issue, b.issuer(), b.decl(lineage=((KI[0], 1, mode, None), (KJ[0], 1, mode, None)))), "CLAIMED_MODE_NOT_HOMOGENEOUS_MODE", (kind, mode))
    def test_a_sub_request_not_bound_to_the_parent_is_refused_at_issue_on_both_consumers(self):      # re-review MEDIUM-1
        for kind in KINDS:
            a = Agg(kind, i_mode=CORR, j_mode=CORR); a.reg._parent.pop("rqM-b"); self.assertEqual(code(a.issue, a.issuer(mixed_view_registry=None)), "RESPONSE_ISSUE_SUB_REQUEST_NOT_BOUND_TO_PARENT", kind)
            b = Agg(kind, i_mode=CORR, j_mode=CORR); b.reg._parent["rqM-b"] = "someOtherParent"; self.assertEqual(code(b.issue, b.issuer(mixed_view_registry=None)), "RESPONSE_ISSUE_SUB_REQUEST_NOT_BOUND_TO_PARENT", kind)
            c = Agg(kind, i_mode=CORR, j_mode=CORR); self.assertIsNotNone(c.issue(c.issuer(mixed_view_registry=None)), kind)      # control: both bound
    def test_an_as_known_parent_never_carries_a_corrected_outcome_and_a_recorded_purpose_must_match(self):      # re-review MEDIUM-1 (purpose at issue)
        import types
        for kind in KINDS:
            a = Agg(kind, i_mode=CORR, j_mode=CORR); iss = a.issuer(mixed_view_registry=None); m = a.reg.get("rqM") if hasattr(a.reg, "get") else a.reg._m["rqM"]
            pins = {KI: a.out["a"], KJ: a.out["b"]}
            iss._check_purpose(dataclasses.replace(m, purpose="RESEARCH_CORRECTED"), pins)      # control: a research parent may carry corrected outcomes
            self.assertEqual(code(iss._check_purpose, dataclasses.replace(m, purpose="AS_KNOWN_REPLAY"), pins), "RESPONSE_ISSUE_OUTCOME_PURPOSE_CONFLICTS_WITH_MANIFEST", kind)
            bare = dataclasses.replace(a.out["a"], request_semantics=None); self.assertEqual(code(iss._check_purpose, dataclasses.replace(m, purpose="AS_KNOWN_REPLAY"), {KI: bare}), "RESPONSE_ISSUE_OUTCOME_PURPOSE_CONFLICTS_WITH_MANIFEST", kind)      # the outcome's own corrected mode alone conflicts with an as-known parent
            sem = types.SimpleNamespace(purpose="RESEARCH_RECOMPUTED"); fake = types.SimpleNamespace(request_semantics=sem, entry=a.out["a"].entry)
            self.assertEqual(code(iss._check_purpose, dataclasses.replace(m, purpose="RESEARCH_CORRECTED"), {KI: fake}), "RESPONSE_ISSUE_OUTCOME_PURPOSE_CONFLICTS_WITH_MANIFEST", kind)
    def test_a_window_id_reads_back_under_its_issued_parent_for_mixed_and_homogeneous_aggregates_with_exact_membership(self):      # Manager 8 Dec 07:27: desk/ML consume pass the WINDOW id
        for kind in KINDS:
            for mixed in (True, False):
                a = Agg(kind, i_mode=ORIG if mixed else CORR, j_mode=CORR); iss = a.issuer(); lin = ((KI[0], 1, ORIG if mixed else CORR, None), (KJ[0], 1, CORR, None)); p = a.issue(iss, a.decl(lineage=lin) if mixed else None)
                for sub, k in (("rqM-a", KI), ("rqM-b", KJ)):
                    self.assertIs(iss.readback(sub, kind, p, CTX, a.out["a" if k == KI else "b"]), p, (kind, mixed, sub))      # POSITIVE: the window id + its own pinned outcome
                    self.assertIs(iss.readback(sub, kind, p, CTX), p, (kind, mixed, sub))      # and without an outcome
                self.assertIs(iss.readback("rqM", kind, p, CTX, a.out["b"]), p, (kind, mixed))      # the parent id keeps working as before
                self.assertEqual(code(iss.readback, "rqM-a", kind, p, CTX, a.out["b"]), "CONSUMER_RESPONSE_OUTCOME_NOT_THIS_WINDOWS", (kind, mixed))      # a SIBLING window's outcome is a foreign member
                self.assertEqual(code(iss.readback, "rqM-zz", kind, p, CTX), "CONSUMER_RESPONSE_NOT_ISSUED", (kind, mixed))      # an unrelated single-window id is unchanged
                self.assertEqual(code(iss.readback, "rqM-a", "ML" if kind == "FW" else "FW", p, CTX), "CONSUMER_RESPONSE_FOREIGN_CONSUMER", (kind, mixed))
                self.assertEqual(code(iss.readback, "rqM-a", kind, dataclasses.replace(p, query_asof=16), CTX), "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE", (kind, mixed))
    def test_a_window_id_of_a_foreign_parent_or_a_rebound_registry_is_refused_and_a_fresh_durable_issuer_resolves_the_window(self):
        for kind in KINDS:
            store = InMemoryObjectStore(); a = Agg(kind, i_mode=ORIG, j_mode=CORR, durable=store); iss = a.issuer(); p = a.issue(iss, a.decl())
            a.reg._parent["rqM-b"] = "someOtherParent"; self.assertEqual(code(iss.readback, "rqM-b", kind, p, CTX), "CONSUMER_RESPONSE_SUB_REQUEST_FOREIGN_PARENT", kind)      # the registry and the stored membership disagree
            a.reg._parent["rqM-b"] = "rqM"
            fresh = a.issuer(); self.assertIs(fresh.readback("rqM-a", kind, p, CTX, None) is not None, True)      # restart: recovered from the durable record by the parent the registry names
    def test_the_ordinary_fw_desk_accepts_the_window_id_of_an_aggregate_and_refuses_a_foreign_package(self):
        from . import test_r56_response_issue as RT
        from stage_a.fw import outcome_desk as OD
        a = Agg("FW", i_mode=ORIG, j_mode=CORR); iss = a.issuer(); p = a.issue(iss, a.decl()); w = FI("FW", "M1", "XAUUSD", "Wa")
        d = OD.OutcomeSeriesDesk(a.g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rqM-a", w.manifest_or_dataset_binding_id), identity=w)
        got = code(d.request, "rqM-a", RT.pkg(), RT.ctx(), identity=w, response_package=p, response_context=CTX); self.assertNotEqual(got, "CONSUMER_RESPONSE_NOT_ISSUED")      # the readback no longer fails on the window id
        self.assertEqual(code(d.request, "rqM-a", RT.pkg(), RT.ctx(), identity=w, response_package=dataclasses.replace(p, query_asof=16), response_context=CTX), "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE")
    def test_a_sub_claimed_by_two_parents_and_a_registry_bound_non_member_window_are_refused(self):      # re-review 3, L1/L2
        for kind in KINDS:
            a = Agg(kind, i_mode=ORIG, j_mode=CORR); iss = a.issuer(); p = a.issue(iss, a.decl())
            a.reg.bind_sub("rqM-a2", "rqM"); self.assertEqual(code(iss.readback, "rqM-a2", kind, p, CTX), "CONSUMER_RESPONSE_NOT_ISSUED", kind)      # bound by the registry but NOT a stored member of the issued package
            iss._issued["rqX"] = iss._issued["rqM"]; self.assertEqual(code(iss.readback, "rqM-a", kind, p, CTX), "CONSUMER_RESPONSE_SUB_REQUEST_IN_MORE_THAN_ONE_PARENT", kind)
    def test_O22_after_an_ordinary_restart_a_window_readback_is_held_until_the_authoritative_parent_is_recovered(self):      # Manager 8 Dec (O-22)
        for kind in KINDS:
            store = InMemoryObjectStore(); a = Agg(kind, i_mode=ORIG, j_mode=CORR, durable=store); p = a.issue(a.issuer(), a.decl())
            fresh = Agg(kind, i_mode=ORIG, j_mode=CORR, durable=store); fresh.reg._m.clear(); fresh.reg._parent.clear(); e = fresh.issuer()      # a restarted process: no registry parentage, nothing issued in memory
            self.assertEqual(code(e.readback, "rqM-a", kind, p, CTX), "CONSUMER_RESPONSE_PARENT_NOT_RECOVERED_HELD", kind)      # typed hold: parentage is never guessed
            self.assertEqual(code(e.readback, "rqM-b", kind, p, CTX, a.out["b"]), "CONSUMER_RESPONSE_PARENT_NOT_RECOVERED_HELD", kind)
            self.assertEqual(code(e.readback, "rqM-unrelated", kind, p, CTX), "CONSUMER_RESPONSE_NOT_ISSUED", kind)      # an id the durable record does not name is not held, it is not issued
            e.recover("rqM")      # the normal recovery sequence: the AUTHORITATIVE parent first
            self.assertIs(e.readback("rqM", kind, p, CTX) is not None, True); self.assertEqual(e.readback("rqM-a", kind, p, CTX).package_hash, p.package_hash, kind)
            self.assertIs(e.readback("rqM-a", kind, p, CTX, fresh.out["a"]), e._issued["rqM"][0]); self.assertEqual(code(e.readback, "rqM-a", kind, p, CTX, fresh.out["b"]), "CONSUMER_RESPONSE_OUTCOME_NOT_THIS_WINDOWS", kind)      # the recovered process's own window outcome is accepted, its sibling is not
            self.assertEqual(code(Agg(kind, i_mode=ORIG, j_mode=CORR).issuer().readback, "rqM-a", kind, p, CTX), "CONSUMER_RESPONSE_NOT_ISSUED", kind)      # no durable store at all: unchanged historical answer
    def test_era_disclosure_allowed_denied_missing_lineage_and_single_era_controls_on_both_consumers(self):      # Manager 8 Dec: Contract V0.38 Backfill / Live Era Disclosure
        L, B = "LIVE", "BACKFILL"
        for kind in KINDS:
            lin = lambda ea, eb: ((KI[0], 1, ORIG, None, ea), (KJ[0], 1, ORIG, None, eb))
            a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=(L, B)); self.assertEqual((a.out["a"].era, a.out["b"].era), (L, B), kind)      # the era travels onto each stored Binding
            iss = a.issuer(); self.assertEqual(code(a.issue, iss), "MIXED_VINTAGE_NOT_DECLARED", kind)      # DENIED: backfill + live without a declaration (modes alone are homogeneous)
            self.assertEqual(code(a.issue, iss, a.decl(lineage=((KI[0], 1, ORIG, None), (KJ[0], 1, ORIG, None)))), "MIXED_VINTAGE_LINEAGE_MISMATCH", kind)      # DENIED: a declaration whose lineage omits the per-row era
            self.assertEqual(code(a.issue, iss, a.decl(lineage=lin(L, L))), "MIXED_VINTAGE_LINEAGE_MISMATCH", kind)      # DENIED: wrong era for a feature
            self.assertEqual(code(a.issue, a.issuer(mixed_view_registry=AggReg()), a.decl(lineage=lin(L, B))), "MIXED_VINTAGE_POLICY_NOT_CURRENT_FOR_CONSUMER", kind)      # DENIED: no current allow-policy for this consumer
            p = a.issue(iss, a.decl(lineage=lin(L, B))); self.assertIs(iss.readback("rqM", kind, p, CTX), p, kind)      # ALLOWED: exact declaration + current allow-policy
            self.assertIs(iss.readback("rqM-a", kind, p, CTX, a.out["a"]), p, kind)
            m = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=(L, None)); self.assertEqual(code(m.issue, m.issuer(), m.decl(lineage=lin(L, None))), "ERA_LINEAGE_MISSING_HELD", kind)      # MISSING LINEAGE: one row marked, one not: held
            u = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=(L, "UNKNOWN-ERA")); self.assertEqual(code(u.issue, u.issuer()), "ERA_LINEAGE_MISSING_HELD", kind)      # an unknown marking cannot be classified
            for same in (L, B):      # SINGLE ERA: homogeneous, no declaration needed, none may claim mixing
                h = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=(same, same)); hi = h.issuer(mixed_view_registry=None); hp = h.issue(hi); self.assertIs(hi.readback("rqM", kind, hp, CTX), hp, (kind, same))
                self.assertEqual(code(h.issue, h.issuer(), h.decl(lineage=lin(same, same))), "CLAIMED_MODE_NOT_HOMOGENEOUS_MODE", (kind, same))
            n = Agg(kind, i_mode=ORIG, j_mode=ORIG); ni = n.issuer(mixed_view_registry=None); np_ = n.issue(ni); self.assertIs(ni.readback("rqM", kind, np_, CTX), np_, kind)      # unmarked rows: the historical behaviour, unchanged
    def test_era_mixed_package_survives_a_fresh_durable_issuer_and_its_historical_bytes_are_four_item_lineage(self):
        L, B = "LIVE", "BACKFILL"
        for kind in KINDS:
            store = InMemoryObjectStore(); a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=(L, B), durable=store); p = a.issue(a.issuer(), a.decl(lineage=((KI[0], 1, ORIG, None, L), (KJ[0], 1, ORIG, None, B))))
            self.assertEqual(a.issuer().recover("rqM").package_hash, p.package_hash, kind)      # a fresh issuer recovers the era-declared package
            old = Agg(kind, i_mode=ORIG, j_mode=CORR); self.assertEqual(RI._lineage_enc(old.issuer()._view({KI: old.out["a"], KJ: old.out["b"]})), [[KI[0], 1, ORIG, None], [KJ[0], 1, CORR, None]], kind)      # no era => the earlier four-item lineage bytes exactly
    def test_an_ml_row_spanning_eras_or_partly_marked_is_refused_and_an_unmarked_or_single_era_row_is_unchanged(self):
        from stage_a.ml import receiver as RX
        from .test_r43_ml_integration import NONE_, EXCL
        class GwShim:
            def __init__(s, outs): s._o = {o.request_id: o for o in outs}
            def outcome(s, rid, c): return s._o.get(rid)
        for eras, want in (((("LIVE", "BACKFILL")), "ERA_MIXED_ROW_NOT_DECLARED"), (("LIVE", None), "ERA_LINEAGE_MISSING_HELD"), (("LIVE", "X"), "ERA_LINEAGE_MISSING_HELD"), (("LIVE", "LIVE"), None), (("BACKFILL", "BACKFILL"), None), ((None, None), None)):
            a = Agg("ML", i_mode=ORIG, j_mode=ORIG, eras=eras); outs = [a.out["a"], a.out["b"]]; ents = [TB._entry(fid=TB.I), TB._entry(fid=TB.J)]
            def build(): return RX.build_row("row", R("gen"), ents, outs, GwShim(outs), ORIG, NONE_, lambda x: EXCL, allow_unverified_hash=True)
            if want: self.assertEqual(code(build), want, eras)
            else: self.assertTrue(build().included, eras)
    def test_the_stored_outcomes_themselves_carry_each_dependencys_mode_and_basis(self):
        a = Agg("FW", sv=True)
        self.assertEqual((a.out["a"].request_semantics.mode, a.out["b"].request_semantics.mode, a.out["b"].request_semantics.source_vintage_ref, a.out["a"].request_semantics.source_vintage_ref), (ORIG, CORR, SV, None))


class DurableManifestRoundTrip(unittest.TestCase):
    """Follow-up finding (comment 7493469092): a structured VintageRequirement with exact References must persist, recover and project losslessly through a FRESH issuer, for both consumers; malformed or contradictory recovered evidence is refused; earlier record bytes are unchanged."""
    def test_a_structured_manifest_with_exact_refs_issues_durably_and_a_fresh_issuer_recovers_it_typed(self):
        for kind in KINDS:
            for sv in (False, True):
                store = InMemoryObjectStore(); a = Agg(kind, sv=sv, durable=store, structured=True); iss = a.issuer(); lin = ((KI[0], 1, ORIG, None), (KJ[0], 1, CORR, SV if sv else None))
                p = a.issue(iss, a.decl(lineage=lin)); self.assertIs(iss.readback("rqM", kind, p, CTX), p)
                same = a.issuer(); self.assertEqual(same.recover("rqM").package_hash, p.package_hash, (kind, sv))      # CONTROL 1: a fresh issuer over the SAME admitted registry accepts the same manifest
                m = a.reg._m["rqM"]; self.assertTrue(all(type(r) is RB.VintageRequirement for r in m.vintage_requirements), (kind, sv))
                empty = Agg(kind, sv=sv, durable=store, structured=True); empty.reg._m.clear(); empty.reg._parent.clear()      # CONTROL 2: a fresh issuer whose registry holds NOTHING
                e = empty.issuer(); self.assertEqual(e.recover("rqM").package_hash, p.package_hash, (kind, sv))
                got = empty.reg._m["rqM"].vintage_requirements; self.assertEqual(got, m.vintage_requirements, (kind, sv)); self.assertTrue(all(type(r) is RB.VintageRequirement and (r.causal_policy_ref is None or type(r.causal_policy_ref) is Ref) for r in got))
                self.assertEqual(RB.from_manifest(empty.reg._m["rqM"], KJ).causal_policy_ref, R("pol"), (kind, sv))      # the ordinary manifest projection still sees the structured basis
    def test_malformed_or_contradictory_recovered_requirements_are_refused(self):
        for kind in KINDS:
            store = InMemoryObjectStore(); a = Agg(kind, durable=store, structured=True); p = a.issue(a.issuer(), a.decl()); raw = store.get("issue/package/rqM")[0]
            def variant(mut):
                rec = RI._dec(raw, "x"); rec.pop("check"); mut(rec); rec["check"] = H(rec); st = InMemoryObjectStore(); st.put_if_absent("issue/package/rqM", RI._enc(rec))
                b = Agg(kind, durable=st, structured=True); b.reg._m.clear(); b.reg._parent.clear(); return code(b.issuer().recover, "rqM")
            self.assertEqual(variant(lambda r: r["manifest"]["vintage_requirements"].__setitem__(0, {"__structured_vintage_requirement__": True, "feature_id": "x"})), "DURABLE_ISSUE_RECORD_CORRUPT", kind)      # a TAGGED entry that is not the structured shape (an untagged dict that is not exactly the shape is kept as before, Batch 107)
            self.assertEqual(variant(lambda r: r["manifest"]["vintage_requirements"].__setitem__(0, dict(r["manifest"]["vintage_requirements"][0], causal_policy_ref={"type": "R"}))), "DURABLE_ISSUE_RECORD_CORRUPT", kind)      # a malformed reference
            self.assertEqual(variant(lambda r: r["manifest"].__setitem__("vintage_requirements", "nope")), "DURABLE_ISSUE_RECORD_CORRUPT", kind)
            c = Agg(kind, durable=store, structured=False); self.assertEqual(code(c.issuer().recover, "rqM"), "CONSUMER_REQUEST_ID_REBOUND_TO_DIFFERENT_MANIFEST", kind)      # the registry holds a manifest WITHOUT the requirement: contradiction, never overwritten
            ok = Agg(kind, durable=store, structured=True); ok.reg._m.clear(); ok.reg._parent.clear(); self.assertEqual(ok.issuer().recover("rqM").package_hash, p.package_hash, kind)      # the untouched record still recovers
    def test_earlier_record_bytes_are_unchanged_for_a_manifest_without_structured_requirements(self):
        for kind in KINDS:
            a = Agg(kind, structured=False); m = a.reg._m["rqM"]; self.assertEqual(RI._enc(RI._manifest_enc(m)), RI._enc(dataclasses.asdict(m)), kind)      # byte-for-byte the earlier encoding
            old = dataclasses.asdict(m); self.assertEqual(RI._manifest_dec(old), m, kind)      # and an earlier-layout record decodes to the same manifest
            legacy_dict_form = dict(old, vintage_requirements=[{"feature_id": KI[0], "feature_version": 1, "mode": ORIG, "source_vintage_ref": None, "causal_policy_ref": None}])
            self.assertEqual(RI._manifest_dec(legacy_dict_form).vintage_requirements, (RB.VintageRequirement(KI[0], 1, ORIG, None, None),), kind)      # the earlier ref-less dict form is recovered as the typed requirement, not left as a dict
