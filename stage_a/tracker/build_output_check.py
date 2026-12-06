"""Composer V9 section 27 BUILD_OUTPUT_PACKAGE / section 28 conformance, as Tracker-side validation of a SUPPLIED package.
Source: Composer V9 (Drive 1aMYAmh5i7ogdQ0vIInPKki3lCSV4Nwotx48zllZhfVw) sections 27-28, 38.2. Cited by ID, not copied.
Section 27 lists its fields 'where applicable' and names many of them in PROSE only (request context, purpose/hypothesis, research mode, construction graph,
exact input ids, dependency closures, ...). Only token-named fields and the explicitly conditional/mandatory rules are enforced here; no field name is invented for
a prose-only item and none is defaulted. The package is immutable EVIDENCE: it is never a Gateway package, an active FW/ML input or a registry entry.
Conformance outcomes are computed from supplied verification evidence, never authored."""
from dataclasses import dataclass
from typing import Optional
from ..errors import Refusal

KNOWN_TOKEN_FIELDS = frozenset({
    "CREATION_REQUEST_ID", "ORDER_ID", "CLAIM_ID", "REQUEST_SCHEMA_VERSION", "BUILDER_BUILD_ID", "PURPOSE_PROFILE_ID", "PURPOSE_PROFILE_HASH",
    "SIMULATION_OR_AUTHORITY_CLASS", "INSTRUMENT_PROFILE_ID", "INSTRUMENT_PROFILE_HASH", "SOURCE_CONFIG_ID", "SOURCE_CONFIG_HASH",
    "BUILDER_VERSION", "BUILDER_HASH", "TRACKER_CATALOG_SNAPSHOT_ID", "TRACKER_CATALOG_SNAPSHOT_HASH", "CATALOG_WATERMARK",
    "OUTCOME_INFORMATION_ACCESS", "UPSTREAM_MODEL_ID", "UPSTREAM_GENERATION_ID", "GENERATION_AUTHORITY_CLASS", "BUILT_AT"})
# Section 27: 'The package is never the registry entry' / 'not a Tracker Consumer Gateway package': these identities belong to other objects.
FORBIDDEN_FIELDS = frozenset({"PACKAGE_CLASS", "CONSUMER_BINDING_ID", "CONSUMER_ID", "BOUND_PAYLOAD_OR_PACKAGE_ID", "REGISTRY_ENTRY_REF", "REGISTRY_ENTRY_ID"})
LEARNED_DERIVED_REQUIRED = ("UPSTREAM_MODEL_ID", "UPSTREAM_GENERATION_ID", "GENERATION_AUTHORITY_CLASS")

def _present(v): return type(v) is str and bool(v.strip())      # exact str: a subclass with an overridden strip()/__ne__ is not presence

