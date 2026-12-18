"""Connected Contract V0.38 delivery-failure objects (read from the operative V0.38 document; see docs/a07 evidence).

STATUS: field-level conformance objects + pure rules for NON_DELIVERY_RESOLUTION, EXPECTED_DEPENDENCY_KEY, structured
OMISSIONS, RESOLUTION_VISIBILITY_WATERMARK, final-resolution identity, settlement delay and forensic classification.
NOT built here, because no source gives bytes: FINAL_RESOLUTION_HASH / PACKAGE_HASH canonical encoding (open item D13).
This is NOT a connection to a real Gateway; the resolver in contracts.py remains a simulation."""
import copy, dataclasses
from dataclasses import dataclass
from typing import Dict, Optional, Tuple
from ..errors import Refusal
from ..schema.encoding import Ref
from . import contracts as C
from . import resolver_policy as _RP

NOT_READY, REJECTED, AFTER_CUTOFF = "NOT_READY_REQUIRED_DEPENDENCY", "REJECTED_FAIL_CLOSED", "REQUEST_AFTER_CUTOFF"
NON_DELIVERY_STATUSES = (NOT_READY, REJECTED, AFTER_CUTOFF)          # V0.38: "the smallest status set"; SUPERSEDED is not one
GENUINE_LATE, SETTLEMENT_BREACH, RESOLVER_FAULT = "GENUINE_LATE", "SETTLEMENT_BREACH", "RESOLVER_FAULT"

# PROPOSED mapping (the source says only: missing/ineligible REQUIRED => NOT_READY "unless a stronger fail-closed
# authority reason applies"). Unknown reasons map to REJECTED_FAIL_CLOSED (fail closed on the unread).
HEALTH_INFORMED_REASONS = ("HEALTH_UNACCEPTABLE", "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE", "HEALTH_NOT_RESOLVED_BEFORE_FENCE")      # Gateway reasons decided FROM a verified Health snapshot (contracts._compute); Health-unavailable reasons (malformed / not confirmed / unbound) are not in this set: no snapshot exists to carry
_NOT_READY_REASONS = {"REQUIRED_DEPENDENCY_ABSENT", "NOT_AVAILABLE_BEFORE_FENCE", "LATE_VISIBILITY"}
_CHAIN_PREFIX = "CHAIN_STATUS_NOT_CURRENT:"
_NOT_CURRENT_CHAIN_STATES = ("CATCHING_UP", "DEGRADED_NOT_CURRENT", "HALTED", "SUPERSEDED")      # Step 1 rev 1 decision 1: the exact known authoritative non-current chain states (tracker.chain_status); HALTED is terminal for that materialization, SUPERSEDED is a chain state, not a status
_REJECTED_REASONS = frozenset(("FENCE_MALFORMED", "CROSS_INSTRUMENT_DENIED", "STALE_WATERMARK", "MULTIPLE_CANDIDATES", "DATA_VINTAGE_MODE_MISMATCH", "STATUS_SOURCE_SIMULATION_NOT_ALLOWED", "STATUS_SOURCE_NOT_COMMITTED_PROJECTION", "STATUS_SOURCE_CLASS_UNKNOWN",
                               "STATUS_PROJECTION_UNAVAILABLE", "NO_STATUS_AUTHORITY_FACT", "HEALTH_SNAPSHOT_MALFORMED", "HEALTH_SNAPSHOT_NOT_CONFIRMED", "HEALTH_BINDING_UNBOUND", "HEALTH_BINDING_MISMATCH", "HEALTH_SNAPSHOT_SHAPE_ONLY_NOT_ACCEPTED",
                               "HEALTH_UNACCEPTABLE", "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE", "HEALTH_NOT_RESOLVED_BEFORE_FENCE", C.HEALTH_OUTAGE_REASON, C.HEALTH_IMPACT_REASON))      # every stronger authority failure the Gateway itself writes: REJECTED_FAIL_CLOSED (the three Health reasons: decision 2; the outage reason: decision 5)
def reason_is_known(reason) -> bool:
    """EXACT match against the reasons this Gateway writes (decision 1: unknown or malformed reasons and suffixes are never readiness, never delay and never certify evidence)."""
    if type(reason) is not str: return False
    if reason in _NOT_READY_REASONS or reason in _REJECTED_REASONS or reason == C.LATE_ADMISSION_REASON: return True
    return reason.startswith(_CHAIN_PREFIX) and reason[len(_CHAIN_PREFIX):] in _NOT_CURRENT_CHAIN_STATES
def status_for_reason(reason: str, rules_revision=None) -> str:
    """Status of a stored reason, DERIVED at completion (never stored). `rules_revision` is the stored revision of the decision: None = the ORIGINAL (pre-rev-1) interpretation, kept unchanged for historical reads (prefix match for chain states; no REQUEST_AFTER_CUTOFF);
    RULESET_REVISION = exact match only: unknown reasons and unknown chain-state suffixes are REJECTED_FAIL_CLOSED; the late-admission reason is REQUEST_AFTER_CUTOFF."""
    if not isinstance(reason, str) or not reason: return REJECTED                    # R56: a non-string/blank reason is the unread: fail closed, never an AttributeError/TypeError
    if rules_revision == C.RULESET_REVISION:
        if reason == C.LATE_ADMISSION_REASON: return AFTER_CUTOFF
        if reason in _NOT_READY_REASONS or (reason.startswith(_CHAIN_PREFIX) and reason[len(_CHAIN_PREFIX):] in _NOT_CURRENT_CHAIN_STATES): return NOT_READY
        return REJECTED
    if reason in _NOT_READY_REASONS or reason.startswith(_CHAIN_PREFIX):
        return NOT_READY
    return REJECTED

@dataclass(frozen=True)
class ExpectedDependencyKey:
    """FEATURE_VERSION + expected EVENT_TIME or STEP_INDEX + DATA_VINTAGE_MODE + scope where not inherited."""
    feature_version: str; time_kind: str; time_value: int; data_vintage_mode: str; scope: Optional[Ref] = None
    def __post_init__(self):
        if type(self.feature_version) is not str or type(self.time_kind) is not str or type(self.data_vintage_mode) is not str: raise Refusal("expected key text fields", code="EXPECTED_KEY_FIELD_NOT_EXACT_STR")      # R56 s36: exact str (forged __eq__ passed the vocabulary check)
        if not (is_nonneg(self.time_value) if self.time_kind == "STEP_INDEX" else is_ts(self.time_value)) and self.time_kind in ("EVENT_TIME", "STEP_INDEX"): raise Refusal("time_value", code="EXPECTED_KEY_TIME_VALUE_MALFORMED")
        if self.time_kind not in ("EVENT_TIME", "STEP_INDEX"):
            raise Refusal(self.time_kind, code="BAD_EXPECTED_KEY_TIME_KIND")
        if not self.feature_version or not self.data_vintage_mode:
            raise Refusal("incomplete key", code="EXPECTED_KEY_INCOMPLETE")

