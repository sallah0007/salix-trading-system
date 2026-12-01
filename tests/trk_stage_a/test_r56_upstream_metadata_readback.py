"""R56 BATCH 40 (MLCore p997/p998; Root195): OPTIONAL SUPPLIED subject-bound upstream-metadata readback through the ACTUAL admit intake. Opaque values, source-named keys, no codec/enum/time unit/VERSION==GENERATION equality; real metadata instances and the causal relation to the evaluated forecast stay HELD. Nothing here admits, qualifies or clears a gate."""
import dataclasses, unittest
from stage_a.tracker.quant_intake_adapter import admit, UPSTREAM_METADATA_KEYS
from tests.trk_stage_a.fixtures import package, momentum_manifest, SIM_CONF
from tests.trk_stage_a.test_r54_ancestry import FITS, FR
SUBJ = ("XAUUSD", "H4", "mom3", "1", "MODEL-TEST", "GEN-TEST")
META = dict(UPSTREAM_MODEL_ID="MODEL-TEST", UPSTREAM_MODEL_VERSION="mv-opaque", UPSTREAM_TRAIN_WINDOW=(0, 90), UPSTREAM_PREDICTION_TS=123, UPSTREAM_EVIDENCE_CLASS="ec-opaque", CAUSAL_GENERATION_METHOD="cgm-opaque")
def rec(**k): d = dict(META, SUBJECT=SUBJ); d.update(k); return d
def adm(src, *, bo=None, fit_refs=FR, **kw):
    p = package(momentum_manifest(fit_refs=fit_refs))
    if bo is not None or True: p = dataclasses.replace(p, build_output=dict(p.build_output, **dict(META, **(bo or {}))))
    return admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF, upstream_metadata_source=src, **kw)