# R54: Composer V9 s27 "must include, where applicable" groups IN SOURCE ORDER (33 semicolon groups; the earlier "35" count is withdrawn - it is not the source grouping).
# kind: TOKEN = the source names the field key(s); MANIFEST = carried by the verified manifest/BuildPackage hashes (not by a bo key); PROSE = the source names no key (no key is invented).
SECTION27_GROUPS = (
 (1, "CREATION_REQUEST_ID/ORDER_ID/CLAIM_ID", "TOKEN", ("CREATION_REQUEST_ID", "ORDER_ID", "CLAIM_ID")), (2, "REQUEST_SCHEMA_VERSION", "TOKEN", ("REQUEST_SCHEMA_VERSION",)),
 (3, "BUILDER_BUILD_ID", "TOKEN", ("BUILDER_BUILD_ID",)), (4, "request context", "PROSE", ()), (5, "purpose/hypothesis", "PROSE", ()), (6, "research mode", "PROSE", ()),
 (7, "PURPOSE_PROFILE_ID/HASH", "TOKEN", ("PURPOSE_PROFILE_ID", "PURPOSE_PROFILE_HASH")), (8, "SIMULATION_OR_AUTHORITY_CLASS", "TOKEN", ("SIMULATION_OR_AUTHORITY_CLASS",)),
 (9, "INSTRUMENT_PROFILE_ID/HASH", "TOKEN", ("INSTRUMENT_PROFILE_ID", "INSTRUMENT_PROFILE_HASH")), (10, "SOURCE_CONFIG_ID/HASH", "TOKEN", ("SOURCE_CONFIG_ID", "SOURCE_CONFIG_HASH")),
 (11, "BUILDER_VERSION/HASH", "TOKEN", ("BUILDER_VERSION", "BUILDER_HASH")), (12, "TRACKER_CATALOG_SNAPSHOT_ID/HASH", "TOKEN", ("TRACKER_CATALOG_SNAPSHOT_ID", "TRACKER_CATALOG_SNAPSHOT_HASH")),
 (13, "CATALOG_WATERMARK", "TOKEN", ("CATALOG_WATERMARK",)), (14, "construction graph ID/hash", "MANIFEST", ()), (15, "exact input IDs/versions/hashes", "MANIFEST", ()),
 (16, "resolved feature identities/versions", "MANIFEST", ()), (17, "dependency graph/closures", "MANIFEST", ()), (18, "source/vintage/time semantics", "PROSE", ()),
 (19, "operation/grammar versions", "MANIFEST", ()), (20, "parameters", "MANIFEST", ()), (21, "search/candidate set/exclusions", "PROSE", ()),
 (22, "OUTCOME_INFORMATION_ACCESS declaration + fitting/holdout contract ref", "TOKEN", ("OUTCOME_INFORMATION_ACCESS",)), (23, "bounded materialization/query policy ref", "PROSE", ()),
 (24, "intermediate nodes/hashes", "MANIFEST", ()), (25, "fitted/learned state", "MANIFEST", ()), (26, "UPSTREAM_MODEL_ID/UPSTREAM_GENERATION_ID/generation authority class (learned-derived)", "TOKEN", LEARNED_DERIVED_REQUIRED),
 (27, "missingness and quality behavior", "PROSE", ()), (28, "environment/code/config", "PROSE", ()), (29, "manifest ID/hash", "MANIFEST", ()), (30, "output hash", "PROSE", ()),
 (31, "BUILT_AT", "TOKEN", ("BUILT_AT",)), (32, "TEST/EVIDENCE REFERENCES", "PROSE", ()), (33, "warnings/unresolved constraints", "PROSE", ()))
assert len(SECTION27_GROUPS) == 33 and [g[0] for g in SECTION27_GROUPS] == list(range(1, 34))

def section27_status(bo, *, learned_derived: bool, manifest_verified: bool):
    """Per-group presence/applicability: [(n, status)] with status in PRESENT | ABSENT_TOKEN:<keys> | CARRIED_BY_VERIFIED_MANIFEST | MANIFEST_NOT_VERIFIED | NOT_APPLICABLE_NOT_LEARNED_DERIVED | NO_SOURCE_KEY. CLAIM_ID is optional (the claim may not exist before intake). Presence only: values are not judged here. Never refuses."""
    bo = bo if type(bo) is dict else {}; out = []
    for n, _name, kind, keys in SECTION27_GROUPS:
        if kind == "PROSE": out.append((n, "NO_SOURCE_KEY")); continue
        if kind == "MANIFEST": out.append((n, "CARRIED_BY_VERIFIED_MANIFEST" if manifest_verified else "MANIFEST_NOT_VERIFIED")); continue
        if n == 26 and not learned_derived: out.append((n, "NOT_APPLICABLE_NOT_LEARNED_DERIVED")); continue
        need = [k for k in keys if k != "CLAIM_ID"]; miss = [k for k in need if not _present(bo.get(k))]
        out.append((n, "PRESENT" if not miss else "ABSENT_TOKEN:" + ",".join(miss)))
    return out