@dataclass(frozen=True)
class StructuredOmission:
    """Minimum fields V0.38 requires for authority-bearing non-delivery evidence; free text alone is insufficient."""
    feature_id: bytes; feature_version: str; reason_code: str; expected_key: ExpectedDependencyKey
    observed_state: Optional[str] = None; observed_available_asof: Optional[int] = None; dependency_ref: Optional[Ref] = None
    def __post_init__(self):
        if type(self.feature_id) is not bytes or type(self.feature_version) is not str or type(self.reason_code) is not str: raise Refusal("omission field types", code="OMISSION_FIELD_NOT_EXACT")      # R56 s36
        if self.observed_state is not None and type(self.observed_state) is not str: raise Refusal("observed_state", code="OMISSION_FIELD_NOT_EXACT")
        if self.observed_available_asof is not None and not is_ts(self.observed_available_asof): raise Refusal("observed_available_asof", code="OMISSION_FIELD_NOT_EXACT")
        if not self.feature_id or not self.feature_version or not self.reason_code:
            raise Refusal("omission needs feature id/version/reason", code="OMISSION_NOT_STRUCTURED")
        if type(self.expected_key) is not ExpectedDependencyKey:
            raise Refusal("EXPECTED_DEPENDENCY_KEY required", code="OMISSION_NO_EXPECTED_KEY")
        if self.expected_key.feature_version != self.feature_version:
            raise Refusal("key/feature version mismatch", code="OMISSION_KEY_MISMATCH")

from ..timestamps import is_ts, is_nonneg

@dataclass(frozen=True)
class VisibilityWatermark:
    """Tracker status-log position + resolver-observed time. Resolver observation only; never widens the causal set."""
    status_log_position: int; observed_time: int; status_log_ref: Optional[object] = None      # source: "Tracker status-log position/reference"; the reference is None where the projection exposes none
    def __post_init__(self):
        if self.status_log_ref is not None and type(self.status_log_ref) not in (str, bytes): raise Refusal("status_log_ref", code="VISIBILITY_WATERMARK_MALFORMED")
        if not (is_nonneg(self.status_log_position) and is_ts(self.observed_time)): raise Refusal("watermark", code="VISIBILITY_WATERMARK_MALFORMED")      # R56: a NaN/float/bool/negative position made every later `>` comparison False (silently RESOLVER_FAULT)

@dataclass(frozen=True)
class FinalResolutionIdentity:
    consumer_id: str; manifest_or_dataset_binding_id: Optional[str]; scope: str; window_fence_id: str
    def __post_init__(self):
        # Root273 sweep: the identity IS the one-outcome key of the final store. Exact types only: a str subclass with a forged __eq__/__hash__ made a second window collapse onto the first window's final outcome (reproduced), and a non-str field was accepted.
        for n in ("consumer_id", "scope", "window_fence_id"):
            if type(getattr(self, n)) is not str: raise Refusal(n, code="FINAL_RESOLUTION_IDENTITY_FIELD_NOT_EXACT_STR")
        if self.manifest_or_dataset_binding_id is not None and type(self.manifest_or_dataset_binding_id) is not str: raise Refusal("manifest_or_dataset_binding_id", code="FINAL_RESOLUTION_IDENTITY_FIELD_NOT_EXACT_STR")

@dataclass(frozen=True)
class NonDeliveryResolutionV038:
    request_id: str; identity: FinalResolutionIdentity; status: str; target_consumer: str; eligibility_as_of_t: int
    causal_policy_id: str; resolver_policy_id: str; temporal_contract_id: str; watermark: VisibilityWatermark
    omissions: Tuple[StructuredOmission, ...]; reason_codes: Tuple[str, ...]; created_ts: int
    issuer: str = "TRACKER_CONSUMER_GATEWAY"
    bound_health_resolution_ref: Optional[Ref] = None; bound_health_resolved_at: Optional[int] = None
    unbound_inputs: Tuple[str, ...] = ()      # names of values supplied by the CALLER that the Gateway did not hold (never bound to a governed source); empty only for a record built entirely from held facts
    resolver_policy_ref: Optional[Ref] = None      # Step 1: the EXACT governed reference of the adopted resolver policy the decision was made under (stored on the compact outcome at finalization)
    authoritative: bool = False      # True ONLY for a completion whose every value is held or verified from an admitted entry (no unbound input) over a compact outcome with a recorded creation time and recorded policy; a synthetic projection is False
    verification: Tuple[Tuple[str, str], ...] = ()      # how each recorded reference verified at completion: (reference type, CURRENT | HISTORICAL_SUPERSEDED)
    causal_policy_ref: Optional[Ref] = None; temporal_contract_ref: Optional[Ref] = None      # the Refs the Gateway held behind SOURCE/VINTAGE/CAUSAL_POLICY_ID and TEMPORAL_CONTRACT_ID (evidence; the ID strings are supplied and unverifiable against them: no source defines the mapping)
    def __post_init__(self):
        for n in ("request_id", "status", "target_consumer", "causal_policy_id", "resolver_policy_id", "temporal_contract_id", "issuer"):      # R56 s36 (Contract V0.38 NON_DELIVERY_RESOLUTION field list): exact non-empty str
            v = getattr(self, n)
            if type(v) is not str or not v: raise Refusal(n, code="NON_DELIVERY_FIELD_NOT_EXACT_STR")
        if type(self.identity) is not FinalResolutionIdentity: raise Refusal("identity", code="NON_DELIVERY_IDENTITY_NOT_EXACT")
        if type(self.watermark) is not VisibilityWatermark: raise Refusal("RESOLUTION_VISIBILITY_WATERMARK", code="NON_DELIVERY_WATERMARK_REQUIRED")      # "REQUIRED for decision-window resolutions"
        if not (is_ts(self.created_ts) and is_ts(self.eligibility_as_of_t)): raise Refusal("timestamps", code="NON_DELIVERY_TIMESTAMP_MALFORMED")
        if type(self.omissions) is not tuple or any(type(o) is not StructuredOmission for o in self.omissions): raise Refusal("omissions", code="NON_DELIVERY_OMISSIONS_NOT_STRUCTURED")      # "Free-form omission text alone is insufficient"
        if type(self.reason_codes) is not tuple or not self.reason_codes or any(type(c) is not str or not c for c in self.reason_codes): raise Refusal("reason_codes", code="NON_DELIVERY_REASON_CODES_MALFORMED")
        if self.bound_health_resolved_at is not None and not is_ts(self.bound_health_resolved_at): raise Refusal("bound_health_resolved_at", code="NON_DELIVERY_TIMESTAMP_MALFORMED")
        if type(self.unbound_inputs) is not tuple or any(type(n) is not str or not n for n in self.unbound_inputs): raise Refusal("unbound_inputs", code="NON_DELIVERY_UNBOUND_INPUTS_MALFORMED")
        for _n in ("causal_policy_ref", "temporal_contract_ref"):
            if getattr(self, _n) is not None and type(getattr(self, _n)) is not Ref: raise Refusal(_n, code="NON_DELIVERY_POLICY_REF_MALFORMED")
        if type(self.authoritative) is not bool or (self.resolver_policy_ref is not None and type(self.resolver_policy_ref) is not Ref): raise Refusal("authoritative", code="NON_DELIVERY_AUTHORITATIVE_MALFORMED")
        if type(self.verification) is not tuple or any(type(v) is not tuple or len(v) != 2 or type(v[0]) is not str or type(v[1]) is not str for v in self.verification): raise Refusal("verification", code="NON_DELIVERY_AUTHORITATIVE_MALFORMED")
        if self.authoritative and (self.unbound_inputs or self.resolver_policy_ref is None or not self.verification): raise Refusal("authoritative completion", code="AUTHORITATIVE_COMPLETION_HAS_UNBOUND_INPUTS")      # fail closed: a record that claims authority carries none of the caller's unbound values
        if self.bound_health_resolution_ref is not None and type(self.bound_health_resolution_ref) is not Ref: raise Refusal("bound_health_resolution_ref", code="NON_DELIVERY_HEALTH_EVIDENCE_MALFORMED")
        if any(c in HEALTH_INFORMED_REASONS for c in tuple(self.reason_codes) + tuple(o.reason_code for o in self.omissions)) and (self.bound_health_resolution_ref is None or self.bound_health_resolved_at is None):
            raise Refusal("health-informed non-delivery without Health ref/time", code="NON_DELIVERY_HEALTH_EVIDENCE_REQUIRED")      # source: "BOUND_HEALTH_RESOLUTION_REF and BOUND_HEALTH_RESOLVED_AT where Health resolution is part of the failure decision"
        if self.status not in NON_DELIVERY_STATUSES:
            raise Refusal(self.status, code="BAD_NON_DELIVERY_STATUS")
        if self.issuer != "TRACKER_CONSUMER_GATEWAY":
            raise Refusal(self.issuer, code="BAD_ISSUER")
        if self.status == NOT_READY and not self.omissions:
            raise Refusal("NOT_READY needs structured OMISSIONS", code="NOT_READY_WITHOUT_OMISSIONS")
        if (self.bound_health_resolution_ref is None) != (self.bound_health_resolved_at is None):
            raise Refusal("health ref/time travel together", code="HEALTH_PAIR")

