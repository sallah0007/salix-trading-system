"""R56 D6 (Composer 27/28 seven-field producer-binding admission, C25 register shape): executed probe before repair: presented acceptance_record {"k": True} was ADMITTED against an authority record {"k": 1}; False vs 0, 1 vs 1.0 and 0 vs -0.0 likewise (Python `==`), although the admission is documented as EXACT EQUALITY. Now same type and value recursively;
NaN never equal. No grammar for validity/supersession and no authority instance is invented; every decision stays qualified=False. Clears no gate."""
import pytest
from stage_a.binding import producer_admission as P
H = "a" * 64
def rec(x): return {"scope": "s", "interface_id": "i", "version": "v", "content_hash": H, "source_authority": "sa", "acceptance_record": {"k": x, "l": [x]}, "validity/supersession": "vs"}
def run(p, a): return P.admit(rec(p), lambda s, i, v: rec(a), "ref")
@pytest.mark.parametrize("p,a", [(True, 1), (1, True), (False, 0), (0, False), (1, 1.0), (1.0, 1), (0.0, -0.0), (0, -0.0)])
def test_type_or_signed_zero_different_scalars_are_not_exactly_equal(p, a):
    d = run(p, a); assert d.status == P.UNSATISFIED and d.reason == "FIELD_MISMATCH:acceptance_record"
def test_nan_never_matches_and_genuine_equal_records_still_admit():
    nan = float("nan"); assert run(nan, nan).status == P.UNSATISFIED
    for v in (True, 0, 1.5, -0.0, "x"): d = run(v, v); assert d.status == P.ADMITTED_AGAINST_SUPPLIED_AUTHORITY and d.qualified is False
