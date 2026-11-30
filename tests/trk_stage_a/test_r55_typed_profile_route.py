"""R55: the typed-manifest check supplied through the row PROFILE reaches the actual separated route (real OS child processes over a shared FileObjectStore): row_verify -> row_accept. A genuine mapped + persisted + re-verified typed manifest
lets rows be verified and accepted; unbound / foreign / missing / corrupt / wrong-feature typed manifests make the independent verifier FAIL, no verification link and no acceptance are written; restoring the genuine mapping accepts the next row.
Upstream/downstream: the same rows' legacy route (profile without the port) is unchanged (test_r53_separated_row_route). Limits: SIM profile, PROVISIONAL typed tables, the expression<->typed mapping and the expression-hash source are SUPPLIED TEST values (real instances HELD); the children are real OS processes but share a test store."""
import json, os
from stage_a.ops.process_supervisor import ProcessSupervisor
from stage_a.ops import workers as W
from stage_a.tracker import row_acceptance as RA, accepted_manifest as AM, typed_manifest_store as TM
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from . import test_r41_separated_caller as RC
from . import test_schema_annex as SA
from .test_r40_separated_handlers import HS
from .test_boundaries import I
from .test_r53_row_acceptance import T, FX, kw as rkw, SCHEMA, enc, dec, step_fn
from .test_r53_separated_row_route import SepRows, ROWHS
class TypedRoute(SepRows):
    test_children_verify_and_accept_rows_then_rows_publish_and_deliver_to_FW_and_ML = None
    test_accept_without_a_verifier_handler_link_and_a_failing_row_never_yield_acceptance = None
    test_a_crash_after_the_accept_effect_before_the_reply_is_retried_to_exactly_one_ROW_ACCEPTED = None
    test_without_the_supplied_profile_port_the_jobs_refuse_and_nothing_is_written = None
    test_a_mismatched_per_row_verification_reference_is_refused_and_writes_no_acceptance = None
    def setUp(self):
        super().setUp(); os.environ["SALIX_ROW_PROFILE"] = "tests.trk_stage_a.row_profile_typed:profile"; b = self.base; self.root = os.environ["SALIX_SEP_ROOT"]
        b.sup.close(); b.sup = ProcessSupervisor(b.q, dict(HS, **ROWHS), reply_timeout=90, max_attempts=2)                      # children inherit the environment at spawn: restart them under the TYPED profile
        self.expr = AM.read_accepted_manifest(b.rig.journals.journal(self.fk.namespace()), b.rig.store, self.fk).manifest_hash
        self.ts = TM.TypedManifestStore(b.rig.store, SA.T); fid = RC.supplied().feature_id
        self.good = self.ts.put(SA.manifest(feature_id=fid, feature_version=self.fk.feature_version)).manifest_hash
        self.foreign = self.ts.put(SA.manifest(feature_id=fid, feature_version=self.fk.feature_version, model_profile_id="other")).manifest_hash
        self.wrongfeat = self.ts.put(SA.manifest(feature_id=bytes(range(100, 116)), feature_version=self.fk.feature_version)).manifest_hash
        fixed = dict(FX, feature_id=fid, feature_version=self.fk.feature_version, quant_manifest_hash=bytes.fromhex(self.good), instrument_id=I, timeframe_id=I, materialization_version="mtyped")
        self.trows = RS.PendingRowStore(b.rig.store, T); ch = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.trows); self.tout, ph = [], None
        for i, x in enumerate([1.0, 2.0, 4.0]):
            row, rc = ch.step(step_fn, ph, {"x": x}, **dict(rkw(i, origin=ph is None), event_time=40 + i)); self.tout.append((row, rc)); ph = rc.row_hash
        self.n = 0
    def cfg(self, **c): open(os.path.join(self.root, "typed_profile.json"), "w").write(json.dumps(c))
    def verify(self, i):
        self.n += 1; h = self.tout[i][1].row_hash; self.base.q.submit(W.Job("tv%d" % self.n, "row.verify", "idem-tv%d" % self.n, (("row", h),))); done = list(self.base.sup.run_until_idle(20))
        link = self.base.rig.store.get("sep/row-ver-by-row/" + h); return [d[1] for d in done], (None if link is None else link[0].decode())
    def accept(self, i, rh):
        self.n += 1; h = self.tout[i][1].row_hash; self.base.q.submit(W.Job("ta%d" % self.n, "row.accept", "idem-ta%d" % self.n, (("row", h), ("verification", rh)))); return [d[1] for d in self.base.sup.run_until_idle(20)]
    def accepted_hashes(self): 
        j = self.base.rig.journals.journal(RA.row_namespace(self.tout[0][0])); return [json.loads(r.body_json)["row_content_hash"] for r in j.read_from(1)] if j.head().seq else []
    def test_the_profile_supplied_typed_check_gates_the_real_child_verify_and_accept_route(self):
        e = self.expr; self.cfg(expr=e, map={e: self.good}); st, rh = self.verify(0); self.assertEqual(st[-1], "DONE"); self.assertIsNotNone(rh)                       # genuine: mapped + persisted + re-verified
        self.assertEqual(self.accept(0, rh)[-1], "DONE"); self.assertEqual(self.accepted_hashes(), [self.tout[0][1].row_hash])
        for why, cfg in (("unbound mapping port", dict(expr=e)), ("absent mapping", dict(expr=e, map={})), ("foreign typed manifest", dict(expr=e, map={e: self.foreign})), ("unpersisted typed manifest", dict(expr=e, map={e: "1" * 64})),
                         ("mapped to a typed manifest of ANOTHER feature", dict(expr=e, map={e: self.wrongfeat})), ("no expression hash", dict(map={e: self.good}))):
            self.cfg(**cfg); st, link = self.verify(1); self.assertEqual(st[-1], "DEAD", why); self.assertIsNone(link, why); self.assertEqual(self.accepted_hashes(), [self.tout[0][1].row_hash], why)            # FAIL: no verification link, no acceptance
        key = TM.key(self.good); raw, et = self.base.rig.store.get(key); self.base.rig.store.put_if_match(key, bytes([raw[0] ^ 0xFF]) + raw[1:], et)               # the persisted typed manifest is corrupted
        self.cfg(expr=e, map={e: self.good}); st, link = self.verify(1); self.assertEqual(st[-1], "DEAD"); self.assertIsNone(link); self.assertEqual(self.accepted_hashes(), [self.tout[0][1].row_hash])
        raw2, et2 = self.base.rig.store.get(key); self.base.rig.store.put_if_match(key, raw, et2)                                                                      # restored: the genuine mapping accepts the next row
        st, rh1 = self.verify(1); self.assertEqual(st[-1], "DONE"); self.assertEqual(self.accept(1, rh1)[-1], "DONE"); self.assertEqual(self.accepted_hashes(), [self.tout[0][1].row_hash, self.tout[1][1].row_hash])
    def test_a_typed_binding_that_changes_between_verification_and_acceptance_is_caught_by_the_acceptor_rederivation(self):
        e = self.expr; self.cfg(expr=e, map={e: self.good}); st, rh = self.verify(0); self.assertEqual(st[-1], "DONE")
        self.cfg(expr=e, map={e: self.foreign}); self.assertEqual(self.accept(0, rh)[-1], "DEAD"); self.assertEqual(self.accepted_hashes(), [])           # the acceptor child re-derives in ITS process under the NOW-foreign binding: no acceptance
        self.cfg(expr=e, map={e: self.good}); self.assertEqual(self.accept(0, rh)[-1], "DONE"); self.assertEqual(self.accepted_hashes(), [self.tout[0][1].row_hash])