def check_settlement(fence: int, settlement_delay: int, certified_max_visibility_lag: Optional[int], resolution_time: int) -> int:
    """Final resolution occurs at fence + SETTLEMENT_DELAY; delay must cover the certified max lag; unknown => fail closed.
    Returns the resolver observation time. Eligibility is still AVAILABLE_ASOF < fence only (the delay never widens it)."""
    if certified_max_visibility_lag is None:
        raise Refusal("certified visibility bound unavailable", code="SETTLEMENT_BOUND_UNAVAILABLE")
    if not (is_ts(fence) and is_ts(resolution_time) and is_nonneg(settlement_delay) and is_nonneg(certified_max_visibility_lag)): raise Refusal("settlement inputs", code="SETTLEMENT_INPUT_MALFORMED")      # R56: NaN/bool/float/negative/str passed or crashed the comparisons (NaN compared False => no refusal)
    if settlement_delay < certified_max_visibility_lag:
        raise Refusal("SETTLEMENT_DELAY below certified lag", code="SETTLEMENT_DELAY_TOO_SMALL")
    if not is_ts(fence + settlement_delay): raise Refusal("due time", code="SETTLEMENT_DUE_TIME_OUT_OF_RANGE")      # the due time is itself a TIMESTAMP_UTC: beyond INT64 it is not representable
    if resolution_time < fence + settlement_delay:
        raise Refusal("resolution before settlement point", code="RESOLUTION_BEFORE_SETTLEMENT")
    return fence + settlement_delay

def classify_late(available_asof: int, fence: int, publish_log_position: int, watermark: VisibilityWatermark,
                  omitted_by_resolver: bool = True) -> str:
    """V0.38 FORENSIC CLASSIFICATION."""
    if not (isinstance(watermark, VisibilityWatermark) and is_ts(available_asof) and is_ts(fence) and is_nonneg(publish_log_position)) or type(omitted_by_resolver) is not bool: raise Refusal("late classification inputs", code="LATE_CLASSIFICATION_INPUT_MALFORMED")      # R56: typed before any comparison
    if available_asof >= fence:
        return GENUINE_LATE
    if publish_log_position > watermark.status_log_position:
        return SETTLEMENT_BREACH
    if omitted_by_resolver:
        return RESOLVER_FAULT
    raise Refusal("pre-fence, visible at watermark, not omitted: not a late dependency", code="NOT_LATE")