def um(a): return [x for x in a.failed if x[0] == "UPSTREAM_METADATA"]
def one(code): return [("UPSTREAM_METADATA", code)]
class UpstreamMetadata(unittest.TestCase):
    def test_genuine_record_passes_and_no_source_is_legacy_unchanged(self):
        self.assertEqual(um(adm(lambda *a: rec())), [])
        self.assertEqual(adm(None).failed, [f for f in adm(lambda *a: rec()).failed])                      # same other failures: the seam adds nothing when consistent
        self.assertEqual(um(adm(lambda *a: None, fit_refs=[])), [])                                          # no fit refs: not learned-derived, never consulted
        seen = []; adm(lambda *a: seen.append(a[1:]) or rec()); self.assertEqual(seen, [("MODEL-TEST", "GEN-TEST")])
    def test_missing_basis_is_HELD_each_key_each_side(self):
        for k in UPSTREAM_METADATA_KEYS:
            r = rec(); r.pop(k); self.assertEqual(um(adm(lambda *a, r=r: r)), one("UPSTREAM_METADATA_HELD:READBACK_FIELD_MISSING:" + k), k)
            if k != "UPSTREAM_MODEL_ID":
                self.assertEqual(um(adm(lambda *a: rec(), bo={k: None})), one("UPSTREAM_METADATA_HELD:PACKAGE_FIELD_MISSING:" + k), k)
        self.assertEqual(um(adm(lambda *a: None)), one("UPSTREAM_METADATA_HELD:NO_RECORD"))
    def test_changed_value_type_exact_foreign_malformed_and_raising_refuse(self):
        for k, v in (("UPSTREAM_MODEL_VERSION", "other"), ("UPSTREAM_TRAIN_WINDOW", (0, 91)), ("UPSTREAM_PREDICTION_TS", 124), ("UPSTREAM_EVIDENCE_CLASS", "x"), ("CAUSAL_GENERATION_METHOD", "x")):
            self.assertEqual(um(adm(lambda *a, k=k, v=v: rec(**{k: v}))), one("UPSTREAM_METADATA_DIFFERS:" + k), k)
        self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_PREDICTION_TS=123.0))), one("UPSTREAM_METADATA_DIFFERS:UPSTREAM_PREDICTION_TS"))      # 123 == 123.0 but a different typed value: no guessed equality
        self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_TRAIN_WINDOW=[0, 90]))), one("UPSTREAM_METADATA_DIFFERS:UPSTREAM_TRAIN_WINDOW"))
        for f in ("feature_id", "model", "gen"):
            bad = {"feature_id": SUBJ[:2] + ("other",) + SUBJ[3:], "model": SUBJ[:4] + ("M2", "GEN-TEST"), "gen": SUBJ[:5] + ("G2",)}[f]
            self.assertEqual(um(adm(lambda *a, bad=bad: rec(SUBJECT=bad))), one("UPSTREAM_METADATA_FOREIGN_SUBJECT"), f)        # a consistent record for another feature/model/generation
        self.assertEqual(um(adm(lambda *a: "x")), one("UPSTREAM_METADATA_MALFORMED"))
        class D(dict): pass
        self.assertEqual(um(adm(lambda *a: D(rec()))), one("UPSTREAM_METADATA_MALFORMED"))
        import threading
        self.assertEqual(um(adm(lambda *a: rec(EXTRA=threading.Lock()))), one("UPSTREAM_METADATA_MALFORMED"))      # an uncopyable record cannot be detached: refuse, never compare a live object
        def boom(*a): raise RuntimeError()
        self.assertEqual(um(adm(boom)), one("UPSTREAM_METADATA_SOURCE_RAISED"))
    def test_returned_record_is_snapshotted_before_comparison(self):
        r = rec(); a = adm(lambda *a: r); r["UPSTREAM_EVIDENCE_CLASS"] = "later"; self.assertEqual(um(a), [])      # SCOPE: the returned verdict is not changed by a post-return mutation; says nothing about a source that answers differently per call
    def test_callback_cannot_change_the_original_package_and_pass(self):
        # Root197 finding 1: the source mutates the caller-owned build_output (model + version) and answers for the new values with the ORIGINAL subject
        p = package(momentum_manifest(fit_refs=FR)); p = dataclasses.replace(p, build_output=dict(p.build_output, **META)); orig = dict(p.build_output)
        def src(fk, mid, gid):
            p.build_output["UPSTREAM_MODEL_ID"] = "FOREIGN-MODEL"; p.build_output["UPSTREAM_MODEL_VERSION"] = "FOREIGN-VERSION"
            return rec(UPSTREAM_MODEL_ID="FOREIGN-MODEL", UPSTREAM_MODEL_VERSION="FOREIGN-VERSION")
        a = admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF, upstream_metadata_source=src); self.assertEqual(um(a), one("UPSTREAM_METADATA_PACKAGE_CHANGED_BY_SOURCE"))
        p.build_output.clear(); p.build_output.update(orig)                                              # same package, original dict restored, genuine source: no metadata failure
        self.assertEqual(um(admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF, upstream_metadata_source=lambda *a: rec())), [])
    def test_nested_typed_equality_no_bool_int_float_conflation_and_unsupported_is_held(self):
        for w in ((0.0, 90), (False, 90), (0, 90.0), [0, 90]):
            self.assertEqual(um(adm(lambda *a, w=w: rec(UPSTREAM_TRAIN_WINDOW=w))), one("UPSTREAM_METADATA_DIFFERS:UPSTREAM_TRAIN_WINDOW"), w)
        for w in ((0,), (0, 90, 1)): self.assertEqual(um(adm(lambda *a, w=w: rec(UPSTREAM_TRAIN_WINDOW=w))), one("UPSTREAM_METADATA_DIFFERS:UPSTREAM_TRAIN_WINDOW"), w)      # a prefix is not equal (zip would truncate)
        self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_TRAIN_WINDOW=(0, 90)))), [])
        nest = {"a": (1, [2.5, "x"])}
        self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_EVIDENCE_CLASS=dict(nest)), bo={"UPSTREAM_EVIDENCE_CLASS": dict(nest)})), [])
        self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_EVIDENCE_CLASS={"a": (1, [2, "x"])}), bo={"UPSTREAM_EVIDENCE_CLASS": dict(nest)})), one("UPSTREAM_METADATA_DIFFERS:UPSTREAM_EVIDENCE_CLASS"))
        o = object(); self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_EVIDENCE_CLASS=o), bo={"UPSTREAM_EVIDENCE_CLASS": o})), one("UPSTREAM_METADATA_HELD:UNSUPPORTED_ORIGINAL_BASIS:UPSTREAM_EVIDENCE_CLASS"))      # never coerced by repr/str: HELD, not a claimed equality
    def test_definite_change_not_masked_by_unrelated_unsupported_sibling_and_unsupported_required_basis_held(self):
        # Root199 residual: unrelated EXTRA=object() makes the whole comparison UNKNOWN; the callback rewrites model AND generation but returns the ORIGINAL record
        for extra in (True, False):
            p = package(momentum_manifest(fit_refs=FR)); p = dataclasses.replace(p, build_output=dict(p.build_output, **META, **({"EXTRA": object()} if extra else {}))); orig = dict(p.build_output)
            def src(fk, mid, gid):
                p.build_output["UPSTREAM_MODEL_ID"] = "FOREIGN-MODEL"; p.build_output["UPSTREAM_GENERATION_ID"] = "FOREIGN-GEN"; return rec()
            self.assertEqual(um(admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF, upstream_metadata_source=src)), one("UPSTREAM_METADATA_PACKAGE_CHANGED_BY_SOURCE"), extra)
            p.build_output.clear(); p.build_output.update(orig)
            self.assertEqual(um(admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF, upstream_metadata_source=lambda *a: rec())), [], extra)      # genuine own + same package restored
            if extra:
                def addkey(fk, mid, gid): p.build_output["NEWKEY"] = 1; return rec()
                self.assertEqual(um(admit(p, accepted_fit_generations=FITS, conformance=SIM_CONF, upstream_metadata_source=addkey)), one("UPSTREAM_METADATA_PACKAGE_CHANGED_BY_SOURCE")); p.build_output.pop("NEWKEY")
        o = object()                                                                                         # a REQUIRED original value of an unsupported shape cannot be checked unchanged: HELD, even when readback equals it
        self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_EVIDENCE_CLASS=o), bo={"UPSTREAM_EVIDENCE_CLASS": o})), one("UPSTREAM_METADATA_HELD:UNSUPPORTED_ORIGINAL_BASIS:UPSTREAM_EVIDENCE_CLASS"))
        a = adm(lambda *a: rec(), bo={"EXTRA": o}); self.assertEqual(um(a), []); self.assertEqual(a.failed, adm(None, bo={"EXTRA": o}).failed)      # unrelated unsupported extra alone neither fails nor changes legacy
    def test_unsupported_readback_value_with_supported_original_is_held(self):
        self.assertEqual(um(adm(lambda *a: rec(UPSTREAM_EVIDENCE_CLASS=object()))), one("UPSTREAM_METADATA_HELD:UNSUPPORTED_VALUE_SHAPE:UPSTREAM_EVIDENCE_CLASS"))
    def test_unsupported_original_generation_id_is_held(self):
        self.assertEqual(um(adm(lambda *a: rec(), bo={"UPSTREAM_GENERATION_ID": object()})), one("UPSTREAM_METADATA_HELD:UNSUPPORTED_ORIGINAL_BASIS:UPSTREAM_GENERATION_ID"))
if __name__ == "__main__": unittest.main()
