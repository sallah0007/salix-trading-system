"""R56 s29 tranche 2: exact-type boundaries where a value is CHECKED by one operation and later USED by another (a str subclass can pass a regex/emptiness check yet format, compare or hash differently).
Sites: ops.keys_v1 (_h/_i feed '%s' key formatting), ops.workers.JobQueue.submit (idempotency identity), ml.durable_ml._read_expected + snapshot request_id lookup, tracker.snapshot_carrier held_inputs, coordination.lifecycle_framework.apply.
Synthetic evidence only; nothing here qualifies a provider or confers authority."""
import unittest
from stage_a.errors import Refusal
from stage_a.ops import keys_v1 as K
from stage_a.ops.workers import JobQueue, Job
from stage_a.ml.durable_ml import _read_expected
from stage_a.tracker import snapshot_carrier as SC
from stage_a.coordination.lifecycle_framework import LifecycleFramework as LF
from .test_r38_lifecycle_framework import J, POL, OK
from .test_r44_snapshot_carrier import setup, args, HI

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None

class Forged(str):
    """passes content checks, formats differently, compares equal to anything"""
    def __str__(self): return "evil/../x"
    __repr__ = __str__
    def __eq__(self, o): return True
    def __hash__(self): return 1

H = "ab" * 32

class KeysV1(unittest.TestCase):
    def test_plain_components_unchanged(self):
        self.assertEqual(K.binding_key("B-1"), "stage-a/v1/bindings/B-1.bin"); self.assertEqual(K.golden_key("set1", H), "stage-a/v1/goldens/set1/%s.bin" % H)
    def test_forged_str_component_or_hash_is_refused_not_formatted(self):
        self.assertEqual(code(K.binding_key, Forged("ok")), "KEY_COMPONENT_INVALID"); self.assertEqual(code(K.non_delivery_key, Forged("ok")), "KEY_COMPONENT_INVALID")
        self.assertEqual(code(K.golden_key, "set1", Forged(H)), "KEY_HASH_INVALID")

class Jobs(unittest.TestCase):
    def test_forged_str_job_fields_are_malformed(self):
        q = JobQueue(); good = Job("j1", "verify", "k1", (("r", "h"),)); self.assertIs(q.submit(good), good)
        for bad in (Job(Forged("j"), "verify", "k2", (("r", "h"),)), Job("j", "verify", Forged("k"), (("r", "h"),)), Job("j", "verify", "k3", ((Forged("r"), "h"),))):
            self.assertEqual(code(q.submit, bad), "JOB_MALFORMED")
        self.assertEqual(len(q.pending()), 1)

class ExpectedHead(unittest.TestCase):
    def test_plain_expected_head_reads_and_forged_last_is_held(self):
        self.assertEqual(_read_expected(lambda: {"n": 1, "last": "abc"}), {"n": 1, "last": "abc"})
        self.assertEqual(code(_read_expected, lambda: {"n": 1, "last": Forged("abc")}), "DURABLE_ML_EXPECTED_HEAD_HELD")

class Carrier(unittest.TestCase):
    def test_forged_held_input_value_or_dict_subclass_is_incomplete(self):
        c, k = setup(); self.assertEqual(SC.resolve_and_bind(c, **args(k))["state"], "RESOLVED")
        h = dict(HI); h["utc_identity"] = Forged("x"); self.assertEqual(code(SC.resolve_and_bind, c, **args(k, held_inputs=h)), "SNAPSHOT_CARRIER_HELD_INPUTS_INCOMPLETE")
        class D(dict): pass
        self.assertEqual(code(SC.resolve_and_bind, c, **args(k, held_inputs=D(HI))), "SNAPSHOT_CARRIER_HELD_INPUTS_INCOMPLETE")

class Lifecycle(unittest.TestCase):
    def test_forged_subject_transition_or_evidence_is_refused_with_a_typed_reason_and_nothing_written(self):
        j = J(); f = LF(j, POL, OK); f.apply("s", "t1", None, "A", "good"); n = len(j.read_from(1))
        for a in (("s", Forged("t2"), "A", "B", "good"), (Forged("s"), "t2", None, "A", "good"), ("s", "t2", "A", "B", Forged("good"))):
            self.assertEqual(code(f.apply, *a), "LIFECYCLE_INPUT_INVALID")
        self.assertEqual(len(j.read_from(1)), n)
