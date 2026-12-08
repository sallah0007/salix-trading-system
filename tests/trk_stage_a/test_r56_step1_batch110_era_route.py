"""BATCH 110 (Manager 8 Dec, finding 2, comment 7499366859): SOURCE-OWNED era evidence is threaded through the ORDINARY accepted/recovered publication route (SimulationPublicationPath -> Composition -> Gateway -> Binding -> ML row), and where the Contract V0.38 'Backfill / Live Era Disclosure' is SELECTED (a supplied EraDisclosurePolicy) missing provenance on fresh governed work is HELD. The live-era miss rate (when availability is SUPPLIED as material) and the backfilled-EVENTUAL non-evidence rule are counted at the owning row store. Era vocabulary, deadlines and the materiality flag are labelled SUPPLIED fixtures; no enum/threshold is defined here and nothing real is qualified."""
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
            for extra in (dataclasses.replace(TB._row(fid=TB.I), era="LIVE", visible_at=500), dataclasses.replace(TB._row(fid=TB.I), era=None)):      # later rows of the SAME scope (late; then unmarked), published after issue
                a.g.publish(extra); self.assertIs(iss.readback("rqM", kind, p, CTX), p, kind); self.assertEqual(iss.era_disclosure("rqM"), want, kind)      # the issued package stays readable and its disclosure does not drift
            fresh = a.issuer(era_policy=MAT, era_due_of=due); self.assertIsNone(fresh.era_disclosure("rqM")); fresh.recover("rqM"); self.assertEqual(fresh.era_disclosure("rqM"), want, kind)      # recovered from the record, not recomputed from the changed store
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
            for label, bad in (("inconsistent rate", dict(good["era_disclosure"], live_rows=1000)), ("not a dict", "x"), ("zero live rows", dict(good["era_disclosure"], live_rows=0, live_miss_rate=[0, 0])), ("unmarked rows", dict(good["era_disclosure"], unmarked_rows=3)), ("float rate", dict(good["era_disclosure"], live_miss_rate=[float(good["era_disclosure"]["live_missed"]), float(good["era_disclosure"]["live_rows"])])), ("missed above live", dict(good["era_disclosure"], live_missed=2, live_miss_rate=[2, good["era_disclosure"]["live_rows"]]))):
                a2 = planted(kind, seal(dict(good, era_disclosure=bad))); a2.reg._m.pop("rqM", None); self.assertEqual(code_of(a2.issuer(era_policy=MAT, era_due_of=due).recover, "rqM"), "DURABLE_ISSUE_RECORD_CORRUPT", (kind, label)); self.assertNotIn("rqM", a2.reg._m, (kind, label))      # NO EFFECT: the fresh registry is untouched
            r = dict(good); r.pop("era_disclosure"); a3 = planted(kind, seal(r)); a3.reg._m.pop("rqM", None)
            i3 = a3.issuer(era_policy=MAT, era_due_of=due); self.assertEqual(code_of(i3.recover, "rqM"), "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", kind); self.assertNotIn("rqM", a3.reg._m, kind); self.assertIsNone(i3.era_disclosure("rqM")); self.assertEqual(code_of(i3.readback, "rqM", kind, None, CTX), "ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD", kind); self.assertNotIn("rqM", a3.reg._m, kind)      # NO EFFECT: nothing registered, nothing issued (readback re-attempts the recovery and is refused the same way)      # the record states an affirmative contemporaneous duty and its evidence is missing: HELD
            r = dict(good); r.pop("era_duty"); a4 = planted(kind, seal(r)); a4.reg._m.pop("rqM", None); self.assertEqual(code_of(a4.issuer(era_policy=MAT, era_due_of=due).recover, "rqM"), "DURABLE_ISSUE_RECORD_CORRUPT", kind); self.assertNotIn("rqM", a4.reg._m, kind)
            a5 = planted(kind, good); a5.reg._m.pop("rqM", None); i5 = a5.issuer(era_policy=MAT, era_due_of=due); i5.recover("rqM"); self.assertIn("rqM", a5.reg._m, kind); self.assertEqual(i5.era_disclosure("rqM"), good["era_disclosure"], kind)      # the successful recovery registers and issues      # evidence without the duty marker is inconsistent
    def test_the_cohort_is_the_exact_delivered_scope_a_second_version_instrument_or_window_cannot_change_it(self):
        from . import test_boundaries as TB
        due = lambda r: 6; lin = ((KI[0], 1, ORIG, None, "LIVE"), (KJ[0], 1, ORIG, None, "BACKFILL"))
        for kind in KINDS:
            base = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL")); biss = base.issuer(era_policy=MAT, era_due_of=due); base.issue(biss, base.decl(lineage=lin)); want = biss.era_disclosure("rqM")
            rows = [r for v in base.g.rows.values() for r in v]; live = [r for r in rows if r.era == "LIVE"][0]
            for label, mut in (("version", dict(feature_version="OTHER-VERSION")), ("instrument", dict(instrument_id=bytes(range(200, 216)))), ("timeframe", dict(timeframe_id=bytes(range(200, 216)))), ("step", dict(step_index=live.step_index + 1)), ("projection", dict(published_projection_name="other-projection"))):
                a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL")); a.g.publish(dataclasses.replace(live, visible_at=900, **mut)); a.g.publish(dataclasses.replace(live, visible_at=901, era=None, **mut))      # a late LIVE and an unmarked row of ANOTHER scope, BEFORE issue
                i2 = a.issuer(era_policy=MAT, era_due_of=due); a.issue(i2, a.decl(lineage=lin)); self.assertEqual(i2.era_disclosure("rqM"), want, (kind, label))
    def test_the_returned_disclosure_is_detached_including_the_nested_rate(self):
        due = lambda r: 6; lin = ((KI[0], 1, ORIG, None, "LIVE"), (KJ[0], 1, ORIG, None, "BACKFILL"))
        for kind in KINDS:
            a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL")); iss = a.issuer(era_policy=MAT, era_due_of=due); p = a.issue(iss, a.decl(lineage=lin)); want = __import__("copy").deepcopy(iss.era_disclosure("rqM"))
            got = iss.era_disclosure("rqM"); got["live_miss_rate"][0] = 99; got["live_rows"] = 99; got.clear()      # a caller mutates the returned evidence, nested list included
            self.assertEqual(iss.era_disclosure("rqM"), want, kind); self.assertIs(iss.readback("rqM", kind, p, CTX), p, kind); self.assertEqual(iss.era_disclosure("rqM"), want, kind)
    def test_replay_uses_the_issuance_time_evidence_and_a_later_material_policy_is_a_separate_fresh_qualification(self):
        from stage_a.storage.object_store import InMemoryObjectStore
        due = lambda r: 6; lin = ((KI[0], 1, ORIG, None, "LIVE"), (KJ[0], 1, ORIG, None, "BACKFILL"))
        for kind in KINDS:
            st = InMemoryObjectStore(); a = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL"), durable=st); orig = a.issuer(); p = a.issue(orig, a.decl(lineage=lin))      # a genuine mixed package issued with NO material disclosure duty
            self.assertNotIn("era_duty", json.loads(st.get("issue/package/rqM")[0]), kind)
            later = a.issuer(era_policy=MAT, era_due_of=due); self.assertEqual(later.recover("rqM").package_hash, p.package_hash, kind); self.assertIsNone(later.era_disclosure("rqM"), kind); self.assertEqual(later.readback("rqM", kind, later._issued["rqM"][0], CTX), later._issued["rqM"][0], kind)      # ORIGINAL replay is unchanged by a policy configured since
            fresh = Agg(kind, i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL")); fi = fresh.issuer(era_policy=MAT, era_due_of=due); fresh.issue(fi, fresh.decl(lineage=lin)); self.assertIsNotNone(fi.era_disclosure("rqM"), kind)      # a FRESH governed evaluation under the material policy carries the duty
    def test_a_repeated_owner_load_does_not_double_the_live_era_counts(self):
        a = Agg("FW", i_mode=ORIG, j_mode=ORIG, eras=("LIVE", "BACKFILL")); rows = [r for v in a.g.rows.values() for r in v]; before = a.g.live_era_report(lambda r: True, lambda r: 6)
        a.g.load_owned_rows(rows, 0, "x"); a.g.load_owned_rows(rows, 0, "x"); self.assertEqual(a.g.live_era_report(lambda r: True, lambda r: 6), before)      # review T-2
    def test_the_counting_at_the_row_store_excludes_backfill_and_lists_backfilled_eventual_as_not_evidence(self):
        _a = Agg("FW"); g = G.SimulatedGateway(_a.g.t, _a.g.status); g.scope_unverified_rows_fixture("TEST_LITERAL_ROWS_FIXTURE_ERA_COUNT")
        from . import test_boundaries as TB
        mk = lambda era, vis, mode="ORIGINAL_AS_OBSERVED", fid=TB.I: dataclasses.replace(TB._row(fid=fid, vint=mode), era=era, visible_at=vis)
        for r in (mk("LIVE", 4), mk("LIVE", 9), mk("BACKFILL", 99), mk("BACKFILL", 1, "EVENTUAL"), mk(None, 3)): g.publish(dataclasses.replace(r, step_index=r.step_index + len(g.rows.get((r.feature_id, r.feature_version, r.instrument_id, r.timeframe_id), []))))
        rep = g.live_era_report(lambda r: True, lambda r: 6)
        self.assertEqual(rep, dict(live_rows=2, live_missed=1, backfill_rows=2, backfill_eventual_not_evidence=1, unmarked_rows=1))      # BACKFILL (late or early, EVENTUAL or not) never counts toward punctual availability
        with self.assertRaises(Refusal): g.live_era_report(lambda r: True, lambda r: "soon")
def code_of(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
if __name__ == "__main__": unittest.main()
