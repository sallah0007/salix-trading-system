"""R67 (TR-12/E01-H1 projection gate): the read model must not report a stale projection as caught up because the caller passed a str subclass with a permissive comparison, and must not store subclass values. Assertion-style failures only (no pytest.raises) so a mutation sweep grades them as behavioural kills."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from stage_a.errors import Refusal
from stage_a.ops.read_model import ReadModel, TABLES

class Permissive(str):
    def __eq__(self, o): return True
    def __ne__(self, o): return False
    __hash__ = str.__hash__

def code(fn, *a):
    got = None
    try: fn(*a)
    except Refusal as e: got = e.code
    assert got is not None, "NO REFUSAL"
    return got

def _model(head="head-OLD"):
    m = ReadModel(); m.rebuild([], built_from_head=head); return m

def test_stale_projection_is_not_caught_up_for_a_permissive_str():
    assert code(_model().require_caught_up, Permissive("head-NEW")) == "READ_MODEL_NOT_CAUGHT_UP"

def test_exact_equal_head_is_caught_up_and_other_exact_head_is_not():
    m = _model(); m.require_caught_up("head-OLD")
    assert code(m.require_caught_up, "head-NEW") == "READ_MODEL_NOT_CAUGHT_UP"
    assert code(m.require_caught_up, "") == "READ_MODEL_NOT_CAUGHT_UP"
    assert code(ReadModel().require_caught_up, "head-OLD") == "READ_MODEL_NOT_CAUGHT_UP"

def _row(table):
    pk, ix = TABLES[table]; from stage_a.ops.read_model import PROVENANCE
    return {c: "v" for c in set(pk) | set(ix) | set(PROVENANCE)}

def test_subclass_row_values_and_containers_are_refused():
    table = sorted(TABLES)[0]; m = ReadModel()
    good = _row(table); m.upsert(table, good)
    class D(dict): pass
    bad_dict = D(good)
    bad_val = dict(good); k = sorted(bad_val)[0]; bad_val[k] = Permissive("v")
    assert code(m.upsert, table, bad_dict) == "READ_MODEL_ROW_MALFORMED"
    assert code(m.upsert, table, bad_val) == "READ_MODEL_ROW_MALFORMED"
    assert code(m.upsert, Permissive(table), good) == "READ_MODEL_TABLE_UNKNOWN"

def test_rebuild_with_a_non_str_head_marker_leaves_the_model_empty():
    m = _model(); table = sorted(TABLES)[0]; m.upsert(table, _row(table))
    assert code(m.rebuild, [], Permissive("h")) == "READ_MODEL_ROW_MALFORMED"
    assert m.built_from_head() is None and sum(len(v) for v in m.snapshot().values()) == 0
