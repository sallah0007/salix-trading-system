"""R56 s34 (D11 area, V0.38 H1): ML applicability and the package-class vocabulary are DERIVED from H1 field values by `==`/`in`; a str subclass with forged equality waived the ML-only requirement or the vocabulary/mismatch checks. Synthetic only."""
from stage_a.errors import Refusal
from stage_a.gateway.v038 import check_h1, h1_is_ml
from .test_r50_h1_augmented import h1

class NeverEq(str):
    def __eq__(self, o): return False
    def __ne__(self, o): return True
    __hash__ = str.__hash__
class AlwaysEq(str):
    def __eq__(self, o): return True
    def __ne__(self, o): return False
    __hash__ = str.__hash__
class D(dict): pass

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    return None

def test_plain_h1_unchanged():
    assert check_h1(h1()) is None
def test_forged_consumer_id_cannot_waive_the_ml_only_requirement():
    base = dict(h1()); base["CONSUMER_ID"] = "ML"; base["PACKAGE_CLASS"] = "ML_PACKAGE"
    assert code(check_h1, dict(base)) == "H1_FIELD_MISSING"                          # control: real ML without ML fields is refused
    f = dict(base); f["CONSUMER_ID"] = NeverEq("ML"); f["PACKAGE_CLASS"] = NeverEq("ML_PACKAGE")
    assert h1_is_ml(f) is True                                                       # non-exact class fields fail toward the STRICTER (ML) requirement
    assert code(check_h1, f) in ("H1_FIELD_MISSING", "H1_FIELD_NOT_EXACT_STR")
    f2 = dict(h1()); f2["PACKAGE_CLASS"] = AlwaysEq("LANE_NAME"); assert code(check_h1, f2) == "H1_FIELD_NOT_EXACT_STR"
    f3 = dict(h1()); f3["ISSUER"] = AlwaysEq("SOMEONE_ELSE"); assert code(check_h1, f3) == "H1_FIELD_NOT_EXACT_STR"
def test_dict_subclass_record_is_refused():
    assert code(check_h1, D(h1())) == "H1_FIELDS_NOT_EXACT_DICT"
