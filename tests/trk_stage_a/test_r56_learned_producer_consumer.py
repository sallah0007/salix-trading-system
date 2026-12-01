"""R56 BATCH 44 (Root211): ONE actual LEARNED-derived chain. A learned-derived construction (fit refs, admitted fit generation, genuine ancestry resolver) with its construction-bound upstream metadata is accepted by the ACTUAL TrackerPipeline with the SUPPLIED metadata readback; the SAME accepted feature is delivered by the SAME Gateway and consumed by MLConsumerPath.consume with the SUPPLIED causal relation whose EXPECTED upstream is read back from the RETAINED construction binding of the CONSUMED feature (never an independently hardcoded tuple). TEST/candidate/unadmitted: the retained binding here is an in-memory test dict (no cold persistence: a restart loses it, so the relation would be HELD, disclosed); real metadata/causal/custody instances stay HELD; qualified stays False; nothing clears a gate."""
import dataclasses
from stage_a.storage.file_object_store import FileObjectStore
from . import test_r53_ml_view_in_consumer_path as V
from .fixtures import Rig, package, momentum_manifest, IDENTITY_FIELDS
from .test_r54_ancestry import FITS, FR, genuine_resolver
from stage_a.composer import order_authority as OA
from .test_r29_intake_order import issue, br, rec as orec
from .test_r41_separated_caller import FB
from stage_a.tracker.quant_intake_adapter import admit
from .fixtures import SIM_CONF
from stage_a.tracker import composition as CO, sim_publication_path as SP
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from .test_r37_sim_publication_path import SPEC
from .test_r38_composition import _g, RES
_Base = V.ViewInPath
def meta(mid, gid, ver="mv"): return dict(UPSTREAM_MODEL_ID=mid, UPSTREAM_MODEL_VERSION=ver, UPSTREAM_TRAIN_WINDOW=(0, 90), UPSTREAM_PREDICTION_TS=123, UPSTREAM_EVIDENCE_CLASS="ec", CAUSAL_GENERATION_METHOD="cgm", UPSTREAM_GENERATION_ID=gid)
def rel_rec(fid, ver, ev, up, **k):
    d = dict(FEATURE=(fid, ver), EVENT=ev, UPSTREAM_MODEL_ID=up[0], UPSTREAM_GENERATION_ID=up[1], CAUSAL_FOR_EVALUATED_FORECAST=True); d.update(k); return d
