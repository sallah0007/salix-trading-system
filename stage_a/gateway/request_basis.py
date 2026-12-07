"""STEP 1 G1/G4 (Trading Change Register decision of 8 Dec 2026, Sydney): the governed REQUEST BASIS of ONE dependency in ONE window - its exact data-vintage mode, its source/vintage basis and the causal policy the exact request or manifest pins.
Sources (cited by ID, no copy): Connected Contract V0.38 Axis H (three modes), Query Contract, Expected Dependency Key and Non-Delivery Resolution; Integrated Blueprint V1.2 CMP-15 and mixed-vintage controls; Tracker Registry s7A (mixed views) and s12 (manifest vintage requirements).
SCOPE: component rules only. No registry, clock, provider or grant is supplied here; every reference in a test is a labelled synthetic fixture. A value that is missing, unknown, ambiguous, unverified or conflicting never becomes an authoritative basis: it is carried as `held` (a typed code) so the Gateway can still record the compact refusal and hold authoritative completion."""
from dataclasses import dataclass, field
from typing import Optional, Tuple
from ..errors import Refusal
from ..schema.encoding import Ref

MODES = ("ORIGINAL_AS_OBSERVED", "CURRENT_CORRECTED", "CURRENT_RECOMPUTED")      # Contract V0.38 Axis H; MIXED_DECLARED is a VIEW-level declaration only (see `check_view`), never a per-dependency mode
ORIGINAL = "ORIGINAL_AS_OBSERVED"
AS_KNOWN_F = "AS_KNOWN_F"          # the ONLY query semantics that can establish what was available at the original fence
OTHER_QUERIES = ("EVENTUAL", "LATENESS", "LATEST")      # named so they are REFUSED at a fence: none of them establishes what was available then
PURPOSE_AS_KNOWN = "AS_KNOWN_REPLAY"      # historical FW replay, original decisions and live-equivalent ML rows
CAUSAL_ORIGINS = ("MANIFEST_VINTAGE_REQUIREMENT", "REQUEST_BINDING", "ENTRY_VINTAGE_REF", "TEMPORAL_CONTRACT_LINK")      # where the causal-policy reference came from; each is accepted ONLY if the owning registry binds it to the causal role and exact subject
SEMANTICS_REVISION = "TRACKER_STEP1_G1_G4_REV1"      # component label (not a governed ID): outcomes decided with a request basis carry it; earlier outcomes carry none and keep their original interpretation

@dataclass(frozen=True)
class VintageRequirement:
    """One structured entry of a manifest's `vintage_requirements` for ONE dependency (the exact source-owned mapping this component interprets). Any other entry shape (free text, an alias, a bare mode word) has NO authority."""
    feature_id: str; feature_version: int; mode: str; source_vintage_ref: Optional[Ref] = None; causal_policy_ref: Optional[Ref] = None

@dataclass(frozen=True)
class RequestBasis:
    """What the exact governed request (or manifest) says about ONE dependency in ONE window. `held` = a typed reason the basis is unusable (the Gateway then records no mode and no causal reference and holds authoritative completion)."""
    mode: Optional[str] = None; source_vintage_ref: Optional[Ref] = None; causal_policy_ref: Optional[Ref] = None; causal_origin: str = "REQUEST_BINDING"
    second_causal_policy_ref: Optional[Ref] = None      # a second supplied representation: it must AGREE or the basis is held
    query: str = AS_KNOWN_F; purpose: str = PURPOSE_AS_KNOWN; origin: str = "REQUEST_BINDING"; held: Optional[str] = None

def check_shape(b):
    """A shape defect never raises out of the Gateway before admission (the arrival must be recorded first): it becomes `held`."""
    if type(b) is not RequestBasis: return RequestBasis(held="REQUEST_BASIS_NOT_A_REQUEST_BASIS")
    if b.held: return b
    bad = None
    if b.mode not in MODES: bad = "REQUEST_BASIS_MODE_UNKNOWN"
    elif b.causal_origin not in CAUSAL_ORIGINS: bad = "REQUEST_BASIS_CAUSAL_ORIGIN_UNKNOWN"
    elif any(r is not None and type(r) is not Ref for r in (b.source_vintage_ref, b.causal_policy_ref, b.second_causal_policy_ref)): bad = "REQUEST_BASIS_REF_MALFORMED"
    elif type(b.query) is not str or type(b.purpose) is not str or not b.purpose: bad = "REQUEST_BASIS_QUERY_MALFORMED"
    return RequestBasis(held=bad) if bad else b