from .exact_content import same as _same_content
class FinalResolutionStore:
    """Exactly one final outcome per resolution identity; REQUEST_ID maps many-to-one; retries reuse, never re-evaluate.

    BOUNDED CONTRACT (until a qualified provider supplies atomicity, D10): single PROCESS only. Within one process the
    check/evaluate/store sequence is serialised by one lock, a re-entrant call for an identity already being evaluated is refused
    (it would otherwise recurse or double-evaluate), the request id is RESERVED for the identity before evaluation (nested or concurrent calls with the same request id and another identity are refused; a failed call releases only a reservation it created), an evaluator that raises stores nothing (the identity stays unresolved and a
    later call may evaluate again), and an evaluator that returns None is refused (None cannot be told apart from 'no outcome').
    Nothing here protects against two processes or a restart: the map is in memory. That is an unresolved provider decision."""
    def __init__(self, time_port=None):
        import threading
        from ..coordination import attempt_time as _AT
        if time_port is not None: _AT.port_ok(time_port)          # the governed Tracker UTC time port (SUPPLIED; a `clocks.Clock` identity clock is refused). None = no admitted clock: compact refusals are finalized with an UNRECORDED creation time
        self._time = time_port
        self._lock = threading.RLock()
        self._by_identity: Dict[FinalResolutionIdentity, object] = {}
        self._req_ids: Dict[tuple, FinalResolutionIdentity] = {}      # key = (consumer_id, request_id): H1 REQUEST_ID is consumer-local
        self._inflight = set()
        self._facts: Dict[FinalResolutionIdentity, object] = {}
        self._adm: Dict[FinalResolutionIdentity, int] = {}      # Step 1 rev 1: governed time of FIRST admission per window identity (first writer wins)
        self._adm_basis: Dict[FinalResolutionIdentity, tuple] = {}      # BATCH 103: the ORIGINAL governed basis stored WITH the first admission: (fence, settlement delay, certified visibility lag, rule revision). A later reader never substitutes its own configuration
        self._adm_fence: Dict[FinalResolutionIdentity, int] = {}      # BATCH 104: the window fence the FIRST receipt was recorded for (a receipt without a basis still has a fence); a later caller's fence never replaces it
        self._unreceipted = set()      # BATCH 104: identities for which a FIRST attempt was seen but its receipt time could not be read (no certified clock): a later reading is then NOT proof that the arrival was the first
        self._pins: Dict[FinalResolutionIdentity, object] = {}      # R35: evaluation parameters pinned to an identity by the caller (opaque, JSON-friendly); first writer wins
        self.evaluations = 0
    def resolve(self, request_id: str, identity: FinalResolutionIdentity, evaluate, replay_check=None, commit_gate=None):
        if type(request_id) is not str or type(identity) is not FinalResolutionIdentity: raise Refusal("resolve inputs", code="FINAL_RESOLUTION_INPUT_NOT_EXACT")          # Root273 sweep: exact request id and identity types before any lookup/reservation
        with self._lock:
            if replay_check is not None and identity in self._by_identity: replay_check(self.pin_of(identity))      # R59: the caller's own pinned parameters are compared to the STORED pin INSIDE the serialized replay, BEFORE the request id is attached, the stored outcome is returned or any registry effect follows (a check made earlier, outside this lock, can be overtaken by a genuine commit)
            rk = (identity.consumer_id, request_id)
            bound = self._req_ids.get(rk)               # includes reservations held by in-flight evaluations
            if bound is not None and bound != identity:
                raise Refusal(request_id, code="REQUEST_ID_REBOUND_TO_OTHER_IDENTITY")
            if identity in self._by_identity:
                self._req_ids.setdefault(rk, identity)
                return copy.deepcopy(self._by_identity[identity])          # never fish for a different result; a detached copy, so a caller mutation cannot rewrite the final outcome
            if identity in self._inflight:
                raise Refusal(identity, code="REENTRANT_RESOLUTION")
            reserved_here = bound is None
            self._req_ids[rk] = identity            # reserve BEFORE evaluating: nested calls cannot rebind it
            self._inflight.add(identity)
            try:
                self.evaluations += 1
                out = evaluate()
                if out is None:
                    raise Refusal(identity, code="EVALUATOR_RETURNED_NO_OUTCOME")
                out = self._stamp_creation(out)                       # Option A: ONE reading of the governed time port for THIS finalization attempt (a retry of a committed outcome never gets here)
                if commit_gate is not None:      # R86: the opt-in conditional effect (in-memory store): the commit is entered under the supplied coordinator gate, which re-checks live validity inside it
                    with commit_gate(): self._by_identity[identity] = copy.deepcopy(out)
                else: self._by_identity[identity] = copy.deepcopy(out)      # R35: the evaluator's object is NOT aliased into the immutable final store
                return copy.deepcopy(self._by_identity[identity])
            except BaseException:
                if reserved_here:
                    self._req_ids.pop(rk, None)     # failure policy: a failed call leaves no binding it created
                raise
            finally:
                self._inflight.discard(identity)
    def _read_time(self):
        """ONE reading of the governed Tracker time port for the admission route. No port = no certified time: the operation is HELD (never defaulted, never taken from a caller or a fence)."""
        if self._time is None: raise Refusal("time port", code="ADMISSION_TIME_NOT_CERTIFIED_HELD")
        from ..coordination import attempt_time as _AT
        try: return _AT.mint_fresh(self._time, set())
        except Refusal: raise
        except Exception as e: raise Refusal("admission clock", code="ADMISSION_CLOCK_UNAVAILABLE") from e
    @staticmethod
    def check_basis(basis):
        """A stored/offered admission basis is exactly (fence, S, certified lag, rule revision): int64-valid times, non-negative S and lag, a non-empty revision string. Anything else is not a basis."""
        from ..timestamps import is_ts, is_nonneg
        ok = type(basis) is tuple and len(basis) == 4 and is_ts(basis[0]) and is_nonneg(basis[1]) and is_nonneg(basis[2]) and type(basis[3]) is str and bool(basis[3])
        if not ok: raise Refusal("admission basis", code="ADMISSION_BASIS_MALFORMED")
        return basis
    def admission_basis_of(self, identity):
        """The basis recorded with this identity's FIRST admission, or None (no admission, or an admission recorded before bases were stored)."""
        with self._lock: return self._adm_basis.get(identity)
    def admit(self, identity: FinalResolutionIdentity, basis=None, fence=None):
        """Governed FIRST admission of a window identity: returns (admitted_at, now). `admitted_at` is the governed time port's reading at the FIRST admission of this identity and is returned unchanged to every later attempt (duplicate, concurrent, after restart in the durable subclass); `now` is this attempt's own fresh reading."""
        if type(identity) is not FinalResolutionIdentity: raise Refusal("admit input", code="FINAL_RESOLUTION_INPUT_NOT_EXACT")
        with self._lock:
            if basis is not None: self.check_basis(basis)
            try: now = self._read_time()
            except BaseException:
                self.note_unreceipted(identity); raise      # BATCH 104: an attempt whose receipt time cannot be read is remembered; it is never converted into a time later
            at = self._adm.get(identity)
            if at is None:
                at = self._adm[identity] = now
                if fence is not None: self._adm_fence[identity] = fence
                if basis is not None: self._adm_basis[identity] = basis      # stored with the FIRST admission only; a later call's basis is ignored (first writer wins)
            return at, now
    def admission_fence_of(self, identity):
        """The fence recorded with this identity's FIRST receipt, or None (earlier layout / not recorded)."""
        with self._lock: return self._adm_fence.get(identity)
    def note_unreceipted(self, identity):
        """BATCH 104: remember that a first attempt for this identity was seen while no receipt time could be read (only while the identity has no admission)."""
        with self._lock:
            if identity not in self._adm: self._unreceipted.add(identity)
    def was_unreceipted(self, identity):
        with self._lock: return identity in self._unreceipted
    def earliest_retired_reading(self, identity):
        """In-memory store: no separate attempts exist (a lost attempt is a lost process); None."""
        return None
    def complete_basis(self, identity, basis):
        """BATCH 104: record the ORIGINAL basis of an admission that was recorded without one, once an owning source has established it. First writer wins; a later call returns the stored basis; an identity with no admission has nothing to complete."""
        with self._lock:
            self.check_basis(basis)
            if identity not in self._adm: raise Refusal("admission", code="ADMISSION_BASIS_WITHOUT_ADMISSION")
            return self._adm_basis.setdefault(identity, basis)
    def admission_of(self, identity):
        with self._lock: return self._adm.get(identity)
    def _stamp_creation(self, out):
        """Compact refusals only (a Binding carries no creation time here). The creation time of a NEW compact record comes ONLY from this store's governed time port: an evaluator-supplied value (any non-None created_ts on the outcome it returns) is refused, whatever its value, so no caller can inject an official creation time at the store boundary.
        No port => the record keeps created_ts None (NOT_RECORDED) permanently. A port that raises or returns anything but a fresh non-negative int64 REFUSES this attempt (nothing is stored); it is never downgraded to NOT_RECORDED."""
        if type(out) is not C.NonDeliveryResolution: return out
        if out.created_ts is not None: raise Refusal("created_ts", code="CREATION_TIME_NOT_FROM_THE_GOVERNED_CLOCK")
        if self._time is None: return out
        from ..coordination import attempt_time as _AT
        try: t = _AT.mint_fresh(self._time, set())
        except Refusal: raise
        except Exception as e: raise Refusal("creation clock", code="CREATION_CLOCK_UNAVAILABLE") from e
        return dataclasses.replace(out, created_ts=t)
    def outcomes(self):
        """Detached read-only list of (identity, outcome) in no promised order (callers sort)."""
        with self._lock: return [(i, copy.deepcopy(o)) for i, o in self._by_identity.items()]
    def pin_of(self, identity: FinalResolutionIdentity):
        with self._lock: return copy.deepcopy(self._pins.get(identity))
    def set_pin(self, identity: FinalResolutionIdentity, pin, facts=None):
        """`pin` = the GOVERNING parameters (compared on every later call). `facts` = immutable facts about the FIRST evaluation (e.g. observation time, watermark): first writer wins, NEVER compared, so a natural later retry at another clock time is not refused (Contract V0.38 52-56: a new REQUEST_ID for the same window MUST return the stored outcome)."""
        with self._lock:
            old = self._pins.get(identity)
            if old is not None and not _same_content(old, pin): raise Refusal(identity, code="RESOLUTION_IDENTITY_PARAMETERS_DIFFER")      # R58: exact, type-preserving content (never Python ==)
            self._pins[identity] = copy.deepcopy(pin)
            if identity not in self._facts: self._facts[identity] = copy.deepcopy(facts)
    def facts_of(self, identity: FinalResolutionIdentity):
        with self._lock: return copy.deepcopy(self._facts.get(identity))
    def outcome_for(self, identity: FinalResolutionIdentity):
        with self._lock: o = self._by_identity.get(identity); return None if o is None else copy.deepcopy(o)
    def identity_of(self, consumer_id: str, request_id: str):
        with self._lock: return self._req_ids.get((consumer_id, request_id))
    def late_dependency_mutates(self, identity: FinalResolutionIdentity):
        with self._lock:
            if identity in self._by_identity:
                raise Refusal(identity, code="FINAL_WINDOW_IMMUTABLE")   # a late dependency may not re-resolve an expired window

