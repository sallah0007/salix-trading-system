"""BATCH 110 (Manager 10 Dec, finding 2, comment 7499366859): SOURCE-OWNED era evidence is threaded through the ORDINARY accepted/recovered publication route (SimulationPublicationPath -> Composition -> Gateway -> Binding -> ML row), and where the Contract V0.38 'Backfill / Live Era Disclosure' is SELECTED (a supplied EraDisclosurePolicy) missing provenance on fresh governed work is HELD. The live-era miss rate (when availability is SUPPLIED as material) and the backfilled-EVENTUAL non-evidence rule are counted at the owning row store. Era vocabulary, deadlines and the materiality flag are labelled SUPPLIED fixtures; no enum/threshold is defined here and nothing real is qualified."""
import dataclasses, json, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, response_issue as RI
from stage_a.schema.encoding import Ref
from .test_r56_step1_batch105_g1_g4_request_basis import *
from .test_r56_step1_batch103_composition_admission_order import FENCE, DUE, Rig103
from .test_r37_sim_publication_path import supplied, F as FEAT
from .test_boundaries import I
from .test_r56_step1_batch106_g4_aggregate_issue import Agg, KI, KJ, ORIG, code as acode, KINDS, AggReg, CTX
for _n in [k for k, v in list(globals().items()) if isinstance(v, type) and issubclass(v, unittest.TestCase) and v.__module__ != __name__]: del globals()[_n]
OTHER = bytes(range(80, 96))
POL = G.EraDisclosurePolicy(Ref("ERA-CONTRACT", b"v038", b"1", None), False)
MAT = G.EraDisclosurePolicy(Ref("ERA-CONTRACT", b"v038", b"1", None), True)

class EraRoute(unittest.TestCase):
    def test_a_marked_row_carries_its_source_owned_era_through_publication_gateway_and_both_consumers_and_recovery(self):
        for era in ("LIVE", "BACKFILL"):
            for which, kind in CALLS:
                rg = wire(Rig103(supplied_over=dict(era=era))); rg.reg.bind(kind, "E1")
                self.assertEqual(json.loads(rg.co._path._sj.read_from(1)[0].body_json)["row"]["era"], era); self.assertEqual([r.era for v in rg.co.gateway.rows.values() for r in v], [era])
                self.assertEqual(timely(rg, which, "re1", "E1")[0], "DELIVERED", (era, which)); st = stored(rg, kind, "E1"); self.assertEqual(st.era, era, (era, which))      # the ordinary FW Binding / ML Binding carries it
                gw = restart(rg); self.assertEqual([r.era for v in gw.rows.values() for r in v], [era], "recovered publication keeps the era")      # RECOVERED route
    def test_an_unmarked_row_commits_exactly_the_earlier_bytes_and_replays_unmarked(self):
        rg = wire(Rig103()); body = json.loads(rg.co._path._sj.read_from(1)[0].body_json); self.assertNotIn("era", body["row"])      # no era key: the committed record bytes are the earlier bytes
        self.assertEqual([r.era for v in rg.co.gateway.rows.values() for r in v], [None])
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "E2"); self.assertEqual(timely(rg, which, "re2", "E2")[0], "DELIVERED", which); self.assertIsNone(stored(rg, kind, "E2").era, which)      # no policy selected: legacy behaviour unchanged
    def test_an_unknown_era_marking_is_never_committed(self):
        rg = Rig103(); n = rg.co._path._sj.head().seq
        with self.assertRaises(Refusal) as x: rg.co._path.commit(rg.fk, supplied(era="SOMETIMES"), "SIM_CUR", sequence=2)
        self.assertEqual(x.exception.code, "SIM_PUBLICATION_INPUT_INVALID"); self.assertEqual(rg.co._path._sj.head().seq, n)
    def test_where_the_contract_is_selected_a_row_without_source_era_evidence_is_held_and_a_marked_row_delivers(self):
        for which, kind in CALLS:
            rg = wire(Rig103()); rg.reg.bind(kind, "E3"); rg.co.gateway.set_era_policy(POL); rg.clock.t = FENCE - 1; go(rg, which, "re3", "E3"); rg.clock.t = DUE
            self.assertEqual(go(rg, which, "re3", "E3")[0], "ERA_PROVENANCE_MISSING_HELD", which); self.assertIsNone(stored(rg, kind, "E3"), which)      # unmarked, selected: HELD, nothing committed
            rg = wire(Rig103(supplied_over=dict(era="LIVE"))); rg.reg.bind(kind, "E4"); rg.co.gateway.set_era_policy(POL); self.assertEqual(timely(rg, which, "re4", "E4")[0], "DELIVERED", which)
    def test_the_era_policy_is_validated(self):
        g = Rig103().co.gateway
        for bad in (None, "x", G.EraDisclosurePolicy(None, True), G.EraDisclosurePolicy(Ref("C", b"a", b"b", None), "yes")):
            with self.assertRaises(Refusal) as x: g.set_era_policy(bad)
            self.assertEqual(x.exception.code, "ERA_POLICY_INVALID")

