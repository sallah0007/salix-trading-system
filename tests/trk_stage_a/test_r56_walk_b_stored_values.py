"""B14 walk gaps (tracker/stored_values): input-shape and not-as-found refusals that survived the FULL suite as author mutants.
NOT covered here: persist L27 STORED_VALUES_ACCEPTED_RECORD_NOT_AS_FOUND (the as-found read raises NO_ACCEPTED_RECORD first; no fixture reaches names=None without raising); (SERIES_LENGTH_DIFFERS is covered by MultiInputLengths below with a TEST two-input manifest)."""
import dataclasses, unittest
from stage_a.tracker import stored_values as SV
from . import test_r37_stored_values as TS
code = TS.code


class StoredValuesGaps(unittest.TestCase):
    def setUp(self):
        t = TS.Stored("test_stored_values_equal_the_independent_recomputation_positive_and_retry_idempotent"); t.setUp(); self.t = t; self.kw = t.kw

    def test_segment_id_refuses_unbound_or_malformed_bindings_and_accepts_the_bound_set(self):
        self.assertTrue(SV.segment_id(self.kw["bindings"]))
        for bad in ({}, None, {"close": "x"}, ["close"]):
            self.assertEqual(code(SV.segment_id, bad), "STORED_VALUES_INPUTS_INVALID", repr(bad))

    def test_verify_refuses_unbound_inputs_and_non_callable_ports(self):
        self.assertEqual(SV.verify_stored_values(**self.kw)["overall"], "UNAVAILABLE")             # positive control: well-formed inputs reach the as-found read
        for k in (dict(bindings={}), dict(fetch=None), dict(series_hash="h")):
            self.assertEqual(code(SV.verify_stored_values, **dict(self.kw, **k)), "STORED_VALUES_INPUTS_INVALID", repr(list(k)))

    def test_persist_for_a_feature_without_an_accepted_record_refuses_and_writes_nothing(self):
        other = dataclasses.replace(self.kw["feature_key"], feature_version="99")
        before = dict(self.t.rig.raw_store._d)
        self.assertEqual(code(SV.persist_stored_values, **dict(self.kw, feature_key=other)), "NO_ACCEPTED_RECORD")             # raised by the owning as-found read; the persist-level L27 refusal is not reached through this fixture
        self.assertEqual(self.t.rig.raw_store._d, before)
        self.assertTrue(SV.persist_stored_values(**self.kw))                                       # the accepted feature persists


class MultiInputLengths(unittest.TestCase):
    """STORED_VALUES_SERIES_LENGTH_DIFFERS: needs an accepted TWO-input materialization (the single-input rig cannot reach it). The manifest below is a TEST
    manifest using only existing opcodes (input, sub); no source feature or grammar is implied."""
    def test_equal_length_two_input_series_persist_and_unequal_lengths_refuse_writing_nothing(self):
        import hashlib
        from . import test_r33_composed as TC
        from .fixtures import package, momentum_manifest
        from .test_r25_scheduler import core
        from .test_r29_intake_order import issue
        from stage_a.composer import order_authority as OA
        from stage_a.tracker.quant_intake_adapter import admit
        from .fixtures import Rig, SIM_CONF
        import json
        m = momentum_manifest(feature_id="spr2")
        m.update(inputs=["close", "open"], nodes=[{"id": "a", "op": "input", "name": "close"}, {"id": "b", "op": "input", "name": "open"}, {"id": "c", "op": "sub", "args": ["a", "b"]}],
                 output="c", declared_opcodes=["input", "sub"], declared_capabilities=["ARITH_BINARY64", "INPUT_SERIES"])
        rig = Rig(); oid = OA.order_id_for("cand-1"); p = package(manifest=m, order_id=oid)
        adm = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF); issue(rig.claims, subject_key=adm.subject_key)
        out = rig.pipe.run(p); self.assertEqual(out.accepted.kind, "CANONICAL_ACCEPTED"); fk = adm.feature_key; j = rig.journals.journal(fk.namespace())
        H = TS.H; A = [100.0 + i for i in range(10)]; B = [50.0 + i for i in range(10)]; B9 = B[:-1]
        res = {"SRC/c": A, "SRC/o": B}
        kw = dict(journal=j, store=rig.store, feature_key=fk, fetch=lambda r: res[r], series_hash=H,
                  bindings={"close": {"ref": "SRC/c", "hash": H(A)}, "open": {"ref": "SRC/o", "hash": H(B)}})
        before = dict(rig.raw_store._d)
        short = dict(kw, fetch=lambda r: {"SRC/c": A, "SRC/o": B9}[r], bindings={"close": {"ref": "SRC/c", "hash": H(A)}, "open": {"ref": "SRC/o", "hash": H(B9)}})
        self.assertEqual(code(SV.persist_stored_values, **short), "STORED_VALUES_SERIES_LENGTH_DIFFERS")
        self.assertEqual(rig.raw_store._d, before)                                                  # nothing written
        rec = SV.persist_stored_values(**kw); self.assertEqual(len(rec["values"]), 10)              # equal lengths persist (positive control, same rig)