# ---- the maintenance / re-verification route (row_maintenance) carries the SAME supplied port
from stage_a.tracker import row_maintenance as RM
from stage_a.tracker.typed_profile import typed_manifest_check_port
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r53_row_l2_maintenance as RLM
class MaintTyped(RLM.RowL2):
    pass
for _n in [n for n in dir(RLM.RowL2) if n.startswith("test_")]: setattr(MaintTyped, _n, None)
class MaintTypedRoute(MaintTyped):
    def test_the_typed_port_reaches_row_reverification_and_unbound_or_legacy_hash_rows_fail_closed_while_the_legacy_profile_and_the_base_are_unchanged(self):
        self.delivered("B", "c0", 0, 12); self.assertEqual(RM.verify_stored_rows(self.reg())["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED")                         # control: legacy profile (no port) unchanged
        ts = InMemoryObjectStore(); expr = lambda row: "e" * 64
        for why, mp in (("unbound mapping", None), ("absent mapping", lambda e: None), ("mapped to an unpersisted typed manifest", lambda e: "1" * 64)):
            port = typed_manifest_check_port(obj_store=ts, tables=SA.T, mapping=mp, expression_hash_of=expr)
            b = self.reg(self.prof(self.src, typed_manifest_check=port)); r = RM.verify_stored_rows(b)
            self.assertEqual(r["overall"], "FAIL", why); self.assertTrue(all(v[0] == "FAIL" and ("typed_manifest_bound" in v[1] or v[1].startswith("TYPED_MANIFEST_RELATION_UNAVAILABLE:")) for k, v in r["rows"].items() if v[0] != "PENDING"), (why, r["rows"]))             # every accepted row refused by the typed check, never skipped
            self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"], why); self.denied("B", "t-" + why[:3], 0, 14)                                      # both consumers deny the affected feature
        self.reg(); self.assertEqual([x[2] for x in self.maint(20)], ["VERIFIED"]); self.delivered("B", "back", 0, 21)                                                        # control: the legacy profile returns to PASS
