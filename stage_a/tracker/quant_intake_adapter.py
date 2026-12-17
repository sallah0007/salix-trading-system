"""Tracker quant intake: SAFE INTAKE -> ADMISSIBILITY -> FEATURE IDENTIFICATION -> CLASSIFICATION.
Consumes a Composer-side build package (field names are this implementation's mapping; exact Composer §27/§7A field
binding is an OPEN source decision) and produces the §28 TRACKER_SAFE_INTAKE_REPORT. Never issues orders, never
accepts a caller-asserted authority: construction authority is a journal-verified claim."""
from dataclasses import dataclass, field
from typing import Optional, Tuple, List
from tracker_identity import (BuiltIdentityCandidate, FeatureDefinitionRecord, LookupOutcome)
from tracker_component.lookup_adapter import construction_gate, PROCEED, DUPLICATE_OR_NEAR
from tracker_component.claims import Refusal as ClaimRefusal
from tracker_component import report as R
from ..errors import Refusal
from ..clocks import Stamp, IDENTITY
from ..identifiers import Scope, FeatureKey
from ..storage.byte_primitives import canonical_bytes, domain_hash
from ..composer.expression.manifest import Manifest
from ..composer.expression.hashing import manifest_hash, graph_hash, program_hash
from ..composer.expression.capability import check_declared
from ..composer.expression.fit_generation import check_fit_refs
from ..composer.request_record import check_request_record
from .build_output_check import check_build_output, check_conformance, check_inputs_resolve
from ..composer.expression.ceilings import check_ceilings, check_capability_declaration

VERIFIER_ID = "SALIX_STAGE_A_TRACKER_INTAKE_V1"
POLICY = {"ID": "SALIX_STAGE_A_INTAKE_POLICY", "VERSION": "1"}
POLICY["HASH"] = domain_hash("SALIX_STAGE_A_INTAKE_POLICY_V1", canonical_bytes(
    {"dimensions": ["SCHEMA", "HASH_BINDING", "CAPABILITY", "FIT_ANCESTRY", "SCOPE_BINDING", "IDENTITY_CONTENT_KEY",
                    "LOOKUP_COMPLETENESS", "DUPLICATE", "CONSTRUCTION_AUTHORITY", "REQUEST_RECORD", "RESOURCE_CEILING", "CAPABILITY_DECLARATION", "BUILD_OUTPUT_CONTRACT", "BUILD_CONFORMANCE"]}))

REQUIRED_IDENTITY_FIELDS = ("scope", "lifecycle_state", "is_current", "declared_normalization", "causal_time_semantics",
                            "completion_semantics", "availability_class", "price_basis", "data_vintage_mode",
                            "scope_universe", "parameters", "fitted_state", "proxy_status", "instrument_applicability",
                            "source_provider")

QUANT_FEATURE = "QUANT_FEATURE"
COMPLETION_CAUSAL_CODE = "COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT"
NO_QUANT_FEATURE = "NO_QUANT_FEATURE"
CLASSIFICATION_UNRESOLVED = "CLASSIFICATION_UNRESOLVED_HELD"   # qualified route: the caller flag says no-quant but no source-owned mapping can confirm it; neither no-quant nor a failed build
FAILED_REQUESTED_BUILD = "FAILED_REQUESTED_BUILD"

PROVENANCE_STR_FIELDS = ("semantic_definition", "created_by", "creation_reason_ref", "authority_ref", "creation_evidence_ref", "era_id")
@dataclass(frozen=True)
class BuildPackage:
    package_id: str
    attempt_id: str
    request_id: str
    order_id: str
    expected_instrument: str
    expected_timeframe: str
    quant_feature_requested: bool
    manifest: Optional[dict]
    declared_manifest_hash: Optional[str]
    declared_graph_hash: Optional[str]
    declared_program_hash: Optional[str]
    lookup_outcome: object
    identity_fields: dict
    semantic_definition: str
    created_by: str
    creation_reason_ref: str
    authority_ref: str
    creation_evidence_ref: str
    era_id: str
    creation_request_id: Optional[str] = None
    resource_ceiling_ref: Optional[str] = None        # RESOURCE_CEILING_REF (governed artifact id); never defaulted
    resource_ceilings: Optional[dict] = None          # the seven ceilings as resolved from that artifact (CLAIMED values)
    capability_declaration: Optional[dict] = None     # PROGRAM_CAPABILITY_DECLARATIONS entry for this program
    build_output: Optional[dict] = None               # Composer V9 s27 BUILD_OUTPUT_PACKAGE evidence (supplied, immutable)
    request_record: Optional[dict] = None          # Composer s7A APPEND request record; REQUIRED for a requested quant build
    producer_binding: Optional[dict] = None        # C25 seven-field producer binding record for the Composer BUILD_OUTPUT_PACKAGE interface (shape + admission against a SUPPLIED authority; D6 minimum admission)

    def content_hash(self) -> str:
        d = {"package_id": self.package_id, "attempt_id": self.attempt_id, "request_id": self.request_id,
             "order_id": self.order_id, "manifest_hash": self.declared_manifest_hash,
             "graph_hash": self.declared_graph_hash, "program_hash": self.declared_program_hash,
             "semantic_definition": self.semantic_definition, "era_id": self.era_id,
             "scope": [self.expected_instrument, self.expected_timeframe],
             "quant": self.quant_feature_requested}
        if self.request_record is not None: d["request_record"] = self.request_record
        if self.producer_binding is not None: d["producer_binding"] = self.producer_binding
        if self.build_output is not None: d["build_output"] = self.build_output
        if self.resource_ceiling_ref is not None: d["resource_ceiling_ref"] = self.resource_ceiling_ref
        if self.resource_ceilings is not None: d["resource_ceilings"] = self.resource_ceilings
        if self.capability_declaration is not None: d["capability_declaration"] = self.capability_declaration
        return domain_hash("SALIX_BUILD_PACKAGE_V1", canonical_bytes(d))

PACKAGE_HASH_NOT_CANONICAL = "NOT_CANONICAL_PACKAGE_NO_CONTENT_HASH"
def _package_hash_or_sentinel(pkg):
    """The canonical encoder admits exact types only (R56 s29), so a package carrying a dict/list/str subclass cannot be content-hashed. The refusal report must still be produced: it carries this non-hex sentinel (a reader expecting a 64-hex hash fails closed on it)."""
    try: return pkg.content_hash()
    except ValueError: return PACKAGE_HASH_NOT_CANONICAL

# Duties the Tracker cannot determine from anything it reads. They are MANDATORY: an admission carrying one cannot proceed to certification/acceptance unless a Tracker-originated
# DutyEvidence names it (pipeline.run). No such evidence provider exists in this repository; only tests construct it (ref labelled SIMULATED). No algorithm is invented.
MANDATORY_UNVERIFIED_DUTIES = ("CAPABILITY_CLASS_STRUCTURE", "OUTCOME_ACCESS_DECLARATION_GOVERNED_BEFORE_BUILD", "S28_INPUTS_RESOLVE", "S28_REPRODUCTION", "S28_FULL_CONFORMANCE")

