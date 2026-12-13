"""R58 adjacent readback callers of the exact-content rule (Manager 13 Dec TR-13/B21): the issued ResponsePackage readback and the FW desk's immutable outcome-series return compared a presented object with the stored one by Python `==`/dataclass equality, so an alias value
(15.0 or True for the int 15) read back as 'the issued one'. They now compare exact content. FIXTURE objects only; no provider, no governed codec."""
import dataclasses, pytest
from stage_a.errors import Refusal
from stage_a.fw import outcome_desk as OD
from stage_a.gateway import exact_content as X
from tests.trk_stage_a import test_r56_response_issue as RI
from tests.trk_stage_a.test_r28_h3 import pkg, ctx
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class TestExactEqual:
    @pytest.mark.parametrize("a,b", [(1, True), (1, 1.0), (0.0, -0.0), ((1,), (True,)), ((1,), [1]), ({"a": 1}, {"a": 1.0}), (frozenset({1}), frozenset({True}))])
    def test_aliases_and_container_kinds_differ(self, a, b): assert (a == b or isinstance(a, tuple)) and not X.exact_equal(a, b)
    def test_equal_content_is_equal_and_dataclasses_compare_field_by_field(self):
        @dataclasses.dataclass(frozen=True)
        class P: a: int; b: tuple
        assert X.exact_equal(P(1, (1, "x")), P(1, (1, "x"))) and not X.exact_equal(P(1, (1,)), P(True, (1,))) and not X.exact_equal(P(1, (1,)), P(1, (1.0,)))
        assert X.exact_equal(1.5, 1.5) and X.exact_equal(None, None) and not X.exact_equal(None, 0) and X.exact_equal(frozenset({1, "a"}), frozenset({"a", 1}))
def _issued():
    t = RI.Issue("test_gateway_issue_is_from_stored_outcomes_once_and_retry_is_identical"); g, reg, w, b = t._fw(); iss = RI.issuer(g, reg); p = iss.issue("rq1", {RI.K: "rq1"}, query_asof=15); return g, reg, w, b, iss, p
@pytest.mark.parametrize("alias", [15.0, True * 15 + 0.0])
def test_an_alias_of_the_issued_package_is_not_the_issued_package_but_the_issued_one_and_an_equal_copy_still_read_back(alias):
    g, reg, w, b, iss, p = _issued()
    assert type(p.query_asof) is int and iss.readback("rq1", "FW", p, RI.CTX) is p
    assert iss.readback("rq1", "FW", dataclasses.replace(p, query_asof=15), RI.CTX) is p                                   # a genuine identical copy (equal content) is accepted
    assert code(iss.readback, "rq1", "FW", dataclasses.replace(p, query_asof=alias), RI.CTX) == "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"
    assert code(iss.readback, "rq1", "FW", p, dict(RI.CTX, attempt=("a",))) == "CONSUMER_RESPONSE_CONTEXT_MISMATCH:ATTEMPT"
def test_the_fw_desk_return_is_immutable_under_exact_content_not_python_equality():
    g, reg, w, b, iss, p = _issued(); d = OD.OutcomeSeriesDesk(g); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w)
    base = pkg(); r = d.request("rq1", base, ctx(), identity=w); assert d.request("rq1", dataclasses.replace(base), ctx(), identity=w) is r
    for k in ("dependency_interval_start", "available_asof"):
        v = getattr(base, k)
        if type(v) is int:
            for alias in (float(v), bool(v) if v in (0, 1) else float(v)):
                assert code(d.request, "rq1", dataclasses.replace(base, **{k: alias}), ctx(), identity=w) == "OUTCOME_REQUEST_IMMUTABLE" and d.return_for("rq1") is r

class _Forged(str):
    """a str subclass whose __eq__/__ne__ always say 'equal': a presented context value or a re-derived source field of this type would pass a Python != comparison."""
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__
def test_a_forged_equal_context_value_is_not_the_issued_context():
    g, reg, w, b, iss, p = _issued()
    for f in ("build", "run", "attempt", "policy"): assert code(iss.readback, "rq1", "FW", p, dict(RI.CTX, **{f: _Forged("zzz")})) == "CONSUMER_RESPONSE_CONTEXT_MISMATCH:" + f.upper()