H1_REQUIRED = ("CONSUMER_BINDING_ID", "CONSUMER_ID", "TARGET_CONSUMER", "REQUEST_ID", "BOUND_FEATURE_IDS_AND_VERSIONS",
               "BOUND_PAYLOAD_OR_PACKAGE_ID", "PACKAGE_CLASS", "PACKAGE_HASH", "PURPOSE", "TEMPORAL_CONTRACT_ID",
               "ELIGIBILITY_AS_OF_T", "SOURCE_VINTAGE_CAUSAL_POLICY_ID", "RESOLVER_POLICY_ID", "OMISSIONS_EXCLUSIONS_REASON_CODES",
               "FINAL_PACKAGE_HASH", "CREATED_TS", "ISSUER", "BOUND_HEALTH_RESOLUTION_REF", "BOUND_HEALTH_RESOLVED_AT")
H1_CONTEXT_GROUP = ("CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE")
AUTHORIZED_NEUTRAL_PACKAGE_CLASSES: tuple = ()      # populated only by a governed successor that explicitly enumerates a neutral package class (Contract V0.38 H1 / V0.37 H1); empty = refuse
ML_MANIFEST_CLASSES = ("OFFICIAL_ML_TRAINING_MANIFEST", "ML_SIMULATION_MANIFEST", "RESEARCH_MANIFEST")      # Contract V0.38 T-ML (Composer Contract section 11 classes)
GENERATION_AUTHORITY_CLASSES = ("ML_STANDALONE", "ML_FW_AUGMENTED")                                              # Contract V0.38 T-ML (ML Core)
def h1_is_ml(fields: dict) -> bool:
    """ML applicability is DERIVED from the bound consumer/package classes, never from a caller flag: CONSUMER_ID == ML or PACKAGE_CLASS == ML_PACKAGE."""
    c, k = fields.get("CONSUMER_ID"), fields.get("PACKAGE_CLASS")
    if (c is not None and type(c) is not str) or (k is not None and type(k) is not str): return True      # a non-exact class value cannot waive the ML-only requirements: fail toward the stricter set (check_h1 then refuses it by name)
    return c == "ML" or k == "ML_PACKAGE"
def check_h1(fields: dict, decision_window: bool = True) -> None:
    """Field-PRESENCE check of the Connected Contract V0.37 H1 CONSUMER_BINDING list (as carried by V0.38). ML_MANIFEST_CLASS / GENERATION_AUTHORITY_CLASS are REQUIRED WHEN CONSUMER_ID = ML (H1); applicability is derived from the
    record (`h1_is_ml`) and cannot be waived by a caller flag (R29). Values must come from the source vocabularies; whether they are the classes of the ACTUAL bound manifest/generation is a source-owned binding checked by
    `check_h1_ml_binding` (T-ML: applicability and classes derive from the bound manifest and generation, never from the receiver). Byte encoding of PACKAGE_HASH / FINAL_PACKAGE_HASH is not defined by any source read (D13)."""
    if type(fields) is not dict: raise Refusal(type(fields).__name__, code="H1_FIELDS_NOT_EXACT_DICT")
    for _k in ("CONSUMER_ID", "PACKAGE_CLASS", "ISSUER", "COVERAGE_STATE", "ML_MANIFEST_CLASS", "GENERATION_AUTHORITY_CLASS"):
        if fields.get(_k) is not None and type(fields[_k]) is not str: raise Refusal(_k, code="H1_FIELD_NOT_EXACT_STR")      # exact str: these are compared with ==/in to derive applicability and vocabulary
    need = list(H1_REQUIRED)
    if decision_window: need.append("RESOLUTION_VISIBILITY_WATERMARK")
    ml = h1_is_ml(fields)
    if ml: need += ["ML_MANIFEST_CLASS", "GENERATION_AUTHORITY_CLASS"]
    missing = [k for k in need if fields.get(k) is None]
    if missing:
        raise Refusal(",".join(missing), code="H1_FIELD_MISSING")
    if fields["ISSUER"] != "TRACKER_CONSUMER_GATEWAY":
        raise Refusal(fields["ISSUER"], code="BAD_ISSUER")
    if fields["PACKAGE_CLASS"] not in ("FW_PACKAGE", "ML_PACKAGE", "NEUTRAL_GOVERNED_PACKAGE"):
        raise Refusal(fields["PACKAGE_CLASS"], code="BAD_PACKAGE_CLASS")   # lane names are not PACKAGE_CLASS values (V0.38)
    if fields["PACKAGE_CLASS"] == "NEUTRAL_GOVERNED_PACKAGE" and "NEUTRAL_GOVERNED_PACKAGE" not in AUTHORIZED_NEUTRAL_PACKAGE_CLASSES:
        raise Refusal("NEUTRAL_GOVERNED_PACKAGE", code="NEUTRAL_PACKAGE_NOT_AUTHORIZED")   # H1: "where explicitly authorized"; contract: no implicit exemption, a separately governed neutral class must permit it. No governed enumeration exists in any source read, so it fails closed (D11 open input)
    if (fields["CONSUMER_ID"] == "FW" and fields["PACKAGE_CLASS"] == "ML_PACKAGE") or (fields["CONSUMER_ID"] == "ML" and fields["PACKAGE_CLASS"] == "FW_PACKAGE"):
        raise Refusal("%s/%s" % (fields["CONSUMER_ID"], fields["PACKAGE_CLASS"]), code="H1_CONSUMER_PACKAGE_CLASS_MISMATCH")      # ML_PACKAGE != FW_PACKAGE; one binding, one consumer
    # R54 (S6 H1 CONDITIONAL groups, re-read from the live Contract): the source ties several conditional fields to ONE condition. Event/Context: CONTEXT_REQUIREMENT_CLASS, SOURCE_AVAILABILITY_STATE, COVERAGE_STATE, EVENT_PRESENCE_STATE are all "when Event/Context is requested/evaluated"; COVERAGE_BASIS "when coverage is evaluated"; the slash pairs APPLICABILITY_MAP_ID/VERSION and REVOCATION_WATERMARK_REF/OBSERVED_AT are each one field group. A partially present group cannot satisfy its condition and is refused (no value is invented; absence of a whole group stays legal because applicability is the Gateway's fact).
    for grp in (H1_CONTEXT_GROUP, ("APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION"), ("REVOCATION_WATERMARK_REF", "REVOCATION_WATERMARK_OBSERVED_AT")):
        have = [k for k in grp if fields.get(k) is not None]
        if have and len(have) != len(grp): raise Refusal(",".join(k for k in grp if k not in have), code="H1_CONDITIONAL_GROUP_INCOMPLETE")
    # COVERAGE_BASIS (H1): "when coverage is evaluated". H1 carries no separate "coverage was evaluated" fact; the ONLY explicit not-evaluated fact in its vocabulary is COVERAGE_STATE = NOT_EVALUATED (S6 section C). COMPLETE/PARTIAL/DELAYED and UNKNOWN can each be the RESULT of an evaluation (UNKNOWN is not an exemption), so with the Event/Context group present every state except NOT_EVALUATED requires COVERAGE_BASIS (fail-closed on the unread). An "UNKNOWN because not evaluated" record cannot be distinguished from "UNKNOWN after evaluation" in H1 and is held as a source gap (no enum/default/extra field invented): it must carry NOT_EVALUATED or a basis. NOT_EVALUATED without a basis is legal in H1 only; H2 (check_h2) separately REQUIRES COVERAGE_BASIS whenever Event/Context is part of the delivery.
    if fields.get("COVERAGE_STATE") is not None and fields.get("COVERAGE_STATE") != "NOT_EVALUATED" and fields.get("COVERAGE_BASIS") is None: raise Refusal("COVERAGE_BASIS", code="H1_CONDITIONAL_GROUP_INCOMPLETE")
    if ml:
        if fields["ML_MANIFEST_CLASS"] not in ML_MANIFEST_CLASSES: raise Refusal(str(fields["ML_MANIFEST_CLASS"]), code="H1_ML_MANIFEST_CLASS_UNKNOWN")
        if fields["GENERATION_AUTHORITY_CLASS"] not in GENERATION_AUTHORITY_CLASSES: raise Refusal(str(fields["GENERATION_AUTHORITY_CLASS"]), code="H1_GENERATION_AUTHORITY_CLASS_UNKNOWN")