@dataclass(frozen=True)
class DutyEvidence:
    """Tracker-originated evidence that named mandatory duties were VERIFIED by a real Tracker check. Never a package field; a caller string/dict is not evidence."""
    duties: frozenset
    evidence_ref: str
    def __post_init__(self):
        if not isinstance(self.duties, frozenset) or not self.duties or not all(isinstance(d, str) for d in self.duties):
            raise Refusal(repr(self.duties), code="DUTY_EVIDENCE_MALFORMED")
        if not isinstance(self.evidence_ref, str) or not self.evidence_ref.strip():
            raise Refusal("evidence_ref", code="DUTY_EVIDENCE_WITHOUT_REF")

def unresolved_mandatory(adm, evidence, *, simulation=False, baseline_connected=True):
    """Mandatory duties still unverified for this admission: [(duty, reason)]. Fail closed. Evidence that is absent or not a DutyEvidence verifies nothing. In QUALIFIED mode
    (simulation=False, the default) NO evidence discharges anything, because no real Tracker verifier exists for any of these duties (a typed object anyone can construct is not
    authority); only an explicit SIMULATION run lets DutyEvidence stand in, and such a run is never qualified. A missing baseline connection is held in qualified mode (TR-02: one
    registry/lifecycle path)."""
    verified = evidence.duties if (simulation and isinstance(evidence, DutyEvidence)) else frozenset()
    out = [(d, "UNRESOLVED_MANDATORY_VERIFICATION") for d, _ in adm.unverified if d in MANDATORY_UNVERIFIED_DUTIES and d not in verified]
    if evidence is not None and not isinstance(evidence, DutyEvidence):
        out.append(("DUTY_EVIDENCE", "DUTY_EVIDENCE_MALFORMED"))
    if not simulation and not baseline_connected:
        out.append(("BASELINE_REGISTRATION", "BASELINE_NOT_CONNECTED"))
    return out

@dataclass
class Admission:
    classification: str
    manifest: Optional[Manifest] = None
    hashes: Optional[Tuple[str, str, str]] = None
    feature_key: Optional[FeatureKey] = None
    subject_key: Optional[str] = None
    definition: Optional[FeatureDefinitionRecord] = None
    failed: List[Tuple[str, str]] = field(default_factory=list)
    lookup_gate: Optional[str] = None
    notes: List[str] = field(default_factory=list)
    ancestry: Tuple[str, str] = ("NOT_REQUIRED", "")                 # R54: whole-ancestry state, separate from the narrow fit-reference currency: NOT_REQUIRED | UNKNOWN:<why> | FAIL:<code> | PASS_CANDIDATE
    unverified: List[Tuple[str, str]] = field(default_factory=list)   # duties the Tracker could NOT determine: labelled, never certified
    upstream_basis: Optional[dict] = None                            # R56 BATCH 45: the CHECKED upstream basis (pinned snapshot) when an opted-in metadata readback passed; None otherwise

    @property
    def admissible(self):
        return not self.failed and self.classification == QUANT_FEATURE

def baseline_definition(pkg: BuildPackage, manifest: Manifest, prog_hash: str) -> FeatureDefinitionRecord:
    idf = pkg.identity_fields
    base = FeatureDefinitionRecord(
        manifest.feature_id, manifest.feature_version, pkg.semantic_definition,
        "SALIX_EXPR_PROGRAM_V1:" + prog_hash, (), pkg.era_id, "", "", manifest.instrument, manifest.timeframe)
    return FeatureDefinitionRecord(
        manifest.feature_id, manifest.feature_version, pkg.semantic_definition,
        "SALIX_EXPR_PROGRAM_V1:" + prog_hash, (), pkg.era_id,
        base.computed_definition_hash(), base.computed_graph_hash(), manifest.instrument, manifest.timeframe,
        declared_normalization=idf["declared_normalization"], causal_time_semantics=idf["causal_time_semantics"],
        completion_semantics=idf["completion_semantics"], availability_class=idf["availability_class"],
        source_provider=idf["source_provider"], price_basis=idf["price_basis"],
        data_vintage_mode=idf["data_vintage_mode"], scope_universe=idf["scope_universe"],
        parameters=idf["parameters"], fitted_state=idf["fitted_state"], proxy_status=idf["proxy_status"],
        instrument_applicability=idf["instrument_applicability"])

def build_candidate(pkg: BuildPackage, definition: FeatureDefinitionRecord, *, claim_request_id=None,
                    creation_evidence_ref=None) -> BuiltIdentityCandidate:
    idf = pkg.identity_fields
    return BuiltIdentityCandidate(
        feature_id=definition.feature_id, feature_version=definition.feature_version,
        definition_hash=definition.definition_hash, graph_hash=definition.graph_hash,
        semantic_definition=definition.semantic_definition, formula=definition.formula,
        lifecycle_state=idf["lifecycle_state"], is_current=idf["is_current"], scope=idf["scope"],
        dependencies=definition.dependencies, instrument=definition.instrument, timeframe=definition.timeframe,
        source_provider=idf["source_provider"], lineage_ref="build:" + pkg.attempt_id,
        creation_reason_ref=pkg.creation_reason_ref, created_by=pkg.created_by, authority_ref=pkg.authority_ref,
        creation_evidence_ref=creation_evidence_ref or pkg.creation_evidence_ref,
        declared_normalization=idf["declared_normalization"], causal_time_semantics=idf["causal_time_semantics"],
        completion_semantics=idf["completion_semantics"], availability_class=idf["availability_class"],
        price_basis=idf["price_basis"], data_vintage_mode=idf["data_vintage_mode"], scope_universe=idf["scope_universe"],
        parameters=idf["parameters"], fitted_state=idf["fitted_state"], proxy_status=idf["proxy_status"],
        claim_request_id=claim_request_id, instrument_applicability=idf["instrument_applicability"])

def _check_producer_binding(pkg, producer_authority, a):
    """Composer 27/28 BUILD_OUTPUT_PACKAGE interface producer binding (C25 'Missing is UNSATISFIED'; D6 minimum admission). `producer_authority` = {"lookup": callable(scope, interface_id, version) -> record|None, "source_ref": str, "interface_id": str}: a SOURCE-OWNED input (the governed record is Manager-only), so
    with none supplied the duty is labelled unverified (never certified, never invented) and the build is not failed for a source this repository cannot read; WITH one supplied a missing, malformed, foreign-interface or unadmitted binding FAILS the build. Admission is exact seven-field equality with the authority's record."""
    if producer_authority is None:
        a.unverified.append(("COMPOSER_PRODUCER_BINDING_ADMISSION", "NOT_VERIFIED_NO_AUTHORITY_SUPPLIED")); return
    from ..binding import producer_admission as PA
    try: lookup, ref, iface = producer_authority["lookup"], producer_authority["source_ref"], producer_authority["interface_id"]
    except (KeyError, TypeError): a.failed.append(("PRODUCER_BINDING", "PRODUCER_AUTHORITY_MALFORMED")); return
    if pkg.producer_binding is None: a.failed.append(("PRODUCER_BINDING", "PRODUCER_BINDING_MISSING_UNSATISFIED")); return
    if not isinstance(pkg.producer_binding, dict) or pkg.producer_binding.get("interface_id") != iface: a.failed.append(("PRODUCER_BINDING", "PRODUCER_BINDING_FOREIGN_INTERFACE")); return
    try: d = PA.admit(pkg.producer_binding, lookup, ref)
    except Refusal as e: a.failed.append(("PRODUCER_BINDING", e.code)); return
    if d.status != PA.ADMITTED_AGAINST_SUPPLIED_AUTHORITY: a.failed.append(("PRODUCER_BINDING", d.reason))

