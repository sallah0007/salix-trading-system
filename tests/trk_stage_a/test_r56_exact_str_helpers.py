"""R56 Root231 sweep: the shared non-empty-string helpers of the Gateway/ML/Context/Tracker-lineage owners accept only an exact str. A str subclass can forge __eq__/__bool__/strip and would pass equality, membership and key derivation; the unread fails closed. Helper-level results only; no caller-proof claim."""
import importlib, pytest
MODS = ["stage_a.gateway.outcome_series", "stage_a.gateway.consumer_request", "stage_a.tracker.research_lineage", "stage_a.ml.writer_finalizer", "stage_a.ml.generation_lifecycle", "stage_a.ml.closure", "stage_a.ml.holdout_ledger", "stage_a.ml.six_joins", "stage_a.ml.consumer_path", "stage_a.ml.consumption_claim", "stage_a.ml.revocation_currentness", "stage_a.ml.dataset_manifest", "stage_a.ml.tracker_ml_contract", "stage_a.ml.dataset_authority", "stage_a.context.event_context_store"]
class S(str):
    def __eq__(s, o): return True
    __hash__ = str.__hash__
@pytest.mark.parametrize("m", MODS)
def test_helper_accepts_exact_str_and_refuses_subclass_and_non_str(m):
    f = importlib.import_module(m)._s
    assert f("x") is True or f("x")
    assert not f(S("x")); assert not f(b"x"); assert not f(None); assert not f(""); assert not f(1)
def test_decision_context_present_and_not_applicable_exact():
    from stage_a.context import decision_context as D
    assert D._present("r") and not D._present(S("r")) and not D._present("  ")
