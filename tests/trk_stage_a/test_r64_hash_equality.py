"""R64 item 1 (B14 real SIM path): a series-hash / resolver callback may only say "equal" with an EXACT plain 64-hex str equal to the bound hash. unittest.mock.ANY, a str subclass with a lying __eq__ and any other object never match. Bindings and expected output are detached plain data BEFORE any callback."""
import unittest
from unittest import mock
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.tracker import stored_values as SV, source_inputs as SI
from stage_a.tracker import composition as CO
from stage_a.gateway import contracts as G
from . import test_r33_composed as TC
from .test_r37_stored_values import SER, H, code
from .test_r38_composition import comp, W
from .test_r37_sim_publication_path import supplied, F
from .test_boundaries import T, I, _entry, R
class Liar(str):
    def __eq__(self, o): return True
    def __ne__(self, o): return False
    __hash__ = str.__hash__
class Sub(str): pass
class Base(unittest.TestCase):
    def setUp(self):
        t = TC.AcceptedRecordVerification(); self.rig, self.fk, self.j, self.body = t.accepted(); self.b = {"close": {"ref": "SRC/close", "hash": H(SER)}}
        self.kw = dict(journal=self.j, store=self.rig.store, feature_key=self.fk, bindings=self.b, fetch=lambda ref: SER, series_hash=H)
    def keys(self): return set(self.rig.raw_store._d)
class StoredValues(Base):
    def test_clean_control_still_persists_and_verifies(self):
        SV.persist_stored_values(**self.kw); self.assertEqual(SV.verify_stored_values(**self.kw)["l2"], "PASS")
    def test_ANY_or_lying_hash_results_never_persist_and_write_nothing(self):
        before = self.keys()
        for bad in (lambda x: mock.ANY, lambda x: Liar(H(x)), lambda x: Sub(H(SER)), lambda x: None, lambda x: 7, lambda x: H(x).upper(), lambda x: ""):
            c = code(SV.persist_stored_values, **dict(self.kw, series_hash=bad)); self.assertIn(c, ("STORED_VALUES_SERIES_UNUSABLE", "STORED_VALUES_SERIES_HASH_MISMATCH"), c); self.assertEqual(self.keys(), before)
    def test_ANY_hash_does_not_verify_stored_values(self):
        SV.persist_stored_values(**self.kw)
        for bad in (lambda x: mock.ANY, lambda x: Liar(H(x))):
            v = SV.verify_stored_values(**dict(self.kw, series_hash=bad)); self.assertNotEqual(v["l2"], "PASS"); self.assertEqual(v["health_effect"], "NOT_HEALTHY")
    def test_second_different_series_with_an_ANY_hash_cannot_replace_or_pass(self):
        SV.persist_stored_values(**self.kw); ser2 = SER[:-1] + [SER[-1] + 22.0]
        self.assertIn(code(SV.persist_stored_values, **dict(self.kw, fetch=lambda ref: ser2, series_hash=lambda x: mock.ANY)), ("STORED_VALUES_SERIES_UNUSABLE", "STORED_VALUES_SERIES_HASH_MISMATCH"))
        v = SV.verify_stored_values(**dict(self.kw, fetch=lambda ref: ser2, series_hash=lambda x: mock.ANY)); self.assertNotEqual(v["l2"], "PASS")
        v = SV.verify_stored_values(**dict(self.kw, fetch=lambda ref: ser2)); self.assertEqual(v["l2"], "FAIL")           # a genuine rehash of the changed series is a mismatch
    def test_alias_and_subclass_bindings_are_refused(self):
        for b in ({"close": {"ref": Sub("SRC/close"), "hash": H(SER)}}, {"close": {"ref": "SRC/close", "hash": Sub(H(SER))}}, {Sub("close"): {"ref": "SRC/close", "hash": H(SER)}}):
            self.assertEqual(code(SV.persist_stored_values, **dict(self.kw, bindings=b)), "STORED_VALUES_INPUTS_INVALID")
        class D(dict): pass
        self.assertEqual(code(SV.persist_stored_values, **dict(self.kw, bindings=D(self.b))), "STORED_VALUES_INPUTS_INVALID")
        self.assertEqual(code(SV.persist_stored_values, **dict(self.kw, bindings={"close": D(self.b["close"])})), "STORED_VALUES_INPUTS_INVALID")