_LEARNED_EDGES = ("LEARNED_DERIVED_MODEL_EDGE", "MODEL_GENERATION_INPUT_EDGE")

@dataclass(frozen=True)
class AncestryQueryReceipt:
    """R52: the resolver's IMMUTABLE echo of the exact query it answered. A cached or replayed binding made for another feature/version/generation/fit set carries THAT query's echo, so intake can compare the echo with THIS intake's own values before it uses the closure. Every field is a raw typed value copied from the query (no derived identity, no byte encoding, no guessed equality between different-typed things): instrument, timeframe, feature_id, feature_version, the raw UPSTREAM_MODEL_ID / UPSTREAM_GENERATION_ID strings, and the fit references as (generation, ref_hash) pairs. `closure_id` names the closure record the receipt was issued for (self-consistency with the binding's record only; it proves no provenance). Candidate: the resolver's appointment and any signature over the receipt are HELD."""
    instrument: str; timeframe: str; feature_id: str; feature_version: str
    upstream_model_id: str; upstream_generation_id: str
    fit_refs: tuple          # sorted tuple of (generation, ref_hash)
    closure_id: str

def query_receipt_for(feature_key, upstream_model_id, upstream_generation_id, fit_refs, closure_id) -> AncestryQueryReceipt:
    """What an honest resolver builds from the query it was handed (also used by the tests as the genuine-resolver positive control)."""
    return AncestryQueryReceipt(feature_key.scope.instrument, feature_key.scope.timeframe, feature_key.feature_id, feature_key.feature_version, upstream_model_id, upstream_generation_id,
                                tuple(sorted((r.get("generation"), r.get("ref_hash")) for r in fit_refs)), closure_id)

@dataclass(frozen=True)
class AncestryBinding:
    """What an EXPLICIT owner-supplied ancestry resolver returns (R54/R52). The resolver, not intake, owns the mapping from the package's two strings and its fit references to nodes of a closure record; intake assumes NO string/number equality between the package fields and node ids or hashes (the sources do not give one). The binding names: the closure `record` (ml/closure ClosureRecord), the node id the resolver says is this FEATURE (`subject_node`), the nodes it says correspond to UPSTREAM_MODEL_ID / UPSTREAM_GENERATION_ID, and one node per fit-reference generation (`fit_ref_nodes`, a mapping or pairs; normalised to an immutable tuple of pairs). `query_receipt` is the resolver's immutable echo of the query it answered: intake compares it with THIS intake before using anything else (a consistent binding for another query is refused). Intake then CHECKS the node claims against the DERIVED closure. Candidate only: the completeness witness stays unadmitted."""
    record: object
    subject_node: str
    upstream_model_node: str
    upstream_generation_node: str
    fit_ref_nodes: object
    query_receipt: object = None
    def __post_init__(self):
        f = self.fit_ref_nodes
        if isinstance(f, dict): object.__setattr__(self, "fit_ref_nodes", tuple(sorted(f.items(), key=lambda kv: repr(kv[0]))))
        elif not (isinstance(f, tuple) and all(isinstance(x, tuple) and len(x) == 2 for x in f)): object.__setattr__(self, "fit_ref_nodes", None)

def _check_ancestry(pkg, m, a, resolver):
    """R54 (Composer V9 s27/s28): UPSTREAM_MODEL_ID/UPSTREAM_GENERATION_ID are ancestry EDGES whose closure is governed by Contract DEPENDENCY_CLOSURE_RECORD / ANCESTRY_CLOSURE_REPORT. Two strings in the package correlate to nothing by themselves, and the narrow fit-reference currency (`check_fit_refs`) is not whole-ancestry completeness. A learned-derived build (fit_refs non-empty) is therefore ancestry UNKNOWN (held: intake does not proceed) unless an EXPLICIT `ancestry_resolver(feature_key, upstream_model_id, upstream_generation_id, fit_refs)` returns an AncestryBinding whose closure (1) is well-formed, (2) DERIVES to PASS, (3) has the claimed subject node as its own subject, (4) reaches the upstream-model and upstream-generation nodes AND every fit-reference node, (5) with at least one content-carrying learned/model-generation edge among the edges into reached model/generation nodes. Any contradiction FAILS; a missing resolver/binding stays UNKNOWN."""
    if not m.data["fit_refs"]: a.ancestry = ("NOT_REQUIRED", ""); return
    bo = pkg.build_output if isinstance(pkg.build_output, dict) else {}
    mid, gid = bo.get("UPSTREAM_MODEL_ID"), bo.get("UPSTREAM_GENERATION_ID")
    def fail(code): a.ancestry = ("FAIL", code); a.failed.append(("ANCESTRY_CLOSURE", code))
    def held(why): a.ancestry = ("UNKNOWN", why); a.failed.append(("ANCESTRY_CLOSURE", "ANCESTRY_CLOSURE_UNRESOLVED_HELD"))
    if not (isinstance(mid, str) and mid.strip() and isinstance(gid, str) and gid.strip()): a.ancestry = ("FAIL", "LEARNED_DERIVED_WITHOUT_UPSTREAM_GENERATION_IDENTITY"); return      # already a failed dimension via the build-output contract check: not re-added
    if a.feature_key is None: return held("SUBJECT_IDENTITY_NOT_DERIVED")
    if resolver is None: return held("NO_RESOLVER_SUPPLIED")
    from ..ml import closure as CL
    import copy
    snap_refs = copy.deepcopy(list(m.data["fit_refs"]))                                      # R52: expected-query snapshot pinned BEFORE the port is called; the port gets its OWN detached copy
    b = resolver(a.feature_key, mid, gid, copy.deepcopy(snap_refs))
    if m.data["fit_refs"] != snap_refs: return fail("ANCESTRY_RESOLVER_MUTATED_PARSED_MANIFEST")   # belt and braces: callback effects must not reach the verified manifest
    if b is None: return held("RESOLVER_RETURNED_NO_BINDING")
    if not isinstance(b, AncestryBinding) or b.fit_ref_nodes is None: return fail("ANCESTRY_BINDING_MALFORMED")
    qr = b.query_receipt
    if qr is None: return held("QUERY_RECEIPT_ABSENT_MAPPING_NOT_ESTABLISHED")            # the mapping to THIS query cannot be established: UNKNOWN, never a pass
    if not isinstance(qr, AncestryQueryReceipt): return fail("ANCESTRY_QUERY_RECEIPT_MALFORMED")
    here = query_receipt_for(a.feature_key, mid, gid, snap_refs, qr.closure_id)
    if qr != here: return fail("ANCESTRY_BINDING_QUERY_MISMATCH")                        # a consistent binding issued for another feature/version/generation/fit set (cache or replay)
    fit_nodes = dict(b.fit_ref_nodes)
    try: v = CL.derive(b.record)
    except Refusal as e: return fail("ANCESTRY_CLOSURE_MALFORMED:" + e.code)
    rec = b.record
    if qr.closure_id != rec.closure_id: return fail("ANCESTRY_RECEIPT_FOR_ANOTHER_CLOSURE")
    if v.verdict != "PASS": return fail("ANCESTRY_CLOSURE_NOT_PASS:" + ",".join(v.reasons))
    if rec.subject_id != b.subject_node: return fail("ANCESTRY_CLOSURE_FOR_ANOTHER_SUBJECT")
    reached = set(v.reached)
    if b.upstream_model_node not in reached or b.upstream_generation_node not in reached: return fail("UPSTREAM_ID_NOT_IN_CLOSURE")
    gens = [r.get("generation") for r in snap_refs]
    if any(g not in fit_nodes or fit_nodes[g] not in reached for g in gens): return fail("FIT_REFERENCE_NOT_IN_CLOSURE")
    if not any(e.edge_class in _LEARNED_EDGES and e.content_carrying and e.child in ({rec.subject_id} | reached) and e.parent in (b.upstream_model_node, b.upstream_generation_node) for e in rec.edges):
        return fail("NO_LEARNED_EDGE_TO_UPSTREAM_IDS")
    a.ancestry = ("PASS_CANDIDATE", "")

