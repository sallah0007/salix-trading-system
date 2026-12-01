"""R56 BATCH 43 (MLCore p997; Root195/205): the OPTIONAL SUPPLIED causal relation of the consumed feature's upstream generation to THIS evaluated forecast event, through the ACTUAL MLConsumerPath.consume and validated BEFORE its first effects (dataset reverse link, issued snapshot). Same real rig as the R53 view-in-path tests. Opaque values; no timestamp inequality, codec or default; the supplier's True is the supplier's statement, not proof; real relation instances stay HELD; qualified stays False; nothing here clears any gate."""
import dataclasses, unittest
from . import test_r53_ml_view_in_consumer_path as V
_Base = V.ViewInPath
MID, GID = "MODEL-TEST", "GEN-TEST"
def good(fid, ver, ev, **k):
    d = dict(FEATURE=(fid, ver), EVENT=ev, UPSTREAM_MODEL_ID=MID, UPSTREAM_GENERATION_ID=GID, CAUSAL_FOR_EVALUATED_FORECAST=True); d.update(k); return d
def rel(fn, expected=(MID, GID)): return dict(readback=fn, expected_upstream=expected)
class UpstreamForecastRelation(_Base):
    def state(self):
        p = self.parts; return (dict(p["dsr"]._links), dict(p["reg"]._issued))
    def test_causal_relation_validated_before_effects_and_restoration_on_the_same_world(self):
        go, fv, m, st, res = self.build(); seen = []
        def src(fid, ver, ev): seen.append((fid, ver, ev)); return good(fid, ver, ev)
        before = self.state()
        probe = go("exact"); self.assertEqual(probe.blockers, ()); after_legacy = self.state(); self.assertNotEqual(after_legacy, before)      # the effects exist: the controls below are meaningful
        self.assertEqual(seen, [])                                                                                                                # no port: never consulted (legacy)
        ok = go("legacy", upstream_forecast_relation=rel(src)); self.assertEqual(ok.blockers, ()); self.assertFalse(ok.qualified); self.assertEqual(len(seen), 1)      # genuine own relation consumes (different window = new effects, so judged by blockers)
        def foreign_feature(fid, ver, ev): return good("00" * 16, ver, ev)
        def foreign_event(fid, ver, ev): return good(fid, ver, "OTHER-EVENT")
        negs = {"UPSTREAM_FORECAST_RELATION_FOREIGN_FEATURE": rel(foreign_feature), "UPSTREAM_FORECAST_RELATION_FOREIGN_EVENT": rel(foreign_event),
                "UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED": rel(lambda f, v, e: good(f, v, e, UPSTREAM_GENERATION_ID="G2")),
                "UPSTREAM_FORECAST_RELATION_CAUSAL_NOT_ESTABLISHED": rel(lambda f, v, e: good(f, v, e, CAUSAL_FOR_EVALUATED_FORECAST=False)),
                "UPSTREAM_FORECAST_RELATION_HELD:CAUSAL_STATEMENT_MISSING_OR_NOT_BOOL": rel(lambda f, v, e: {k: x for k, x in good(f, v, e).items() if k != "CAUSAL_FOR_EVALUATED_FORECAST"}),
                "UPSTREAM_FORECAST_RELATION_HELD:CAUSAL_STATEMENT_MISSING_OR_NOT_BOOL ": rel(lambda f, v, e: good(f, v, e, CAUSAL_FOR_EVALUATED_FORECAST=1)),
                "UPSTREAM_FORECAST_RELATION_HELD:NO_RECORD": rel(lambda f, v, e: None), "UPSTREAM_FORECAST_RELATION_MALFORMED": rel(lambda f, v, e: "x"),
                "UPSTREAM_FORECAST_RELATION_READBACK_RAISED": rel(lambda f, v, e: 1 / 0), "UPSTREAM_FORECAST_RELATION_INPUT_INVALID": dict(readback=None, expected_upstream=(MID, GID))}
        for code, r in negs.items():
            s0 = self.state(); b = go("outside", upstream_forecast_relation=r)
            self.assertEqual(b.blockers, (code.strip(),), code); self.assertIsNone(b.row); self.assertFalse(b.usable_for_simulation); self.assertEqual(self.state(), s0, code)      # refused BEFORE any dataset-link/snapshot effect
        self.assertEqual(go("outside", upstream_forecast_relation=dict(readback=src, expected_upstream=(MID,))).blockers, ("UPSTREAM_FORECAST_RELATION_INPUT_INVALID",))
        def typed_event(fid, ver, ev): return good(fid, ver, dataclasses.replace(ev, forecast_ts=float(ev.forecast_ts)))               # same EventIdentity type, int field returned as float: NOT the same typed event
        def typed_event2(fid, ver, ev): return good(fid, ver, dataclasses.replace(ev, knowledge_boundary=float(ev.knowledge_boundary)))
        for fn in (typed_event, typed_event2):
            s0 = self.state(); self.assertEqual(go("outside", upstream_forecast_relation=rel(fn)).blockers, ("UPSTREAM_FORECAST_RELATION_FOREIGN_EVENT",)); self.assertEqual(self.state(), s0)
        for bad_rec in (lambda f, v, e: good(f, v, e), lambda f, v, e: good(f, v, e, UPSTREAM_MODEL_ID="FOREIGN", UPSTREAM_GENERATION_ID="FOREIGN-GEN")):      # the readback rewrites the SUPPLIED expectation, answering with the ORIGINAL or the FOREIGN record
            r = rel(None); r["readback"] = lambda f, v, e, bad_rec=bad_rec, r=r: (r.__setitem__("expected_upstream", ("FOREIGN", "FOREIGN-GEN")), bad_rec(f, v, e))[1]
            s0 = self.state(); self.assertEqual(go("outside", upstream_forecast_relation=r).blockers, ("UPSTREAM_FORECAST_RELATION_BASIS_CHANGED_BY_READBACK",)); self.assertEqual(self.state(), s0)
        def other_inst(fid, ver, ev): return good(fid, ver, dataclasses.replace(ev, instrument_id=ev.instrument_id + "-X"))
        s0 = self.state(); self.assertEqual(go("outside", upstream_forecast_relation=rel(other_inst)).blockers, ("UPSTREAM_FORECAST_RELATION_FOREIGN_EVENT",)); self.assertEqual(self.state(), s0)      # same type, a DIFFERENT scalar field value
        s0 = self.state(); self.assertEqual(go("outside", upstream_forecast_relation=rel(lambda f, v, e: good(f, v, object()))).blockers, ("UPSTREAM_FORECAST_RELATION_HELD:UNSUPPORTED_EVENT_SHAPE",)); self.assertEqual(self.state(), s0)      # unsupported shape: HELD, never coerced
        r2 = rel(None); r2["readback"] = lambda f, v, e: (r2.__setitem__("readback", lambda *a: good(*a)), good(f, v, e))[1]
        s0 = self.state(); self.assertEqual(go("outside", upstream_forecast_relation=r2).blockers, ("UPSTREAM_FORECAST_RELATION_BASIS_CHANGED_BY_READBACK",)); self.assertEqual(self.state(), s0)      # the callback swaps the readback itself
        s0 = self.state(); aff = go("outside", upstream_forecast_relation=rel(src)); self.assertEqual(aff.blockers, ()); self.assertNotEqual(self.state(), s0)    # the AFFECTED window itself: genuine relation consumes after the negatives and DOES produce the effects
        again = go("legacy", upstream_forecast_relation=rel(src)); self.assertEqual(again.blockers, ())                                                            # and another window on the same world
    def test_a_relation_for_another_upstream_is_not_causality_for_this_one(self):
        go, fv, m, st, res = self.build()
        def mut(fid, ver, ev): return good(fid, ver, ev, UPSTREAM_MODEL_ID="OTHER")
        self.assertEqual(go("exact", upstream_forecast_relation=rel(mut)).blockers, ("UPSTREAM_FORECAST_RELATION_UPSTREAM_DIFFERS_FROM_EXPECTED",))
for _n in [n for n in dir(_Base) if n.startswith("test_") and n not in UpstreamForecastRelation.__dict__]: setattr(UpstreamForecastRelation, _n, None)      # do not re-collect the inherited bodies
del _Base      # keep the borrowed rig class out of the module namespace so it is not collected again
if __name__ == "__main__": unittest.main()
