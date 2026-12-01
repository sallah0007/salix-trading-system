"""R56 BATCH 46 (MLCore p276-p281 HOLDOUT GOVERNANCE, current text): the holdout state UNTOUCHED -> EXPOSED -> CONSUMED (p278) as an append-only, fail-closed ledger. Source-present duties implemented, nothing more: exposure is informational (p279: any information capable of influencing design counts; the KIND is an opaque caller label, no enumeration is chosen); a holdout or shadow segment that influences redesign is permanently exploratory for the REDESIGNED generation (p280); fresh confirmatory evidence needs a NEW untouched generation (a new holdout id), never the same one (p280); repeated redesign after exposure consumes the generation (p276: the AUTOMATIC trigger/threshold is NOT chosen here, so CONSUMED is reached only by an explicit `consume` of an EXPOSED holdout); cross-program exposure recording (p281) is NOT modelled and is HELD.
CANDIDATE / UNADMITTED: in-memory, no durable carrier, no principal grants, no wiring into any claim or generation registry (a consumer of `confirmatory_blockers` is a separate step); the real holdout instances and the research-program owner stay HELD. A clean result is not a certificate that the holdout is untouched in the world, only that this ledger recorded no exposure."""
import threading
from ..errors import Refusal
UNTOUCHED, EXPOSED, CONSUMED = "UNTOUCHED", "EXPOSED", "CONSUMED"
def _s(x): return isinstance(x, str) and bool(x.strip())
class HoldoutLedger:
    def __init__(self): self._lock = threading.Lock(); self._state = {}; self._log = []; self._exploratory = {}
    def register(self, holdout_id):
        if not _s(holdout_id): raise Refusal("holdout_id", code="HOLDOUT_ID_INVALID")
        with self._lock:
            if holdout_id in self._state: raise Refusal(holdout_id, code="HOLDOUT_ALREADY_REGISTERED")
            self._state[holdout_id] = UNTOUCHED; self._exploratory[holdout_id] = set(); self._log.append(("REGISTERED", holdout_id)); return UNTOUCHED
    def state(self, holdout_id):
        with self._lock: return self._state.get(holdout_id)
    def record_exposure(self, holdout_id, kind, evidence_ref):
        if not (_s(kind) and _s(evidence_ref)): raise Refusal("exposure", code="HOLDOUT_EXPOSURE_INPUT_INVALID")
        with self._lock:
            st = self._state.get(holdout_id)
            if st is None: raise Refusal(holdout_id, code="HOLDOUT_UNKNOWN")
            if st == CONSUMED: raise Refusal(holdout_id, code="HOLDOUT_CONSUMED")
            self._state[holdout_id] = EXPOSED; self._log.append(("EXPOSED", holdout_id, kind, evidence_ref)); return EXPOSED
    def record_redesign_influence(self, holdout_id, redesigned_generation_id, evidence_ref):
        """p280: the holdout influenced the design of `redesigned_generation_id`: it is permanently exploratory for THAT generation. Requires a recorded exposure (influence without exposure is not a recorded fact)."""
        if not (_s(redesigned_generation_id) and _s(evidence_ref)): raise Refusal("redesign", code="HOLDOUT_REDESIGN_INPUT_INVALID")
        with self._lock:
            st = self._state.get(holdout_id)
            if st is None: raise Refusal(holdout_id, code="HOLDOUT_UNKNOWN")
            if st == UNTOUCHED: raise Refusal(holdout_id, code="HOLDOUT_REDESIGN_WITHOUT_RECORDED_EXPOSURE")
            self._exploratory[holdout_id].add(redesigned_generation_id); self._log.append(("REDESIGN_INFLUENCE", holdout_id, redesigned_generation_id, evidence_ref)); return True
    def consume(self, holdout_id, evidence_ref):
        if not _s(evidence_ref): raise Refusal("evidence_ref", code="HOLDOUT_CONSUME_INPUT_INVALID")
        with self._lock:
            st = self._state.get(holdout_id)
            if st is None: raise Refusal(holdout_id, code="HOLDOUT_UNKNOWN")
            if st != EXPOSED: raise Refusal(holdout_id, code="HOLDOUT_CONSUME_REQUIRES_EXPOSED")
            self._state[holdout_id] = CONSUMED; self._log.append(("CONSUMED", holdout_id, evidence_ref)); return CONSUMED
    def confirmatory_blockers(self, holdout_id, generation_id):
        with self._lock:
            st = self._state.get(holdout_id)
            if st is None: return ["HOLDOUT_UNKNOWN"]
            out = []
            if st == CONSUMED: out.append("HOLDOUT_CONSUMED")
            if generation_id in self._exploratory[holdout_id]: out.append("GENERATION_EXPLORATORY_FOR_THIS_HOLDOUT")
            return out
    def log(self):
        with self._lock: return tuple(self._log)