UPSTREAM_METADATA_KEYS = ("UPSTREAM_MODEL_ID", "UPSTREAM_MODEL_VERSION", "UPSTREAM_TRAIN_WINDOW", "UPSTREAM_PREDICTION_TS", "UPSTREAM_EVIDENCE_CLASS", "CAUSAL_GENERATION_METHOD")      # field NAMES from MLCore p998 (the last is the source's "causal generation method", label is a CANDIDATE); values are OPAQUE: no codec, domain, enum, time unit or VERSION==GENERATION_ID equality is chosen here
_TYPED_SCALARS = (str, int, float, bool, type(None), bytes)
def _typed_eq(x, y):
    """Recursive TYPED equality of OPAQUE values: exact type at every level (no bool/int/float conflation, no tuple/list conflation). Returns True/False, or None for a shape this check does not support (never coerced by repr/str/hash)."""
    if type(x) is not type(y): return False if all(type(v) in _TYPED_SCALARS + (tuple, list, dict) for v in (x, y)) else None
    if type(x) in _TYPED_SCALARS: return x == y
    if type(x) in (tuple, list):
        if len(x) != len(y): return False
        r = [_typed_eq(i, j) for i, j in zip(x, y)]
        return None if None in r else all(r)
    if type(x) is dict:
        if list(sorted(x, key=repr)) != list(sorted(y, key=repr)) or any(type(k) is not str for k in x): return False if all(type(k) is str for k in list(x) + list(y)) else None
        r = [_typed_eq(x[k], y[k]) for k in x]
        return None if None in r else all(r)
    return None
def _check_upstream_metadata(pkg, m, a, source, fail):
    """R56 BATCH 40 (MLCore p997/p998; Root195): through an OPTIONAL SUPPLIED subject-bound readback `source(feature_key, upstream_model_id, upstream_generation_id) -> dict|None`, a learned-derived build's package metadata must equal the independently supplied record BEFORE any effect. The record must echo THIS subject (`SUBJECT` = instrument, timeframe, feature_id, feature_version, upstream_model_id, upstream_generation_id) and carry each source-named key; the package's `build_output` must carry the same keys with type-exact equal opaque values. Missing basis (no record, key absent either side) is HELD, a foreign/changed/malformed/raising readback FAILS. No receipt presence is a causal proof; whether the Tracker package must carry these at all stays a source-owner decision, so this is opt-in only (no source => legacy admission unchanged). Real metadata instances are HELD."""
    import copy
    if not m.data["fit_refs"]: return
    live = pkg.build_output if isinstance(pkg.build_output, dict) else {}
    try: bo = copy.deepcopy(live)                                                            # pinned BEFORE the callback: every comparison below uses THIS snapshot, never the caller-owned alias
    except Exception: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_MALFORMED")
    mid, gid = bo.get("UPSTREAM_MODEL_ID"), bo.get("UPSTREAM_GENERATION_ID")
    if a.feature_key is None: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_HELD:SUBJECT_IDENTITY_NOT_DERIVED")
    try: rec = source(a.feature_key, mid, gid)
    except Exception: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_SOURCE_RAISED")
    if set(live) != set(bo): return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_PACKAGE_CHANGED_BY_SOURCE")
    verdicts = {k: _typed_eq(live[k], bo[k]) for k in bo}
    if any(v is False for v in verdicts.values()): return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_PACKAGE_CHANGED_BY_SOURCE")      # a DEFINITE change is never masked by an unrelated unsupported sibling
    for k in UPSTREAM_METADATA_KEYS + ("UPSTREAM_GENERATION_ID",):
        if k in bo and verdicts[k] is None: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_HELD:UNSUPPORTED_ORIGINAL_BASIS:" + k)      # the REQUIRED original basis cannot be checked unchanged: HELD, never an implicit pass
    if rec is None: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_HELD:NO_RECORD")
    if type(rec) is not dict: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_MALFORMED")
    try: rec = copy.deepcopy(rec)
    except Exception: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_MALFORMED")
    k = a.feature_key
    if rec.get("SUBJECT") != (k.scope.instrument, k.scope.timeframe, k.feature_id, k.feature_version, mid, gid): return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_FOREIGN_SUBJECT")
    for key in UPSTREAM_METADATA_KEYS:
        if bo.get(key) in (None, "", (), [], {}): return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_HELD:PACKAGE_FIELD_MISSING:" + key)
        if rec.get(key) in (None, "", (), [], {}): return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_HELD:READBACK_FIELD_MISSING:" + key)
        eq = _typed_eq(bo[key], rec[key])
        if eq is None: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_HELD:UNSUPPORTED_VALUE_SHAPE:" + key)
        if not eq: return fail("UPSTREAM_METADATA", "UPSTREAM_METADATA_DIFFERS:" + key)
    a.upstream_basis = {k2: copy.deepcopy(bo[k2]) for k2 in UPSTREAM_METADATA_KEYS + ("UPSTREAM_GENERATION_ID",) if k2 in bo}      # the CHECKED original, detached