def check_build_output(bo, *, order_id: str, creation_request_id: str, learned_derived: bool) -> None:
    """Refuses (first defect). learned_derived is DERIVED by the caller from the verified manifest (fit_refs), never taken from the package."""
    if type(bo) is not dict:
        raise Refusal(type(bo).__name__, code="BUILD_OUTPUT_PACKAGE_MISSING")
    bad = sorted(set(bo) & FORBIDDEN_FIELDS)
    if bad:
        raise Refusal(",".join(bad), code="BUILD_OUTPUT_PACKAGE_CARRIES_OTHER_OBJECT_IDENTITY")
    if bo.get("ORDER_ID") != order_id or not _present(bo.get("ORDER_ID")):
        raise Refusal(str(bo.get("ORDER_ID")), code="BUILD_OUTPUT_ORDER_ID_DIFFERS_FROM_GOVERNED_ORDER")     # sole Tracker order authority
    if bo.get("CREATION_REQUEST_ID") != creation_request_id or not _present(bo.get("CREATION_REQUEST_ID")):
        raise Refusal(str(bo.get("CREATION_REQUEST_ID")), code="BUILD_OUTPUT_CREATION_REQUEST_ID_DIFFERS")
    if learned_derived:
        missing = [k for k in LEARNED_DERIVED_REQUIRED if not _present(bo.get(k))]
        if missing:       # 'A learned-derived construct without upstream generation identity FAILS CONFORMANCE; ancestry cannot be recovered after the fact.'
            raise Refusal(",".join(missing), code="LEARNED_DERIVED_WITHOUT_UPSTREAM_GENERATION_IDENTITY")
    elif any(bo.get(k) is not None for k in ("UPSTREAM_MODEL_ID", "UPSTREAM_GENERATION_ID")):
        raise Refusal("upstream ancestry on a construct with no fit_refs", code="UPSTREAM_ANCESTRY_WITHOUT_LEARNED_DERIVATION")
    for k, v in bo.items():
        if k in KNOWN_TOKEN_FIELDS and not _present(v) and k != "CLAIM_ID":
            raise Refusal(k, code="BUILD_OUTPUT_FIELD_EMPTY")

def check_outcome_access(declared, consulted_by_verification) -> None:
    """A build that consults outcome/label information under OUTCOME_INFORMATION_ACCESS = FORBIDDEN fails conformance. `consulted_by_verification` is the
    Tracker's own verification result (True/False) or None when it could not be determined: FORBIDDEN with an undetermined result fails closed."""
    if declared == "FORBIDDEN":
        if consulted_by_verification is True:
            raise Refusal("FORBIDDEN", code="OUTCOME_INFORMATION_CONSULTED_UNDER_FORBIDDEN")
        if consulted_by_verification is None:
            raise Refusal("FORBIDDEN", code="OUTCOME_ACCESS_UNVERIFIED_UNDER_FORBIDDEN")

def check_inputs_resolve(input_ids, tracker_identities, returned_nodes) -> None:
    """Every input must resolve to a Tracker identity or a returned node; dangling or unresolved input fails."""
    known = set(tracker_identities) | set(returned_nodes)
    dangling = sorted(i for i in input_ids if i not in known)
    if dangling:
        raise Refusal(",".join(dangling), code="DANGLING_INPUT")

def check_reproduction(declared_hash, recomputed_hash, not_possible_governed_reason_ref=None) -> None:
    """Where deterministic recomputation is possible, mismatch fails; where it is not, the reason must be governed and carried (a ref is required)."""
    if recomputed_hash is None:
        if not _present(not_possible_governed_reason_ref):
            raise Refusal("no recomputation and no governed reason", code="RECOMPUTATION_IMPOSSIBLE_WITHOUT_GOVERNED_REASON")
        return
    if declared_hash != recomputed_hash:
        raise Refusal("%s!=%s" % (declared_hash, recomputed_hash), code="DETERMINISTIC_RECOMPUTATION_MISMATCH")

@dataclass(frozen=True)
class ConformanceEvidence:
    """Tracker-ORIGINATED verification evidence about a build (Composer V9 s28: outcomes are computed from supplied verification evidence, never authored by the package).
    NOT a field of the package and NOT an approved schema: it is the seam a real Tracker verification path must fill. outcome_access_consulted is True / False, or None when
    the verification could not determine it. evidence_ref names where the determination came from (an empty ref is refused). Nothing in this repository produces a real one:
    only tests construct it, and they label the ref SIMULATED."""
    outcome_access_consulted: Optional[bool]
    evidence_ref: str
    def __post_init__(self):
        if self.outcome_access_consulted is not None and type(self.outcome_access_consulted) is not bool:
            raise Refusal(repr(self.outcome_access_consulted), code="CONFORMANCE_EVIDENCE_MALFORMED")
        if not _present(self.evidence_ref):
            raise Refusal("evidence_ref", code="CONFORMANCE_EVIDENCE_WITHOUT_REF")