# H2 EVENT_CONTEXT_DELIVERY_BINDING (S6 "REQUIRED WHEN EVENT/CONTEXT IS PART OF THE DELIVERY"). Only the items with unambiguous source names are checked. HELD (source writes them in slash notation and names no separate field): "CONTEXT_PACKAGE_ID / HASH" and "CONTEXT_OMISSIONS / REASON_CODES" - no field names are invented here. EVENT_RECORD_REFS[] must be PRESENT (a list, possibly empty is a stated empty set).
H2_REQUIRED = ("CONSUMER_BINDING_ID", "CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE", "COVERAGE_BASIS", "REQUESTED_WINDOW_START", "REQUESTED_WINDOW_END", "EVENT_RECORD_REFS", "AVAILABLE_ASOF")
H2_HELD_SLASH_ITEMS = ("CONTEXT_PACKAGE_ID / HASH", "CONTEXT_OMISSIONS / REASON_CODES")
def check_h2(fields: dict) -> None:
    missing = [k for k in H2_REQUIRED if fields.get(k) is None]
    if missing: raise Refusal(",".join(missing), code="H2_FIELD_MISSING")            # COVERAGE_BASIS is required here EVEN when COVERAGE_STATE = NOT_EVALUATED (H2 scope differs from H1)
    if not isinstance(fields["EVENT_RECORD_REFS"], (list, tuple)): raise Refusal("EVENT_RECORD_REFS", code="H2_EVENT_RECORD_REFS_NOT_A_LIST")
    for a, b in (("APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION"),):
        if (fields.get(a) is None) != (fields.get(b) is None): raise Refusal(a + "/" + b, code="H2_CONDITIONAL_GROUP_INCOMPLETE")
    if fields["COVERAGE_STATE"] not in ("COMPLETE", "PARTIAL", "DELAYED", "UNKNOWN", "NOT_EVALUATED"): raise Refusal(str(fields["COVERAGE_STATE"]), code="H2_COVERAGE_STATE_VOCABULARY")
    # CONDITIONAL (Contract H2): OPTIONAL_DEGRADED_POLICY_REF 'required if optional degraded/unknown context is permitted'; PRIOR_COVERAGE_OBJECT_REF 'required if COMPLETE relies on a prior immutable coverage object' (UNAVAILABLE + COMPLETE is the source's reliance case, News Hub V2 9.3). Reference PRESENCE is a presence check only: it is not proof the policy/object qualifies or contains the window.
    degraded = fields["CONTEXT_REQUIREMENT_CLASS"] == "OPTIONAL" and (fields["EVENT_PRESENCE_STATE"] in ("UNKNOWN", "NOT_EVALUATED") or fields["COVERAGE_STATE"] != "COMPLETE" or fields["SOURCE_AVAILABILITY_STATE"] != "AVAILABLE")
    if degraded and fields.get("OPTIONAL_DEGRADED_POLICY_REF") is None: raise Refusal("OPTIONAL_DEGRADED_POLICY_REF", code="H2_OPTIONAL_DEGRADED_POLICY_REF_REQUIRED")
    if fields["SOURCE_AVAILABILITY_STATE"] == "UNAVAILABLE" and fields["COVERAGE_STATE"] == "COMPLETE" and fields.get("PRIOR_COVERAGE_OBJECT_REF") is None: raise Refusal("PRIOR_COVERAGE_OBJECT_REF", code="H2_PRIOR_COVERAGE_OBJECT_REF_REQUIRED")

def h1_has_context_request(h1: dict) -> bool:
    """H1 says Event/Context is requested/evaluated iff its CONTEXT group is present with a class other than NOT_REQUESTED (group completeness is `check_h1`'s)."""
    c = h1.get("CONTEXT_REQUIREMENT_CLASS"); return c is not None and c != "NOT_REQUESTED"
def _ne(a, b):
    """R58: exact, type-preserving inequality (H1 and H2 must carry the SAME content, not merely Python-equal aliases); values that are not supported content are never equal."""
    try: return not _same_content(a, b)
    except Refusal: return True
def check_h1_h2_agree(h1: dict, h2: dict) -> None:
    """R55 (Registry p294 / Contract H2): the delivery's H2 EVENT_CONTEXT_DELIVERY_BINDING must be the one the H1 consumer binding announces: same CONSUMER_BINDING_ID, and the shared context fields equal (COVERAGE_BASIS only when H1 carries it). Refuses; never reconciles."""
    check_h2(h2)
    if _ne(h2["CONSUMER_BINDING_ID"], h1.get("CONSUMER_BINDING_ID")): raise Refusal("%r!=%r" % (h2["CONSUMER_BINDING_ID"], h1.get("CONSUMER_BINDING_ID")), code="H2_BINDING_ID_DIFFERS_FROM_H1")
    if _ne(h2["AVAILABLE_ASOF"], h1.get("ELIGIBILITY_AS_OF_T")): raise Refusal("%r!=%r" % (h2["AVAILABLE_ASOF"], h1.get("ELIGIBILITY_AS_OF_T")), code="H2_CUTOFF_DIFFERS_FROM_H1_ELIGIBILITY_AS_OF_T")
    for k in ("APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION"):                      # the pair is bound identity (Contract H1 / H2; News Hub V2 COVERAGE_BASIS): H1 and H2 carry the SAME pair or both none; no cross-namespace mapping is invented
        if _ne(h1.get(k), h2.get(k)): raise Refusal(k, code="H2_APPLICABILITY_MAP_DIFFERS_FROM_H1")
    for k in ("OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF"):
        if h1.get(k) is not None and _ne(h1[k], h2.get(k)): raise Refusal(k, code="H2_DISAGREES_WITH_H1_CONTEXT")
    for k in H1_CONTEXT_GROUP + ("COVERAGE_BASIS",):
        if h1.get(k) is not None and _ne(h1[k], h2[k]): raise Refusal(k, code="H2_DISAGREES_WITH_H1_CONTEXT")
def check_h2_applicability(h1: dict, h2) -> None:
    if h1_has_context_request(h1):
        if h2 is None: raise Refusal(str(h1.get("CONSUMER_ID")), code="H2_REQUIRED_FOR_REQUESTED_CONTEXT")           # source: H2 REQUIRED WHEN EVENT/CONTEXT IS PART OF THE DELIVERY
        check_h1_h2_agree(h1, h2)
    elif h2 is not None: raise Refusal(str(h1.get("CONSUMER_ID")), code="H2_SUPPLIED_FOR_UNREQUESTED_CONTEXT")             # no context delivery the binding did not announce
def check_h1_ml_binding(fields: dict, bound_manifest_class, bound_generation_authority_class) -> None:
    """The source-owned part: the classes carried in H1 must equal those of the ACTUAL bound ML manifest / generation, supplied by their owner. Without that owner input the H1 classes are only vocabulary-valid, not verified
    (an exact held slot; nothing is inferred)."""
    check_h1(fields)
    if not h1_is_ml(fields): raise Refusal("not an ML binding", code="H1_NOT_ML")
    if (fields["ML_MANIFEST_CLASS"], fields["GENERATION_AUTHORITY_CLASS"]) != (bound_manifest_class, bound_generation_authority_class): raise Refusal("H1 ML classes differ from the bound manifest/generation", code="H1_ML_CLASSES_NOT_THE_BOUND_ONES")