def _check_inputs(m, resolver, fail):
    """R55 (Composer s28 'Every input must resolve to a Tracker identity or a returned node. Dangling or unresolved input fails'). The EXTERNAL input names are the manifest's declared `inputs` PLUS the `name` of every input-op leaf node; each must resolve through the SUPPLIED `resolver(name) -> True` (a Tracker identity). A node ID never witnesses an input NAME: a leaf named like its own external input (or a computed node given that name) would otherwise self-certify a still-unresolved input by namespace collision, so `returned_nodes` is deliberately EMPTY for leaves (internal node-to-node references are checked at manifest parse as DANGLING_ARG; no key exists for an input that is another build's returned node, so that case is only resolvable if the supplied resolver itself answers True). Anything not exactly True, or a raising resolver, is UNRESOLVED and fails. Returns the unverified-duty reason: a supplied resolver is NOT Tracker-originated duty evidence, so the mandatory duty stays unverified for qualified acceptance (DutyEvidence decides)."""
    if resolver is None: return "NOT_VERIFIED_NO_RESOLVER_SUPPLIED"
    ids = list(m.data["inputs"]) + [n["name"] for n in m.data["nodes"] if n.get("op") == "input" and isinstance(n.get("name"), str) and n["name"] not in m.data["inputs"]]
    try: ok = {i for i in ids if resolver(i) is True}
    except Exception: fail("INPUT_RESOLUTION", "INPUT_RESOLVER_RAISED"); return "RESOLVER_RAISED"
    try: check_inputs_resolve(ids, ok, set())
    except Refusal as e: fail("INPUT_RESOLUTION", e.code); return "RESOLVER_LEFT_INPUTS_UNRESOLVED"
    return "SUPPLIED_RESOLVER_RESOLVED_ALL_NOT_TRACKER_ORIGINATED_EVIDENCE"

FITTING_DUTY_KEYS = ("fitting_window", "target_outcome_consulted", "data_vintage", "instrument_set", "holdout_exposure_state", "attempt_identity", "code_formula_hash")      # CANDIDATE labels for the SEVEN Registry p132 duties (outcome-bearing fitting requires a governed manifest with: fitting window, target/outcome consulted, data vintage, instrument set, holdout exposure state, attempt identity, code/formula hash). NOT a governed carrier or codec.
def _check_fitting_manifests(pkg, m, source, fail, order_access_of=None):
    """R56 (Registry p132; B07 'fitting-manifest 7-field completeness NOT enforced'): through an OPTIONAL SUPPLIED readback `source(generation, ref_hash) -> dict|None` (the governed fitting manifest of THAT fit generation), every fit reference must resolve to a record that (1) names the SAME generation and ref_hash, (2) carries all seven duties non-empty (missing = HELD), (3) declares `target_outcome_consulted` as an exact bool and does not CONTRADICT the order's OUTCOME_INFORMATION_ACCESS declaration (outcome consulted without PERMITTED_UNDER_DECLARED_FITTING_CONTRACT refuses), (4) lists the manifest's instrument in its instrument_set. Values are OPAQUE (no fitting algorithm, no canonical carrier/codec, no equality between code_formula_hash and any Tracker hash is claimed). The source is read ONCE per reference; only an exact plain `dict` is accepted and it is deep-copied before use. NOTE (B07, Root source read): `check_conformance` still HARD-REFUSES every PERMITTED_UNDER_DECLARED_FITTING_CONTRACT declaration (PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE); this seam does NOT release that hold and a consistent seven-field record is not a verified contract."""
    import copy
    access = (pkg.request_record or {}).get("OUTCOME_INFORMATION_ACCESS")
    if order_access_of is not None:                                                                  # correlate with the ONE order authority's own stored constraint (ClaimService.verified_order), read ONCE; the ORDER's value is authoritative
        try: oa = order_access_of(pkg.order_id)
        except Exception: fail("FITTING_MANIFEST", "FITTING_ORDER_READBACK_HELD"); return
        if oa != access: fail("FITTING_MANIFEST", "FITTING_PACKAGE_ACCESS_DECLARATION_DIFFERS_FROM_ORDER"); return
        access = oa
    for f in m.data["fit_refs"]:
        g, h = f["generation"], f["ref_hash"]
        try: rec = source(g, h)
        except Exception: fail("FITTING_MANIFEST", "FITTING_MANIFEST_SOURCE_RAISED"); continue
        if rec is None: fail("FITTING_MANIFEST", "FITTING_MANIFEST_HELD:NO_RECORD:%s" % (g,)); continue
        if type(rec) is not dict: fail("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED"); continue          # exact dict only: a subclass could answer differently per call
        try: rec = copy.deepcopy(rec)
        except Exception: fail("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED"); continue
        if rec.get("generation") != g or rec.get("ref_hash") != h or type(rec.get("generation")) is not type(g): fail("FITTING_MANIFEST", "FITTING_MANIFEST_FOREIGN_TO_FIT_REF:%s" % (g,)); continue
        miss = [k for k in FITTING_DUTY_KEYS if rec.get(k) in (None, "", (), [], {})]
        if miss: fail("FITTING_MANIFEST", "FITTING_MANIFEST_HELD:MISSING:" + ",".join(miss)); continue
        c = rec["target_outcome_consulted"]
        if type(c) is not bool: fail("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED:target_outcome_consulted"); continue
        if c and access != "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT": fail("FITTING_MANIFEST", "FITTING_MANIFEST_CONTRADICTS_OUTCOME_ACCESS_DECLARATION"); continue
        iset = rec["instrument_set"]
        if not (isinstance(iset, (list, tuple)) and all(isinstance(x, str) for x in iset)): fail("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED:instrument_set"); continue
        if m.instrument not in iset: fail("FITTING_MANIFEST", "FITTING_MANIFEST_INSTRUMENT_NOT_IN_FITTING_SET"); continue
        if not all(isinstance(rec[k], str) for k in ("attempt_identity", "code_formula_hash")): fail("FITTING_MANIFEST", "FITTING_MANIFEST_MALFORMED:identity"); continue

PIN_POLICY_STRICT_SIM = "SIM_STRICT_PINS_V1"      # R82: EXPLICIT, VERSIONED, opt-in strict applicability (no adopted rule says an omitted pinned field is a defect: the default stays contradiction-only; an unknown label is HELD)
KNOWN_PIN_POLICIES = (PIN_POLICY_STRICT_SIM,)
_PINNED_AT_ORDER = ("REQUEST_SCHEMA_VERSION", "CANDIDATE_IDENTITY", "EXPECTED_DELIVERY_CONTRACT", "OUTCOME_INFORMATION_ACCESS", "RESEARCH_FAMILY_REFERENCE")

