"""R107 decision 3b (SIM; CODER_AUTHORED; `qualified` False): the STRICT status-return boundary around the EXISTING `pipeline.run` call, for the actual strict Composer/Tracker caller (`Composition.accept_and_publish` -> `self._p.run(pkg)`). `stage_a/tracker/pipeline.py` is NOT edited (pinned blob 48327c9c...); this object has the same `run(pkg)` interface and delegates every other attribute, so a strict Composition is built with `StrictReturn(pipeline, claims)` in place of the pipeline.
PRE-EFFECT (before `pipeline.run`, so nothing downstream happens on a refusal): the package names exact request/attempt/order strings; the pipeline is on the strict pin policy (`SIM_STRICT_PINS_V1`); the order is ACTIVE now (anchored, unrevoked, unexpired) with its association view; the request's claim row is absent (fresh) or BOUND to THIS order and request or CONSUMED by exactly this request's own acceptance. A RELEASED / ABANDONED / foreign / other-order claim, or a CONSUMED claim whose acceptance belongs to another attempt, is refused: a historical retry is no grant.
POST-RESULT (before the status is returned): the outcome is a real `Outcome` of the exact type; an accepted outcome must carry a CANONICAL_ACCEPTED record whose body names THIS attempt and the feature key, a claim that is now CONSUMED for that same feature with the very witness the acceptance cites, and an order that is STILL active at return (a revocation between the run and the return makes the status a hold, never a success); a non-accepted outcome must not have consumed the claim. Any divergence raises a typed `Refusal`; the durable effects the pipeline already wrote are NOT undone here (named limit: the boundary refuses the RETURN, it is not a transaction around the pipeline).
Limits (named): no appointed requester identity or order authority exists; the check reads the claims journal this process can see; an internal edit of `pipeline.py` would be needed for an atomic pre-claim check (isolated proposal in the R107 closeout)."""
from ..errors import Refusal
from .pipeline import Outcome
STRICT = "SIM_STRICT_PINS_V1"
def _s(x): return type(x) is str and bool(x)
class StrictReturn:
    def __init__(self, pipeline, claims, *, pin_policy=STRICT):
        if not (hasattr(pipeline, "run") and hasattr(claims, "claim") and hasattr(claims, "verified_order") and hasattr(claims, "consumed_record")): raise Refusal("ports", code="SIM_STRICT_RETURN_PORTS_INCOMPLETE_HELD")
        object.__setattr__(self, "_p", pipeline); object.__setattr__(self, "_c", claims); object.__setattr__(self, "_pol", pin_policy)
    def __getattr__(self, name): return getattr(self._p, name)
    def _hold(self, code, what=""): raise Refusal(what or code, code="SIM_STRICT_RETURN_" + code)
    def _pre(self, pkg):
        for f in ("request_id", "attempt_id", "order_id"):
            if not _s(getattr(pkg, f, None)): self._hold("PACKAGE_IDENTITY_MALFORMED_HELD", f)
        if getattr(self._p, "_order_pin_policy", None) != self._pol: self._hold("PIN_POLICY_NOT_STRICT_HELD")
        try: order = self._c.verified_order(pkg.order_id)
        except Exception as e: self._hold("ORDER_NOT_ACTIVE_HELD", str(getattr(e, "code", e)))
        cid = "CLAIM:" + pkg.request_id; c = self._c.claim(cid)
        if c is not None:
            if c.get("request_id") != pkg.request_id or c.get("order_id") != pkg.order_id: self._hold("CLAIM_FOR_ANOTHER_REQUEST_OR_ORDER_HELD", cid)
            if c.get("state") == "BOUND": pass
            elif c.get("state") == "CONSUMED":
                w = self._c.consumed_record(cid)
                if w is None: self._hold("CONSUMED_CLAIM_WITHOUT_WITNESS_HELD", cid)
            else: self._hold("HISTORICAL_CLAIM_IS_NO_GRANT_HELD", str(c.get("state")))
        return {"claim": c, "order_subject": getattr(order, "subject_key", None)}
    def _post(self, pkg, pre, out):
        if type(out) is not Outcome: self._hold("OUTCOME_NOT_AN_OUTCOME_HELD", type(out).__name__)
        cid = "CLAIM:" + pkg.request_id; c = self._c.claim(cid); acc = out.accepted
        if getattr(acc, "kind", None) == "CANONICAL_ACCEPTED":
            try: body = acc.body()
            except Exception: self._hold("ACCEPTED_RECORD_UNREADABLE_HELD")
            fk = getattr(getattr(out, "admission", None), "feature_key", None)
            if fk is None or body.get("attempt_id") != pkg.attempt_id or body.get("feature_key") != fk.key(): self._hold("ACCEPTANCE_NOT_FOR_THIS_ATTEMPT_OR_FEATURE_HELD")
            if c is None or c.get("state") != "CONSUMED" or c.get("order_id") != pkg.order_id or c.get("request_id") != pkg.request_id: self._hold("CLAIM_NOT_CONSUMED_FOR_THIS_REQUEST_HELD")
            w = self._c.consumed_record(cid)
            if w is None or w.body().get("identity_ref") != fk.key() or body.get("claim_witness") != "claims#%d:%s" % (w.seq, w.record_hash): self._hold("CLAIM_WITNESS_DIFFERS_FROM_ACCEPTANCE_HELD")
            try: self._c.verified_order(pkg.order_id)
            except Exception as e: self._hold("ORDER_NOT_ACTIVE_AT_RETURN_HELD", str(getattr(e, "code", e)))
        else:
            was = None if pre["claim"] is None else pre["claim"].get("state")
            if c is not None and c.get("state") == "CONSUMED" and was != "CONSUMED": self._hold("REFUSED_OUTCOME_CONSUMED_THE_CLAIM_HELD", cid)
    def run(self, pkg):
        pre = self._pre(pkg); out = self._p.run(pkg); self._post(pkg, pre, out); return out
