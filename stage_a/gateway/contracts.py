"""Tracker->Gateway dependency resolution CONTRACT + an in-memory SIMULATED Gateway.

STATUS: contract objects and a simulated resolver. This is NOT a connection to the existing Connected Contract / Gateway
implementation (not present in this repository). It encodes Annex V1.2 §§X, XII and the G1..G9 / OB1 / OB2 families so that a
real Gateway can be held to the same behaviour. Dependency schema is generic (G8): no feature-specific connector exists.
Visibility is half-open: a row is eligible iff available_asof < consumer fence (G1)."""
import json
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, Optional, Tuple
from ..errors import Refusal, IntegrityFailure
from .exact_content import exact_equal
from ..schema import objects as O
from . import binding as B
from ..schema.encoding import Ref, CodeTables
from ..timestamps import is_ts as is_ts_
from ..tracker.chain_status import ChainStatusAuthority, CURRENT

REQUIRED, OPTIONAL = "REQUIRED", "OPTIONAL"
_ENTRY_KEYS = {"feature_id", "feature_version", "requirement_class", "expected_projection", "scope_ref", "temporal_ref",
               "vintage_ref", "health_rule_ref", "absence_rule_ref"}

@dataclass(frozen=True)
class DependencyEntry:
    feature_id: bytes; feature_version: str; requirement_class: str; expected_projection: str
    scope_ref: Ref; temporal_ref: Ref; vintage_ref: Ref; health_rule_ref: Ref; absence_rule_ref: Optional[Ref] = None
    def __post_init__(self):
        if self.requirement_class not in (REQUIRED, OPTIONAL):
            raise Refusal(self.requirement_class, code="BAD_REQUIREMENT_CLASS")
        if (self.requirement_class == OPTIONAL) != (self.absence_rule_ref is not None):
            raise Refusal("ABSENCE_HANDLING_RULE_REF required iff OPTIONAL", code="ABSENCE_RULE_PRESENCE")
    @classmethod
    def from_dict(cls, d: dict):
        extra = set(d) - _ENTRY_KEYS
        if extra:                                           # G8: no feature-specific schema fields
            raise Refusal(",".join(sorted(extra)), code="FEATURE_SPECIFIC_FIELD_REFUSED")
        return cls(**d)

@dataclass(frozen=True)
class PublishedRow:
    """What the Tracker has canonically published (the Gateway reads this; it never reads private Tracker state)."""
    feature_id: bytes; feature_version: str; quant_manifest_hash: bytes; instrument_id: bytes; timeframe_id: bytes
    materialization_version: str; step_index: int; event_time: int; logical_encoding_version: str
    published_projection_name: str; published_projection_bits: bytes; published_projection_hash: bytes
    fit_generation_ref: Optional[Ref]; data_vintage_mode: str; available_asof: int; visible_at: int
    source_or_causal_policy_ref: Ref; canonical_transition_ref: Ref
    era: Optional[str] = None      # Contract V0.38 'Backfill / Live Era Disclosure': the per-row lineage/era marking (labelled FIXTURE vocabulary ERAS); None = not marked (the earlier rows). It is carried onto the Binding for the aggregate/ML mixed-era rules.

@dataclass(frozen=True)
class HealthSnapshot:
    resolution_ref: Ref; resolved_at: int; acceptable: bool

@dataclass(frozen=True)
class HealthBinding:
    """INTERNAL candidate binding of a Core-produced Health reading to the exact dependency it speaks for, in the Gateway's own identifier vocabulary (no canonical field/layout is invented; an ADMITTED
    external binding/provenance is a separate input and is not modelled here)."""
    feature_id: bytes; feature_version: str; instrument_id: bytes; timeframe_id: bytes

# ---- Step 1 revision 1 (Trading Change Register entry "Tracker Step 1 - five Gateway decisions for D11/D12", 7 Dec 2026): component rule-set label and the reason codes it introduces. These are COMPONENT labels, not governed IDs, hashes or registry entries.
RULESET_REVISION = "TRACKER_STEP1_FIVE_DECISIONS_REV1"
LATE_ADMISSION_REASON = "ADMITTED_AT_OR_AFTER_FENCE"                       # decision 3: REQUEST_AFTER_CUTOFF's late-admission reason
HEALTH_OUTAGE_REASON = "HEALTH_SOURCE_UNAVAILABLE_AT_SETTLEMENT"           # decision 5: distinct reason, carries NO Health pair
HEALTH_IMPACT_REASON = "HEALTH_IMPACT_BLOCK_PROVEN_AT_SETTLEMENT"           # O-9 (Manager 8 Dec): the consumer-closure impact decision PROVED a failed upstream dependency for THIS window at T (the provider attests it for the due point): REJECTED_FAIL_CLOSED, THIS dependency only, no Health pair
OUTAGE_BASES = ("OBSERVED_AT_SETTLEMENT_POINT", "ATTESTED_AT_SETTLEMENT_POINT")
CURRENTNESS_RESULTS = ("CURRENT", "NOT_CURRENT", "NOT_QUERIED")           # decision 2: point-of-use currentness is its OWN result; SOURCE_CONFIRMED does not imply it

class _Outage(Exception): pass
class HealthImpactBlocked(Refusal):
    """The consumer-closure impact supplier decided to BLOCK or REFUSE this dependency (use = its decision). A plain Refusal everywhere the Gateway does not judge it (legacy route: unchanged technical hold); on the settlement route the Gateway judges it AT T (O-9)."""
    def __init__(self, use, impact=None): super().__init__(use, code="HEALTH_IMPACT_" + use); self.use, self.impact = use, impact
class _ImpactBlock:
    def __init__(self, exc): self.exc = exc
_TECHNICAL_POLICY_CODES = ("GOVERNED_REF_UNVERIFIABLE", "GOVERNED_REF_PORT_NOT_SUPPLIED_HELD", "CAUSAL_POLICY_VERIFICATION_RAISED_HELD", "SOURCE_VINTAGE_VERIFICATION_RAISED_HELD")
_RB_ORIGINAL = "ORIGINAL_AS_OBSERVED"      # request_basis.ORIGINAL
_RB_PURPOSE_ONLY = "MANIFEST_PURPOSE"      # request_basis.PURPOSE_FROM_MANIFEST (kept literal: contracts imports request_basis lazily)
class _SupplierOutage:
    """A lazy Health supplier raised `HealthSourceUnavailable` before any reading existed: judged at the Health stage exactly like an outage signalled by the confirm/currentness calls."""
    def __init__(self, exc): self.exc = exc
class HealthSupplier:
    """BATCH 103 (item 3): a LAZY Health reading. `resolve_window` calls `fn()` ONLY when it is about to evaluate a timely window at/after T: never for a stored final decision (a retry), never for a pending window before T, never for a late identity. `fn` carries the caller's whole pre-resolution dependency work (impact decision, carried evidence, Core `gateway_health`); a Refusal it raises is a hold before any pin or outcome exists."""
    def __init__(self, fn):
        if not callable(fn): raise Refusal("health supplier", code="HEALTH_SUPPLIER_NOT_CALLABLE")
        self._fn = fn; self.calls = 0
    def get(self):
        self.calls += 1; return self._fn()
class HealthSourceUnavailable(Exception):
    """The ONLY signal a SUPPLIED Health source may raise to say 'I am unavailable'. Any other exception is a programming/technical fault (`HEALTH_SOURCE_PORT_RAISED_HELD`) and can never establish an outage."""

@dataclass(frozen=True)
class SettlementPolicy:
    """SUPPLIED operational inputs (tests use clearly labelled synthetic values): S = versioned settlement delay; certified_max_visibility_lag = the lag S is certified to cover (None = no certification supplied: the Gateway holds, it never assumes one)."""
    settlement_delay: int; certified_max_visibility_lag: Optional[int] = None
    historical_policy: Optional[Callable] = field(default=None, compare=False, repr=False)      # BATCH 104: OPTIONAL owning-source port `historical_policy(receipt_time) -> (S, certified lag, rules revision)`: the policy that was in force AT a recorded receipt time. Used ONLY for an admission whose original basis was not recorded (certification gap, earlier layout); absent/None/raising/malformed = the window is HELD, a newly supplied policy is never assumed to have been in force. SYNTHETIC in tests
    expected_basis: Optional[tuple] = field(default=None, compare=False, repr=False)      # R57 D16: (unit, clock_domain) the OWNING source expects; set ONLY by `certified`. When set, a historical answer must be a certified record under the same basis (a bare tuple holds). Never defaulted.
    certification_ref: Optional[str] = field(default=None, compare=False, repr=False)      # R57 D16: certifier/evidence labels of the record wiring validated (audit label only; NOT stored in any basis)
    @classmethod
    def certified(cls, cert, *, expected_unit, expected_clock_domain, historical_policy=None):
        """BOUNDED CONSTRUCTOR (R57 D16): validates SUPPLIED certification metadata when the policy is BUILT and makes historical recovery under THIS policy require a certified record. It is NOT universal certification: `set_settlement_authority` still accepts any exact `SettlementPolicy`, so a plain policy keeps its accepted Step 1 behaviour (bare-tuple history, no metadata), the stored basis is the unchanged 4-tuple (no source defines a byte layout for certification metadata), no certifier or delay is qualified here, and no production caller wires either form."""
        """R57 D16: build the policy from a SUPPLIED certification record. Missing/incomplete/mismatched metadata raises (fail-closed at wiring: the Gateway then has no policy and holds fresh windows as SETTLEMENT_NOT_WIRED_HELD). No value, unit, clock or certifier is defined or defaulted here; a supplied record is not qualified."""
        from .settlement_certification import validate_certification
        validate_certification(cert, expected_unit, expected_clock_domain)
        return cls(cert.settlement_delay, cert.certified_max_visibility_lag, historical_policy, (expected_unit, expected_clock_domain), cert.certifier_ref + " | " + cert.evidence_ref)

@dataclass(frozen=True)
class AdmissionFacts:
    """Recorded with every decision made through the settlement route: the governed time of FIRST admission of the window identity and the S / certified lag the decision was made under. F is the outcome's own fence; T = F + S."""
    admitted_at: int; settlement_delay: int; certified_visibility_lag: int
    def __post_init__(self):
        from ..timestamps import is_ts, is_nonneg
        if not (is_ts(self.admitted_at) and is_nonneg(self.settlement_delay) and is_nonneg(self.certified_visibility_lag)): raise Refusal("admission", code="ADMISSION_FACTS_MALFORMED")

@dataclass(frozen=True)
class HealthEscalation:
    """Operational Health escalation event (decision 5). `kind`: OUTAGE_FINAL_REFUSAL (the Gateway is about to record the outage refusal) | OUTAGE_UNPROVEN_HOLD (an outage could not be proven at T: the operation is held). `key` is stable per (identity, kind) so a receiver can de-duplicate (delivery is at-least-once)."""
    kind: str; key: str; consumer_id: str; request_id: str; fence: int; due: int; observed_now: int

@dataclass(frozen=True)
class RequestBasisFacts:
    """STEP 1 G1/G4 (decision of 8 Dec 2026): what the exact governed request/manifest said about THIS dependency in THIS window, recorded with the refusal. `causal_origin` keeps REQUEST (the policy that governed what COULD have been used; no claim that data were read, that a row existed or that Health ran) apart from EVALUATED_ROW (provenance of a row the Gateway actually selected).
    `request_causal_policy_ref` = the one admitted, role-bound, full versioned reference read back at THIS decision (None when none qualified: `causal_hold` then names why and authoritative completion is held). `mode` is recorded only from a usable basis (never from a mode word alone)."""
    mode: Optional[str] = None; source_vintage_ref: Optional[Ref] = None; request_causal_policy_ref: Optional[Ref] = None; causal_origin: Optional[str] = None; causal_ref_origin: Optional[str] = None
    query: Optional[str] = None; purpose: Optional[str] = None; basis_origin: Optional[str] = None; causal_hold: Optional[str] = None; basis_held: Optional[str] = None; revision: Optional[str] = None; source_hold: Optional[str] = None