class SourceInputs(Base):
    def test_clean_controls(self):
        self.assertEqual(SI.verify_source_values(**self.kw)["overall"], "VERIFIED_RECOMPUTED")
        self.assertEqual(SI.verify_accepted_source_inputs(journal=self.j, store=self.rig.store, feature_key=self.fk, bindings=self.b, resolver=lambda r: H(SER))["overall"], "VERIFIED")
    def test_ANY_and_lying_hash_results_do_not_verify_values(self):
        for bad in (lambda x: mock.ANY, lambda x: Liar(H(x)), lambda x: Sub(H(SER))):
            v = SI.verify_source_values(**dict(self.kw, series_hash=bad)); self.assertEqual(v["overall"], "FAIL"); self.assertIsNone(v["recomputed"]); self.assertNotEqual(v["inputs"]["close"], "BOUND_VERIFIED")
    def test_ANY_and_lying_resolver_results_do_not_verify_bindings(self):
        for bad in (lambda r: mock.ANY, lambda r: Liar(H(SER)), lambda r: Sub(H(SER)), lambda r: 7):
            v = SI.verify_accepted_source_inputs(journal=self.j, store=self.rig.store, feature_key=self.fk, bindings=self.b, resolver=bad); self.assertEqual(v["overall"], "FAIL")
    def test_a_resolver_cannot_rewrite_the_hash_or_remove_an_extra_binding(self):
        b = {"close": {"ref": "SRC/close", "hash": "a" * 64}, "zzextra": {"ref": "x", "hash": "b" * 64}}
        def res(ref): b["close"]["hash"] = H(SER); b.pop("zzextra", None); return H(SER)
        v = SI.verify_accepted_source_inputs(journal=self.j, store=self.rig.store, feature_key=self.fk, bindings=b, resolver=res); self.assertEqual(v["overall"], "FAIL"); self.assertEqual(v["extra"], ("zzextra",)); self.assertEqual(v["inputs"]["close"], "MISMATCH")
    def test_a_fetch_callback_cannot_overwrite_the_expected_output(self):
        good = SI.verify_source_values(**self.kw)["recomputed"]; exp = list(good); exp[-1] = format(int(exp[-1], 16) ^ 1, "016x") if exp[-1] else exp[-1]
        def fetch(ref): exp[:] = good; return SER
        v = SI.verify_source_values(**dict(self.kw, fetch=fetch, expected_output=exp)); self.assertEqual((v["overall"], v["matches_expected"]), ("FAIL", False))
        self.assertEqual(SI.verify_source_values(**dict(self.kw, expected_output=list(good)))["overall"], "VERIFIED_RECOMPUTED")          # clean control
    def test_malformed_expected_output_is_refused(self):
        for e in ((), "x", [1], [Sub("0" * 16)], ["g" * 16], ["0" * 15]):
            self.assertEqual(code(SI.verify_source_values, **dict(self.kw, expected_output=e)), "SOURCE_VALUE_INPUTS_INVALID")
    def test_malformed_binding_maps_are_missing_or_refused(self):
        v = SI.verify_source_values(**dict(self.kw, bindings={"close": {"ref": Sub("SRC/close"), "hash": H(SER)}})); self.assertEqual((v["overall"], v["inputs"]["close"]), ("FAIL", "MISSING"))
        self.assertEqual(code(SI.verify_accepted_source_inputs, journal=self.j, store=self.rig.store, feature_key=self.fk, bindings={Sub("close"): {"ref": "r", "hash": "a" * 64}}), "SOURCE_INPUT_BINDINGS_INVALID")