def check_permitted_contract(source, expected, declaration):
    """R56 B07 (Registry p132): OPTIONAL SUPPLIED readback `source() -> dict|None` of the ORDERED declared fitting contract for THIS order and THIS build's fit generations. The record must be an exact dict echoing the order id, the PERMITTED declaration and the build's fit generations plus a non-blank `contract_ref`;
    missing = HELD, malformed/foreign/raising = refused. NOT a governed contract/carrier/principal: the contract ref is opaque, and the real fitting-contract INSTANCES and their owner stay HELD. Flags or presence of the seven duties never release the hold."""
    import copy
    try: rec = source()
    except Exception: raise Refusal("source", code="PERMITTED_FITTING_CONTRACT_SOURCE_RAISED")
    if rec is None: raise Refusal("source", code="PERMITTED_FITTING_CONTRACT_HELD:NO_RECORD")
    if type(rec) is not dict: raise Refusal("source", code="PERMITTED_FITTING_CONTRACT_MALFORMED")
    try: rec = copy.deepcopy(rec)
    except Exception: raise Refusal("source", code="PERMITTED_FITTING_CONTRACT_MALFORMED")
    try:
        from tracker_component.canonical import canonical_json; canonical_json(rec)             # exact JSON types only (no str/dict/list subclass with forged comparisons)
    except Exception: raise Refusal("source", code="PERMITTED_FITTING_CONTRACT_MALFORMED")
    if not (type(rec.get("contract_ref")) is str and rec["contract_ref"].strip()): raise Refusal("contract_ref", code="PERMITTED_FITTING_CONTRACT_MALFORMED")
    if type(expected) is not dict: raise Refusal("expected", code="PERMITTED_FITTING_CONTRACT_HELD:NO_EXPECTED_BINDING")
    foreign = [k for k in ("order_id", "fit_generations") if rec.get(k) != expected.get(k)] + (["declaration"] if rec.get("declaration") != declaration else [])
    if foreign: raise Refusal(",".join(foreign), code="PERMITTED_FITTING_CONTRACT_FOREIGN_TO_THIS_ORDER_OR_BUILD")

def check_conformance(bo, evidence, order_declaration, permitted_contract=None, expected=None) -> None:
    """Connects check_outcome_access to the intake. The `order_declaration` argument is the request_record SUPPLIED INSIDE the BuildPackage (the ORDER's own stored OIA constraint can be read back through the pipeline's optional fitting/order readback, ClaimService.verified_order.constraints; this check itself is still supplied-record STRUCTURAL equality, NOT issued-order evidence). The returned BUILD_OUTPUT_PACKAGE must carry the same declaration (missing => refused; different => conflict). FORBIDDEN additionally needs Tracker-originated
    verification evidence (none/undetermined => HELD). PERMITTED_UNDER_DECLARED_FITTING_CONTRACT is HELD: no source-defined reference to the declared fitting contract exists
    to verify, so the Tracker cannot certify it (named input). Nothing is defaulted to FORBIDDEN."""
    if type(bo) is not dict:
        return                                                      # already refused by check_build_output
    if order_declaration not in ("FORBIDDEN", "PERMITTED_UNDER_DECLARED_FITTING_CONTRACT"):
        raise Refusal(repr(order_declaration), code="ORDER_OUTCOME_ACCESS_DECLARATION_UNKNOWN")
    d = bo.get("OUTCOME_INFORMATION_ACCESS")
    if d is None:
        raise Refusal("OUTCOME_INFORMATION_ACCESS", code="BUILD_OUTPUT_OUTCOME_ACCESS_DECLARATION_MISSING")
    if type(d) is not str or d != order_declaration:
        raise Refusal("%r != order %r" % (d, order_declaration), code="OUTCOME_ACCESS_DECLARATION_CONFLICT")
    if evidence is not None and type(evidence) is not ConformanceEvidence:
        raise Refusal(type(evidence).__name__, code="CONFORMANCE_EVIDENCE_MALFORMED")
    if order_declaration != "FORBIDDEN":
        if permitted_contract is None: raise Refusal(order_declaration, code="PERMITTED_FITTING_CONTRACT_NOT_VERIFIABLE")           # unchanged default: no supplied relation => HELD
        check_permitted_contract(permitted_contract, expected, order_declaration); return
    check_outcome_access("FORBIDDEN", None if evidence is None else evidence.outcome_access_consulted)