@dataclass(frozen=True)
class NonDeliveryResolution:
    """Compact stored outcome of every ordinary Gateway refusal. The optional evidence fields carry ONLY facts the Gateway actually held at the refusal (Contract V0.38 NON_DELIVERY_RESOLUTION: Health ref/time where
    Health is part of the failure decision; observed AVAILABLE_ASOF and the exact materialization reference where one exists); each is None when it did not exist. Nothing is inferred or defaulted."""
    request_id: str; feature_id: bytes; feature_version: str; reason: str; fence: int
    observed_state: Optional[str] = None; observed_available_asof: Optional[int] = None; dependency_ref: Optional[Ref] = None
    bound_health_resolution_ref: Optional[Ref] = None; bound_health_resolved_at: Optional[int] = None
    # BATCH 88: the request/identity facts the Gateway actually held (None = not supplied/not held; never defaulted). consumer/target/identity from the caller's request context; step and vintage basis are the requested ones
    consumer_id: Optional[str] = None; target_consumer: Optional[str] = None
    manifest_or_dataset_binding_id: Optional[str] = None; scope: Optional[str] = None; window_fence_id: Optional[str] = None
    step_index: Optional[int] = None; data_vintage_mode: Optional[str] = None; vintage_ref: Optional[Ref] = None
    instrument_id: Optional[bytes] = None; timeframe_id: Optional[bytes] = None
    # RESOLUTION_VISIBILITY_WATERMARK parts (Contract V0.38: Tracker status-log position/reference + resolver-observed time). NOT the currentness `watermark` used by STALE_WATERMARK.
    status_log_position: Optional[int] = None; status_log_ref: Optional[object] = None; resolver_observed_time: Optional[int] = None
    # the Refs the Gateway actually holds for the V0.38 SOURCE/VINTAGE/CAUSAL_POLICY_ID and TEMPORAL_CONTRACT_ID fields (entry.temporal_ref; the selected row's source_or_causal_policy_ref). Retained as evidence; NOT converted to ID strings (no source defines that mapping)
    temporal_ref: Optional[Ref] = None; source_or_causal_policy_ref: Optional[Ref] = None
    # Step 1 (adopted `tracker.gateway.resolver` v1; Option A creation time). resolver_policy_ref = the EXACT governed reference (type, id, version, hash) the new decision was made under (None when the Gateway had no admitted policy registry).
    # created_ts = the governed Tracker UTC time port reading retained from the WINNING finalization write (None = NOT_RECORDED: no admitted clock at that write, or a record from an earlier layout; it is never filled in later and such a record can never receive an authoritative V0.38 completion).
    resolver_policy_ref: Optional[Ref] = None; created_ts: Optional[int] = None
    # BATCH 101: what the Gateway ITSELF verified about the Health reading at THIS decision, recorded ONLY with a Health pair: SOURCE_CONFIRMED (a Core snapshot the supplied Health source confirmed and bound to this dependency) or SHAPE_ONLY (a plain snapshot of the legacy harness). None = not recorded (a record from an earlier layout, or no Health pair). Authoritative completion rests on THIS stored fact, never on the reading Gateway's own configuration.
    health_evidence_class: Optional[str] = None
    # STEP 1 REVISION 1. rules_revision = the component rule set the decision was made under (RULESET_REVISION when decided through the settlement route; None = decided before/without it: such a record keeps its ORIGINAL interpretation and is never relabelled).
    # admission = governed first-admission time + S + certified lag (None where no settlement route). health_currentness = the point-of-use currentness result for the Health reading, recorded only with a Health pair (CURRENT / NOT_CURRENT / NOT_QUERIED): SOURCE_CONFIRMED proves issuance and exact dependency binding and says nothing about it.
    # outage_basis = how a Health-source outage at T was shown (only with HEALTH_OUTAGE_REASON). source_conflicts = names of historical facts whose owning sources contradicted each other (the fact is then NOT recorded and authoritative completion is held).
    rules_revision: Optional[str] = None; admission: Optional["AdmissionFacts"] = None; health_currentness: Optional[str] = None; outage_basis: Optional[str] = None; source_conflicts: Optional[tuple] = None
    # BATCH 103 (Manager review of 3a1391d8, items 2 and 3): three DIFFERENT facts are kept apart. due_point = the CERTIFIED settlement point T = fence + S (the evidence cutoff). resolver_observed_time (above) = on the settlement route the governed time port's ACTUAL reading when the resolver observed (a delayed worker records its own later reading; it is never T unless the clock really read T).
    # outage_reported_at = the governed reading taken when the Health source reported unavailability (only with HEALTH_OUTAGE_REASON); it is not T, not the admission reading and not the resolver observation, and a late report establishes nothing at T without attributable availability evidence for T.
    due_point: Optional[int] = None; outage_reported_at: Optional[int] = None
    # STEP 1 G1/G4 (8 Dec 2026): the request basis and causal-policy provenance of THIS decision (None = decided before / without a governed request basis: the record keeps its ORIGINAL interpretation and is never relabelled).
    request_semantics: Optional["RequestBasisFacts"] = None

@dataclass(frozen=True)
class AbsenceApplied:
    request_id: str; feature_id: bytes; feature_version: str; absence_handling_applied_ref: Ref
    resolver_policy_ref: Optional[Ref] = None      # P6: the exact governed resolver-policy reference this outcome was decided under (None = decided on the LEGACY ungoverned route, or a record from an earlier layout)

@dataclass(frozen=True)
class LateEvidence:
    """Immutable forensic evidence (V0.38 FORENSIC CLASSIFICATION) recorded BESIDE a stored outcome; it never rewrites the outcome. classification in GENUINE_LATE | SETTLEMENT_BREACH | RESOLVER_FAULT."""
    request_id: str; consumer_id: Optional[str]; fence: int; classification: str; available_asof: int; publish_log_position: int; watermark_position: int

@dataclass(frozen=True)
class Binding:
    request_id: str; entry: O.DeliveredFeatureEntry; delivered_feature_hash: bytes; fence: int
    resolver_policy_ref: Optional[Ref] = None      # P6: as for AbsenceApplied; it is NOT part of the delivered entry and does not enter delivered_feature_hash
    request_semantics: Optional["RequestBasisFacts"] = None      # STEP 1 G4: the exact request basis (mode, source/vintage basis) the delivered row was selected under; NOT part of the delivered entry and not of delivered_feature_hash. Records written before it decode with None and keep their original interpretation
    era: Optional[str] = None      # the delivered row's era marking (Contract V0.38 Backfill/Live Era Disclosure); NOT part of the delivered entry or its hash; records written before it decode with None

@dataclass(frozen=True)
class RowReadCoverage:
    """Manager 8 Dec (finding 1): AFFIRMATIVE coverage statement from the OWNING eligible-row source for ONE dependency. `key` = (feature_id, feature_version, instrument_id, timeframe_id) of an identity the source itself publishes under; `cursor_seq`/`cursor_ref` = the source cursor/basis (the committed journal head) a COMPLETE read of the source was taken at. Derived by the owning source from its own read (SimulationPublicationPath.feed), never attested by a caller and never derived by the Gateway from its own (possibly unloaded) row view. The read is complete through the cursor, so it covers any fence: a later commit moves the head and makes the statement stale."""
    key: tuple; cursor_seq: int; cursor_ref: object
@dataclass(frozen=True)
class EraDisclosurePolicy:
    """SUPPLIED selection of Contract V0.38 'Backfill / Live Era Disclosure' for a Gateway/issuer: `contract_ref` = the selected contract reference it applies under (supplied, never inferred); `availability_material` = the SUPPLIED determination that availability performance is scientifically material (the Contract's condition for the live-era miss-rate disclosure). Neither is defaulted: no policy supplied = the earlier behaviour."""
    contract_ref: object; availability_material: bool
ERAS = ("LIVE", "BACKFILL")      # labelled FIXTURE vocabulary of the per-row era marking (the Contract names backfill-era and live-era values; it defines no enum)

H2_PINNED_KEYS = ("CONSUMER_BINDING_ID", "CONTEXT_REQUIREMENT_CLASS", "SOURCE_AVAILABILITY_STATE", "COVERAGE_STATE", "EVENT_PRESENCE_STATE", "COVERAGE_BASIS", "REQUESTED_WINDOW_START", "REQUESTED_WINDOW_END", "EVENT_RECORD_REFS", "AVAILABLE_ASOF",
                  "APPLICABILITY_MAP_ID", "APPLICABILITY_MAP_VERSION", "OPTIONAL_DEGRADED_POLICY_REF", "PRIOR_COVERAGE_OBJECT_REF")      # == v038.H2_REQUIRED + the four optional pinned keys (pinned by a test)