def to_v038(nd: "C.NonDeliveryResolution", identity: Optional[FinalResolutionIdentity] = None, key: Optional[ExpectedDependencyKey] = None, wm: Optional[VisibilityWatermark] = None,
            target_consumer: Optional[str] = None, causal_policy_id: Optional[str] = None, resolver_policy_id: Optional[str] = None, temporal_contract_id: Optional[str] = None, created_ts: Optional[int] = None,
            observed_state: Optional[str] = None, observed_asof: Optional[int] = None, stored_identity: Optional[FinalResolutionIdentity] = None,
            admitted=None, authoritative: bool = False) -> NonDeliveryResolutionV038:
    """Convert a stored compact outcome. Every value the Gateway HELD is taken from `nd`; a caller argument may supply a value the Gateway did not hold, never contradict one it did. Values that no source-backed input yields
    (policy ids, temporal contract id, created_ts) have NO default: absent => refusal naming them. Health fields come only from nd.
    `stored_identity` is the committed envelope identity the final store recovered for this window (earlier compact layouts do not carry it inside nd): it is HELD, governs the identity, is checked against any nd-held part, and any supplied identity must agree with it (a supplied manifest may be omitted, never differ, and never contradict a genuinely absent one)."""
    unbound = []      # names of values the CALLER supplied that the Gateway did not hold and no admitted entry verified
    def pick(name, held, arg):
        if held is not None and arg is not None and held != arg: raise Refusal(name, code="TO_V038_EVIDENCE_CONFLICT")
        if held is None and arg is not None: unbound.append(name)
        return held if held is not None else arg
    if admitted is not None and (type(admitted) is not _RP.AdmittedIds or not _RP.was_read_back(admitted)): raise Refusal("admitted", code="TO_V038_ADMITTED_NOT_EXACT")      # verified status exists only as an object the registry readback itself returned
    if authoritative and (admitted is None or getattr(nd, "created_ts", None) is None or getattr(nd, "resolver_policy_ref", None) is None): raise Refusal("authoritative completion", code="AUTHORITATIVE_COMPLETION_NOT_ADMITTED")      # checked FIRST: a record with no recorded creation time or policy can never complete authoritatively, whatever else is supplied
    if admitted is not None and (admitted.resolver_policy_ref != getattr(nd, "resolver_policy_ref", None) or admitted.temporal_contract_ref != getattr(nd, "temporal_ref", None) or admitted.causal_policy_ref != getattr(nd, "source_or_causal_policy_ref", None)):
        raise Refusal("admitted", code="TO_V038_EVIDENCE_CONFLICT")      # the entries read back must be for EXACTLY the references this decision holds
    # ID strings come ONLY from verified entries when `admitted` is given (a supplied one must equal it); otherwise they are caller values, labelled unbound (a synthetic projection)
    causal_policy_id = pick("causal_policy_id", getattr(admitted, "causal_policy_id", None), causal_policy_id)
    resolver_policy_id = pick("resolver_policy_id", getattr(admitted, "resolver_policy_id", None), resolver_policy_id)
    temporal_contract_id = pick("temporal_contract_id", getattr(admitted, "temporal_contract_id", None), temporal_contract_id)
    created_ts = pick("created_ts", getattr(nd, "created_ts", None), created_ts)      # the stored winning-write reading is HELD; a different supplied value conflicts; a missing one is never invented
    for n, v in (("causal_policy_id", causal_policy_id), ("resolver_policy_id", resolver_policy_id), ("temporal_contract_id", temporal_contract_id), ("created_ts", created_ts)):
        if v is None: raise Refusal(n, code="TO_V038_HELD_INPUT_NOT_SUPPLIED")
    g = lambda n: getattr(nd, n, None)
    # identity: EACH held part is compared to the supplied identity even when the held group is incomplete (e.g. `resolve` holds the consumer but no window); the supplied identity completes what is not held
    sid = stored_identity
    if sid is not None:
        if type(sid) is not FinalResolutionIdentity: raise Refusal("stored_identity", code="TO_V038_EVIDENCE_CONFLICT")
        for n in ("consumer_id", "manifest_or_dataset_binding_id", "scope", "window_fence_id"):
            if g(n) is not None and g(n) != getattr(sid, n): raise Refusal("identity." + n, code="TO_V038_EVIDENCE_CONFLICT")      # the compact object and its envelope must agree where both name a part
            if identity is not None and getattr(identity, n) is not None and getattr(identity, n) != getattr(sid, n): raise Refusal("identity." + n, code="TO_V038_EVIDENCE_CONFLICT")      # a caller assertion must match the committed window exactly (an omitted manifest is preserved; a differing or contradicting-absence one refuses)
        identity = sid
    elif identity is not None:
        # rebuilt from CHECKED parts: a known stored part (e.g. the manifest/dataset binding id) survives a supplied identity that omits it
        identity = FinalResolutionIdentity(pick("identity.consumer_id", g("consumer_id"), identity.consumer_id), pick("identity.manifest_or_dataset_binding_id", g("manifest_or_dataset_binding_id"), identity.manifest_or_dataset_binding_id),
                                           pick("identity.scope", g("scope"), identity.scope), pick("identity.window_fence_id", g("window_fence_id"), identity.window_fence_id))
    else:
        miss = [n for n in ("consumer_id", "scope", "window_fence_id") if not g(n)]
        if miss: raise Refusal("identity parts not held and not supplied: " + ",".join(miss), code="TO_V038_HELD_INPUT_NOT_SUPPLIED")
        identity = FinalResolutionIdentity(g("consumer_id"), g("manifest_or_dataset_binding_id"), g("scope"), g("window_fence_id"))
    target_consumer = pick("target_consumer", g("target_consumer"), target_consumer)
    if target_consumer is None: raise Refusal("target_consumer", code="TO_V038_HELD_INPUT_NOT_SUPPLIED")
    # expected key: feature_version, step and vintage basis each compared on their own; the supplied key's scope is preserved
    hs, hv = g("step_index"), g("data_vintage_mode")
    if key is not None:
        if key.feature_version != nd.feature_version: raise Refusal("expected_key.feature_version", code="TO_V038_EVIDENCE_CONFLICT")
        if hs is not None and (key.time_kind != "STEP_INDEX" or key.time_value != hs): raise Refusal("expected_key.step_index", code="TO_V038_EVIDENCE_CONFLICT")
        if hv is not None and key.data_vintage_mode != hv: raise Refusal("expected_key.data_vintage_mode", code="TO_V038_EVIDENCE_CONFLICT")
    kind, val = ("STEP_INDEX", hs) if hs is not None else ((key.time_kind, key.time_value) if key is not None else (None, None))
    vint = hv if hv is not None else (key.data_vintage_mode if key is not None else None)
    if val is None or vint is None: raise Refusal("expected_key " + ("step_index " if val is None else "") + ("data_vintage_mode" if vint is None else ""), code="TO_V038_HELD_INPUT_NOT_SUPPLIED")      # not held and not supplied
    if key is not None:      # every supplied key part the Gateway did not hold is named truthfully: the time KIND and value actually used (STEP_INDEX or EVENT_TIME), the vintage basis, and any supplied key scope
        if hs is None: unbound.append("expected_key.time:%s=%s" % (key.time_kind, key.time_value))
        if hv is None: unbound.append("expected_key.data_vintage_mode")
        if key.scope is not None: unbound.append("expected_key.scope")
    key = ExpectedDependencyKey(nd.feature_version, kind, val, vint, key.scope if key is not None else None)
    # watermark: position, observed time and log reference each compared; held parts are never replaced
    hp, ho, hr = g("status_log_position"), g("resolver_observed_time"), g("status_log_ref")
    if wm is not None:
        pick("watermark.status_log_position", hp, wm.status_log_position); pick("watermark.observed_time", ho, wm.observed_time)
        if hr is not None and wm.status_log_ref is not None and hr != wm.status_log_ref: raise Refusal("watermark.status_log_ref", code="TO_V038_EVIDENCE_CONFLICT")
        if hp is not None and hr is None and wm.status_log_ref is not None: raise Refusal("watermark.status_log_ref (position held without a reference: supplied reference cannot be verified)", code="TO_V038_EVIDENCE_CONFLICT")
    pos = hp if hp is not None else (wm.status_log_position if wm is not None else None); obs = ho if ho is not None else (wm.observed_time if wm is not None else None)
    ref = hr if hr is not None else (wm.status_log_ref if wm is not None else None)
    if pos is None or obs is None: raise Refusal("RESOLUTION_VISIBILITY_WATERMARK " + ("status_log_position " if pos is None else "") + ("observed_time" if obs is None else ""), code="TO_V038_HELD_INPUT_NOT_SUPPLIED")
    if wm is not None and hr is None and wm.status_log_ref is not None: unbound.append("watermark.status_log_ref")
    wm = VisibilityWatermark(pos, obs, ref)
    observed_state = pick("observed_state", g("observed_state"), observed_state); observed_asof = pick("observed_available_asof", g("observed_available_asof"), observed_asof)
    om = StructuredOmission(nd.feature_id, nd.feature_version, nd.reason, key, observed_state, observed_asof, g("dependency_ref"))
    if authoritative:
        if admitted is None or getattr(nd, "created_ts", None) is None or getattr(nd, "resolver_policy_ref", None) is None: raise Refusal("authoritative completion", code="AUTHORITATIVE_COMPLETION_NOT_ADMITTED")
        if unbound: raise Refusal(",".join(dict.fromkeys(unbound)), code="AUTHORITATIVE_COMPLETION_HAS_UNBOUND_INPUTS")
    return NonDeliveryResolutionV038(nd.request_id, identity, status_for_reason(nd.reason, g("rules_revision")), target_consumer, nd.fence,
                                     causal_policy_id, resolver_policy_id, temporal_contract_id, wm, (om,), (nd.reason,), created_ts,
                                     bound_health_resolution_ref=g("bound_health_resolution_ref"), bound_health_resolved_at=g("bound_health_resolved_at"),
                                     causal_policy_ref=g("source_or_causal_policy_ref"), temporal_contract_ref=g("temporal_ref"), unbound_inputs=tuple(dict.fromkeys(unbound)),
                                     resolver_policy_ref=g("resolver_policy_ref"), authoritative=bool(authoritative), verification=tuple(getattr(admitted, "verification", ())))