def _check_order_local_contract(pkg, source, fail, pin_policy=None):
    """R56 Root247 (Binding p97-99 / News Hub V2 p80-89 at the normal Tracker->Composer dependency): through an OPTIONAL SUPPLIED readback `source(order_id) -> dict` (the ORDER's own stored constraints, e.g. ClaimService.verified_order(order_id).constraints), the applicable consumer-local contract fields carried by the package's request record (TEMPORAL_EVIDENCE_CONTRACT, VINTAGE_MODE, ALLOWED_INPUTS, FORBIDDEN_INPUTS, CAUSAL_FEATURE_AVAILABILITY, SCOPE, CAUSAL_BOUNDARY_DECISION_T, in whatever plain / FW_LOCAL: / ML_LOCAL: shape the order stored them) must equal the ORDER's by canonical bytes. The ORDER is authoritative: a stored field the record omits, differs on, or a local field the order never bound is a REQUEST_RECORD failure; an unreadable/malformed readback HOLDS (fail closed). No field value grammar is invented: ALLOWED_INPUTS etc. are compared as opaque supplied values; relating ALLOWED_INPUTS to the manifest's input identities needs the source-owned value grammar and stays held."""
    from ..composer.order_authority import local_family
    try: oc = source(pkg.order_id)
    except Exception: fail("REQUEST_RECORD", "ORDER_LOCAL_CONTRACT_READBACK_HELD"); return
    if type(oc) is not dict: fail("REQUEST_RECORD", "ORDER_LOCAL_CONTRACT_READBACK_MALFORMED"); return
    rr = pkg.request_record
    if type(rr) is not dict:
        # Root251: check_request_record accepts isinstance(dict); a dict SUBCLASS could carry the compared values yet is not the checked plain snapshot. The opted-in comparison refuses any non-exact-dict record that carries a local field or faces an order that bound one; a non-dict (already failed REQUEST_RECORD) or a subclass with no local field on either side is legacy-unchanged
        if isinstance(rr, dict) and (any(type(k) is str and local_family(k) for k in rr) or any(type(k) is str and local_family(k) for k in oc)): fail("REQUEST_RECORD", "ORDER_LOCAL_CONTRACT_RECORD_SHAPE_UNSUPPORTED")
        return
    def same(x, y):
        try: return canonical_bytes(x) == canonical_bytes(y)
        except Exception: return False
    for k in sorted(k for k in oc if type(k) is str and local_family(k)):
        if k not in rr: fail("REQUEST_RECORD", "ORDER_LOCAL_CONTRACT_OMITS:" + k)
        elif not same(rr[k], oc[k]): fail("REQUEST_RECORD", "ORDER_LOCAL_CONTRACT_DIFFERS:" + k)
    for k in sorted(k for k in rr if type(k) is str and local_family(k) and k not in oc): fail("REQUEST_RECORD", "ORDER_LOCAL_CONTRACT_DIFFERS:" + k)      # a local field (or another consumer's) the order never bound
    if pin_policy is not None and pin_policy not in KNOWN_PIN_POLICIES: fail("REQUEST_RECORD", "ORDER_PIN_POLICY_UNKNOWN_HELD"); return
    strict = pin_policy == PIN_POLICY_STRICT_SIM
    for k in _PINNED_AT_ORDER:      # R81 F03/F04: the fields the order bound at creation and the build gate restates (`BUILD_BOUND` and the schema version), compared ONLY where the order stored them (a legacy order without them creates no key and is unchanged); a contradiction or another TYPE is a defect before any effect
        if strict and k in oc and k not in rr: fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_MISSING:" + k); continue          # R82 strict SIM: a field the order pinned must be restated by the record
        if k not in oc or k not in rr: continue                                                    # an omission is not a contradiction: existing records that never restate a pinned field are unchanged (the schema version itself is mandatory in the record: `request_record`)
        if not same(rr[k], oc[k]): fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:" + k)
    if strict: from ..composer.order_authority import intent_check; intent_check(rr, oc, fail)
    bo = pkg.build_output
    if strict and "REQUEST_SCHEMA_VERSION" in oc and (type(bo) is not dict or "REQUEST_SCHEMA_VERSION" not in bo): fail("BUILD_OUTPUT", "ORDER_PINNED_BUILD_OUTPUT_SCHEMA_VERSION_MISSING")
    if type(bo) is dict and "REQUEST_SCHEMA_VERSION" in bo and "REQUEST_SCHEMA_VERSION" in oc and not same(bo["REQUEST_SCHEMA_VERSION"], oc["REQUEST_SCHEMA_VERSION"]): fail("BUILD_OUTPUT", "ORDER_PINNED_BUILD_OUTPUT_SCHEMA_VERSION_DIFFERS")      # the OUTPUT copy is required to agree only when it exists (s27 group 2 token); no key is created in an output that lacks it