class RealSimPath(unittest.TestCase):
    """The Manager's reproduction on the R38 composition: accept_and_publish with an ANY series hash must not store, pass L2, publish or deliver."""
    def _go(self, **si):
        rig, pkg, fk, c, co, path = comp(); r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, stored_inputs=dict(bindings={"close": {"ref": "SRC/close", "hash": H(SER)}}, **si))
        c.declare_ancestry_complete(fk.key(), "src"); b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(fk.key(), b1, "assoc"); e = _entry(fid=F, ver=fk.feature_version)
        try: co.deliver("fw1", W("W1"), e, I, I, 3, 20, r, binding=b1, now=12, ref=R("hl"), resolved_at=11, tables=T); d = "DELIVERED"
        except Refusal as x: d = x.code
        except Exception as x: d = type(x).__name__
        return r, d, rig
    def test_clean_control_publishes_and_delivers(self):
        r, d, rig = self._go(fetch=lambda ref: SER, series_hash=H); self.assertEqual((r.status, r.stored_values["l2"], d), ("PUBLISHED_SIMULATION", "PASS", "DELIVERED"))
    def test_ANY_series_hash_never_passes_l2_publishes_or_delivers(self):
        r, d, rig = self._go(fetch=lambda ref: SER, series_hash=lambda x: mock.ANY); self.assertNotEqual(r.stored_values["l2"], "PASS"); self.assertNotEqual(r.status, "PUBLISHED_SIMULATION"); self.assertEqual(d, "NON_DELIVERY" if d != "DELIVERED" else "x")
        self.assertFalse([k for k in rig.raw_store._d if "stored-values" in k])
    def test_a_wrong_second_series_with_an_ANY_hash_cannot_pass_either(self):
        ser2 = SER[:-1] + [SER[-1] + 22.0]; r, d, rig = self._go(fetch=lambda ref: ser2, series_hash=lambda x: mock.ANY); self.assertNotEqual(r.stored_values["l2"], "PASS"); self.assertNotEqual(d, "DELIVERED")
class AllSegments(Base):
    def test_a_malformed_requested_map_is_refused_not_treated_as_absent(self):
        SV.persist_stored_values(**self.kw)
        class D(dict): pass
        kw = dict(journal=self.j, store=self.rig.store, feature_key=self.fk, fetch=lambda ref: SER, series_hash=H)
        self.assertEqual(code(SV.verify_all_stored_segments, requested=D(self.b), **kw), "STORED_VALUES_INPUTS_INVALID"); self.assertEqual(code(SV.verify_all_stored_segments, requested="x", **kw), "STORED_VALUES_INPUTS_INVALID")
        self.assertEqual(SV.verify_all_stored_segments(requested=self.b, **kw)["l2"], "PASS")          # clean control
    def test_ANY_hash_over_the_whole_known_scope_is_not_a_pass(self):
        SV.persist_stored_values(**self.kw); v = SV.verify_all_stored_segments(journal=self.j, store=self.rig.store, feature_key=self.fk, fetch=lambda ref: SER, series_hash=lambda x: mock.ANY); self.assertNotEqual(v["l2"], "PASS")