# ---- BOTH: one request, two consumers -> two separate packages, bindings and final resolutions -------------------------------
# Connected Contract V0.37 H1: CONSUMER_ID = FW | ML | other authorized consumer; PACKAGE_CLASS = FW_PACKAGE | ML_PACKAGE | NEUTRAL...;
# REQUEST_ID is a consumer-local reference; TARGET_CONSUMER comes from the request context. Companion D02 (supporting proposal): BOTH = separate
# FW/ML package and binding ids and hashes.
BOTH_LANES = {"FW": {"PACKAGE_CLASS": "FW_PACKAGE", "ML": False}, "ML": {"PACKAGE_CLASS": "ML_PACKAGE", "ML": True}}
BOTH_DISTINCT_FIELDS = ("CONSUMER_BINDING_ID", "BOUND_PAYLOAD_OR_PACKAGE_ID", "PACKAGE_HASH", "FINAL_PACKAGE_HASH")

def check_both_separation(fw: dict, ml: dict) -> None:
    """Each record is H1-checked for ITS lane (ML with ML-only fields), must carry that lane's source-defined CONSUMER_ID ('FW'/'ML') and
    PACKAGE_CLASS, TARGET_CONSUMER == 'BOTH' (target comes from the request context), and the two must differ in every identity field.
    Swapped, unknown or arbitrary consumer labels are refused. Hash BYTE ENCODING is undefined (D13): inequality of claimed values only."""
    for lane, rec in (("FW", fw), ("ML", ml)):
        if rec.get("CONSUMER_ID") != lane:                          # lane identity first (exact lane code), then the H1 check whose ML applicability is derived from the record
            raise Refusal("%s:%r" % (lane, rec.get("CONSUMER_ID")), code="BOTH_LANE_CONSUMER_ID_WRONG")
        if rec.get("PACKAGE_CLASS") != BOTH_LANES[lane]["PACKAGE_CLASS"]:
            raise Refusal("%s:%s" % (lane, rec.get("PACKAGE_CLASS")), code="BOTH_LANE_PACKAGE_CLASS_MISMATCH")
        check_h1(rec)
        if rec["TARGET_CONSUMER"] != "BOTH":
            raise Refusal("%s:%s" % (lane, rec["TARGET_CONSUMER"]), code="BOTH_LANE_TARGET_NOT_BOTH")
    for f in BOTH_DISTINCT_FIELDS:
        if fw[f] == ml[f]:
            raise Refusal("%s=%r" % (f, fw[f]), code="BOTH_LANES_SHARE_IDENTITY_FIELD")

def check_binding_matches_identity(h1: dict, identity: FinalResolutionIdentity) -> None:
    """The checked binding and the resolution identity must agree: same consumer, and the same manifest/dataset binding id when the binding carries one."""
    if identity.consumer_id != h1["CONSUMER_ID"]:
        raise Refusal("%r!=%r" % (identity.consumer_id, h1["CONSUMER_ID"]), code="IDENTITY_CONSUMER_DIFFERS_FROM_BINDING")
    b = h1.get("MANIFEST_OR_DATASET_BINDING_ID")
    if b is not None and identity.manifest_or_dataset_binding_id != b:
        raise Refusal("%r!=%r" % (identity.manifest_or_dataset_binding_id, b), code="IDENTITY_BINDING_DIFFERS_FROM_BINDING")

def resolve_both(store: FinalResolutionStore, fw_h1: dict, ml_h1: dict, fw_identity: FinalResolutionIdentity,
                 ml_identity: FinalResolutionIdentity, evaluate_fw, evaluate_ml, fw_h2: Optional[dict] = None, ml_h2: Optional[dict] = None) -> dict:
    """Pair-validate first (a pair defect refuses BOTH lanes before any evaluation), then resolve each lane independently under its own
    consumer-local (consumer_id, REQUEST_ID) key through the ordinary store path: no alias namespace, no request-key suffix. A lane's
    failure is returned as that lane's refusal and never alters or blocks the other lane's stored outcome."""
    check_both_separation(fw_h1, ml_h1)
    check_binding_matches_identity(fw_h1, fw_identity)
    check_binding_matches_identity(ml_h1, ml_identity)
    check_h2_applicability(fw_h1, fw_h2); check_h2_applicability(ml_h1, ml_h2)          # R55: a pair defect in the Event/Context binding refuses BOTH lanes before any evaluation
    out = {}
    for lane, h1, ident, ev in (("FW", fw_h1, fw_identity, evaluate_fw), ("ML", ml_h1, ml_identity, evaluate_ml)):
        try:
            out[lane] = ("RESOLVED", store.resolve(h1["REQUEST_ID"], ident, ev))
        except Refusal as e:
            out[lane] = ("REFUSED", e.code)
    return out