def admit(pkg: BuildPackage, *, accepted_fit_generations: dict, conformance=None, producer_authority=None, ancestry_resolver=None, input_resolver=None, fitting_source=None, upstream_metadata_source=None, order_access_of=None, permitted_contract_source=None, order_contract_of=None, order_pin_policy=None) -> Admission:
    """Pure admissibility + identification (no journal effects)."""
    if type(pkg.quant_feature_requested) is not bool:      # R56 s35 (TR-06): the request flag decides NO_QUANT_FEATURE vs a requested build; a non-bool (0/None/""/forged __bool__) is an unreadable request, never "no build requested"
        a0 = Admission(FAILED_REQUESTED_BUILD); a0.failed.append(("CLASSIFICATION", "QUANT_REQUEST_FLAG_NOT_EXACT_BOOL")); return a0
    if not pkg.quant_feature_requested:
        # Explicit NO_QUANT_FEATURE only when no quant build was requested AND none was supplied.
        if pkg.manifest is not None:
            a = Admission(FAILED_REQUESTED_BUILD)
            a.failed.append(("CLASSIFICATION", "MANIFEST_SUPPLIED_FOR_NO_QUANT_REQUEST"))
            return a
        return Admission(NO_QUANT_FEATURE)
    a = Admission(QUANT_FEATURE)
    def fail(dim, code):
        a.failed.append((dim, code))
    for _n in PROVENANCE_STR_FIELDS:      # R57 B04: creation provenance must be exact non-empty str BEFORE anything is parsed or hashed (an object/None/int/empty here used to be accepted in simulation, or crash later with a non-Refusal TypeError). Names only are reported, never values.
        _v = getattr(pkg, _n, None)
        if type(_v) is not str or not _v.strip(): fail("PROVENANCE", "PROVENANCE_FIELD_NOT_NONEMPTY_STR:" + _n)
    if pkg.creation_request_id is not None and (type(pkg.creation_request_id) is not str or not pkg.creation_request_id.strip()): fail("PROVENANCE", "PROVENANCE_FIELD_NOT_NONEMPTY_STR:creation_request_id")
    if a.failed:
        a.classification = FAILED_REQUESTED_BUILD; return a
    try:
        if not isinstance(pkg.manifest, dict):
            raise Refusal("no manifest for a requested quant build", code="MANIFEST_MISSING")
        try:                                              # ceilings first: they bound the parse; absence refuses, nothing is defaulted
            ceilings = check_ceilings(pkg.resource_ceiling_ref, pkg.resource_ceilings)
        except Refusal as e:
            a.failed.append(("RESOURCE_CEILING", e.code)); a.classification = FAILED_REQUESTED_BUILD
            return a
        m = Manifest.from_dict(pkg.manifest, ceilings)
    except Refusal as e:
        fail("SCHEMA", e.code)
        a.classification = FAILED_REQUESTED_BUILD      # TR-06: never silently baseline-only / NONE
        return a
    a.manifest = m
    if type((pkg.identity_fields or {}).get("completion_semantics")) is str and pkg.identity_fields["completion_semantics"] == "COMPLETED_CONTAINING_T":
        fail("BUILD_CONFORMANCE", COMPLETION_CAUSAL_CODE)      # Composer Binding V1 s8 (p92): COMPLETED_CONTAINING_T may not be used as causal decision input. Only that exact named token is refused; the full completion_semantics vocabulary is source-owned and not invented here.
    # s7A request record (stage ORDER: the package carries an order_id). Missing record fails closed; UNKNOWN target -> REVIEW_REQUIRED, not admitted.
    if pkg.request_record is None:
        fail("REQUEST_RECORD", "REQUEST_RECORD_MISSING")
    else:
        try:
            if check_request_record(pkg.request_record, "ORDER") == "REVIEW_REQUIRED":
                fail("REQUEST_RECORD", "REQUEST_REVIEW_REQUIRED_TARGET_CONSUMER_UNKNOWN")
        except Refusal as e:
            fail("REQUEST_RECORD", e.code)
    if order_contract_of is not None: _check_order_local_contract(pkg, order_contract_of, fail, order_pin_policy)      # R56 Root247 optional supplied readback; legacy admission is unchanged without it
    _check_producer_binding(pkg, producer_authority, a)
    a.hashes = (manifest_hash(m), graph_hash(m), program_hash(m))
    if (pkg.declared_manifest_hash, pkg.declared_graph_hash, pkg.declared_program_hash) != a.hashes:
        fail("HASH_BINDING", "DECLARED_HASH_NOT_RECOMPUTED_HASH")
    if (m.instrument, m.timeframe) != (pkg.expected_instrument, pkg.expected_timeframe):
        fail("SCOPE_BINDING", "MANIFEST_SCOPE_DIFFERS_FROM_REQUEST")
    try:
        check_declared(m)
    except Refusal as e:
        fail("CAPABILITY", e.code)
    try:
        check_build_output(pkg.build_output, order_id=pkg.order_id, creation_request_id=pkg.creation_request_id or pkg.request_id,
                           learned_derived=bool(m.data["fit_refs"]))
    except Refusal as e:
        fail("BUILD_OUTPUT_CONTRACT", e.code)
    pc_held = False
    _bo = pkg.build_output; _decl = (pkg.request_record or {}).get("OUTCOME_INFORMATION_ACCESS"); _bdecl = _bo.get("OUTCOME_INFORMATION_ACCESS") if isinstance(_bo, dict) else None
    if permitted_contract_source is not None and "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT" in (_decl, _bdecl):          # R56 B07 (Root #295): a supplied contract echo can never override the ORDER's own stored constraint. Read ONCE BEFORE the contract source is consulted, independent of fitting_source/fit refs.
        if order_access_of is None: fail("BUILD_CONFORMANCE", "PERMITTED_ORDER_ACCESS_READBACK_NOT_SUPPLIED_HELD"); pc_held = True
        else:
            try: _oa = order_access_of(pkg.order_id)
            except Exception: fail("BUILD_CONFORMANCE", "PERMITTED_ORDER_ACCESS_READBACK_HELD"); pc_held = True
            else:
                if not (_oa == _decl == _bdecl == "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT"): fail("BUILD_CONFORMANCE", "PERMITTED_PACKAGE_ACCESS_DECLARATION_DIFFERS_FROM_ORDER"); pc_held = True
    try:
        pc = None if (permitted_contract_source is None or pc_held) else (lambda: permitted_contract_source(pkg.order_id, tuple(sorted(f["generation"] for f in m.data["fit_refs"]))))      # R56 B07 optional supplied readback; None => the hard hold is unchanged
        check_conformance(pkg.build_output, conformance, (pkg.request_record or {}).get("OUTCOME_INFORMATION_ACCESS"), pc, {"order_id": pkg.order_id, "fit_generations": tuple(sorted(f["generation"] for f in m.data["fit_refs"]))})            # Tracker-originated verification evidence; none supplied => FORBIDDEN is held
        # R18: the declaration compared above comes from the request_record SUPPLIED INSIDE the BuildPackage. The ORDER's own stored OIA constraint (ClaimService.verified_order.constraints) IS readable and is correlated by the optional fitting/order readback (`order_access_of`, R56) when that is supplied;
        # without it this equality is STRUCTURAL only and governed-before-build binding is unverified.
        a.unverified.append(("OUTCOME_ACCESS_DECLARATION_GOVERNED_BEFORE_BUILD", "NOT_VERIFIED_SUPPLIED_RECORD_STRUCTURAL_EQUALITY"))
        # Composer s28 duties the Tracker cannot determine here (R19): exact input ids are prose-only (no key; check_inputs_resolve is never called), the pipeline's hash recomputation is
        # domain-limited (not a build-output reproduction claim), and full s28 conformance is a boundary the Tracker did not assess.
        a.unverified.extend([("S28_INPUTS_RESOLVE", _check_inputs(m, input_resolver, fail)), ("S28_REPRODUCTION", "NOT_VERIFIED_DOMAIN_LIMITED_HASH_RECOMPUTE_ONLY"),
                             ("S28_FULL_CONFORMANCE", "NOT_ASSESSED_BOUNDARY")])
    except Refusal as e:
        fail("BUILD_CONFORMANCE", e.code)
    try:
        check_capability_declaration(pkg.capability_declaration, m, pkg.resource_ceiling_ref)
        # Parent V1.2 capability-emulation firewall: class-to-structure verification is mandatory. Enum membership (checked above) is NOT that verification, and no source read
        # defines the compatibility semantics: the declared class is carried UNVERIFIED (never read as certified); an ambiguous classification would route to GENERIC_EXTENSION review.
        a.unverified.append(("CAPABILITY_CLASS_STRUCTURE", "NOT_VERIFIED_NO_SOURCE_COMPATIBILITY_RULE"))
    except Refusal as e:
        fail("CAPABILITY_DECLARATION", e.code)
    try:
        check_fit_refs(m.data["fit_refs"], accepted_fit_generations)
    except Refusal as e:
        fail("FIT_ANCESTRY", e.code)
    if fitting_source is not None and m.data["fit_refs"]: _check_fitting_manifests(pkg, m, fitting_source, fail, order_access_of)          # R56 OPTIONAL SUPPLIED (opted-in only); legacy admission is byte-for-byte unchanged without it
    missing = [k for k in REQUIRED_IDENTITY_FIELDS if k not in pkg.identity_fields or pkg.identity_fields[k] is None]
    if missing:
        fail("IDENTITY_CONTENT_KEY", "IDENTITY_FIELDS_MISSING:" + ",".join(missing))
    else:
        a.feature_key = FeatureKey(Scope(m.instrument, m.timeframe), m.feature_id, m.feature_version)
        d = baseline_definition(pkg, m, a.hashes[2])
        key, errs = d.content_identity_key()
        if key is None:
            fail("IDENTITY_CONTENT_KEY", "CONTENT_KEY_NOT_DERIVABLE:" + ",".join(errs))
        else:
            a.definition, a.subject_key = d, key.composite
    _check_ancestry(pkg, m, a, ancestry_resolver)
    if upstream_metadata_source is not None: _check_upstream_metadata(pkg, m, a, upstream_metadata_source, fail)          # R56 BATCH 40 OPTIONAL SUPPLIED (opted-in only)
    gate = construction_gate(pkg.lookup_outcome)
    a.lookup_gate = gate
    if gate == DUPLICATE_OR_NEAR:
        fail("DUPLICATE", "EXACT_OR_NEAR_MATCH_EXISTS")
    elif gate != PROCEED:
        fail("LOOKUP_COMPLETENESS", "INCOMPLETE_LOOKUP")
    if a.failed:
        a.classification = FAILED_REQUESTED_BUILD
    return a