def from_manifest(manifest, feature_key):
    """The structured requirement the admitted manifest holds for `feature_key` = (feature_id, version). Returns None when the manifest holds NO structured requirement at all (a legacy manifest: no basis is claimed); a held basis when it holds structured requirements but none (or more than one) for this dependency."""
    reqs = [r for r in getattr(manifest, "vintage_requirements", ()) if type(r) is VintageRequirement]
    if not reqs: return None
    mine = [r for r in reqs if (r.feature_id, r.feature_version) == tuple(feature_key)]
    if not mine: return RequestBasis(held="MANIFEST_VINTAGE_REQUIREMENT_MISSING_FOR_DEPENDENCY", origin="MANIFEST_VINTAGE_REQUIREMENT")
    if len(mine) > 1: return RequestBasis(held="MANIFEST_VINTAGE_REQUIREMENT_AMBIGUOUS", origin="MANIFEST_VINTAGE_REQUIREMENT")
    r = mine[0]
    return check_shape(RequestBasis(mode=r.mode, source_vintage_ref=r.source_vintage_ref, causal_policy_ref=r.causal_policy_ref, causal_origin="MANIFEST_VINTAGE_REQUIREMENT", origin="MANIFEST_VINTAGE_REQUIREMENT"))

def merge(explicit, from_mf, mode_arg):
    """Combine every supplied representation of the same fact. They must AGREE: a second representation of the mode (`mode_arg`, the legacy parameter), of the source/vintage basis or of the causal reference that differs holds the basis. None = nothing supplied (legacy route, no claim)."""
    cands = [b for b in (explicit, from_mf) if b is not None]
    if not cands: return None
    cands = [check_shape(b) for b in cands]
    for b in cands:
        if b.held: return b
    first = cands[0]
    for other in cands[1:]:
        for f in ("mode", "source_vintage_ref", "causal_policy_ref"):
            if getattr(first, f) != getattr(other, f) and getattr(first, f) is not None and getattr(other, f) is not None: return RequestBasis(held="REQUEST_BASIS_REPRESENTATIONS_DISAGREE")
        if first.query != other.query or first.purpose != other.purpose: return RequestBasis(held="REQUEST_BASIS_REPRESENTATIONS_DISAGREE")
    derived = {c.causal_origin for c in cands if c.causal_origin in ("ENTRY_VINTAGE_REF", "TEMPORAL_CONTRACT_LINK")}      # at most one: the manifest side always carries MANIFEST_VINTAGE_REQUIREMENT
    if mode_arg is not None and mode_arg != first.mode: return RequestBasis(held="REQUEST_BASIS_MODE_REPRESENTATIONS_DISAGREE")
    def pick(f):
        for b in cands:
            if getattr(b, f) is not None: return getattr(b, f)
        return None
    return RequestBasis(mode=first.mode, source_vintage_ref=pick("source_vintage_ref"), causal_policy_ref=pick("causal_policy_ref"), causal_origin=(next(iter(derived)) if derived else first.causal_origin), second_causal_policy_ref=pick("second_causal_policy_ref"),
                        query=first.query, purpose=first.purpose, origin=first.origin)

def semantic_refusal(b):
    """Reason code when the request's own semantics cannot be answered AT THE FENCE, else None. AS_KNOWN(F) with the original-as-observed basis is the only combination that establishes what was available at the original fence: EVENTUAL/LATENESS/'latest', a later correction or a recomputation cannot. Corrected or recomputed RESEARCH keeps its explicit purpose and is not an as-known use."""
    if b.query != AS_KNOWN_F: return "QUERY_SEMANTICS_NOT_AS_KNOWN_AT_FENCE"
    if b.purpose == PURPOSE_AS_KNOWN and b.mode != ORIGINAL: return "AS_KNOWN_REQUIRES_ORIGINAL_AS_OBSERVED"
    return None

def check_view(feature_modes, claimed_mode, allow_policy, per_feature_lineage):
    """G4 view-level rule (Registry s7A). A homogeneous view declares its ONE mode only if it applies to every included feature. A genuinely mixed view uses MIXED_DECLARED only with an explicit applicable consumer allow-policy AND per-feature vintage and dependency lineage; each dependency keeps its own basis. Anything else is refused."""
    if not (isinstance(feature_modes, dict) and feature_modes and all(m in MODES for m in feature_modes.values())): raise Refusal("modes", code="SNAPSHOT_VINTAGE_MODE_UNKNOWN")
    ms = set(feature_modes.values())
    if len(ms) == 1:
        if claimed_mode not in (None, next(iter(ms))): raise Refusal(str(claimed_mode), code="CLAIMED_MODE_NOT_HOMOGENEOUS_MODE")
        return next(iter(ms))
    if claimed_mode != "MIXED_DECLARED": raise Refusal("mixed", code="MIXED_VINTAGE_NOT_DECLARED")
    if allow_policy is not True: raise Refusal("policy", code="MIXED_VINTAGE_POLICY_UNSET")
    if not (isinstance(per_feature_lineage, dict) and set(per_feature_lineage) == set(feature_modes) and all(per_feature_lineage.values())): raise Refusal("lineage", code="MIXED_VINTAGE_LINEAGE_MISSING")
    return "MIXED_DECLARED"
