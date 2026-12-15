"""R91 item G / R93 P3+P5 (opt-in SIM; NOT a production change; not imported by any default path). CHARACTERISATION: `IncrementalEvaluator.push` appends each node's value for the NEW row before it can refuse; when a later node refuses (e.g. DOMAIN_DIV_ZERO) `n` is not advanced but earlier history lists were appended, so the same instance is poisoned for the next row. The SHIPPED callers (`persist_stored_values`, `StatefulMaterializer.materialize`) build a FRESH evaluator per call and are not affected; this wrapper is the SIM's retry-safe use.
R93: the wrapper used to keep the CALLER'S manifest by reference and rebuild from it on every refusal, so a caller who edited the manifest (a changed `m.data` or one nested node op) between pushes changed the program replayed over the accepted rows (reproduced on R92: lag(div(a,b),1) answered 27,16 instead of 3,4 after a `mul` manifest was swapped in and the original contents restored). The validated program is now FROZEN at entry (a private deep copy, re-validated through `Manifest.from_dict`, bound to the caller's manifest hash), accepted rows are frozen copies, the evaluator is rebuilt ONLY from those, and a failed recovery leaves NO partial state: the instance holds a typed hold until a complete rebuild succeeds."""
import copy, hashlib, json, threading
from ..errors import Refusal
from ..composer.expression.manifest import Manifest
from ..tracker.materialization.stateful_materializer import IncrementalEvaluator


def _digest(data): return hashlib.sha256(json.dumps(data, sort_keys=True, default=repr).encode("utf-8")).hexdigest()      # a canonical digest of the program data (a SIM check value; NOT the governed manifest hash)


class RetrySafeIncremental:
    def __init__(self, manifest):
        if not isinstance(manifest, Manifest): raise Refusal("manifest", code="SIM_INCREMENTAL_MANIFEST_MALFORMED_HELD")
        self._m = Manifest.from_dict(copy.deepcopy(manifest.data))      # frozen validated program: never the caller's object
        self._hash = _digest(self._m.data); self._rows = []; self._lock = threading.RLock(); self._inner = IncrementalEvaluator(self._m)
    def program_hash(self): return self._hash
    def _rebuild(self):
        """a COMPLETE replay of the frozen accepted rows into a fresh evaluator, or nothing: the instance is never left half-rebuilt"""
        fresh = IncrementalEvaluator(Manifest.from_dict(copy.deepcopy(self._m.data)))
        for r in self._rows: fresh.push(copy.deepcopy(r))
        return fresh
    def push(self, row):
        with self._lock:
            if self._inner is None:      # an earlier recovery did not complete: finish it BEFORE accepting anything
                try: self._inner = self._rebuild()
                except Refusal as e: raise Refusal("recovery", code="SIM_INCREMENTAL_RECOVERY_FAILED_HELD") from e
            frozen = copy.deepcopy(row)
            try: v = self._inner.push(copy.deepcopy(frozen))
            except BaseException:
                self._inner = None      # the poisoned evaluator is dropped FIRST; a replacement is installed only when fully rebuilt
                try: self._inner = self._rebuild()
                except BaseException: self._inner = None      # still unrebuilt: the next push retries the whole rebuild, no partial state is ever served
                raise
            self._rows.append(frozen); return v
