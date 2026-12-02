"""Shared fixtures. Expected values below are HAND-DERIVED by the author from the written opcode spec (see
composer/expression/opcodes.py). They are a self-generated oracle: independent expected-byte review is OPEN."""
import copy
from tracker_identity import LookupOutcome
from tracker_component.order import ConstructionOrder, TrustAnchor
from tracker_component.claims import ClaimService
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.clocks import FixedClock
from stage_a.observability import EventSink
from stage_a.tracker.registry import FeatureJournalSet
from stage_a.storage.authority_class import SimulationStore
from stage_a.tracker.pipeline import TrackerPipeline
from stage_a.tracker.quant_intake_adapter import BuildPackage, admit
from stage_a.composer.expression.manifest import Manifest
from stage_a.composer.expression.hashing import manifest_hash, graph_hash, program_hash
from stage_a.composer.expression.evaluator import encode_const

ANCHOR = TrustAnchor(frozenset({"MANAGER"}), "SRC-BINDING-1")

IDENTITY_FIELDS = dict(
    scope="current_active", lifecycle_state="CURRENT", is_current=True, declared_normalization="NONE",
    causal_time_semantics="SALIX-XAUUSD-BROKER-UTC-TRANSITION-V1", completion_semantics="LAST_COMPLETED_BEFORE_T",
    availability_class="RECONSTRUCTED_NOT_OBSERVED", price_basis="BID", data_vintage_mode="CURRENT_RECOMPUTED",
    scope_universe="XAUUSD/ERA_1", parameters={"lookback_bars": 3}, fitted_state="NONE", proxy_status="NOT_PROXY",
    instrument_applicability="INSTRUMENT_SPECIFIC", source_provider="COMPOSER")

def momentum_manifest(feature_id="mom3", version="1", instrument="XAUUSD", timeframe="H4", window=3, fit_refs=None):
    nodes = [{"id": "a", "op": "input", "name": "close"}, {"id": "b", "op": "lag", "args": ["a"], "n": 1},
             {"id": "c", "op": "sub", "args": ["a", "b"]}, {"id": "d", "op": "rolling_mean", "args": ["c"], "n": window}]
    return {"schema": "SALIX_EXPR_MANIFEST_V1", "feature_id": feature_id, "feature_version": version,
            "instrument": instrument, "timeframe": timeframe, "inputs": ["close"], "nodes": nodes, "output": "d",
            "fit_refs": fit_refs or [],
            "declared_opcodes": ["input", "lag", "rolling_mean", "sub"],
            "declared_capabilities": ["ARITH_BINARY64", "INPUT_SERIES", "WINDOW_LAG", "WINDOW_ROLLING"]}

_DEFAULT = object()

def package(manifest=_DEFAULT, *, request_id="REQ-1", attempt_id="ATT-1", order_id="ORD-1", lookup=LookupOutcome.ABSENT,
            quant=True, **over):
    m = momentum_manifest() if manifest is _DEFAULT else manifest
    declared = (None, None, None)
    if m is not None:
        try:
            M = Manifest.from_dict(m)
            declared = (manifest_hash(M), graph_hash(M), program_hash(M))
        except Exception:
            pass
    kw = dict(package_id="PKG-1", attempt_id=attempt_id, request_id=request_id, order_id=order_id,
              expected_instrument=m.get("instrument", "XAUUSD") if isinstance(m, dict) else "XAUUSD",
              expected_timeframe=m.get("timeframe", "H4") if isinstance(m, dict) else "H4",
              quant_feature_requested=quant, manifest=m, declared_manifest_hash=declared[0], declared_graph_hash=declared[1],
              declared_program_hash=declared[2], lookup_outcome=lookup, identity_fields=copy.deepcopy(IDENTITY_FIELDS),
              semantic_definition="3-bar mean of one-bar close change", created_by="SALIX_MANAGER",
              creation_reason_ref="decision:approved-definition", authority_ref="owner:era1-intake",
              creation_evidence_ref="evidence:definition-review", era_id="ERA_1",
              request_record=copy.deepcopy(REQUEST_RECORD),
              resource_ceiling_ref="CEILREF-TEST", resource_ceilings=dict(CEILINGS), capability_declaration=declaration_for(m), build_output=build_output_for(m, order_id, request_id))
    kw.update(over)
    return BuildPackage(**kw)

CEILINGS = {"MAX_OPCODE_COUNT_PER_PROGRAM": 64, "MAX_BRANCH_COUNT": 0, "MAX_VECTOR_LENGTH": 0, "MAX_MATRIX_ROWS": 0, "MAX_MATRIX_COLS": 0,
            "MAX_STATE_ELEMENTS": 64, "MAX_REDUCTION_LENGTH": 64}      # TEST values for this repository's fixtures only; not governed values
