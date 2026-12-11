"""R57 B04: per-field missing / wrong-type / extra / duplicate battery over `quant_intake_adapter.admit` (the prototype intake contract). Synthetic fixtures only. Pins: (1) creation provenance fields must be exact non-empty str (a defect FIXED this pass:
None/int/object/empty used to be admitted in simulation and an object crashed later with a non-Refusal TypeError); (2) `admit` never raises on a corrupted ordinary field; (3) duplicate/extra declarations are refused by the manifest layer, not coerced."""
import copy, unittest
from dataclasses import fields, replace
from stage_a.tracker.quant_intake_adapter import admit, PROVENANCE_STR_FIELDS, FAILED_REQUESTED_BUILD
from .fixtures import package, SIM_CONF, Rig, momentum_manifest

class Foreign:
    def __str__(self): return "looks-like-a-name"
class S(str): pass
def adm(p): return admit(p, accepted_fit_generations={}, conformance=SIM_CONF)
CORRUPT = {"None": None, "int": 7, "object": Foreign(), "empty": "", "blank": "   ", "list": ["x"], "bool": True}

def _state(rig):
    st = rig.raw_store; keys = sorted(st.list_prefix(""))
    return (tuple((k, st.get(k)) for k in keys), rig.claims_journal.head())
class B04Battery(unittest.TestCase):
    def test_control_unmodified_package_is_admissible(self):
        a = adm(package()); self.assertTrue(a.admissible, a.failed)
    def test_every_provenance_field_rejects_every_corruption_and_never_raises(self):
        for n in PROVENANCE_STR_FIELDS:
            for vn, v in CORRUPT.items():
                a = adm(replace(package(), **{n: v}))
                self.assertFalse(a.admissible, (n, vn)); self.assertEqual(a.classification, FAILED_REQUESTED_BUILD, (n, vn))
                self.assertIn(("PROVENANCE", "PROVENANCE_FIELD_NOT_NONEMPTY_STR:" + n), a.failed, (n, vn))
    def test_str_subclass_is_not_an_exact_str(self):
        for n in PROVENANCE_STR_FIELDS: self.assertFalse(adm(replace(package(), **{n: S("ok")})).admissible, n)
    def test_creation_request_id_none_allowed_but_wrong_type_or_blank_refused(self):
        self.assertTrue(adm(replace(package(), creation_request_id=None)).admissible)
        for vn, v in CORRUPT.items():
            if v is None: continue
            a = adm(replace(package(), creation_request_id=v)); self.assertFalse(a.admissible, vn); self.assertIn(("PROVENANCE", "PROVENANCE_FIELD_NOT_NONEMPTY_STR:creation_request_id"), a.failed, vn)
    def test_failure_names_the_field_only_never_the_value(self):
        a = adm(replace(package(), created_by=Foreign())); self.assertNotIn("looks-like-a-name", repr(a.failed))
    def test_corrupted_pipeline_input_is_refused_not_crashed_and_writes_nothing(self):
        # NO governed write (claim, feature journal, object-store key, publication state) may result from a refused build; EventSink observability events ARE allowed and are checked separately.
        for n in ("era_id", "semantic_definition", "created_by", "authority_ref"):
            rig = Rig(simulation=True); p = replace(package(), **{n: Foreign()})
            rig.issue(replace(package()))        # a valid order for the SAME subject so only the corrupted field differs
            before = _state(rig); ev0 = len(rig.events.events) if hasattr(rig.events, "events") else None
            o = rig.pipe.run(p); self.assertFalse(o.accepted_ok, n); self.assertEqual(o.classification, FAILED_REQUESTED_BUILD, n)
            self.assertEqual(_state(rig), before, "governed write after a refused build: " + n)
            self.assertIsNone(o.accepted, n)
            if ev0 is not None: self.assertGreaterEqual(len(rig.events.events), ev0)      # observability may grow; it is not a governed record
    def test_the_no_write_check_can_fail_a_valid_build_does_write(self):
        rig = Rig(simulation=True); rig.issue(package()); before = _state(rig); o = rig.pipe.run(package())
        self.assertTrue(o.accepted_ok); self.assertNotEqual(_state(rig), before)      # control: the same snapshot detects a real write, so the equality above is not vacuous
    def test_duplicate_and_extra_manifest_declarations_are_refused_not_coerced(self):
        base = momentum_manifest()
        dup = copy.deepcopy(base); dup["inputs"] = ["close", "close"]; a = adm(package(dup)); self.assertFalse(a.admissible); self.assertTrue(any(c == "DUPLICATE_INPUT" for _d, c in a.failed), a.failed)
        extra = copy.deepcopy(base); extra["undeclared_field"] = 1; a = adm(package(extra)); self.assertFalse(a.admissible, a.failed)
        missing = copy.deepcopy(base); del missing["nodes"]; a = adm(package(missing)); self.assertFalse(a.admissible)
    def test_quant_flag_must_be_exact_bool(self):
        for v in (0, 1, None, "", "True"):
            a = adm(replace(package(), quant_feature_requested=v)); self.assertFalse(a.admissible, v); self.assertIn(("CLASSIFICATION", "QUANT_REQUEST_FLAG_NOT_EXACT_BOOL"), a.failed)
    def test_no_quant_request_with_manifest_is_refused(self):
        a = adm(replace(package(), quant_feature_requested=False)); self.assertEqual(a.classification, FAILED_REQUESTED_BUILD); self.assertIn(("CLASSIFICATION", "MANIFEST_SUPPLIED_FOR_NO_QUANT_REQUEST"), a.failed)
if __name__ == "__main__": unittest.main()
