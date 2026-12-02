"""R56 Root231: ML row builder enforces the TAGGED_ENUM_OR_REF shape of ROW_ELIGIBILITY_REASON (Annex V1.2 p541-543; shape only, no vocabulary added); Context edge.assert_declared consumes used_edges once. Row-builder / context-helper results only (TR-12); no caller-proof or live-delivery claim."""
import pytest
from stage_a.errors import Refusal
from stage_a.ml import receiver as ML
from stage_a.context import edge as E
from tests.trk_stage_a.test_boundaries import _bound, T, R, _entry, NONE_

def _row(reason, why=NONE_):
    gw, b = _bound(); return ML.build_row("r", R("gen"), [_entry()], [b], gw, "ORIGINAL_AS_OBSERVED", reason, lambda o: why, tables=T)

@pytest.mark.parametrize("bad", [None, ("BOGUS",), ("ENUM",), ("ENUM", "A"), ("ENUM", "A", ""), ("ENUM", "A", 1), ("REF", "x"), ("REF",), ["ENUM", "A", "B"], "ENUM", ("enum", "A", "B"), ("ENUM", "A", "B", "C")])
def test_malformed_eligibility_reason_is_refused(bad):
    with pytest.raises(Refusal) as e: _row(bad)
    assert e.value.code == "ROW_ELIGIBILITY_REASON_INVALID"

def test_str_subclass_tag_and_members_are_not_a_reason():
    class S(str):
        def __eq__(s, o): return True
        __hash__ = str.__hash__
    for bad in ((S("x"), "A", "B"), ("ENUM", S("A"), "B"), ("ENUM", "A", S("B"))):
        with pytest.raises(Refusal) as e: _row(bad)
        assert e.value.code == "ROW_ELIGIBILITY_REASON_INVALID"

def test_legitimate_reason_is_preserved_included_row():
    r = _row(NONE_); assert r.included and r.row_eligibility_reason == NONE_
    r2 = _row(("REF", R("why"))); assert r2.row_eligibility_reason == ("REF", R("why"))

def test_malformed_eligibility_reason_refused_before_the_outcome_loop():
    # malformed eligibility reason is refused even on the non-delivery path (checked before outcomes are read)
    gw, b = _bound()
    with pytest.raises(Refusal) as e: ML.build_row("r", R("gen"), [_entry()], [b], gw, "ORIGINAL_AS_OBSERVED", None, lambda o: NONE_, tables=T)
    assert e.value.code == "ROW_ELIGIBILITY_REASON_INVALID"

class TestEdge:
    D = (("f", "c"),)
    def test_tuple_input_returns_checked_edge(self): assert E.assert_declared(self.D, (("f", "c"),)) == (("f", "c"),)
    def test_one_shot_iterator_returns_the_checked_edge_not_empty(self): assert E.assert_declared(self.D, iter([("f", "c")])) == (("f", "c"),)
    def test_generator_input_is_not_consumed_twice(self): assert E.assert_declared(self.D, (x for x in [("f", "c")])) == (("f", "c"),)
    def test_undeclared_iterator_still_refuses(self):
        with pytest.raises(Refusal) as e: E.assert_declared(self.D, iter([("f", "x")]))
        assert e.value.code == "UNDECLARED_CONTEXT_EDGE"
    def test_one_declared_one_undeclared_iterator_refuses(self):
        with pytest.raises(Refusal): E.assert_declared(self.D, iter([("f", "c"), ("g", "c")]))
    def test_restoration_after_refusal(self): assert E.assert_declared(self.D, [("f", "c")]) == (("f", "c"),)