class EraAggregate(unittest.TestCase):
    """The aggregate issuer on the actual FW/ML issuers (the earlier mixed/declared controls live in batch 106; here: selected-contract and disclosure rules)."""
    def test_selected_contract_holds_a_fresh_package_with_no_era_evidence_but_history_and_unselected_issuance_are_unchanged(self):
        for kind in KINDS:
            a = Agg(kind, i_mode=ORIG, j_mode=ORIG); iss = a.issuer(era_policy=POL); self.assertEqual(acode(a.issue, iss), "ERA_LINEAGE_MISSING_HELD", kind)      # new governed work: unmarked, selected -> HELD
            un = a.issuer(mixed_view_registry=None); p = a.issue(un); self.assertIs(un.readback("rqM", kind, p, CTX), p, kind)      # unselected: issues as before
            m = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "LIVE")); sel = m.issuer(era_policy=POL, mixed_view_registry=None); pk = m.issue(sel); self.assertIs(sel.readback("rqM", kind, pk, CTX), pk, kind)      # known single era: delivers, no declaration
    def test_live_era_miss_rate_is_disclosed_only_when_material_with_a_backfill_row_and_never_from_backfilled_values(self):
        for kind in KINDS:
            due = lambda r: 6      # SUPPLIED punctuality terms (fixture): a live row is a miss when visible after 6
            a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL")); lin = ((KI[0], 1, ORIG, None, "LIVE"), (KJ[0], 1, ORIG, None, "BACKFILL"))
            iss = a.issuer(era_policy=MAT, era_due_of=due); p = a.issue(iss, a.decl(lineage=lin)); rep = iss.era_disclosure("rqM")
            self.assertEqual((rep["live_rows"], rep["backfill_rows"], rep["unmarked_rows"]), (1, 1, 0), kind); self.assertEqual(rep["live_miss_rate"], [rep["live_missed"], 1], kind)
            self.assertEqual(code_of(a.issue, a.issuer(era_policy=MAT), a.decl(lineage=lin)), "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", kind)      # no supplied punctuality terms: held, never a default
            nm = a.issuer(era_policy=POL, era_due_of=due); a.issue(nm, a.decl(lineage=lin)); self.assertIsNone(nm.era_disclosure("rqM"), kind)      # not material: no disclosure duty
            ll = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "LIVE")); li = ll.issuer(era_policy=MAT, era_due_of=due, mixed_view_registry=None); ll.issue(li); self.assertIsNone(li.era_disclosure("rqM"), kind)      # no backfill row: nothing to disclose alongside
            bb = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("BACKFILL", "BACKFILL")); self.assertEqual(code_of(bb.issue, bb.issuer(era_policy=MAT, era_due_of=due, mixed_view_registry=None)), "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", kind)      # only backfilled rows: no live rate can be produced -> HELD
    def test_the_disclosure_is_frozen_at_issue_recovered_exactly_and_not_changed_or_broken_by_later_row_store_changes(self):
        from stage_a.storage.object_store import InMemoryObjectStore
        from . import test_boundaries as TB
        for kind in KINDS:
            due = lambda r: 6; lin = ((KI[0], 1, ORIG, None, "LIVE"), (KJ[0], 1, ORIG, None, "BACKFILL"))
            a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL"), durable=InMemoryObjectStore()); iss = a.issuer(era_policy=MAT, era_due_of=due); p = a.issue(iss, a.decl(lineage=lin)); want = iss.era_disclosure("rqM"); self.assertEqual(want["live_miss_rate"], [0, 1], kind)
            for extra in (dataclasses.replace(TB._row(fid=TB.I), era="LIVE", visible_at=500, step_index=99), dataclasses.replace(TB._row(fid=TB.I), era=None, step_index=98)):      # later rows of the same feature id (another step, late; then an unmarked one)
                a.g.publish(extra); self.assertIs(iss.readback("rqM", kind, p, CTX), p, kind); self.assertEqual(iss.era_disclosure("rqM"), want, kind)      # the issued package stays readable and its disclosure does not drift
            fresh = a.issuer(era_policy=MAT, era_due_of=due); self.assertIsNone(fresh.era_disclosure("rqM")); fresh.recover("rqM"); self.assertEqual(fresh.era_disclosure("rqM"), want, kind)      # recovered from the record, not recomputed from the changed store
    def test_the_coverage_is_threaded_on_recovery_and_the_head_is_read_before_the_rows(self):
        h = {}; rg = wire(Rig103(supplied_over=dict(feature_id=OTHER), covered=lambda: [((FEAT, h["v"], I, I), 10 ** 6)])); h["v"] = rg.fk.feature_version
        res = rg.co.recover_publication(rg.fk); key = (FEAT, h["v"], I, I); self.assertIn(key, rg.co.gateway.row_coverage)      # the RECOVERED route states coverage too
        orig = rg.co._path.rows
        def racing():      # a commit lands while the owning read is in progress
            out = orig(); rg.co._path.commit(rg.fk, supplied(feature_id=OTHER, materialization_version="m9"), "SIM_CUR", sequence=9); return out
        rg.co._path.rows = racing; gw = rg.co._gf(rg.co._path.status_projection()); rg.co._path.feed(gw, rg.co._covered()); gw.status.refresh()
        self.assertFalse(gw._row_coverage_proves(key, FENCE), "head read BEFORE the rows: the statement is stale, never an over-claim")
    def test_the_actual_ml_row_builder_refuses_an_undeclared_era_mix_even_when_a_required_result_would_exclude_the_row(self):
        from stage_a.ml import receiver as RX
        from stage_a.schema.encoding import Ref as _R
        from . import test_boundaries as TB
        from .test_r43_ml_integration import NONE_, EXCL
        class GwShim:
            def __init__(s, outs): s._o = {o.request_id: o for o in outs}
            def outcome(s, rid, c): return s._o.get(rid)
        K = bytes(range(100, 116))
        for eras, want in ((("LIVE", "BACKFILL"), "ERA_MIXED_ROW_NOT_DECLARED"), (("LIVE", None), "ERA_LINEAGE_MISSING_HELD"), (("LIVE", "LIVE"), None), (("BACKFILL", "BACKFILL"), None), ((None, None), None)):
            a = Agg("ML", i_mode=ORIG, j_mode=ORIG, eras=eras); nd = G.NonDeliveryResolution("rqK", K, "f1", "REQUIRED_DEPENDENCY_ABSENT", 10)
            outs = [a.out["a"], a.out["b"], nd]; ents = [TB._entry(fid=TB.I), TB._entry(fid=TB.J), TB._entry(fid=K)]
            build = lambda: RX.build_row("row", _R("g", b"g", b"1", None), ents, outs, GwShim(outs), ORIG, NONE_, lambda x: EXCL, allow_unverified_hash=True)
            if want: self.assertEqual(code_of(build), want, eras)
            else: row = build(); self.assertFalse(row.included, eras); self.assertEqual(len(row.bindings), 2, eras)      # a single-era/unmarked excluded row is built as before
    def test_records_without_a_disclosure_carry_no_era_key_and_a_recovered_disclosure_is_validated(self):
        from stage_a.storage.object_store import InMemoryObjectStore
        due = lambda r: 6; lin = ((KI[0], 1, ORIG, None, "LIVE"), (KJ[0], 1, ORIG, None, "BACKFILL"))
        rec = lambda st: json.loads(st.get("issue/package/rqM")[0])
        def planted(kind, r):
            st = InMemoryObjectStore(); st.put_if_absent("issue/package/rqM", RI._enc(r)); return Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL"), durable=st)
        for kind in KINDS:
            for label, eras, kw, decl in (("no policy", (None, None), {}, False), ("not material", ("LIVE", "BACKFILL"), dict(era_policy=POL, era_due_of=due), True), ("all LIVE", ("LIVE", "LIVE"), dict(era_policy=MAT, era_due_of=due, mixed_view_registry=None), False)):
                st = InMemoryObjectStore(); ag = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=eras, durable=st); ag.issue(ag.issuer(**kw), ag.decl(lineage=lin) if decl else None); self.assertNotIn("era_disclosure", rec(st), (kind, label))      # byte stability: no key at all, not a null
            st = InMemoryObjectStore(); a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL"), durable=st); a.issue(a.issuer(era_policy=MAT, era_due_of=due), a.decl(lineage=lin)); good = rec(st); H_ = a.issuer()._h
            def seal(r): r = dict(r); r.pop("check", None); r["check"] = H_(r); return r
            for label, bad in (("inconsistent rate", dict(good["era_disclosure"], live_rows=1000)), ("not a dict", "x"), ("zero live rows", dict(good["era_disclosure"], live_rows=0, live_miss_rate=[0, 0])), ("unmarked rows", dict(good["era_disclosure"], unmarked_rows=3))):
                a2 = planted(kind, seal(dict(good, era_disclosure=bad))); self.assertEqual(code_of(a2.issuer(era_policy=MAT, era_due_of=due).recover, "rqM"), "DURABLE_ISSUE_RECORD_CORRUPT", (kind, label))
            r = dict(good); r.pop("era_disclosure"); a3 = planted(kind, seal(r))
            self.assertEqual(code_of(a3.issuer(era_policy=MAT, era_due_of=due).recover, "rqM"), "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", kind)      # BACKFILL row, MATERIAL policy, no recorded disclosure: HELD, never silently 'no duty'
    def test_the_counting_at_the_row_store_excludes_backfill_and_lists_backfilled_eventual_as_not_evidence(self):
        _a = Agg("FW"); g = G.SimulatedGateway(_a.g.t, _a.g.status)
        from . import test_boundaries as TB
        mk = lambda era, vis, mode="ORIGINAL_AS_OBSERVED", fid=TB.I: dataclasses.replace(TB._row(fid=fid, vint=mode), era=era, visible_at=vis)
        for r in (mk("LIVE", 4), mk("LIVE", 9), mk("BACKFILL", 99), mk("BACKFILL", 1, "EVENTUAL"), mk(None, 3)): g.publish(dataclasses.replace(r, step_index=r.step_index + len(g.rows.get((r.feature_id, r.feature_version, r.instrument_id, r.timeframe_id), []))))
        rep = g.live_era_report(lambda k: True, lambda r: 6)
        self.assertEqual(rep, dict(live_rows=2, live_missed=1, backfill_rows=2, backfill_eventual_not_evidence=1, unmarked_rows=1))      # BACKFILL (late or early, EVENTUAL or not) never counts toward punctual availability
        with self.assertRaises(Refusal): g.live_era_report(lambda k: True, lambda r: "soon")
def code_of(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
if __name__ == "__main__": unittest.main()
