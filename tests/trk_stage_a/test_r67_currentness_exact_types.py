"""R67: as-of resolution takes an exact str mode and exact int sequence; subclass values with overridden comparisons are refused (assertion-style)."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from stage_a.errors import Refusal
from stage_a import currentness as C

class LyingInt(int):
    def __lt__(self, o): return False                      # passes the "< 0" guard
    def __ge__(self, o): return True                       # reflected r.seq <= asof_seq is True for every record
class LyingStr(str):
    def __eq__(self, o): return True
    __hash__ = str.__hash__

def code(fn, *a, **k):
    got = None
    try: fn(*a, **k)
    except Refusal as e: got = e.code
    assert got is not None, "NO REFUSAL"
    return got

def test_lying_int_asof_is_refused():
    assert code(C.resolve_asof, "ns", [], mode=C.AS_KNOWN, asof_seq=LyingInt(0)) == "ASOF_REQUIRED"

def test_bool_and_negative_and_missing_asof_stay_refused():
    for v in (True, -1, None, 1.0): assert code(C.resolve_asof, "ns", [], mode=C.AS_KNOWN, asof_seq=v) == "ASOF_REQUIRED"

def test_lying_str_mode_is_refused():
    assert code(C.resolve_asof, "ns", [], mode=LyingStr("x")) == "UNKNOWN_QUERY_MODE"

def test_exact_inputs_still_resolve():
    assert C.resolve_asof("ns", [], mode=C.AS_KNOWN, asof_seq=0).available_version is None
    assert C.resolve_asof("ns", [], mode=C.EVENTUAL).mode == C.EVENTUAL