class Units(Base):
    """Each protection layer is pinned on its own so that removing one of two redundant layers is still detected."""
    def test_hash_equal_is_exact(self):
        h = H(SER)
        self.assertTrue(SI.hash_equal(h, h))
        for got in (mock.ANY, Liar(h), Sub(h), None, 7, h.encode(), h.upper(), h[:-1], ""): self.assertFalse(SI.hash_equal(got, h), repr(got))
        self.assertFalse(SI.hash_equal("zz", "zz")); self.assertFalse(SI.hash_equal(h, Liar(h))); self.assertFalse(SI.hash_equal(h, "a" * 64))          # equal but not a 64-hex digest is never a verified hash
    def test_snap_bindings_returns_only_plain_data(self):
        class D(dict): pass
        out = SI.snap_bindings({"a": {"ref": Sub("r"), "hash": Sub("h")}, "b": {"ref": "r", "hash": "h"}, "c": "notadict", "d": {1: "x"}})
        self.assertEqual(out, {"a": {"ref": None, "hash": None}, "b": {"ref": "r", "hash": "h"}, "c": None, "d": None})
        for n, v in out.items():
            if v is not None: self.assertTrue(all(type(k) is str and (x is None or type(x) is str) for k, x in v.items()))
        for bad in (D(), [], None, {Sub("a"): {"ref": "r", "hash": "h"}}): self.assertIsNone(SI.snap_bindings(bad))
        self.assertFalse(SV._check_bindings(D(self.b))); self.assertFalse(SV._check_bindings({"close": None}))
    def test_malformed_callback_results_have_the_unavailable_status(self):
        for bad in (lambda x: mock.ANY, lambda x: Liar(H(x)), lambda x: None, lambda x: 7):
            v = SI.verify_source_values(**dict(self.kw, series_hash=bad)); self.assertEqual(v["inputs"]["close"], "UNRESOLVED")
        v = SI.verify_source_values(**dict(self.kw, series_hash=lambda x: "a" * 64)); self.assertEqual(v["inputs"]["close"], "MISMATCH")          # a well-formed different digest is a mismatch, not unavailable
        for bad in (lambda r: mock.ANY, lambda r: Liar(H(SER)), lambda r: None, lambda r: 7):
            v = SI.verify_accepted_source_inputs(journal=self.j, store=self.rig.store, feature_key=self.fk, bindings=self.b, resolver=bad); self.assertEqual(v["inputs"]["close"], "UNRESOLVED")
        def boom(ref): raise OSError("down")
        v = SI.verify_accepted_source_inputs(journal=self.j, store=self.rig.store, feature_key=self.fk, bindings=self.b, resolver=boom); self.assertEqual((v["overall"], v["inputs"]["close"]), ("FAIL", "UNRESOLVED"))
    def test_persist_codes_by_kind_of_malformation(self):
        for bad in (lambda x: mock.ANY, lambda x: Liar(H(x)), lambda x: None, lambda x: 7): self.assertEqual(code(SV.persist_stored_values, **dict(self.kw, series_hash=bad)), "STORED_VALUES_SERIES_UNUSABLE")
        self.assertEqual(code(SV.persist_stored_values, **dict(self.kw, series_hash=lambda x: "a" * 64)), "STORED_VALUES_SERIES_HASH_MISMATCH")
def boom(*a): raise OSError("source down")
class NoEscape(Base):
    """R65: assertion-based control for the raising-callback protections. A callback that raises is UNAVAILABLE evidence: the call RETURNS (the exception does not escape, caught here by an explicit try so a failure is an ASSERTION, not an incidental crash), the result is not a pass, and nothing is healthy."""
    def _returns(self, f, **kw):
        err = None
        try: return f(**kw)
        except Exception as e: err = "%s: %s" % (type(e).__name__, e)
        self.assertIsNone(err, "a raising callback escaped (must return UNRESOLVED/FAIL)")          # outside the except block: the report carries ONE AssertionError, not a chained original exception
    def test_raising_resolver_returns_unresolved_and_fail(self):
        v = self._returns(SI.verify_accepted_source_inputs, journal=self.j, store=self.rig.store, feature_key=self.fk, bindings=self.b, resolver=boom)
        self.assertEqual((v["overall"], v["inputs"]["close"]), ("FAIL", "UNRESOLVED")); self.assertNotIn("BOUND_VERIFIED", v["inputs"].values())
    def test_raising_fetch_and_hash_return_unresolved_and_fail_in_source_values(self):
        for k in ("fetch", "series_hash"):
            v = self._returns(SI.verify_source_values, **dict(self.kw, **{k: boom}))
            self.assertEqual(v["overall"], "FAIL"); self.assertEqual(v["inputs"]["close"], "UNRESOLVED"); self.assertIsNone(v["recomputed"])
    def test_raising_callbacks_in_stored_values_are_not_healthy(self):
        SV.persist_stored_values(**self.kw)
        for k in ("fetch", "series_hash"):
            v = self._returns(SV.verify_stored_values, **dict(self.kw, **{k: boom}))
            self.assertNotEqual(v["l2"], "PASS"); self.assertEqual(v["health_effect"], "NOT_HEALTHY")
if __name__ == "__main__": unittest.main()