class LearnedProducerConsumer(_Base):
    def setUp(self):
        super().setUp(); self.retained = {}                                                                 # feature key -> the construction-bound metadata RETAINED at construction (TEST dict, in memory only)
        def src(fk, mid, gid):
            r = self.retained.get((fk.feature_id, fk.feature_version)); return None if r is None else dict(r, SUBJECT=(fk.scope.instrument, fk.scope.timeframe, fk.feature_id, fk.feature_version, mid, gid))
        self.rig = Rig(store=FileObjectStore(self.root), fits=FITS, ancestry_resolver=lambda *a: genuine_resolver(*a), upstream_metadata_source=src); self.acc = None            # in-process acceptance through the rig's PIPELINE
    def _feature(self, fid, n, up=("MODEL-A", "GEN-A"), retained_up=None):
        rig = self.rig; oid = OA.order_id_for("cand-%d" % n); m = meta(*up); mr = meta(*(retained_up or up))
        p = package(momentum_manifest(feature_id=fid, window=2 + n, fit_refs=FR), identity_fields=dict(IDENTITY_FIELDS, parameters={"lookback_bars": 2 + n}), request_id="REQ-%d" % n, attempt_id="ATT-%d" % n, order_id=oid)
        p = dataclasses.replace(p, build_output=dict(p.build_output, **m)); self.retained[(fid, "1")] = dict(mr)                 # retained AT construction from the same values the package carries
        a = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF); issue(rig.claims, orec(CANDIDATE_IDENTITY="cand-%d" % n), subject_key=a.subject_key); from stage_a.composer.build_gate import accept_build_start as abs_; abs_(rig.claims, oid, br(CANDIDATE_IDENTITY="cand-%d" % n)); fk = a.feature_key
        sj = ObjectStoreJournal(rig.store, "SIMPUB-%s-%s" % (fk.scope.instrument, fid), "w"); sj.acquire_epoch(); path = SP.SimulationPublicationPath(rig.store, rig.journals.journal(fk.namespace()), sj, SPEC)
        return p, fk, CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=self.c, path=path, gateway_factory=lambda proj: _g(proj, self.c), l2_scope_resolver=RES)
    def state(self): p = self.parts; return (dict(p["dsr"]._links), dict(p["reg"]._issued))
    def retained_up(self, symbol): r = self.retained.get((symbol, "1")); return None if r is None else (r["UPSTREAM_MODEL_ID"], r["UPSTREAM_GENERATION_ID"])
    def relation(self, fv, entry_symbol_of, *, record_up=None, expected_up=None, fn=None):
        """The relation for the CONSUMED feature: expected upstream and the supplier's record both come from the RETAINED construction binding of the feature the entry maps to (never a hardcoded tuple), unless a negative overrides one side."""
        sym = lambda fid_hex: entry_symbol_of(bytes.fromhex(fid_hex))
        def readback(fid, ver, ev):
            if fn is not None: return fn(fid, ver, ev)
            up = record_up or self.retained_up(sym(fid))
            return None if up is None else rel_rec(fid, ver, ev, up)
        return dict(readback=readback, expected_upstream=expected_up or self.retained_up(sym(FB.hex())))
    def test_learned_construction_accepted_by_the_pipeline_then_consumed_with_its_own_retained_upstream_and_every_foreign_or_missing_basis_refuses_before_effects(self):
        go, fv, m, st, res = self.build(); fkb = self.parts["fkb"]; so = fv["symbol_of"]; calls = []
        # the producer side really was LEARNED-derived: fit refs, admitted fit generation, genuine ancestry, and the supplied metadata readback agrees with the retained construction binding
        pk = package(momentum_manifest(feature_id=fkb.feature_id, window=4, fit_refs=FR)); pk = dataclasses.replace(pk, build_output=dict(pk.build_output, **meta("MODEL-A", "GEN-A")))
        a = admit(pk, accepted_fit_generations=FITS, conformance=SIM_CONF, ancestry_resolver=lambda *x: genuine_resolver(*x), upstream_metadata_source=lambda fk, mi, gi: dict(self.retained[(fk.feature_id, fk.feature_version)], SUBJECT=(fk.scope.instrument, fk.scope.timeframe, fk.feature_id, fk.feature_version, mi, gi)))
        self.assertEqual(a.ancestry[0], "PASS_CANDIDATE"); self.assertEqual([x for x in a.failed if x[0] in ("UPSTREAM_METADATA", "ANCESTRY_CLOSURE", "FIT_ANCESTRY")], [])
        self.assertEqual(self.retained_up(fkb.feature_id), ("MODEL-A", "GEN-A"))
        own = self.relation(fv, so); s0 = self.state()
        ok = go("exact", upstream_forecast_relation=own); self.assertEqual(ok.blockers, ()); self.assertFalse(ok.qualified); self.assertNotEqual(self.state(), s0)      # genuine own learned positive creates the effects
        self.assertEqual(go("legacy").blockers, ())                                                                                                              # unrelated legacy: no port, unchanged
        # a SECOND genuine learned construction (different upstream) exists in the same retained store: it must not bless the first
        pB, fkB, coB = self._feature("momO", 3, up=("MODEL-B", "GEN-B")); rB = coB.accept_and_publish(pB, __import__("tests.trk_stage_a.test_r37_sim_publication_path", fromlist=["supplied"]).supplied(feature_id=bytes(range(80, 96))), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=V.AP, accept_fn=None)
        self.assertEqual(rB.status, "PUBLISHED_SIMULATION"); self.assertEqual(self.retained_up("momO"), ("MODEL-B", "GEN-B"))
        negs = {"UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED": (dict(record_up=("MODEL-B", "GEN-B")), "foreign construction's upstream answered for the consumed feature"),
                "UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED ": (dict(expected_up=("MODEL-B", "GEN-B")), "expected taken from the foreign construction"),
                "UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED  ": (dict(record_up=("MODEL-A", "GEN-A2")), "same model, different generation"),
                "UPSTREAM_FORECAST_RELATION_HELD:NO_RECORD": (dict(fn=lambda f, v, e: None), "missing"), "UPSTREAM_FORECAST_RELATION_READBACK_RAISED": (dict(fn=lambda f, v, e: 1 / 0), "raising"),
                "UPSTREAM_FORECAST_RELATION_CAUSAL_NOT_ESTABLISHED": (dict(fn=lambda f, v, e: rel_rec(f, v, e, ("MODEL-A", "GEN-A"), CAUSAL_FOR_EVALUATED_FORECAST=False)), "causal False"),
                "UPSTREAM_FORECAST_RELATION_FOREIGN_FEATURE": (dict(fn=lambda f, v, e: rel_rec("00" * 16, v, e, ("MODEL-A", "GEN-A"))), "another feature")}
        for code, (kw, why) in negs.items():
            s1 = self.state(); b = go("outside", upstream_forecast_relation=self.relation(fv, so, **kw)); self.assertEqual(b.blockers, (code.strip(),), why); self.assertEqual(self.state(), s1, why)      # refused BEFORE the dataset link / snapshot
        s1 = self.state(); aff = go("outside", upstream_forecast_relation=self.relation(fv, so)); self.assertEqual(aff.blockers, ()); self.assertNotEqual(self.state(), s1)            # SAME affected window, genuine own relation: restored and effective
    def test_a_construction_whose_package_upstream_differs_from_its_retained_binding_is_refused_at_intake_and_never_reaches_the_consumer(self):
        go, fv, m, st, res = self.build()
        pF, fkF, coF = self._feature("momF", 4, up=("MODEL-C", "GEN-C"), retained_up=("MODEL-D", "GEN-D"))
        rF = coF.accept_and_publish(pF, __import__("tests.trk_stage_a.test_r37_sim_publication_path", fromlist=["supplied"]).supplied(feature_id=bytes(range(96, 112))), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=V.AP, accept_fn=None)
        self.assertEqual(rF.status, "NOT_ACCEPTED"); self.assertIn(("UPSTREAM_METADATA", "UPSTREAM_METADATA_DIFFERS:UPSTREAM_MODEL_ID"), [tuple(f) for f in getattr(rF.outcome, "failures", ())] or [])
        self.assertEqual(len([r for r in self.rig.journals.journal(fkF.namespace()).read_from(1) if r.kind == "CANONICAL_ACCEPTED"]) if self.rig.journals.journal(fkF.namespace()).head().seq else 0, 0)
for _n in [n for n in dir(_Base) if n.startswith("test_") and n not in LearnedProducerConsumer.__dict__]: setattr(LearnedProducerConsumer, _n, None)
del _Base
