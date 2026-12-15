"""R91 item G (opt-in SIM; NOT a production change; not imported by any default path). CHARACTERISATION: `IncrementalEvaluator.push` appends each node's value for the NEW row before it can refuse; when a later node refuses (e.g. DOMAIN_DIV_ZERO) `n` is not advanced but the per-node histories already hold the failed row, so every LATER push on the SAME instance reads the failed row's values and is refused too (reproduced: push 9/3 ok, 1/0 refused, 8/2 refused; a fresh instance returns 4.0). REACHABILITY: the only non-test callers (`stored_values.persist_stored_values`, `StatefulMaterializer.materialize`) construct a fresh evaluator per call and discard it on a refusal, so the reuse is NOT reachable in the shipped paths; this is therefore reported as a LATENT property of a reusable instance, not a production defect. SAFE RETRY inside the SIM: `RetrySafeIncremental` keeps the ACCEPTED rows and, on any exception, rebuilds the inner evaluator from them before re-raising, so a refused row leaves no trace."""
from ..tracker.materialization.stateful_materializer import IncrementalEvaluator
class RetrySafeIncremental:
    def __init__(self, manifest): self._m = manifest; self._rows = []; self._inner = IncrementalEvaluator(manifest)
    def push(self, row):
        try: v = self._inner.push(row)
        except BaseException:
            self._inner = IncrementalEvaluator(self._m)
            for r in self._rows: self._inner.push(r)      # replay ACCEPTED rows only (they were accepted once; they are accepted again)
            raise
        self._rows.append(dict(row)); return v
