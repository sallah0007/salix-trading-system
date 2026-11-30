"""R56: generic REVOCATION-CURRENTNESS read boundary (Blueprint p818-819, CURRENT; Coder read, generic; unqualified).
Source rule engineered here (cited by ID/range, never copied): read availability never creates authority; a read-serving path must prove a REVOCATION_WATERMARK/currentness observation within a governed
bounded age for the consumer/use; a currentness-REQUIRED use that is stale fails closed; only an EXPLICITLY governed use may receive STALE, never silently current/HEALTHY.
Producer -> observation/basis -> consumer gate -> read effect:
  * `RevocationCurrentnessGate.observe(consumer, use, ...)` reads the OWNING ledgers (`DatasetRegistry.ledger()`, `GenerationRegistry.ledger()`), re-reads them (readback agreement), stamps a SUPPLIED clock value and issues
    an observation that this gate remembers (identity by issuance: a forged / foreign-gate / other-ledger observation is not in `_issued`);
  * `check(observation, consumer, use, ...)` (called by `MLConsumerPath.consume` when a gate is supplied) re-reads the CURRENT heads, compares with the observation basis, applies the SUPPLIED policy, and returns blockers/held.
NOT invented: the age threshold, the use classes, the clock, the watermark wire format/hash. `CurrentnessPolicy` is SUPPLIED (max_age, required_uses, stale_allowed_uses); no default; an unclassified use is a blocker on a route that
supplied the gate. A route that supplied NO gate is only NAMED held (never a global denial of unrelated BASE). A pass here is never a gate/acceptance clearance."""
from dataclasses import dataclass
from ..errors import Refusal
def _s(x): return isinstance(x, str) and bool(x)
def _i(x): return type(x) is int and x >= 0
REQUIRED_USE, STALE_ALLOWED_USE = "CURRENTNESS_REQUIRED", "STALE_ALLOWED_EXPLICIT"
@dataclass(frozen=True)
class CurrentnessPolicy:
    max_age: int; required_uses: frozenset; stale_allowed_uses: frozenset; source_ref: str
    def __post_init__(self):
        if not (_i(self.max_age) and isinstance(self.required_uses, frozenset) and isinstance(self.stale_allowed_uses, frozenset) and _s(self.source_ref)
                and all(_s(u) for u in self.required_uses | self.stale_allowed_uses) and not (self.required_uses & self.stale_allowed_uses) and (self.required_uses | self.stale_allowed_uses)):
            raise Refusal("policy", code="REVOCATION_CURRENTNESS_POLICY_MALFORMED")
    def classify(self, use): return REQUIRED_USE if use in self.required_uses else STALE_ALLOWED_USE if use in self.stale_allowed_uses else None
@dataclass(frozen=True)
class RevocationObservation:
    observation_id: str; consumer: str; use: str; observed_ts: int; dataset_basis: tuple; generation_basis: tuple; dataset_id: str; generation_id: str
class RevocationCurrentnessGate:
    def __init__(self, *, datasets, generations, clock, policy=None):
        if datasets is None or generations is None or not callable(clock): raise Refusal("ports", code="REVOCATION_CURRENTNESS_PORT_MISSING")
        if policy is not None and not isinstance(policy, CurrentnessPolicy): raise Refusal("policy", code="REVOCATION_CURRENTNESS_POLICY_MALFORMED")
        self._d, self._g, self._clock, self._policy, self._issued, self._n = datasets, generations, clock, policy, {}, 0
    def bound_to(self, datasets, generations): return self._d is datasets and self._g is generations
    def _now(self):
        t = self._clock()
        if not _i(t): raise Refusal("clock", code="REVOCATION_CURRENTNESS_CLOCK_INVALID")
        return t
    def _heads(self): return tuple(self._d.ledger()), tuple(self._g.ledger())
    def observe(self, consumer, use, dataset_id, generation_id):
        if not (_s(consumer) and _s(use) and (_s(dataset_id) or dataset_id is None) and (_s(generation_id) or generation_id is None) and (dataset_id is not None or generation_id is not None)): raise Refusal("observe", code="REVOCATION_OBSERVATION_REQUEST_MALFORMED")
        a = self._heads(); b = self._heads()
        if a != b: raise Refusal("ledger", code="REVOCATION_LEDGER_READBACK_DISAGREES")      # independent readback of the owning heads; a moving head is never stamped
        self._n += 1; ts = self._now()
        o = RevocationObservation("REVOBS-%d" % self._n, consumer, use, ts, a[0], a[1], dataset_id, generation_id); self._issued[o.observation_id] = o; return o
    def check(self, observation, consumer, use, dataset_id, generation_id):
        """(blockers, held). Required route semantics: policy / classification / observation missing => blocker (fail closed)."""
        p = self._policy
        if p is None: return ("REVOCATION_CURRENTNESS_POLICY_NOT_SUPPLIED_HELD",), ()
        cls = p.classify(use)
        if cls is None: return ("REVOCATION_CURRENTNESS_USE_UNCLASSIFIED_HELD",), ()
        stale = []
        if observation is None:
            if cls == REQUIRED_USE: return ("REVOCATION_OBSERVATION_MISSING",), ()
            return (), ("REVOCATION_CURRENTNESS_STALE_NO_OBSERVATION_ALLOWED_BY_POLICY:" + use,)
        if self._issued.get(getattr(observation, "observation_id", None)) is not observation: return ("REVOCATION_OBSERVATION_NOT_ISSUED_FROM_THESE_LEDGERS",), ()
        if observation.consumer != consumer or observation.use != use: return ("REVOCATION_OBSERVATION_FOREIGN_CONSUMER_OR_USE",), ()
        if observation.dataset_id != dataset_id or observation.generation_id != generation_id: return ("REVOCATION_OBSERVATION_FOREIGN_SUBJECT",), ()
        now = self._now()
        if now < observation.observed_ts: return ("REVOCATION_CLOCK_BEFORE_OBSERVATION",), ()
        if now - observation.observed_ts > p.max_age: stale.append("AGE")
        d, g = self._heads()
        if d != observation.dataset_basis or g != observation.generation_basis: stale.append("LEDGER_ADVANCED")
        if not stale: return (), ()
        if cls == REQUIRED_USE: return tuple("REVOCATION_CURRENTNESS_STALE_" + x for x in stale), ()
        return (), ("REVOCATION_CURRENTNESS_STALE_ALLOWED_BY_POLICY:" + use + ":" + "+".join(stale),)
