"""R85 candidate OPT-IN frozen OPERATION INTENT (isolated, NON-AUTHORITATIVE, SIMULATION; SIM_* codes are not governed; no default module imports this package).

A `SimIntent` is built ONCE by the strict route for ONE fresh consumer leg and carried into the owning Gateway writer (`Gateway.resolve_window(..., intent=...)`, reached through `Composition.deliver/deliver_ml(..., intent=...)`; default None = unchanged legacy behaviour). The Gateway calls three duck-typed hooks:
  before_effect(request_id, identity, entry, instrument_id, timeframe_id, step_index, fence)   BEFORE any admission, pin or decision write: every selector of the actual call must equal the frozen intent (step, instrument, timeframe, request, consumer, scope, binding id, window fence, fence, feature id/version, expected projection name); then the live fence.
  live(request_id)                                                                          immediately before the first durable write of the attempt.
  before_commit(request_id, outcome)                                                        the DECIDED outcome's delivered entry must equal the immutable published row on every identity field (INCLUDING step, bits and canonical transition ref) and the live fence is asked again; raised INSIDE the writer BEFORE `final_store.resolve` commits.
LINEARIZATION POINT (stated, not hidden): the durable final is the Gateway final store's put; the last route-owned check is `before_commit`, executed in the same call. Between that check and the store's put no cross-authority transaction exists; an arbitrary second writer is out of this model. A final already written is immutable."""
from ..errors import Refusal

_SEL = ("request_id", "consumer_id", "scope", "binding_id", "window_fence_id", "instrument_id", "timeframe_id", "fence")
_ENTRY_FIELDS = ("feature_id", "instrument_id", "timeframe_id", "materialization_version", "step_index", "event_time", "logical_encoding_version", "published_projection_name", "published_projection_bits",
                 "published_projection_hash", "fit_generation_ref", "data_vintage_mode", "available_asof", "visible_at", "source_or_causal_policy_ref", "canonical_transition_ref")

class SimIntent:
    __slots__ = ("_kind", "_step", "_pub", "_sel", "_live", "_log", "_hold")
    def __init__(self, kind, step, published, selectors, live, hold=None):
        if type(kind) is not str or kind not in ("FW", "ML") or type(step) is not int or type(step) is bool or step < 0: raise Refusal("intent", code="SIM_INTENT_MALFORMED_HELD")
        if type(selectors) is not dict or set(selectors) != set(_SEL) or not callable(live) or published is None: raise Refusal("intent", code="SIM_INTENT_MALFORMED_HELD")
        object.__setattr__(self, "_kind", kind); object.__setattr__(self, "_step", step); object.__setattr__(self, "_pub", published); object.__setattr__(self, "_sel", dict(selectors)); object.__setattr__(self, "_live", live); object.__setattr__(self, "_hold", hold); object.__setattr__(self, "_log", [])
    def __setattr__(self, n, v): raise AttributeError("SimIntent is frozen")
    @property
    def step(self): return self._step
    @property
    def kind(self): return self._kind
    @property
    def log(self): return tuple(self._log)
    def _same(self, a, b): return type(a) is type(b) and a == b
    def before_effect(self, request_id, identity, entry, instrument_id, timeframe_id, step_index, fence):
        self._log.append("before_effect")
        got = {"request_id": request_id, "consumer_id": getattr(identity, "consumer_id", None), "scope": getattr(identity, "scope", None), "binding_id": getattr(identity, "manifest_or_dataset_binding_id", None),
               "window_fence_id": getattr(identity, "window_fence_id", None), "instrument_id": instrument_id, "timeframe_id": timeframe_id, "fence": fence}
        if not self._same(step_index, self._step): raise Refusal(str(step_index), code="SIM_INTENT_REQUEST_DIFFERS_HELD:step_index")
        for f in _SEL:
            if not self._same(got[f], self._sel[f]): raise Refusal(f, code="SIM_INTENT_REQUEST_DIFFERS_HELD:" + f)
        if not self._same(getattr(entry, "feature_id", None), self._pub.feature_id): raise Refusal("feature_id", code="SIM_INTENT_REQUEST_DIFFERS_HELD:feature_id")
        if not self._same(getattr(entry, "expected_projection", None), self._pub.published_projection_name): raise Refusal("expected_projection", code="SIM_INTENT_REQUEST_DIFFERS_HELD:expected_projection")
        self._live()
    def live(self, request_id):
        self._log.append("live"); self._live()
    def before_commit(self, request_id, outcome):
        self._log.append("before_commit")
        e = getattr(outcome, "entry", None)
        if e is not None:
            for f in _ENTRY_FIELDS:
                if hasattr(e, f) and not self._same(getattr(e, f), getattr(self._pub, f, None)): raise Refusal(f, code="SIM_INTENT_OUTCOME_DIFFERS_HELD:" + f)
            if not hasattr(e, "canonical_transition_ref") or not hasattr(e, "step_index"): raise Refusal("entry", code="SIM_INTENT_OUTCOME_DIFFERS_HELD:shape")
        self._live()

    def commit_gate(self):
        """R86 CONDITIONAL EFFECT: a context manager the owning final store enters IMMEDIATELY around its durable identity put. It takes the SIM coordinator (the same lock every authority mutation takes), repeats the full live fence INSIDE it, and holds the coordinator until the put returns, so revocation and commit are totally ordered: revocation first -> the live fence refuses and nothing is written; commit first -> the revocation waits and lands after the durable final. Without a coordinator the gate refuses (fail closed)."""
        import contextlib
        if self._hold is None: raise Refusal("intent", code="SIM_INTENT_NO_COORDINATOR_HELD")
        @contextlib.contextmanager
        def gate():
            with self._hold():
                self._log.append("commit_gate"); self._live(); yield
        return gate()