def declaration_for(m, ref="CEILREF-TEST"):
    ops = sorted({n["op"] for n in m["nodes"]}) if isinstance(m, dict) and isinstance(m.get("nodes"), list) else []
    return {"PROGRAM_REF": "PROG-1", "PROGRAM_CAPABILITY_CLASS": "SCALAR_RECURRENCE", "OPCODE_SET_USED": ops, "RESOURCE_CEILING_REF": ref}
def build_output_for(m, order_id="ORD-1", request_id="REQ-1"):
    bo = {"ORDER_ID": order_id, "CREATION_REQUEST_ID": request_id, "REQUEST_SCHEMA_VERSION": "1", "BUILDER_BUILD_ID": "BUILD-TEST", "OUTCOME_INFORMATION_ACCESS": "FORBIDDEN"}
    if isinstance(m, dict) and m.get("fit_refs"):
        bo.update(UPSTREAM_MODEL_ID="MODEL-TEST", UPSTREAM_GENERATION_ID="GEN-TEST", GENERATION_AUTHORITY_CLASS="CLASS-TEST")
    return bo
REQUEST_RECORD = {"REQUEST_SCHEMA_VERSION": "1", "REQUESTER_ID": "fixture-requester", "REQUESTER_TYPE": "MANAGER",
                  "REQUEST_CLASS": "GOVERNED_INTAKE_REQUEST", "TARGET_CONSUMER": "FORWARD_WALK",
                  "REQUEST_CONTEXT": "FW_MANIFEST_NEED", "PURPOSE_STATEMENT": "fixture purpose", "OUTCOME_INFORMATION_ACCESS": "FORBIDDEN",
                  # Root253: the seven consumer-local fields as the modern governed record carries them (values equal the R29 `rec()` order); a legacy ConstructionOrder (constraints=None) does not compare them
                  **{f: "x" for f in ("CAUSAL_BOUNDARY_DECISION_T", "SCOPE", "TEMPORAL_EVIDENCE_CONTRACT", "VINTAGE_MODE", "CAUSAL_FEATURE_AVAILABILITY", "ALLOWED_INPUTS", "FORBIDDEN_INPUTS")}}

from stage_a.tracker.build_output_check import ConformanceEvidence
from stage_a.tracker.quant_intake_adapter import DutyEvidence, MANDATORY_UNVERIFIED_DUTIES
SIM_DUTIES = DutyEvidence(frozenset(MANDATORY_UNVERIFIED_DUTIES), "SIMULATED:test-fixture (no real Tracker verification of these duties exists)")
SIM_CONF = ConformanceEvidence(False, "SIMULATED:test-fixture (no real Tracker verification path exists)")

class Rig:
    def __init__(self, store=None, fits=None, baseline=None, conformance_source=lambda pkg: SIM_CONF, duty_source=lambda pkg, adm: SIM_DUTIES, simulation=True, ancestry_resolver=None, attempt_time_port=None, typed_certification=None, upstream_metadata_source=None):
        self.raw_store = store or InMemoryObjectStore()
        self.store = SimulationStore(self.raw_store) if simulation else self.raw_store
        self.claims_journal = ObjectStoreJournal(self.store, "claims", "claims-writer")
        self.claims_journal.acquire_epoch()
        self.claims = ClaimService(self.claims_journal, ANCHOR)
        self.journals = FeatureJournalSet(self.store, "tracker-1")
        self.events = EventSink()
        self.fits = fits or {}
        self.pipe = TrackerPipeline(store=self.store, claims=self.claims, journals=self.journals, clock=FixedClock(),
                                    events=self.events, accepted_fit_generations=self.fits, baseline=baseline, conformance_source=conformance_source, duty_source=duty_source, simulation=simulation, ancestry_resolver=ancestry_resolver, attempt_time_port=attempt_time_port, typed_certification=typed_certification, upstream_metadata_source=upstream_metadata_source)

    def issue(self, pkg, issuer="MANAGER", binding="SRC-BINDING-1"):
        adm = admit(pkg, accepted_fit_generations=self.fits, conformance=SIM_CONF)
        assert adm.subject_key, adm.failed
        self.claims.issue_order(ConstructionOrder(pkg.order_id, adm.subject_key, binding, issuer))
        return adm


def qualified_journal_from_simulated(rig, ns="XAUUSD/H4/mom3"):
    """TEST-ONLY. Publication/read-model mechanics are only reachable on a QUALIFIED journal, and no real qualified acceptance can be produced (no DutyEvidence provider exists). This helper
    HAND-WRITES the simulated CANONICAL_ACCEPTED body into a fresh QUALIFIED store purely to exercise publication mechanics; it is not an acceptance path and is never called by production code."""
    import json
    from stage_a.storage.object_store import InMemoryObjectStore as _S
    src = rig.journals.journal(ns).read_from(1)[0]
    j = ObjectStoreJournal(_S(), ns, "qualified-test-writer"); j.acquire_epoch()
    j.append(j.head(), src.kind, json.loads(src.body_json))
    return j
