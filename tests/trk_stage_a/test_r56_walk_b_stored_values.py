"""B14 walk gaps (tracker/stored_values): input-shape and not-as-found refusals that survived the FULL suite as author mutants.
NOT covered here: persist L27 STORED_VALUES_ACCEPTED_RECORD_NOT_AS_FOUND (the as-found read raises NO_ACCEPTED_RECORD first; no fixture reaches names=None without raising); (needs a multi-input accepted materialization fixture, which the existing rig lacks): STORED_VALUES_SERIES_LENGTH_DIFFERS."""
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