def reserve_authority(claims, pkg: BuildPackage, adm: Admission):
    """Final-authority step: journal-verified order + claim. Returns claim dict or records a failed dimension."""
    try:
        return claims.reserve(subject_key=adm.subject_key, request_id=pkg.request_id, order_id=pkg.order_id,
                              lookup_outcome=pkg.lookup_outcome)
    except ClaimRefusal as e:
        adm.failed.append(("CONSTRUCTION_AUTHORITY", e.code))
        adm.classification = FAILED_REQUESTED_BUILD
        return None

def build_safe_intake_report(pkg: BuildPackage, adm: Admission, *, clock, verdict: str, identity_decision: str,
                             registry_ref: Optional[str]) -> dict:
    Stamp(IDENTITY, clock.now_iso())
    failed = list(adm.failed)
    fit_refs = adm.manifest.data["fit_refs"] if adm.manifest else []
    # R54: ancestry completeness is NOT PASS when s27's learned-derived construction-side ancestry is missing/inconsistent (reason codes from check_build_output), nor when the manifest/hash/fit ancestry failed.
    # R54: whole-ancestry state comes from the closure check (separate from the narrow fit-reference currency verdict below). FAIL on any ancestry failure; UNKNOWN when required ancestry was not resolved; PASS only for NOT_REQUIRED (no fit_refs) or a derived candidate closure.
    _ANC_CODES = ("LEARNED_DERIVED_WITHOUT_UPSTREAM_GENERATION_IDENTITY", "UPSTREAM_ANCESTRY_WITHOUT_LEARNED_DERIVATION")
    st = getattr(adm, "ancestry", ("NOT_REQUIRED", ""))[0]
    hard = adm.manifest is None or any(d in ("SCHEMA", "FIT_ANCESTRY", "HASH_BINDING") or c in _ANC_CODES or (d == "ANCESTRY_CLOSURE" and not c.endswith("UNRESOLVED_HELD")) for d, c in failed)
    ancestry = "FAIL" if (hard and failed) else ("UNKNOWN" if (st == "UNKNOWN" or adm.manifest is None) else ("PASS" if st in ("NOT_REQUIRED", "PASS_CANDIDATE") else "FAIL"))
    oia_fail = [c for d, c in failed if d == "BUILD_CONFORMANCE" and c != COMPLETION_CAUSAL_CODE]      # R56 Root229: the completion-semantics refusal is its own s28 verdict and must not be reported as an outcome-information-access failure
    oia = ("FAIL:" + oia_fail[0]) if oia_fail else ("PASS_ON_SUPPLIED_CONFORMANCE_EVIDENCE" if pkg.build_output is not None and adm.manifest is not None and not any(d == "BUILD_OUTPUT_CONTRACT" for d, _ in failed) else "NOT_ASSESSED")
    from .build_output_check import section27_status
    g27 = section27_status(pkg.build_output, learned_derived=bool(fit_refs), manifest_verified=adm.manifest is not None and not any(d in ("SCHEMA", "HASH_BINDING") for d, _ in failed))
    omissions = ["SOURCE_VINTAGE_NOT_ASSESSED_BOUNDARY"] + (["OUTCOME_ACCESS_NOT_ASSESSED_BOUNDARY"] if oia == "NOT_ASSESSED" else []) \
        + ["S27_GROUP_%d_%s" % (n, st.replace(":", "=")) for n, st in g27 if st.startswith("ABSENT_TOKEN")] \
        + ["S27_PROSE_GROUPS_NO_SOURCE_KEY_NOT_ASSESSED=" + ",".join(str(n) for n, st in g27 if st == "NO_SOURCE_KEY")]
    body = {
        "SAFE_INTAKE_REPORT_ID": "TSIR:" + pkg.attempt_id,
        "BUILD_OUTPUT_PACKAGE": {"ID": pkg.package_id, "HASH": _package_hash_or_sentinel(pkg)},
        "REQUEST": {"REQUEST_ID": pkg.request_id, "CREATION_REQUEST_ID": pkg.creation_request_id or pkg.request_id},
        "INTAKE_VERDICT": verdict, "FAILED_DIMENSIONS": [d for d, _ in failed],
        "FAILED_DIMENSION_REASON_CODES": [c for _, c in failed],
        "IDENTITY_DECISION": identity_decision,
        "RESULTING_FEATURE": ({"FEATURE_ID": adm.feature_key.feature_id, "FEATURE_VERSION": adm.feature_key.feature_version,
                               "REGISTRY_ENTRY_REF": registry_ref} if (adm.feature_key and registry_ref) else None),
        "CANONICAL_SURVIVOR": None, "FEATURE_VERSION_RELATIONSHIP_REF": None,
        "DEPENDENCY_CLOSURE_REF": "DEPCLOSURE:" + (adm.hashes[2] if adm.hashes else "NONE"),
        "ANCESTRY_COMPLETENESS": ancestry,
        "CAUSAL_AVAILABILITY_VERDICT": "PASS_EXPRESSION_CAUSAL_ONLY" if adm.manifest else "NOT_ASSESSED",
        "SOURCE_VINTAGE_PROVENANCE_VERDICT": "NOT_ASSESSED_BOUNDARY",
        "OUTCOME_INFORMATION_ACCESS_VERDICT": oia,
        "LEARNED_OR_FITTED_ANCESTRY_VERDICT": ("PASS_REFS_CURRENT" if fit_refs and not any(d == "FIT_ANCESTRY" for d, _ in failed)
                                               else ("FAIL" if any(d == "FIT_ANCESTRY" for d, _ in failed) else "NONE_DECLARED")),
        "COMPLETION_SEMANTICS_VERDICT": ("FAIL:COMPLETED_CONTAINING_T_NOT_CAUSAL_INPUT" if ("BUILD_CONFORMANCE", COMPLETION_CAUSAL_CODE) in failed else "DECLARED:" + str(pkg.identity_fields.get("completion_semantics"))),
        "CURRENTNESS_HEALTH_ELIGIBILITY_INITIAL_STATE": "CANDIDATE_NOT_CURRENT",
        "OMISSIONS_EXCLUSIONS_REASONS": omissions + (["ANCESTRY_CLOSURE_" + adm.ancestry[0] + (":" + adm.ancestry[1] if adm.ancestry[1] else "")] if adm.ancestry[0] != "NOT_REQUIRED" else []),
        "SAFE_INTAKE_TS": clock.now_iso(), "TRACKER_VERIFIER_ID": VERIFIER_ID,
        "POLICY": {"ID": POLICY["ID"], "VERSION": POLICY["VERSION"], "HASH": POLICY["HASH"]},
    }
    return R.build_report(body)