class SimulatedGateway:
    """Resolves dependencies at a consumer fence and stores each outcome ONCE (G4 idempotent, G5/G6 immutable)."""
    def __init__(self, tables: CodeTables, status, watermark: int = 0, allow_uncommitted_status: bool = False, health_source=None, allow_shape_only_health: bool = False, allow_simulation_status: bool = False):
        """status must be a committed-journal projection (tracker.status_projection.StatusProjection, `authoritative` True). A bare in-memory ChainStatusAuthority
        is NOT consumer-authoritative: it is accepted only when allow_uncommitted_status=True (tests/simulation), never by default."""
        self.t, self.status, self.watermark = tables, status, watermark
        self.allow_uncommitted_status = allow_uncommitted_status
        self.allow_simulation_status = allow_simulation_status      # R37: a SIMULATION-class committed projection is consumed only by a Gateway that opted in explicitly
        self.health_source = health_source                    # object with confirm_snapshot(snapshot)->bool (the Core that issued the snapshot); no source => Core snapshots are NOT confirmable and are denied
        self.allow_shape_only_health = allow_shape_only_health  # LEGACY shape-only harness switch: a plain HealthSnapshot proves nothing about any subject. Default False: denied.
        self.cross_instrument = None                            # R36: optional gateway.cross_instrument.CrossInstrumentPolicy; with `target_instrument` given and no policy/grant the dependency is DENIED (default cross-instrument deny)
        self.request_manifests = None                           # R56: optional gateway.consumer_request.ManifestRegistry (issued-request correlation checked before any resolve effect)
        self.policy_registry = None                             # Step 1: SUPPLIED registry port (`entries_for`); None = no admitted registry (new decisions are not policy-checked, authoritative completion is refused)
        self.resolver_policy_ref = None                         # the exact reference of the adopted resolver policy this Gateway decides under (set with `set_policy_authority`)
        self.settlement = None                                  # Step 1 rev 1: SUPPLIED SettlementPolicy (S, certified lag). BATCH 103: None no longer selects the pre-rev-1 route for a FRESH governed identity (it holds SETTLEMENT_NOT_WIRED_HELD); only a gateway explicitly scoped with `scope_legacy_fixture` decides without settlement (labelled: rules_revision None)
        self.health_escalation = None                           # Step 1 rev 1: SUPPLIED operational Health escalation port (`emit(HealthEscalation)`); needed before an outage refusal may be recorded
        self.final_store = None                                 # R35: optional v038.FinalResolutionStore; `resolve_window` is the ONLY path that uses it
        self.binding_registry = None                           # R55 E09-M1: optional gateway.binding_registry.FinalBindingRegistry (one final immutable H1 object per CBID)
        self._window_outcome: Dict[object, object] = {}       # identity -> the durably CONFIRMED outcome object
        self._window_issued: Dict[tuple, object] = {}         # (consumer_id, request_id) -> confirmed outcome; consumer-local namespace, never mixed with the legacy request-id cache
        self.rows: Dict[tuple, list] = {}
        self.era_policy = None                                  # Manager 8 Dec (finding 2): SUPPLIED EraDisclosurePolicy; None = the contract is not selected here and nothing changes
        self._rows_epoch = 0                                    # bumps on every publish: a coverage recorded before a later publish no longer describes the loaded view
        self.row_coverage: Dict[tuple, tuple] = {}              # dependency key -> (RowReadCoverage, epoch it was recorded at)
        self._outcomes: Dict[str, object] = {}
        self._later_lineage: Dict[str, list] = {}
        self._late_evidence: Dict[tuple, list] = {}
    def publish(self, row: PublishedRow):
        k = (row.feature_id, row.feature_version, row.instrument_id, row.timeframe_id)
        self.rows.setdefault(k, []).append(row); self._rows_epoch += 1
    def set_era_policy(self, policy):
        if type(policy) is not EraDisclosurePolicy or type(policy.contract_ref) is not Ref or type(policy.availability_material) is not bool: raise Refusal("era policy", code="ERA_POLICY_INVALID")
        self.era_policy = policy
    def live_era_report(self, match, due_of):
        """Contract V0.38 'Backfill / Live Era Disclosure', counting at the OWNING row store over SUPPLIED terms: `match(row)` selects the exact scoped cohort (the caller derives it from the delivered rows' own key/step/projection); `due_of(row)` is the supplied punctuality deadline. Only LIVE-era rows count toward punctual availability (miss = visible after its due); BACKFILL rows never prove original availability, and a BACKFILL EVENTUAL value is listed as not-evidence; unmarked rows are reported, never silently counted."""
        live = missed = bf = bfe = un = 0
        gov = self.unverified_rows_fixture_scope is None      # governed report: ONLY rows of the owning committed journal, in a complete correctly-bucketed cache, are evidence (Manager 8 Dec, live_era_report)
        if gov:
            _o = self._committed_order()
            if _o is None or not self._cache_holds_committed_population(): raise Refusal("rows", code="ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD")
        _acc = set()
        for k, rows in self.rows.items():
            for r in (rows if gov else dict.fromkeys(rows)):
                if gov:      # validate the correct bucket and TYPE-EXACT committed membership FIRST, then deduplicate accepted fingerprints (never Python-equal raw rows: 3.0 == 3)
                    if k != (r.feature_id, r.feature_version, r.instrument_id, r.timeframe_id): continue
                    _fp = repr(self._row_fingerprint(r))
                    if _fp not in _o[0] or _fp in _acc: continue
                    _acc.add(_fp)
                if not match(r): continue
                e = getattr(r, "era", None)
                if e == "LIVE":
                    live += 1; d = due_of(r)
                    if not is_ts_(d) or not is_ts_(r.visible_at): raise Refusal("due", code="ERA_LIVE_MISS_RATE_UNAVAILABLE_HELD")
                    missed += 1 if r.visible_at > d else 0
                elif e == "BACKFILL": bf += 1; bfe += 1 if r.data_vintage_mode == "EVENTUAL" else 0
                else: un += 1
        return dict(live_rows=live, live_missed=missed, backfill_rows=bf, backfill_eventual_not_evidence=bfe, unmarked_rows=un)
    @staticmethod
    def _row_fingerprint(r):
        return (r.feature_id.hex(), r.feature_version, r.quant_manifest_hash.hex(), r.instrument_id.hex(), r.timeframe_id.hex(), r.materialization_version, r.step_index, r.event_time, r.logical_encoding_version,
                r.published_projection_name, r.published_projection_bits.hex(), r.published_projection_hash.hex(), r.data_vintage_mode, r.available_asof, r.visible_at, getattr(r, "era", None),
                *(None if x is None else [x.ref_type, x.target_id.hex(), x.target_version.hex(), None if x.target_hash is None else x.target_hash.hex()] for x in (r.fit_generation_ref, r.source_or_causal_policy_ref, r.canonical_transition_ref)))
    def _journal_row_fingerprints(self):
        """The row facts of the AUTHORITATIVE committed status journal this Gateway reads, as fingerprints (sorted), or None when they cannot be read as complete row facts (a journal that is not a simulation publication journal, an unreadable or foreign record). Read from the committed records themselves, never from any caller."""
        try:
            st = self.status; j = st._j
            if getattr(st, "simulation", False) is not True: return None
            h = j.head(); out = []
            for rec in (j.read_from(1) if h.seq else []):
                if rec.kind != "SIM_STATUS_FACT": return None
                w = json.loads(rec.body_json)["row"]
                out.append((w["feature_id"], w["feature_version"], w["quant_manifest_hash"], w["instrument_id"], w["timeframe_id"], w["materialization_version"], w["step_index"], w["event_time"], w["logical_encoding_version"],
                            w["published_projection_name"], w["published_projection_bits"], w["published_projection_hash"], w["data_vintage_mode"], w["available_asof"], w["visible_at"], w.get("era"), w["fit_generation_ref"], w["source_or_causal_policy_ref"], w["canonical_transition_ref"]))
            return out      # journal (read) ORDER: the Gateway's selection fallback is order-dependent, so order is part of the comparison
        except Exception: return None
    unverified_rows_fixture_scope: Optional[str] = None      # Manager 8 Dec (row delivery): a non-empty LABEL = a bounded FIXTURE gateway whose rows are literal (no readable owning journal) and which is explicitly scoped as such; the default (None) is the governed behaviour
    def scope_unverified_rows_fixture(self, label: str):
        """Explicit, labelled opt-in for a fixture gateway to decide SETTLED windows over literal rows when no owning committed journal can be read. Never selected by default, never used by the composed publication routes."""
        if not isinstance(label, str) or not label: raise Refusal("label", code="UNVERIFIED_ROWS_FIXTURE_SCOPE_LABEL_REQUIRED")
        self.unverified_rows_fixture_scope = label
    def _committed_order(self):
        """(set of row fingerprints (repr), {identity key: [repr in committed journal order]}) of the AUTHORITATIVE committed journal, cached per committed head; None when the owning rows cannot be read as complete row facts (a failed read is never cached)."""
        h = self._status_head()
        if h is None: return None
        c = getattr(self, "_crs", None)
        h = (h, id(self.status))      # keyed by the committed head AND the status source object (a swapped source never reuses the other's set)
        if c is not None and c[0] == h: return c[1]
        fps = self._journal_row_fingerprints()
        if fps is None: return None
        by = {}
        for x in fps: by.setdefault((x[0], x[1], x[3], x[4]), {})[repr(x)] = None
        v = (frozenset(repr(x) for x in fps), {k: list(d) for k, d in by.items()})
        self._crs = (h, v); return v
    def _committed_row_set(self):
        o = self._committed_order(); return None if o is None else o[0]
    def _verified_cache(self):
        """{identity key: [row fingerprints (repr) in CACHE order]} of the cached rows that (a) sit in the bucket of their OWN identity and (b) are rows of the committed journal; None when not provable."""
        o = self._committed_order()
        if o is None: return None
        out = {}
        try:
            for k, v in self.rows.items():
                for r in v:
                    if k != (r.feature_id, r.feature_version, r.instrument_id, r.timeframe_id): continue      # a row in a neighbouring bucket is not where selection looks: it does not count
                    fp = self._row_fingerprint(r); rp = repr(fp)
                    if rp in o[0]: out.setdefault((fp[0], fp[1], fp[3], fp[4]), {})[rp] = None
        except Exception: return None
        return {k: list(d) for k, d in out.items()}
    def _cache_holds_committed_population(self):
        """The cache holds EVERY committed row in its correct identity bucket and in committed (journal) order for each bucket (selection fallbacks are order-dependent)."""
        o = self._committed_order(); vc = self._verified_cache()
        return o is not None and vc is not None and all(vc.get(k) == lst for k, lst in o[1].items())
    def load_owned_rows(self, rows, cursor_seq, cursor_ref):
        """Rows loaded from the OWNING source's read at a cursor. Loading rows is ordinary and always happens; COVERAGE is derived only when the handoff is shown to BE the committed population (Manager 8 Dec; independent review HIGH): the cursor must equal the head of the authoritative committed status journal this Gateway reads, AND the handed rows' full content fingerprints, in order, must equal the row facts RE-READ from that committed journal (so duplicate padding, other-identity padding, withheld rows padded to the right count, and altered content all fail). Coverage is then stated only for the identities the rows carry. An incomplete, padded, stale or unverifiable handoff loads its rows and states no coverage; where the status journal cannot be read as complete row facts (not a simulation publication journal) no coverage results (a real provider/custody input, not assumed)."""
        rows = list(rows)
        h = self._status_head(); theirs = self._journal_row_fingerprints() if h is not None else None
        if theirs is None:      # the owning journal cannot be read as row facts: the rows are loaded as before (bounded fixture/legacy scope), NO coverage; the governed settled route will not decide over them without an explicit fixture scope
            for r in rows: self.publish(r)
            return len(rows)
        try: mine = [self._row_fingerprint(r) for r in rows]
        except Exception: return 0
        if repr(mine) != repr(theirs) or type(cursor_seq) is not int or isinstance(cursor_seq, bool) or (cursor_seq, cursor_ref) != h: return 0      # an UNVERIFIED handoff never enters the candidate population (independent/Manager 8 Dec): neither rows nor coverage
        for r in rows: self.publish(r)
        for key in dict.fromkeys((r.feature_id, r.feature_version, r.instrument_id, r.timeframe_id) for r in rows): self._record_row_coverage(RowReadCoverage(key, cursor_seq, cursor_ref))
        return len(rows)
    def _record_row_coverage(self, cov):
        """Private recorder (fixtures that need a specific statement call it explicitly). Recorded against the current row-view epoch; any later direct publish makes it stale."""
        if type(cov) is not RowReadCoverage or type(cov.key) is not tuple or len(cov.key) != 4 or type(cov.cursor_seq) is not int or isinstance(cov.cursor_seq, bool): raise Refusal("coverage", code="ROW_READ_COVERAGE_INVALID")
        self.row_coverage[cov.key] = (cov, self._rows_epoch)
    def _row_coverage_proves(self, key, fence):
        """True only for coverage of THIS dependency, through at least this fence, taken at the CURRENT status-journal head, over the CURRENT loaded row view. Absent/unreadable/partial/stale/foreign -> False."""
        try:
            got = self.row_coverage.get(key)
            if got is None: return False
            cov, ep = got; h = self._status_head()
            return h is not None and ep == self._rows_epoch and cov.key == key and is_ts_(fence) and (cov.cursor_seq, cov.cursor_ref) == h
        except Exception: return False
    def set_watermark(self, w: int): self.watermark = w
    def set_policy_authority(self, registry_port, resolver_policy_ref):
        """Wire the SUPPLIED registry port and the exact adopted resolver-policy reference (`tracker.gateway.resolver` v1). Nothing is looked up here and no instance is created."""
        from . import resolver_policy as RP
        if registry_port is None or not callable(getattr(registry_port, "entries_for", None)): raise Refusal("registry port", code="GOVERNED_REF_PORT_NOT_SUPPLIED_HELD")
        if type(resolver_policy_ref) is not Ref or resolver_policy_ref.ref_type != RP.RESOLVER_POLICY_REF_TYPE or resolver_policy_ref.target_id != RP.RESOLVER_POLICY_ID.encode() or resolver_policy_ref.target_version != RP.RESOLVER_POLICY_VERSION.encode():
            raise Refusal("resolver policy ref", code="RESOLVER_POLICY_REF_NOT_THE_ADOPTED_ONE")
        self.policy_registry, self.resolver_policy_ref = registry_port, resolver_policy_ref
    legacy_fixture_scope: Optional[str] = None      # BATCH 103 item 1: a non-empty LABEL = this gateway is explicitly scoped as a legacy (pre-settlement) fixture; the default (None) is the governed behaviour
    def scope_legacy_fixture(self, label: str):
        """Explicit, labelled opt-in for a legacy/fixture gateway to decide FRESH windows without a settlement policy (decisions then carry rules_revision None and keep the earlier interpretation). Never selected by a missing port, never by the ordinary composition/factory default."""
        if not isinstance(label, str) or not label: raise Refusal("label", code="LEGACY_FIXTURE_SCOPE_LABEL_REQUIRED")
        self.legacy_fixture_scope = label; return self
    def set_settlement_authority(self, policy):
        """Wire the SUPPLIED settlement inputs (S and the certified lag it covers). From here every NEW window decision goes through governed first admission and the F / T rules (resolve_window). Nothing is looked up, defaulted or certified here."""
        if type(policy) is not SettlementPolicy: raise Refusal("settlement policy", code="SETTLEMENT_POLICY_NOT_SUPPLIED_HELD")
        self.settlement = policy
    @property
    def issuance_class(self):
        """GOVERNED = a registry port and the adopted policy reference are wired: every NEW decision must verify them. LEGACY_UNGOVERNED_SYNTHETIC = none wired (the supported simulation/test route): outcomes carry no policy reference, are never authoritative and are not governed issuance."""
        return "GOVERNED" if self.policy_registry is not None else "LEGACY_UNGOVERNED_SYNTHETIC"
    def _select_policy(self, entry):
        """A NEW decision's policy step, BEFORE any pin or evaluation. GOVERNED: the CURRENT entry for the adopted resolver policy AND the CURRENT entry for the dependency's temporal contract must each verify exactly; ANY failure (unknown, unversioned, ambiguous, inconsistent, stale, revoked, unverifiable) refuses the new decision and nothing is stored or published.
        A temporal reference that is not a Ref (including None) is not a governed reference: governed issuance refuses it. LEGACY_UNGOVERNED_SYNTHETIC returns None (no reference is stored). A committed outcome never reaches here (retries and replay return the stored outcome without a registry read)."""
        if self.policy_registry is None: return None
        from . import resolver_policy as RP
        sel = RP.select_resolver_policy(self.policy_registry, self.resolver_policy_ref)
        tref = getattr(entry, "temporal_ref", None)
        if type(tref) is not Ref: raise Refusal("temporal ref", code="GOVERNED_REF_MALFORMED")
        RP.require_current_ref(self.policy_registry, tref)
        return sel
    def _receipt_known(self, identity):
        """True when a first-admission receipt exists for this identity (or cannot be ruled out: an unreadable store fails closed)."""
        fs = self.final_store
        try: return fs.admission_fence_of(identity) is not None or fs.admission_basis_of(identity) is not None
        except Exception: return True
    def _first_basis_unproven(self, identity, prior, basis):
        """Item 2 (continuity): the request basis is attached to the decision ONLY if it is the one supplied at the FIRST arrival. Proven when this call IS the first arrival (no receipt yet) or when the pin written with the first arrival is the one in force; a receipt that already exists with NO pin (a hold or a failed pin write before the basis was recorded, in this or another process) or a pin written by a later attempt cannot prove which basis was first: the basis is then held, never replaced."""
        if basis is None or self.settlement is None: return False
        if prior is None:
            try: unrec = bool(self.final_store.was_unreceipted(identity))      # an EARLIER attempt left a durable unreceipted marker: this attempt is not provably the first
            except Exception: unrec = True      # fail closed: an unreadable marker is not proof that this is the first attempt
            return self._receipt_known(identity) or unrec
        try: f = self.final_store.facts_of(identity)
        except Exception: return True
        return bool(isinstance(f, dict) and f.get("basis_unproven"))
    def _check_h1_policy(self, request_id, h1, governed):
        """GOVERNED new window with an H1 handoff: the H1's own resolver-policy ID must be the adopted policy's ID (Contract V0.38 H1 RESOLVER_POLICY_ID; P6) BEFORE the pin, the outcome or the H1 is written."""
        if governed and h1 is not None:
            from . import resolver_policy as _RP
            _hid = h1.get("RESOLVER_POLICY_ID")
            if type(_hid) is not str or _hid != _RP.RESOLVER_POLICY_ID: raise Refusal(request_id, code="H1_RESOLVER_POLICY_ID_DIFFERS_FROM_SELECTED_POLICY")
    def _request_semantics(self, basis, entry, identity):
        """G1/G4 at a NEW decision: build the `RequestBasisFacts` to record. The causal-policy reference the exact request/manifest pins is read back from the admitted registry by its FULL identity and must be bound by that registry to the causal-policy ROLE and to this consumer, dependency, scope and window. Candidates by origin: the manifest/request binding's own reference, the entry's vintage reference (ONLY when the basis names that origin) or the causal link the registry holds on the bound temporal contract (ONLY when the basis names that origin). A second supplied representation must agree.
        Anything missing, ambiguous, revoked, unknown, wrong-role, unbound or unverifiable records the compact refusal with `causal_hold` and NO reference: authoritative completion is then held. A mode word, a resolver-policy ID, an arbitrary vintage artifact or a placeholder is never a causal policy. No dependency or Health work happens here."""
        from . import request_basis as RB, resolver_policy as RP
        if basis.held: return RequestBasisFacts(basis_held=basis.held, causal_origin="REQUEST", query=basis.query if type(basis.query) is str else None, purpose=basis.purpose if type(basis.purpose) is str else RB.PURPOSE_AS_KNOWN, basis_origin=basis.origin if type(basis.origin) is str else None, revision=RB.SEMANTICS_REVISION)
        ref = None; hold = None; sref = None; shold = None
        try:
            cands = []      # EVERY supplied representation of the causal reference: the request/manifest's own, the entry vintage ref (only when the basis names that origin), the registry's link on the bound temporal contract (only when named), and the explicit second representation. They must all agree.
            if basis.causal_policy_ref is not None: cands.append(basis.causal_policy_ref)
            if basis.causal_origin == "ENTRY_VINTAGE_REF" and getattr(entry, "vintage_ref", None) is not None: cands.append(entry.vintage_ref)
            if basis.causal_origin == "TEMPORAL_CONTRACT_LINK":
                tref = getattr(entry, "temporal_ref", None)
                if type(tref) is not Ref: raise Refusal("temporal ref", code="GOVERNED_REF_MALFORMED")
                link = RP.lookup_exact(self.policy_registry, tref).causal_link if self.policy_registry is not None else None
                if link is not None: cands.append(link)
            if basis.second_causal_policy_ref is not None: cands.append(basis.second_causal_policy_ref)
            if not cands: raise Refusal("causal ref", code="CAUSAL_POLICY_REQUEST_REFERENCE_ABSENT_HELD")
            if len(set(cands)) > 1: raise Refusal("causal ref", code="CAUSAL_POLICY_REPRESENTATIONS_DISAGREE")
            if self.policy_registry is None: raise Refusal("registry", code="GOVERNED_REF_PORT_NOT_SUPPLIED_HELD")
            sub = RP.causal_subject(getattr(identity, "consumer_id", None), entry.feature_id, entry.feature_version, getattr(identity, "scope", None), getattr(identity, "window_fence_id", None), getattr(identity, "manifest_or_dataset_binding_id", None))
            ref = RP.lookup_causal(self.policy_registry, cands[0], sub).ref
        except Refusal as e: hold = e.code; ref = None
        except Exception: hold = "CAUSAL_POLICY_VERIFICATION_RAISED_HELD"; ref = None      # a registry answer that breaks the port contract is a hold, never a raw exception after the pin
        if basis.source_vintage_ref is not None:      # F3: the governed source/vintage basis is verified like any governed reference (admitted, unique, hash-consistent); an unverified one is NOT recorded as a basis
            try:
                if self.policy_registry is None: raise Refusal("registry", code="GOVERNED_REF_PORT_NOT_SUPPLIED_HELD")
                sref = RP.lookup_source(self.policy_registry, basis.source_vintage_ref, RP.causal_subject(getattr(identity, "consumer_id", None), entry.feature_id, entry.feature_version, getattr(identity, "scope", None), getattr(identity, "window_fence_id", None), getattr(identity, "manifest_or_dataset_binding_id", None))).ref
            except Refusal as e: shold = e.code; sref = None
            except Exception: shold = "SOURCE_VINTAGE_VERIFICATION_RAISED_HELD"; sref = None
        return RequestBasisFacts(mode=basis.mode, source_vintage_ref=sref, request_causal_policy_ref=ref, causal_origin="REQUEST", causal_ref_origin=basis.causal_origin, query=basis.query, purpose=(basis.purpose if basis.purpose is not None else RB.PURPOSE_AS_KNOWN), basis_origin=basis.origin, causal_hold=hold, revision=RB.SEMANTICS_REVISION, source_hold=shold)
    def outcome(self, request_id, consumer_id=None):
        """Request-id keyed outcomes (legacy `resolve`) are global to this Gateway. WINDOW outcomes are consumer-local (H1: REQUEST_ID is consumer-local) and are visible only through a consumer-qualified read and only after the durable final store confirmed them."""
        if consumer_id is not None:
            o = self._window_issued.get((consumer_id, request_id))
            if o is not None: return o
        return self._outcomes.get(request_id)
    def later_lineage(self, request_id): return tuple(self._later_lineage.get(request_id, ()))

    def _store(self, request_id, outcome):
        self._outcomes[request_id] = outcome
        return outcome

    def resolve(self, request_id: str, entry: DependencyEntry, instrument_id: bytes, timeframe_id: bytes, step_index: int,
                fence: int, health: HealthSnapshot, require_current: bool = True, data_vintage_mode: Optional[str] = None,
                observed_at: Optional[int] = None, target_instrument: Optional[bytes] = None, consumer_id: Optional[str] = None):
        self._check_request_authority(request_id, consumer_id, entry, instrument_id, timeframe_id, target_instrument)
        done = self._outcomes.get(request_id)
        if done is not None:                                         # G4: retry returns the identical stored outcome
            return done
        if self.legacy_fixture_scope is None: raise Refusal(request_id, code="LEGACY_REQUEST_ID_ROUTE_NOT_SCOPED_HELD")      # BATCH 104: this request-id route has NO admission, fence gate or settlement. It is a bounded legacy fixture route: a FRESH evaluation through it holds unless the gateway was explicitly scoped (`scope_legacy_fixture`); replay of an already stored outcome (above) is unchanged. Governed callers use `resolve_window`
        sel = self._select_policy(entry)
        return self._compute(request_id, entry, instrument_id, timeframe_id, step_index, fence, health, require_current, data_vintage_mode, observed_at, self._store, target_instrument, consumer_id, resolver_policy_ref=sel)

    def _check_request_authority(self, request_id, consumer_id, entry, instrument_id, timeframe_id, target_instrument, fence=None):
        """Contract V0.38 H1: CONSUMER_ID = FW | ML | 'other authorized consumer'. No governed grant for any other consumer is supplied to, or checkable by, this issuer (a registered request manifest names a requester; it is NOT a grant),
        so a consumer other than FW/ML is refused BEFORE any outcome lookup, pin, evaluation or binding, whether or not its request is registered. FW, ML and the unlabelled legacy path (consumer_id None) are unchanged."""
        if consumer_id is not None and consumer_id not in ("FW", "ML"):
            raise Refusal(repr(consumer_id), code="CONSUMER_NOT_AUTHORIZED_NO_GOVERNED_GRANT")
        if self.request_manifests is not None:
            try: return self.request_manifests.check(request_id, consumer_id, entry, instrument_id, timeframe_id, target_instrument, **({} if fence is None else {"fence": fence}))
            except (Refusal, IntegrityFailure): raise      # (review 8 Dec L2: corruption is definitive, never 'retry later') a DEFINITIVE answer of the governed registry (rejected / missing manifest where one is required): refused before any pin, outcome or binding
            except Exception as _le: raise Refusal(request_id, code="CONSUMER_REQUEST_MANIFEST_LOOKUP_UNAVAILABLE_HELD") from _le      # O-24 (Manager 8 Dec): a registry that could not ANSWER is a TECHNICAL hold (typed, retryable, nothing committed); it is never a rejection, an absence or a purpose      # the governed request manifest (None where the registry holds none for this request): the owning source of the target consumer on routes without an H1

    def _status_head(self):
        """(position, reference) of the Tracker status log the resolver can see, only from an AUTHORITATIVE committed-journal projection that exposes its built head; otherwise None (explicitly absent). Not the currentness watermark."""
        st = self.status
        try:
            h = getattr(st, "built_head", None)
            if h is None or st.authoritative is not True: return None
            pos, ref = h.seq, h.hash
        except Exception: return None
        if type(pos) is not int or pos < 0 or type(ref) not in (str, bytes): return None
        return pos, ref

    def _compute(self, request_id, entry, instrument_id, timeframe_id, step_index, fence, health, require_current, data_vintage_mode, observed_at, _sink, target_instrument=None, consumer_id=None, ctx=None, resolver_policy_ref=None, settle=None, sem=None, basis=None, as_known_only=False):
        """Pure evaluation of one dependency at a fence. `_sink(request_id, outcome)` is the ONLY place an outcome is published: `resolve` passes the request-id cache; `resolve_window` passes an identity function so a provisional outcome is NOT visible to any consumer until the durable final store has confirmed it (R36)."""
        from ..timestamps import is_ts as _ists
        def _x(v, t): return v if type(v) is t else None
        ev = dict(consumer_id=_x(consumer_id, str), step_index=_x(step_index, int), data_vintage_mode=_x(data_vintage_mode, str), vintage_ref=_x(entry.vintage_ref, Ref), instrument_id=_x(instrument_id, bytes),
                  timeframe_id=_x(timeframe_id, bytes), temporal_ref=_x(entry.temporal_ref, Ref), resolver_observed_time=((settle["now"] if _ists(settle["now"]) else None) if settle is not None else (observed_at if _ists(observed_at) else None)), resolver_policy_ref=_x(resolver_policy_ref, Ref))      # evidence actually held; None where not supplied
        for _k, _t in (("target_consumer", str), ("manifest_or_dataset_binding_id", str), ("scope", str), ("window_fence_id", str)): ev[_k] = _x((ctx or {}).get(_k), _t)
        ev["source_conflicts"] = _x((ctx or {}).get("source_conflicts"), tuple) or None
        if sem is not None: ev.update(request_semantics=sem, source_or_causal_policy_ref=sem.request_causal_policy_ref)      # G1: with a request basis the REQUEST's causal policy is recorded; a selected row replaces it below with its own provenance
        if settle is not None: ev.update(rules_revision=settle["rules_revision"], admission=settle["admission"], due_point=settle["due"])      # Step 1 rev 1: decided through governed admission under S / the certified lag
        _h = self._status_head()
        if _h is not None: ev.update(status_log_position=_h[0], status_log_ref=_h[1])
        def nd(reason, **more):
            return _sink(request_id, NonDeliveryResolution(request_id, entry.feature_id, entry.feature_version, reason, fence, **dict(ev, **more)))
        from ..timestamps import is_ts
        if settle is not None and settle["late"]: return nd(LATE_ADMISSION_REASON)      # decision 3: a window first admitted at/after F: ONE REQUEST_AFTER_CUTOFF, NO dependency evaluation (no row, status or Health read below this line happens)
        if basis is not None and basis.held: return nd("REQUEST_VINTAGE_BASIS_UNRESOLVED")      # G4: a missing, unknown, ambiguous or conflicting request basis supplies no authoritative basis: compact fail-closed refusal, nothing evaluated
        if basis is not None and fence is not None:
            from . import request_basis as _RB
            _sr = _RB.semantic_refusal(basis)
            if _sr: return nd(_sr)      # AS_KNOWN(F) needs the original-as-observed basis; EVENTUAL/LATENESS/'latest' cannot establish what was available at the fence
        if not is_ts(fence):                                          # R56 Stage 2: a bool/float/NaN fence is not a timestamp; it must never select rows or admit a binding (fail closed, typed)
            return nd("FENCE_MALFORMED")
        if target_instrument is not None and target_instrument != instrument_id and not (self.cross_instrument is not None and self.cross_instrument.allows(consumer_id, target_instrument, instrument_id)):
            return nd("CROSS_INSTRUMENT_DENIED")                       # DOCX s7A: default cross-instrument access = DENY; explicit grant only
        if self.watermark < fence:                                   # G7: stale currentness/revocation watermark
            return nd("STALE_WATERMARK")
        _auth_unavail = False; _cache_incomplete = False
        try:
            cands = [r for r in self.rows.get((entry.feature_id, entry.feature_version, instrument_id, timeframe_id), [])
                     if r.step_index == step_index and r.published_projection_name == entry.expected_projection
                     and r.feature_id == entry.feature_id and r.feature_version == entry.feature_version and r.instrument_id == instrument_id and r.timeframe_id == timeframe_id]      # a row filed under another identity key is never this dependency's candidate (independent review F1)
            if settle is not None and self.unverified_rows_fixture_scope is None:      # Manager 8 Dec (row delivery) -- a gateway explicitly labelled as a literal-row FIXTURE keeps its bounded fixture behaviour; the default is governed: on the governed settled route ONLY rows of the owning committed journal can determine delivery, non-delivery or evidence; a direct cache publication or unverified handoff never does
                _cs = self._committed_row_set()
                if _cs is not None:
                    _pos = {rp: i for lst in self._committed_order()[1].values() for i, rp in enumerate(lst)}      # position in the owning journal's governed order, per identity
                    _seen = {}
                    for r in cands:
                        rp = repr(self._row_fingerprint(r))
                        if rp in _pos: _seen.setdefault(rp, r)
                    cands = [_seen[rp] for rp in sorted(_seen, key=_pos.get)]      # deduplicated, in COMMITTED order: re-publishing a cached row can never reorder the evidence (review 3 / observed-time finding)
                else: cands = []; _auth_unavail = True      # owning row authority cannot be read: NO row can determine delivery or absence; held below
                if _cs is not None and not self._cache_holds_committed_population(): _cache_incomplete = True      # the cache no longer holds every committed row: it cannot decide delivery, MULTIPLE_CANDIDATES or absence (review F2)
        except Exception as _re:
            if settle is None: raise
            raise Refusal(request_id, code="REQUIRED_DEPENDENCY_POPULATION_UNREADABLE_HELD") from _re      # an unreadable population is never an empty one
        if _cache_incomplete: raise Refusal(request_id, code="REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD")
        if not cands:
            if _auth_unavail and not (entry.requirement_class != OPTIONAL and self._status_head() is None): raise Refusal(request_id, code="REQUIRED_DEPENDENCY_ROW_AUTHORITY_UNAVAILABLE_HELD")      # never an applied absence or a REQUIRED absence over rows that could not be authorised
            if entry.requirement_class == OPTIONAL:                  # G9: only via the exact governed absence rule
                return _sink(request_id, AbsenceApplied(request_id, entry.feature_id, entry.feature_version, entry.absence_rule_ref, _x(resolver_policy_ref, Ref)))
            # necessary precondition, NOT a completeness proof (review 8 Dec M1): the head proves status-log visibility, not that self.rows is complete; a row-store completeness witness is an OPEN input
            if settle is not None and self._status_head() is None: raise Refusal(request_id, code="REQUIRED_DEPENDENCY_ABSENCE_POPULATION_UNPROVEN_HELD")
            if settle is not None and self.unverified_rows_fixture_scope is None and not self._cache_holds_committed_population(): raise Refusal(request_id, code="REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD")      # the loaded cache lost/changed a committed row after coverage was stated: absence over it is unproven
            if settle is not None and not self._row_coverage_proves((entry.feature_id, entry.feature_version, instrument_id, timeframe_id), fence): raise Refusal(request_id, code="REQUIRED_DEPENDENCY_ROW_COVERAGE_UNPROVEN_HELD")      # Manager 8 Dec: a readable head proves visibility of the status event, NOT that the eligible-row population was read; affirmative owning-source coverage at this dependency/fence/cursor or HOLD      # Manager 8 Dec (population proof): on the settled route a DEFINITIVE absence is recorded only when the owning source proves the population complete for this dependency/scope/fence under the certified visibility rule (S certified at admission + the resolver's status-log visibility at T from an AUTHORITATIVE committed-journal projection). An empty or unreadable result alone is not that proof: a TECHNICAL hold (no final record, retryable), never a permanent absence claim
            return nd("REQUIRED_DEPENDENCY_ABSENT")                  # G3
        eligible = [r for r in cands if r.available_asof < fence]     # R36 (DOCX s7A RESOLVER DETERMINISM): select among the CAUSALLY VALID candidates, never by registration order; the last-published row may be a later (excluded) one
        distinct = list(dict.fromkeys(eligible))
        if len(distinct) > 1: return nd("MULTIPLE_CANDIDATES")          # materially non-equivalent valid candidates and NO governed deterministic tie-break exists in any source read: REQUIRE_EXPLICIT_SELECTION, never a silent pick
        row = distinct[0] if distinct else cands[-1]
        ev.update(observed_available_asof=row.available_asof, dependency_ref=row.canonical_transition_ref)
        if sem is None: ev.update(source_or_causal_policy_ref=_x(row.source_or_causal_policy_ref, Ref))      # legacy route (no request basis): the selected row's own facts, as before
        elif distinct:
            _tr = ("GOVERNED_REF_UNVERIFIABLE", "CAUSAL_POLICY_VERIFICATION_RAISED_HELD", "SOURCE_VINTAGE_VERIFICATION_RAISED_HELD", "GOVERNED_REF_PORT_NOT_SUPPLIED_HELD")
            if sem.causal_hold in _tr or sem.source_hold in _tr: raise Refusal(str(sem.causal_hold or sem.source_hold), code="REQUEST_CAUSAL_POLICY_VERIFICATION_UNAVAILABLE_HELD")      # re-review M2: a registry that could not ANSWER is a retryable technical hold (no final record), exactly like the same fault in `_select_policy`; only a DEFINITIVE negative answer is a final refusal
            if sem.causal_hold == "CAUSAL_POLICY_REQUEST_REFERENCE_ABSENT_HELD" and basis.origin != _RB_PURPOSE_ONLY: return nd("REQUEST_CAUSAL_POLICY_REFERENCE_ABSENT")      # O-13: missing REQUIRED causal evidence cannot authorize delivery; only a row whose causal provenance is verified against a pinned, role-bound request reference is accepted (a basis that carries only the manifest purpose claims no causal policy)
            if (sem.causal_hold and sem.causal_hold != "CAUSAL_POLICY_REQUEST_REFERENCE_ABSENT_HELD") or sem.source_hold: return nd("REQUEST_CAUSAL_POLICY_UNVERIFIED")      # review F1: a request that PINNED a causal reference (or source/vintage basis) that did not verify cannot be shown compatible with the row: fail closed, never deliver. A basis that pins NO causal reference has nothing to be incompatible with.
            # G1: a row the Gateway SELECTED keeps its OWN causal reference, which must be compatible with the governed request; an ineligible row was never selected, so the REQUEST policy stays the recorded one
            if sem.request_causal_policy_ref is not None and _x(row.source_or_causal_policy_ref, Ref) != sem.request_causal_policy_ref: return nd("ROW_CAUSAL_POLICY_INCOMPATIBLE_WITH_REQUEST")
            ev.update(source_or_causal_policy_ref=_x(row.source_or_causal_policy_ref, Ref), request_semantics=replace(sem, causal_origin="EVALUATED_ROW"))
        # O-6 (Manager 8 Dec): AUTHORITY failures that are proven by the status SOURCE itself (a simulated, uncommitted or unclassified carrier) are decided from evidence admissible at the fence and BEFORE any delay classification: they cannot be explained away as ordinary lateness. Anything that needs the row's own CONTENT (vintage mode) or the row's status stays after visibility: a row not yet visible to the resolver is post-fence data and cannot prove a pre-fence fault.
        cls = getattr(self.status, "carrier_class", None)                # R38: class is derived from the actual carrier by the projection (read-only); a missing/foreign class is NEVER defaulted to qualified
        if cls == "SIMULATION" or getattr(self.status, "simulation", False) is True:
            if not self.allow_simulation_status: return nd("STATUS_SOURCE_SIMULATION_NOT_ALLOWED")   # fail closed: a simulated committed status is not consumer authority for a Gateway that did not opt in
        if not getattr(self.status, "authoritative", False) and not self.allow_uncommitted_status:
            return nd("STATUS_SOURCE_NOT_COMMITTED_PROJECTION")      # fail closed: a direct append is not consumer authority
        if cls not in ("QUALIFIED", "SIMULATION") and not self.allow_uncommitted_status:
            return nd("STATUS_SOURCE_CLASS_UNKNOWN")                  # R38: an authoritative-looking object with no derived carrier class is never defaulted to qualified
        if row.available_asof >= fence:                              # G1: equality at the fence is excluded
            return nd("NOT_AVAILABLE_BEFORE_FENCE") if entry.requirement_class == REQUIRED else _sink(
                request_id, AbsenceApplied(request_id, entry.feature_id, entry.feature_version, entry.absence_rule_ref, _x(resolver_policy_ref, Ref)))
        obs = fence if observed_at is None else observed_at         # V0.38: resolver observes at fence + SETTLEMENT_DELAY
        if row.visible_at >= obs:                                    # not visible to the resolver: causal set NOT widened
            return nd("LATE_VISIBILITY")
        if data_vintage_mode is not None and row.data_vintage_mode != data_vintage_mode:
            return nd("DATA_VINTAGE_MODE_MISMATCH")
        if as_known_only and data_vintage_mode is None and basis is None and row.data_vintage_mode != _RB_ORIGINAL: return nd("DATA_VINTAGE_MODE_MISMATCH")      # re-review HIGH-2: the admitted manifest is AS-KNOWN and the caller named no mode: the delivered row must be the ORIGINAL as-observed one (nothing is recorded: a legacy call keeps its bytes)
        mv = (row.feature_id, row.feature_version, row.instrument_id, row.timeframe_id, row.materialization_version)
        try:
            st = self.status.status_at(mv, fence)
        except Refusal:
            return nd("STATUS_PROJECTION_UNAVAILABLE")
        if st is None:
            return nd("NO_STATUS_AUTHORITY_FACT")                    # fail closed on the unread
        if require_current and st.status != CURRENT:
            return nd("CHAIN_STATUS_NOT_CURRENT:" + st.status, observed_state=st.status)       # CATCHING_UP where CURRENT required
        if type(health) is _ImpactBlock: return self._health_impact(nd, settle, request_id, consumer_id, fence, health.exc, (consumer_id, entry.feature_id, entry.feature_version, (ctx or {}).get("scope"), (ctx or {}).get("window_fence_id"), (ctx or {}).get("manifest_or_dataset_binding_id")))
        if type(health) is _SupplierOutage:      # the supplier signalled 'unavailable' before a reading existed: judged at T on the settlement route (proof or hold + escalation), else only a technical hold
            if settle is None: raise Refusal("health supplier", code="HEALTH_SOURCE_UNAVAILABLE_HELD") from health.exc
            return self._health_outage(nd, settle, request_id, consumer_id, fence)
        if not isinstance(health, HealthSnapshot) or type(health.acceptable) is not bool or not is_ts(health.resolved_at) or type(health.resolution_ref) is not Ref:
            return nd("HEALTH_SNAPSHOT_MALFORMED")                   # R56 Stage 2: truthy non-bool 'acceptable', bool/NaN/non-INT64 stamp, non-Ref ref or a non-snapshot object is never Health evidence; typed refusal, not a raw crash or a Binding
        from ..core.tracker_core import CoreHealthSnapshot
        def _hq(name, *a):
            try: return self._hs(name, *a)
            except Refusal as r:
                if r.code == "HEALTH_SOURCE_UNAVAILABLE_HELD" and isinstance(r.__cause__, HealthSourceUnavailable) and settle is not None: raise _Outage() from r      # decision 5: the typed 'unavailable' signal is judged at the settlement point below; any other failure stays a technical hold
                raise
        def _health_part():
            if type(health) is CoreHealthSnapshot:                       # decided by TYPE, never by an optional marker field: Core snapshot must be journal-confirmed and bound to exactly this dependency
                if self.health_source is None or not _hq("confirm_snapshot", health): return nd("HEALTH_SNAPSHOT_NOT_CONFIRMED")
                b = health.binding
                if b is None: return nd("HEALTH_BINDING_UNBOUND")
                if (b.feature_id, b.feature_version, b.instrument_id, b.timeframe_id) != (entry.feature_id, entry.feature_version, instrument_id, timeframe_id): return nd("HEALTH_BINDING_MISMATCH")
            elif not self.allow_shape_only_health: return nd("HEALTH_SNAPSHOT_SHAPE_ONLY_NOT_ACCEPTED")        # a plain snapshot is not verified Health for any subject
            _hec = "SOURCE_CONFIRMED" if type(health) is CoreHealthSnapshot else "SHAPE_ONLY"      # reached only after confirm/binding checks for a Core snapshot; a plain snapshot got here only through the legacy harness switch
            _pair = dict(bound_health_resolution_ref=health.resolution_ref, bound_health_resolved_at=health.resolved_at, health_evidence_class=_hec)
            if not health.acceptable:
                return nd("HEALTH_UNACCEPTABLE", health_currentness="NOT_QUERIED", **_pair)      # currentness at use was NOT asked: the refusal rests on the reading itself (decision 2: SOURCE_CONFIRMED is issuance + exact binding only)
            if type(health) is CoreHealthSnapshot and not _hq("snapshot_current_at_use", health, fence):
                return nd("HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE", health_currentness="NOT_CURRENT", **_pair)             # issuance integrity is not current permission: re-read the CURRENT journal at use (quarantine/epoch/expiry/proof)
            if health.resolved_at >= fence:
                return nd("HEALTH_NOT_RESOLVED_BEFORE_FENCE", health_currentness=("CURRENT" if type(health) is CoreHealthSnapshot else "NOT_QUERIED"), **_pair)
            return None
        try: _r = _health_part()
        except _Outage: return self._health_outage(nd, settle, request_id, consumer_id, fence)
        if _r is not None: return _r
        d = B.build_delivered_entry(row, st.status, health.resolution_ref, health.resolved_at)
        if settle is not None and self.era_policy is not None and getattr(row, "era", None) not in ERAS: raise Refusal(request_id, code="ERA_PROVENANCE_MISSING_HELD")      # Manager 8 Dec: where the era contract is selected, a delivered row with no known source-owned era is HELD on new governed work (nothing committed); legacy/unselected unchanged
        return _sink(request_id, Binding(request_id, d, O.delivered_hash(self.t, d), fence, _x(resolver_policy_ref, Ref), ev.get("request_semantics"), getattr(row, "era", None)))

    @staticmethod
    def _context_pin(request_id, identity, fence, h1, h2, alias_of=None):
        """Pair-validate and reduce the Event/Context delivery to its stable governing fields. A caller cannot supply an H2 without its H1, an H1 requesting context without an H2, or a stray H2; the binding, consumer, REQUEST_ID and cutoff must be the ones this window is resolved with. Candidate/unadmitted: nothing here proves the stored facts or any provider."""
        from . import v038 as V
        from .exact_content import same
        if h1 is None: raise Refusal(request_id, code="CONTEXT_H2_WITHOUT_H1_BINDING")
        h1 = SimulatedGateway._snap_h1(request_id, h1); h2 = SimulatedGateway._snap_h2(request_id, h2)      # R58: ONE exact snapshot of each supplied record; every check and the pin below read THESE copies (a caller mutating its own object, or a view that changes between reads, cannot make the check and the pin differ). Unsupported values refuse here.
        V.check_h1(h1); V.check_binding_matches_identity(h1, identity)
        if h1["REQUEST_ID"] != (alias_of or request_id): raise Refusal("%r!=%r" % (h1["REQUEST_ID"], alias_of or request_id), code="CONTEXT_H1_REQUEST_ID_DIFFERS")      # a separately correlated alias request presents the ORIGINAL unchanged H1, which names the ORIGINAL request; the H1 itself is never changed
        V.check_h2_applicability(h1, h2)
        h1c = h1                                                                 # E09-M1: the FULL H1 content (every field, incl. PACKAGE_HASH / FINAL_PACKAGE_HASH / BOUND_PAYLOAD_OR_PACKAGE_ID) is pinned with the identity; the exact snapshot (no aliasing, types preserved)
        if h2 is None: return {"CONSUMER_BINDING_ID": h1["CONSUMER_BINDING_ID"], "CONTEXT": None, "H1": h1c}
        if V._ne(h2["AVAILABLE_ASOF"], fence): raise Refusal("%r!=%r" % (h2["AVAILABLE_ASOF"], fence), code="CONTEXT_CUTOFF_DIFFERS_FROM_RESOLUTION_FENCE")
        return {"CONSUMER_BINDING_ID": h1["CONSUMER_BINDING_ID"], "H1": h1c, "CONTEXT": {k: h2.get(k) for k in H2_PINNED_KEYS}}

    @staticmethod
    def _snap_h1(request_id, h1):
        from .exact_content import snapshot
        if not isinstance(h1, dict): h1 = h1.thaw() if hasattr(h1, "thaw") else None
        if h1 is None: raise Refusal(request_id, code="CONTEXT_H1_NOT_A_RECORD")
        if type(h1) is not dict: raise Refusal(type(h1).__name__, code="H1_FIELDS_NOT_EXACT_DICT")
        try: return snapshot(h1)
        except Refusal: raise Refusal(request_id, code="CONTEXT_H1_CONTENT_NOT_PINNABLE")
    @staticmethod
    def _snap_h2(request_id, h2):
        """the pinned H2 keys only (what the pin records and the checks read), snapshot once; unsupported values refuse."""
        from .exact_content import snapshot
        if h2 is None: return None
        if not isinstance(h2, dict): raise Refusal(request_id, code="CONTEXT_H2_NOT_A_RECORD")
        try: return {k: snapshot(h2[k]) for k in H2_PINNED_KEYS if k in h2}
        except Refusal: raise Refusal(request_id, code="CONTEXT_H2_CONTENT_NOT_PINNABLE")

    def _pin_first_arrival(self, identity, gov, facts):
        """R58: write the first arrival's governing pin. A TECHNICAL write failure leaves the arrival pending, as before (the next attempt retries). A pin that exists with DIFFERENT exact content means another concurrent first writer won: that is a refusal of THIS call, never a swallowed pending answer."""
        try: self.final_store.set_pin(identity, gov, facts)
        except Refusal as e:
            if e.code == "RESOLUTION_IDENTITY_PARAMETERS_DIFFER": raise
        except Exception: pass
    def _alias_refusal(self, request_id, identity, alias_of, pending=False):
        """explicit request-alias association: `alias_of` (the ORIGINAL request the unchanged H1 names) and `request_id` must be issued to the SAME final identity; `pending` = the alias request is being resolved now (resolve_window associates it)."""
        fs = self.final_store; cid = getattr(identity, "consumer_id", None)
        if fs is None or not isinstance(alias_of, str) or not alias_of or alias_of == request_id: return "REQUEST_ALIAS_INVALID"
        if fs.identity_of(cid, alias_of) != identity: return "REQUEST_ALIAS_ORIGINAL_NOT_ISSUED_TO_THIS_IDENTITY"
        if not pending and fs.identity_of(cid, request_id) != identity: return "REQUEST_ALIAS_NOT_ISSUED_TO_THIS_IDENTITY"
        return None
    def context_readback(self, request_id, identity, h1, h2, alias_of_request_id=None):
        """R55: consumer-side READBACK of the Event/Context pin the Gateway's final store holds for this identity. Returns blockers (empty = the H1+H2 the consumer presents are exactly the ones this identity was resolved with). It reads the pin only: no raw store read, no resolver call, no re-evaluation. A legacy (no-context) identity, an unpinned identity, a missing/stray/mismatched H2 or an H1 that does not belong to this request all block."""
        from .exact_content import same
        fs = self.final_store
        if fs is None: return ("CONTEXT_FINAL_STORE_NOT_CONFIGURED",)
        pin = fs.pin_of(identity)
        pinned = bool(pin) and isinstance(pin[-1], dict) and pin[-1].get("CONTEXT") is not None and "CONSUMER_BINDING_ID" in pin[-1]      # R55: whether context is REQUIRED comes from the AUTHORITATIVE issued identity's pin, never from the caller's optional arguments
        if h1 is None and h2 is None:
            return ("CONTEXT_PINNED_IDENTITY_REQUIRES_H1_AND_H2_READBACK",) if pinned else ()          # no-context identity (legacy / NOT_REQUESTED / unrelated BASE) is NOT blocked
        if not pin: return ("CONTEXT_PIN_ABSENT",)
        if alias_of_request_id is not None:
            bad = self._alias_refusal(request_id, identity, alias_of_request_id)
            if bad: return ("CONTEXT_" + bad,)
        try: exp = self._context_pin(request_id, identity, None if h2 is None else h2.get("AVAILABLE_ASOF"), h1, h2, alias_of_request_id)
        except Refusal as e: return ("CONTEXT_" + e.code,)
        try: return () if same(pin[-1], exp) else ("CONTEXT_NOT_THE_RESOLVED_ONES",)      # R58: exact type-preserving content, never Python == (1 == True == 1.0)
        except Refusal: return ("CONTEXT_NOT_THE_RESOLVED_ONES",)
    def resolve_window(self, request_id: str, identity, entry: DependencyEntry, instrument_id: bytes, timeframe_id: bytes, step_index: int, fence: int, health,
                       require_current: bool = True, data_vintage_mode: Optional[str] = None, observed_at: Optional[int] = None, target_instrument: Optional[bytes] = None,
                       consumer_h1=None, context_h2=None, alias_of_request_id=None, request_basis=None, second_mode=None, intent=None):
        """Window-level resolution (Contract V0.38 FINAL RESOLUTION IDENTITY, current 52-56): a NEW REQUEST_ID for the SAME final resolution identity reuses the stored outcome and is never re-evaluated. REQUEST_ID alone is not the identity.
        The identity (consumer_id, binding id, scope, window/fence id) is SUPPLIED and its string encoding is not defined by any source read, so it is not derived here; instead the FIRST evaluation pins the exact evaluation parameters to the identity
        and a later call that names the same identity with DIFFERENT parameters (dependency, version, instrument, timeframe, step, fence, vintage mode, observation time) is refused rather than silently answered with another window's outcome.
        Candidate/simulation only: the store is the single-process FinalResolutionStore (D10); `resolve` (request-id keyed) is unchanged and does NOT use the final store."""
        if self.final_store is None: raise Refusal("no final store", code="GATEWAY_FINAL_RESOLUTION_STORE_NOT_CONFIGURED")
        if not isinstance(request_id, str) or not request_id: raise Refusal("request_id", code="GATEWAY_REQUEST_ID_INVALID")
        if intent is not None: intent.before_effect(request_id, identity, entry, instrument_id, timeframe_id, step_index, fence)      # R85 OPT-IN operation intent (duck-typed, default None = unchanged): the frozen intent is compared with THIS request BEFORE any admission, pin or decision write; a mismatch refuses with nothing durable
        from . import v038 as V
        if consumer_h1 is not None: consumer_h1 = self._snap_h1(request_id, consumer_h1)      # R58: snapshot ONCE, before any admission/pin/effect; every later read in this call is of the snapshot (the H2 record is read exactly once, by `_context_pin`, which snapshots it)
        _mf = self._check_request_authority(request_id, getattr(identity, "consumer_id", None), entry, instrument_id, timeframe_id, target_instrument, fence)
        cid = getattr(identity, "consumer_id", None)
        from . import request_basis as RB
        _bm = None
        if _mf is not None and self.request_manifests is not None:      # G4: the admitted manifest's structured vintage requirement for THIS dependency (a legacy manifest with none claims no basis)
            try: _bm = RB.from_manifest(_mf, self.request_manifests._fk(entry))
            except Exception: _bm = RB.RequestBasis(held="MANIFEST_VINTAGE_REQUIREMENT_UNREADABLE")
        _mp = getattr(_mf, "purpose", None) if _mf is not None else None
        basis = RB.merge(request_basis, _bm, (data_vintage_mode, second_mode), _mp if type(_mp) is str and _mp else None)      # O-16: EVERY supplied representation of the mode must agree whatever the argument order; the PURPOSE is owned by the admitted manifest; None = nothing supplied (legacy route, no claim)
        _synth = basis is None and self.settlement is not None and _mf is not None and type(_mp) is str and bool(_mp) and _mp not in RB.KNOWN_PURPOSES
        if _synth: basis = RB.RequestBasis(held="REQUEST_PURPOSE_UNCLASSIFIED_HELD", purpose=_mp, origin=RB.PURPOSE_FROM_MANIFEST)      # Manager 8 Dec (O-20e, adopted G4): a FRESH governed request whose admitted manifest purpose this component cannot classify holds (no row, of any mode, fills the gap; no absence is claimed); the explicitly separate legacy scope and stored outcomes are untouched
        _mode_eval = (basis.mode if not basis.held else None) if basis is not None else data_vintage_mode
        gov = [x.hex() if isinstance(x, bytes) else x for x in (entry.feature_id, entry.feature_version, entry.requirement_class, entry.expected_projection, instrument_id, timeframe_id, step_index, fence, require_current, data_vintage_mode, target_instrument)]
        if basis is not None: gov = gov + ["REQUEST_BASIS:" + repr(basis)]      # the request basis is part of the window's governing parameters: a later call naming the same window with a DIFFERENT basis is refused
        if consumer_h1 is not None or context_h2 is not None:                                    # R55: Event/Context delivery rides THIS final-resolution path (Registry p294 / Contract H1+H2): the validated H1 + H2 are pair-checked BEFORE any pin or evaluation and become part of the identity's GOVERNING parameters
            if alias_of_request_id is not None:                                                  # explicit alias: a NEW request for the SAME final identity presents the ORIGINAL unchanged H1/H2; nothing about the canonical payload changes
                bad = self._alias_refusal(request_id, identity, alias_of_request_id, pending=True)
                if bad: raise Refusal(request_id, code=bad)
            gov = gov + [self._context_pin(request_id, identity, fence, consumer_h1, context_h2, alias_of_request_id)]
            from .exact_content import snapshot as _wrapped      # R59: the WRAPPED representation (the whole governing list as pinned, compared, stored and read back), not only the H1 inside it, must be supported and round-trip BEFORE any admission, pin, registry or store effect
            try: _wrapped(gov)
            except Refusal: raise Refusal(request_id, code="CONTEXT_PIN_CONTENT_NOT_REPRESENTABLE")
        prior = self.final_store.pin_of(identity)
        if prior is not None and _synth and request_basis is None:      # Batch 108 re-review F1: a window ALREADY DECIDED under a legacy pin (before the unclassified-purpose hold existed) replays its stored outcome unchanged; a legacy pin with NO decided outcome still gets the hold
            _g0 = [x for x in gov if x != "REQUEST_BASIS:" + repr(basis)]
            if not V._ne(prior, _g0) and self.final_store.outcome_for(identity) is not None: gov, basis, _mode_eval = _g0, None, data_vintage_mode
        if prior is not None and V._ne(prior, gov): raise Refusal(request_id, code="RESOLUTION_IDENTITY_PARAMETERS_DIFFER")      # R58: exact, type-preserving (a pinned 1 is not True/1.0, 0.0 is not -0.0)
        _alt = [x for x in gov if x != "REQUEST_BASIS:" + repr(basis)] if (basis is not None and _synth and request_basis is None) else None
        def _pin_ok(pin):      # R59: the SAME comparison as above, made against the pin as it is NOW (inside the store's serialized section), not as it was when this call began
            if pin is None or not V._ne(pin, gov): return True
            return _alt is not None and not V._ne(pin, _alt)
        if request_id in self._outcomes: raise Refusal(request_id, code="REQUEST_ID_USED_OUTSIDE_THIS_WINDOW")                # the legacy global request-id cache already owns this id (misuse guard retained)
        _h1 = consumer_h1 if isinstance(consumer_h1, dict) else (consumer_h1.thaw() if hasattr(consumer_h1, "thaw") else None)
        _wctx = dict(manifest_or_dataset_binding_id=getattr(identity, "manifest_or_dataset_binding_id", None), scope=getattr(identity, "scope", None), window_fence_id=getattr(identity, "window_fence_id", None),
                     target_consumer=(_h1 or {}).get("TARGET_CONSUMER"))       # identity and the SUPPLIED target (H1 TARGET_CONSUMER) only; absent stays None
        _mt = getattr(_mf, "consumer", None) if _mf is not None else None
        if _h1 is None and type(_mt) is str: _wctx["target_consumer"] = _mt      # decision 4: on a route WITHOUT an H1 the governed request manifest is the owning source of the target consumer (never guessed from the caller's label); no manifest = absent = held
        elif _h1 is not None and type(_mt) is str and type(_wctx["target_consumer"]) is str and _wctx["target_consumer"] not in (_mt, "BOTH"):      # both owning sources present and contradictory ('BOTH' is the H1 value that names either consumer): neither is recorded, the contradiction is, and authoritative completion is held; both sources stay available (pinned H1, registered manifest)
            _wctx["target_consumer"] = None; _wctx["source_conflicts"] = ("target_consumer",)
        def _replay_check(pin):
            if not _pin_ok(pin): raise Refusal(request_id, code="RESOLUTION_IDENTITY_PARAMETERS_DIFFER")
        def evaluate():
            if intent is not None: intent.live(request_id)      # R85: the supplied live-validity fence immediately before the first durable write of this attempt (admission/pin)
            if self.settlement is None and self.legacy_fixture_scope is None: raise Refusal(request_id, code="SETTLEMENT_NOT_WIRED_HELD")      # BATCH 103 item 1 (decision 3): a FRESH governed identity never silently takes the earlier route because a port is missing; stored final decisions are replayed before this runs, and only an explicitly scoped legacy fixture may decide without settlement
            _unp = self._first_basis_unproven(identity, prior, basis)      # item 2: a basis that cannot be tied to the FIRST durable receipt of this identity is never attached to it
            try: settle = self._admit(identity, fence) if self.settlement is not None else None
            except Refusal as _e:
                if basis is not None and prior is None and self.settlement is not None and self._receipt_known(identity):      # the arrival IS recorded (by this or an earlier attempt): whatever hold stopped the decision, the basis supplied at the first arrival is pinned with it
                    try: self._select_policy(entry); self._check_h1_policy(request_id, _h1, True)      # re-review (Batch 107, finding 1): a transient registry/H1 failure at a first arrival before T must not leave the receipt without its first basis, so the pin is written whatever these checks answer and their failure is re-raised below
                    except Refusal as _ce:
                        if _ce.code in _TECHNICAL_POLICY_CODES:      # a RETRYABLE technical failure: pin the first basis (no identity wedge), then surface the check's own refusal; a DEFINITIVE policy failure writes no pin (R1)
                            self._pin_first_arrival(identity, gov, dict({"observed_at": None, "watermark": self.watermark}, **({"basis_unproven": True} if _unp else {})))
                        raise _ce
                    self._pin_first_arrival(identity, gov, dict({"observed_at": None, "watermark": self.watermark}, **({"basis_unproven": True} if _unp else {})))      # review F5 + item 2: pinned at ANY hold after the receipt (certification unavailable, before settlement, ...); a pin written by a LATER attempt than the receipt is flagged unproven. A failed write leaves the arrival pending: the next attempt is then unproven.
                raise
            beff = basis if not _unp else RB.RequestBasis(held="REQUEST_BASIS_FIRST_ARRIVAL_UNPROVEN", query=basis.query, purpose=basis.purpose, origin=basis.origin)      # item 2: hold authoritative use until the original basis is proved
            try: sel = self._select_policy(entry)                                              # NEW decision only (retries return the stored outcome before this runs): a policy that does not verify refuses BEFORE the pin is written
            except Refusal:
                if basis is not None and prior is None and not _unp and self.settlement is not None:      # re-review MEDIUM-4: the arrival is recorded and the basis is the FIRST one: a transient registry failure must not leave it unpinned (the retry would then be unproven)
                    try: self._check_h1_policy(request_id, _h1, True)
                    except Exception: pass
                    else: self._pin_first_arrival(identity, gov, {"observed_at": None, "watermark": self.watermark})
                raise
            self._check_h1_policy(request_id, _h1, sel is not None)
            obs = observed_at
            if settle is not None:      # decision 4/3: the resolver's observation point of a settled window is T = F + S, derived from certified inputs; a caller label can neither supply nor contradict it
                if observed_at is not None and observed_at != settle["due"]: raise Refusal(request_id, code="OBSERVED_AT_IS_NOT_THE_SETTLEMENT_POINT")
                obs = settle["due"]
            h = health
            if isinstance(health, HealthSupplier):
                _no_eval = beff is not None and (beff.held or RB.semantic_refusal(beff))      # G4: a request whose basis is unresolved, or whose query/mode cannot be answered at the fence, is refused WITHOUT any dependency or Health work
                if (settle is not None and settle["late"]) or _no_eval: h = None      # late identity: NO dependency or Health work at all
                else:
                    try: h = health.get()
                    except HealthImpactBlocked as _e:
                        if settle is None: raise      # legacy route: the earlier technical hold, unchanged
                        h = _ImpactBlock(_e)      # O-9: judged at the Health stage of THIS window only (an unrelated dependency is never affected)
                    except Refusal: raise
                    except HealthSourceUnavailable as _e: h = _SupplierOutage(_e)      # review MEDIUM-1: the supplier's own typed 'unavailable' is judged at the Health stage (settlement proof at T), never escaping as a raw exception
                    except Exception as _e: raise Refusal(type(_e).__name__, code="HEALTH_SOURCE_PORT_RAISED_HELD") from _e
            if prior is None: self.final_store.set_pin(identity, gov, dict({"observed_at": obs, "watermark": self.watermark}, **({"basis_unproven": True} if _unp else {})))   # facts of the FIRST evaluation: immutable, never compared
            sem = self._request_semantics(beff, entry, identity) if beff is not None else None      # G1: pinned/verified at THIS decision (registry reads only: no dependency or Health work, so a late request is unchanged)
            _res = self._compute(request_id, entry, instrument_id, timeframe_id, step_index, fence, h, require_current, _mode_eval, obs, lambda rid, o: o, target_instrument, cid, _wctx, resolver_policy_ref=sel, settle=settle, sem=sem, basis=beff, as_known_only=(_mp == "AS_KNOWN_REPLAY"))
            if intent is not None: intent.before_commit(request_id, _res)      # R85: the DECIDED outcome (its delivered published entry) is compared with the intent, and the live fence is asked again, INSIDE the writer and BEFORE `final_store.resolve` commits it; a refusal here commits nothing
            return _res   # provisional: published nowhere
        reg = getattr(self, "binding_registry", None) if consumer_h1 is not None else None
        if reg is not None: reg.check(consumer_h1)                                       # E09-M1 ORDER: a conflicting final CBID object refuses BEFORE any pin/evaluation; nothing is written here
        out = (self.final_store.resolve(request_id, identity, evaluate, _replay_check) if intent is None else self.final_store.resolve(request_id, identity, evaluate, _replay_check, commit_gate=intent.commit_gate))                    # COMMIT POINT: raises, with nothing published, unless the store durably holds this outcome
        if reg is not None and isinstance(out, Binding): reg.register(consumer_h1)        # R56 Root237: ONLY an actual issued delivery lands a final H1; a committed non-delivery keeps its H1/H2 correlation and pin but mints no CBID object. The final binding object lands only AFTER the window outcome is durably resolved (a request rejected earlier mints nothing); a retry reconciles idempotently
        canon = self._window_outcome.get(identity)
        if canon is None: canon = self._window_outcome[identity] = out                  # first confirmation (or restart: adopt the STORED outcome, the store is the authority)
        elif canon != out: raise Refusal(request_id, code="WINDOW_OUTCOME_STORE_DISAGREES")
        self._window_issued.setdefault((cid, getattr(canon, "request_id", request_id)), canon)      # the outcome object names the request that first decided it; the identity record (not that request's binding) is the commit
        return self._window_issued.setdefault((cid, request_id), canon)

    def _admit(self, identity, fence):
        """Decision 3. Governed FIRST admission of a window identity (durable, first writer wins, identical across duplicate/concurrent/restarted attempts) and the F / T gate: F = the window's snapshot fence, T = F + S with S certified to cover the maximum visibility lag.
        Admission strictly before F is TIMELY; admission at or after F (equality included, and every new request during settlement) is LATE. Before T nothing is final (a hold: RESOLUTION_BEFORE_SETTLEMENT); at/after T a timely window is evaluated (observation point T) and a late window gets its single REQUEST_AFTER_CUTOFF with no dependency evaluation.
        A missing time port/certification holds (never defaults); an unreadable earlier admission write holds the identity until recovery. Returns the facts `_compute` records."""
        from ..timestamps import is_ts
        from . import v038 as V
        if not is_ts(fence): raise Refusal("fence", code="SETTLEMENT_INPUT_MALFORMED")      # an invalid window is refused, never admitted and never given a final record
        fs, st = self.final_store, self.settlement
        prior = fs.admission_basis_of(identity); offer = prior; cur_err = None
        if prior is None:      # no stored basis: offer the CURRENT certified policy as the basis of a NEW admission, but only if it validates; it is never assumed for an admission that already exists without one
            try:
                _s = st.settlement_delay; V.check_settlement(fence, _s, st.certified_max_visibility_lag, fence + _s if type(_s) is int and is_ts(fence + _s) else fence)
                offer = (fence, _s, st.certified_max_visibility_lag, RULESET_REVISION)
            except Refusal as e: cur_err = e      # BATCH 104: the certification being unavailable no longer prevents recording the RECEIPT (below); it only means there is no current basis to store with it
        admitted_at, now = fs.admit(identity, offer, fence)      # BATCH 104: the first receipt is recorded durably (first writer wins) even with no certified policy; a clock that cannot be read raises here and leaves a durable unreceipted-attempt marker
        basis = fs.admission_basis_of(identity)      # the stored basis is the authority after admit (a competing writer's or an earlier process's record is adopted whole)
        rf = fs.admission_fence_of(identity)
        if basis is None and rf is None: raise Refusal(str(identity), code="ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD")      # BATCH 104 review HIGH-1: a receipt with neither a basis nor a recorded fence cannot be tied to a window: a retry's own fence is never taken for it
        if rf is not None and rf != fence: raise Refusal(str(identity), code="ADMISSION_BASIS_FENCE_DIFFERS")      # the receipt was recorded for another fence; a retry never re-frames it
        if basis is None: basis = self._establish_original_basis(identity, admitted_at, fence, cur_err)      # receipt known, original policy not: established from the owning source or HELD; never backdated, never taken from the current policy
        b_fence, b_s, b_lag, b_rev = V.FinalResolutionStore.check_basis(basis)
        if b_rev != RULESET_REVISION: raise Refusal(str(identity), code="ADMISSION_BASIS_RULES_REVISION_UNKNOWN_HELD")      # a rule revision this code cannot apply
        if b_fence != fence: raise Refusal(str(identity), code="ADMISSION_BASIS_FENCE_DIFFERS")      # the identity was admitted for another fence
        due = V.check_settlement(b_fence, b_s, b_lag, b_fence + b_s if is_ts(b_fence + b_s) else b_fence)      # the ORIGINAL S and certification decide T, whatever the reader is configured with now
        if admitted_at >= b_fence:      # the late path only: another attempt may hold an EARLIER governed reading, or an attempt may have begun whose time was never recorded
            floor = fs.earliest_retired_reading(identity)
            if floor is not None and floor < admitted_at: admitted_at = floor      # a governed reading recorded by an attempt that lost the write race but read the clock EARLIER: the arrival was no later than that reading
        if admitted_at >= b_fence and fs.was_unreceipted(identity): raise Refusal(str(identity), code="ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD")      # BATCH 104: an EARLIER attempt was seen whose receipt time was unreadable; a reading at/after F is therefore not proof that this arrival was the first, so it is never converted to REQUEST_AFTER_CUTOFF; held (a reading before F is still timely)
        if now < due: raise Refusal(str(identity), code="RESOLUTION_BEFORE_SETTLEMENT")
        return {"admission": AdmissionFacts(admitted_at, b_s, b_lag), "late": admitted_at >= b_fence, "due": due, "now": now, "rules_revision": b_rev,
                "identity_key": "%s/%s/%s/%s" % (identity.consumer_id, identity.manifest_or_dataset_binding_id, identity.scope, identity.window_fence_id)}
    def _establish_original_basis(self, identity, admitted_at, fence, cur_err):
        """BATCH 104. The receipt `admitted_at` is known but the policy and certification in force at that time were not recorded. They are established ONLY from the owning source (the supplied `historical_policy` port, asked for the recorded receipt time), then stored first-writer-wins. Anything else holds: no port, no answer, a raising or malformed answer. The current policy is never assumed and the receipt is never moved."""
        from ..timestamps import is_ts
        from . import v038 as V
        st = self.settlement; port = getattr(st, "historical_policy", None); ident = str(identity)
        if not callable(port):
            if cur_err is not None: raise cur_err      # the current certification is unavailable too: its own hold names the gap
            raise Refusal(ident, code="ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD")
        try: got = port(admitted_at)
        except Exception as e: raise Refusal(ident, code="ADMISSION_HISTORICAL_POLICY_PORT_RAISED_HELD") from e
        if got is None: raise Refusal(ident, code="ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD")
        try:
            if st.expected_basis is None and (type(got) is not tuple or len(got) != 3): raise Refusal(ident, code="ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD")
            if st.expected_basis is not None:      # R57 D16: a policy built from a certification record accepts only a CERTIFIED historical answer under the same expected basis; a bare tuple holds (never assumed certified)
                from .settlement_certification import SettlementCertification, validate_certification
                if not (type(got) is tuple and len(got) == 2 and type(got[0]) is SettlementCertification): raise Refusal(ident, code="ADMISSION_HISTORICAL_POLICY_CERTIFICATION_REQUIRED_HELD")
                validate_certification(got[0], *st.expected_basis); got = (got[0].settlement_delay, got[0].certified_max_visibility_lag, got[1])
            if type(got) is not tuple or len(got) != 3: raise Refusal(ident, code="ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD")
            h_s, h_lag, h_rev = got; basis = (fence, h_s, h_lag, h_rev); V.FinalResolutionStore.check_basis(basis)
            V.check_settlement(fence, h_s, h_lag, fence + h_s if is_ts(fence + h_s) else fence)
        except Refusal as e:
            if e.code == "ADMISSION_HISTORICAL_POLICY_CERTIFICATION_REQUIRED_HELD": raise
            raise Refusal(ident, code="ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD") from e
        return self.final_store.complete_basis(identity, basis)
    def _hs(self, name, *a):
        """The SUPPLIED Health source's answer. A provider exception is a TECHNICAL hold (the repository's `*_PORT_RAISED_HELD` convention): it is NOT a Health reading, never becomes a Health status or a stored non-delivery outcome (the window stays undecided and a retry re-asks), and masks nothing: a Refusal the source itself raises passes through unchanged."""
        try: return getattr(self.health_source, name)(*a)
        except Refusal: raise
        except HealthSourceUnavailable as e: raise Refusal(type(e).__name__, code="HEALTH_SOURCE_UNAVAILABLE_HELD") from e      # the source SAYS it is unavailable: still only a technical hold unless the settlement route proves it at T (`_health_outage`)
        except Exception as e: raise Refusal(type(e).__name__, code="HEALTH_SOURCE_PORT_RAISED_HELD") from e
    def _emit_escalation(self, kind, settle, consumer_id, request_id, fence, required):
        """Operational Health escalation (at-least-once; the key is stable per window and kind). `required`: the outage REFUSAL may be recorded only after an emit succeeded, so a recorded refusal always had an escalation sent; a hold's escalation is best effort (the hold stands either way)."""
        ev = HealthEscalation(kind, "%s|%s" % (kind, settle["identity_key"]), consumer_id, request_id, fence, settle["due"], settle["now"])
        try:
            port = self.health_escalation
            if port is None or not callable(getattr(port, "emit", None)): raise Refusal("escalation", code="HEALTH_ESCALATION_PORT_NOT_SUPPLIED_HELD")
            port.emit(ev)
        except Refusal:
            if required: raise
        except Exception as e:
            if required: raise Refusal(type(e).__name__, code="HEALTH_ESCALATION_PORT_RAISED_HELD") from e
    def _health_impact(self, nd, settle, request_id, consumer_id, fence, exc, subject=None):
        """O-9. The adopted Health refusal rule applied ONLY where evidence proves the condition for the DUE POINT: the impact supplier's own BLOCK_PROVEN_DEPENDENCY decision AND the provider's attributable attestation for T (`impact_attested_at(T) is True`). Missing, contradictory (attestation False), raising or indeterminate proof - and every REFUSE_* use (consumer unbound, independence unproven, Health unreadable, entry outside the closure) - is HELD with an escalation and NO final outcome; the window stays open for a retry. A recorded refusal always had its escalation sent. Only this dependency's window is affected."""
        proven = False
        if exc.use == "BLOCK_PROVEN_DEPENDENCY":
            att = getattr(self.health_source, "impact_attested_at", None)
            if callable(att):
                try: proven = subject is not None and att(settle["due"], subject) is True      # Manager 8 Dec (O-20b): the attestation is keyed by the EXACT dependency/window (consumer, feature id+version, scope, window, binding) at T; a provider answer that cannot take the subject (one argument) or proves only another dependency/window is NOT proof
                except Exception: proven = False
        if not proven:
            self._emit_escalation("IMPACT_UNPROVEN_HOLD", settle, consumer_id, request_id, fence, False)
            raise Refusal(request_id, code="HEALTH_IMPACT_AT_SETTLEMENT_UNPROVEN_HELD") from exc
        self._emit_escalation("IMPACT_FINAL_REFUSAL", settle, consumer_id, request_id, fence, True)
        return nd(HEALTH_IMPACT_REASON, outage_basis="ATTESTED_AT_SETTLEMENT_POINT")
    def _health_outage(self, nd, settle, request_id, consumer_id, fence):
        """Decision 5. Reached only for a TIMELY window evaluated at/after T whose supplied Health source signalled `HealthSourceUnavailable`. An outage AT T is shown only (a) by observing the signal at exactly T on a governed-time reading, or (b) by the provider's own attestation that it was unavailable at T (`outage_attested_at(T) is True`). A late observation alone, an attestation that is missing/raising/not True, a programming exception (never reaches here) or a missing time certification (refused earlier) is NOT proof: the operation is held and escalated.
        With proof: escalate FIRST (required), then record ONE REJECTED_FAIL_CLOSED outcome with the distinct reason, NO Health pair and NO extra grace."""
        basis = None; reported = None
        try: reported = self.final_store._read_time()      # BATCH 103 item 2: a FRESH governed reading taken NOW, when the source's unavailability has been observed (the clock may have moved since admission and since evaluation began); never the admission reading, never T by assumption
        except Exception: reported = None                  # no certified reading of the report time: the report itself cannot be dated
        if reported is not None and reported == settle["due"]: basis = "OBSERVED_AT_SETTLEMENT_POINT"      # reported at exactly T on the governed clock
        else:
            att = getattr(self.health_source, "outage_attested_at", None)      # a later/undated report is proof about T only through the provider's own attributable availability evidence FOR T
            if callable(att):
                try: basis = "ATTESTED_AT_SETTLEMENT_POINT" if att(settle["due"]) is True else None
                except Exception: basis = None
        if basis is None:
            self._emit_escalation("OUTAGE_UNPROVEN_HOLD", settle, consumer_id, request_id, fence, False)
            raise Refusal(request_id, code="HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD")
        self._emit_escalation("OUTAGE_FINAL_REFUSAL", settle, consumer_id, request_id, fence, True)
        return nd(HEALTH_OUTAGE_REASON, outage_basis=basis, outage_reported_at=reported)      # an attested outage with no certified report reading stays attested; reported time None = NOT recorded, never T

    def complete_non_delivery(self, request_id: str, consumer_id: Optional[str] = None, **completion):
        """OWNING CALLER for the V0.38 SYNTHETIC PROJECTION of a STORED ordinary refusal. It reads the stored outcome (replay/readback, never re-evaluates) and completes it with `v038.to_v038`.
        LIMIT (explicit): every value in `completion` that the Gateway did not itself hold is an UNBOUND caller input (policy ids, temporal contract id, created_ts, any identity/target/key/watermark part not held). Each is
        checked against the stored facts and listed in the result's `unbound_inputs`, but none is an admitted source or an authority; nothing is minted and the projection is not a qualified NON_DELIVERY_RESOLUTION.
        ENVELOPE: the committed window identity the store recovered is carried into the completion for every known layout (earlier compact layouts do not hold it inside the object); a supplied identity must agree with it.
        LOOKUP: with a consumer, a recovered/replayed WINDOW is found through the final store's consumer-qualified `identity_of` then `outcome_for` (works after durable recovery with an empty in-memory cache; a different consumer
        cannot substitute); otherwise the consumer-qualified window cache, then the legacy request-id route for the unlabelled caller. A stored record that names a consumer must name the requested one."""
        from . import v038 as V
        if "admitted" in completion or "authoritative" in completion: raise Refusal(request_id, code="VERIFIED_STATUS_IS_NOT_A_PUBLIC_COMPLETION_INPUT")      # a synthetic projection stays synthetic whatever the caller passes
        o, ident = self._stored_non_delivery(request_id, consumer_id)
        return V.to_v038(o, stored_identity=ident, **completion)

    def _source_basis_join(self, o, ident=None):
        """O-10 (Manager 8 Dec): the expected dependency key carries the MODE, not the source/vintage reference. The join to the governed basis is read from the immutable record (`request_semantics.source_vintage_ref`, verified at readback). If two COMMITTED outcomes of this consumer in the durable final store (not a process-local cache: the scan is the same after a restart) collide on the same key (dependency, version, mode, scope, fence) with DIFFERENT recorded bases, the join is ambiguous: authoritative completion HOLDS (stored hashes are never reinterpreted; a key layout carrying the reference would be a schema revision - reported, not made). An unreadable store holds."""
        sem = getattr(o, "request_semantics", None)
        if sem is None or sem.mode is None: return
        try: allo = list(self.final_store.outcomes())
        except Exception as e: raise Refusal(o.request_id, code="AUTHORITATIVE_COMPLETION_SOURCE_BASIS_JOIN_UNREADABLE_HELD") from e
        mine = (o.consumer_id, o.feature_id, o.feature_version, getattr(ident, "scope", o.scope), o.fence, sem.mode)
        for oid, other in allo:
            if other is o or oid == ident or getattr(oid, "consumer_id", None) != o.consumer_id: continue
            osem = getattr(other, "request_semantics", None)
            if osem is None or osem.mode is None: continue
            if isinstance(other, NonDeliveryResolution): key = (oid.consumer_id, other.feature_id, other.feature_version, oid.scope, other.fence, osem.mode)
            elif isinstance(other, Binding): key = (oid.consumer_id, other.entry.feature_id, other.entry.feature_version, oid.scope, other.fence, osem.mode)
            else: continue
            if key == mine and osem.source_vintage_ref != sem.source_vintage_ref: raise Refusal(o.request_id, code="AUTHORITATIVE_COMPLETION_SOURCE_BASIS_JOIN_AMBIGUOUS_HELD")
    def complete_non_delivery_authoritative(self, request_id: str, consumer_id: str, **completion):
        """OWNING CALLER for an AUTHORITATIVE V0.38 completion. The Gateway itself reads the stored decision (replay/readback, also after durable recovery), then READS BACK from its OWN registry the exact references that decision holds (resolver policy, temporal contract, causal/source policy);
        recorded versions verify historically. The ID strings come only from those entries. `admitted`/`authoritative` are NOT accepted from the caller. Refused: no registry wired, no recorded creation time (NOT_RECORDED stays so forever), no recorded policy, a missing/unknown/ambiguous/inconsistent/revoked/unavailable reference, any caller value that contradicts a held or verified one, and any value still unbound (identity, target consumer, step, vintage, observed time, status-log position must all be HELD by the decision).
        A refusal here never alters the stored decision; the synthetic projection stays available through `complete_non_delivery`."""
        from . import v038 as V, resolver_policy as RP
        if "admitted" in completion or "authoritative" in completion: raise Refusal(request_id, code="VERIFIED_STATUS_IS_NOT_A_PUBLIC_COMPLETION_INPUT")
        if consumer_id is None: raise Refusal(request_id, code="AUTHORITATIVE_COMPLETION_REQUIRES_A_CONSUMER")
        o, ident = self._stored_non_delivery(request_id, consumer_id)
        self._source_basis_join(o, ident)      # O-10: held when the expected dependency cannot be joined to ONE source/vintage basis
        adm = RP.readback_completion_refs(self.policy_registry, o)
        out = V.to_v038(o, stored_identity=ident, admitted=adm, authoritative=True, **completion)
        if getattr(o, "bound_health_resolution_ref", None) is not None and getattr(o, "health_evidence_class", None) != "SOURCE_CONFIRMED":      # Contract V0.38: the Health pair is required where Health is part of the failure decision. Authority needs evidence attributable to the ORIGINAL decision: the class the writing Gateway recorded. A record without it (earlier layout) or recorded SHAPE_ONLY is HELD for authoritative completion whatever this reader is configured to accept; synthetic readback and retrieval are unaffected
            raise Refusal(request_id, code="AUTHORITATIVE_COMPLETION_HEALTH_EVIDENCE_NOT_SOURCE_CONFIRMED")
        bad = self._rev1_evidence_refusal(o)
        if bad: raise Refusal(request_id, code=bad)
        return out
    @staticmethod
    def _rev1_evidence_refusal(o):
        """Step 1 rev 1 (decisions 1, 3, 4, 5): what an AUTHORITATIVE label additionally needs from the STORED decision. Returns a refusal code or None. Nothing here rewrites or relabels a stored decision; a record that fails stays readable and completes synthetically.
        A reason the Gateway does not write (an unknown reason or chain-state suffix) never certifies; a decision of a later/unknown rule revision is not interpreted; a decision made through the settlement route must show timeliness facts consistent with its own reason; a decision whose owning sources contradicted each other is held."""
        from . import v038 as V
        rev = getattr(o, "rules_revision", None)
        if rev not in (None, RULESET_REVISION): return "AUTHORITATIVE_COMPLETION_RULESET_REVISION_UNKNOWN_HELD"
        if not V.reason_is_known(o.reason): return "AUTHORITATIVE_COMPLETION_REASON_NOT_RECOGNISED_HELD"
        if getattr(o, "source_conflicts", None): return "AUTHORITATIVE_COMPLETION_SOURCE_EVIDENCE_CONTRADICTORY_HELD"
        ad = getattr(o, "admission", None); basis = getattr(o, "outage_basis", None)
        if rev is None:
            if ad is not None or basis is not None or o.reason in (LATE_ADMISSION_REASON, HEALTH_OUTAGE_REASON, HEALTH_IMPACT_REASON): return "AUTHORITATIVE_COMPLETION_REV1_FACTS_WITHOUT_REVISION_HELD"
            return None
        if type(ad) is not AdmissionFacts or ad.settlement_delay < ad.certified_visibility_lag: return "AUTHORITATIVE_COMPLETION_ADMISSION_NOT_RECORDED_HELD"
        if getattr(o, "due_point", None) != o.fence + ad.settlement_delay: return "AUTHORITATIVE_COMPLETION_DUE_POINT_NOT_RECORDED_HELD"      # BATCH 103: T is its own recorded fact, derived from the certified F and S
        if type(o.resolver_observed_time) is not int or o.resolver_observed_time < o.due_point: return "AUTHORITATIVE_COMPLETION_OBSERVATION_BEFORE_THE_SETTLEMENT_POINT_HELD"      # the recorded observation is an ACTUAL reading, never earlier than T; it is not required to equal T
        late = ad.admitted_at >= o.fence
        if (o.reason == LATE_ADMISSION_REASON) != late: return "AUTHORITATIVE_COMPLETION_ADMISSION_CONTRADICTS_OUTCOME_HELD"
        if o.reason == HEALTH_OUTAGE_REASON:
            if basis not in OUTAGE_BASES or o.bound_health_resolution_ref is not None or o.bound_health_resolved_at is not None or o.health_evidence_class is not None: return "AUTHORITATIVE_COMPLETION_OUTAGE_EVIDENCE_NOT_RECORDED_HELD"
            rep_t = getattr(o, "outage_reported_at", None)
            if basis == "OBSERVED_AT_SETTLEMENT_POINT" and rep_t != o.due_point: return "AUTHORITATIVE_COMPLETION_OUTAGE_REPORT_TIME_NOT_THE_SETTLEMENT_POINT_HELD"      # 'observed at T' needs a recorded governed report reading that IS T
            if rep_t is not None and (type(rep_t) is not int or rep_t < o.due_point): return "AUTHORITATIVE_COMPLETION_OUTAGE_REPORT_TIME_INCONSISTENT_HELD"
        elif o.reason == HEALTH_IMPACT_REASON:
            if basis != "ATTESTED_AT_SETTLEMENT_POINT" or o.bound_health_resolution_ref is not None or o.bound_health_resolved_at is not None or o.health_evidence_class is not None or getattr(o, "outage_reported_at", None) is not None: return "AUTHORITATIVE_COMPLETION_IMPACT_EVIDENCE_NOT_RECORDED_HELD"
        elif basis is not None or getattr(o, "outage_reported_at", None) is not None: return "AUTHORITATIVE_COMPLETION_OUTAGE_EVIDENCE_WITHOUT_OUTAGE_REASON_HELD"
        if o.bound_health_resolution_ref is not None and getattr(o, "health_currentness", None) not in CURRENTNESS_RESULTS: return "AUTHORITATIVE_COMPLETION_HEALTH_CURRENTNESS_NOT_RECORDED_HELD"
        if o.bound_health_resolution_ref is not None and {"HEALTH_UNACCEPTABLE": "NOT_QUERIED", "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE": "NOT_CURRENT"}.get(o.reason, o.health_currentness) != o.health_currentness: return "AUTHORITATIVE_COMPLETION_HEALTH_CURRENTNESS_CONTRADICTS_REASON_HELD"      # review LOW-3: the recorded currentness must agree with the reason
        return None

    def _stored_non_delivery(self, request_id, consumer_id):
        o = None; ident = None
        fs = self.final_store
        if consumer_id is not None and fs is not None:
            ident = fs.identity_of(consumer_id, request_id)
            if ident is not None:
                if ident.consumer_id != consumer_id: raise Refusal(request_id, code="NON_DELIVERY_CONSUMER_MISMATCH")
                o = fs.outcome_for(ident)
                if o is None: raise Refusal(request_id, code="NO_STORED_NON_DELIVERY_FOR_REQUEST")      # the window is committed: never fall back to another route for it
        if ident is None and o is None: o = self.outcome(request_id, consumer_id)          # the legacy request-only route (unlabelled caller / no committed window) is preserved separately
        if type(o) is not NonDeliveryResolution: raise Refusal(request_id, code="NO_STORED_NON_DELIVERY_FOR_REQUEST")
        if consumer_id is not None and o.consumer_id is not None and o.consumer_id != consumer_id: raise Refusal(request_id, code="NON_DELIVERY_CONSUMER_MISMATCH")      # a same-named request of another consumer is not this window; a legacy record that does not name its consumer is accepted as before
        return o, ident

    def record_late_evidence(self, request_id: str, available_asof: int, publish_log_position: int, watermark, *, omitted_by_resolver: bool = True, consumer_id: Optional[str] = None) -> "LateEvidence":
        """The emitter for `v038.classify_late`: when data with AVAILABLE_ASOF before the stored outcome's fence is observed to have become visible LATER than the outcome's visibility watermark, classify it (SETTLEMENT_BREACH when its publish-log position is past the watermark) and append immutable evidence beside the outcome.
        The stored outcome is NOT rewritten, re-evaluated or widened. The SETTLEMENT_DELAY / certified lag themselves are not supplied here (no invented bound; `v038.check_settlement` takes them from a governed slot that stays held). Identical evidence is idempotent. `watermark` is the VisibilityWatermark the outcome was resolved under (supplied)."""
        from . import v038 as V
        o = self.outcome(request_id, consumer_id)
        if o is None: raise Refusal(request_id, code="NO_OUTCOME_TO_ANNOTATE")
        if not isinstance(watermark, V.VisibilityWatermark) or not all(type(x) is int for x in (available_asof, publish_log_position)): raise Refusal(request_id, code="LATE_EVIDENCE_INPUT_INVALID")
        ev = LateEvidence(request_id, consumer_id, o.fence, V.classify_late(available_asof, o.fence, publish_log_position, watermark, omitted_by_resolver), available_asof, publish_log_position, watermark.status_log_position)
        lst = self._late_evidence.setdefault((consumer_id, request_id), [])
        if ev not in lst: lst.append(ev)
        return ev
    def late_evidence(self, request_id: str, consumer_id: Optional[str] = None): return tuple(self._late_evidence.get((consumer_id, request_id), ()))
    def all_late_evidence(self): return tuple(e for k in sorted(self._late_evidence, key=repr) for e in self._late_evidence[k])

    def note_correction_after_bind(self, request_id: str, evidence: Ref):
        """Correction after bind: the stored binding is NOT rewritten; later lineage evidence is appended beside it."""
        if not isinstance(self._outcomes.get(request_id), Binding):
            raise Refusal(request_id, code="NO_BINDING_TO_ANNOTATE")
        self._later_lineage.setdefault(request_id, []).append(evidence)
