"""Adopted Gateway resolver policy `tracker.gateway.resolver` v1 and the exact-version reference lookup (Step 1; Trading Change Register decision of 7 Dec 2026, delegated Manager approval; recorded in docs/closeout/TRK-STAGE-A-STEP1-DECISION-PROPOSAL.md).

SCOPE OF THE ADOPTION. This module carries the COMPONENT rules only: the policy identity, its clauses P1-P9 (own wording of already-frozen Contract V0.38 / Integrated Blueprint V1.2 / Registry s12 / Build Plan 5.5A rules; no source text is copied) and the lookup mechanics.
It supplies NO runtime reference instance, NO registry provider, NO clock provider, NO atomic primitive, NO binary reference type, NO grant or principal appointment and NO D13 hash bytes: the registry is a SUPPLIED port (`entries_for`) and every instance in a test is a FIXTURE.
The stronger fail-closed reason mapping, the generic Health-unacceptable status and D12-prime stay with their recorded owners.

LOOKUP (each call reads the port; nothing is cached, so a stale cached entry can never authorize): the key is the FULL governed reference (type, id, version, applicable hash). The ID string comes ONLY from the matched entry. Refused, each with its own code:
unknown, unversioned, ambiguous, inconsistent (hash or ID text), stale (SUPERSEDED), revoked, and unverifiable (no port, a port that raises, or an answer that is not a list of entries)."""
from dataclasses import dataclass, field
from typing import Optional, Tuple
from ..errors import Refusal
from ..schema.encoding import Ref

RESOLVER_POLICY_ID = "tracker.gateway.resolver"
RESOLVER_POLICY_VERSION = "1"
RESOLVER_POLICY_REF_TYPE = "RESOLVER_POLICY_REF"          # a Python-level reference type name; NO binary reference type code is introduced (held)
CURRENT, SUPERSEDED, REVOKED = "CURRENT", "SUPERSEDED", "REVOKED"
_STATES = (CURRENT, SUPERSEDED, REVOKED)
HISTORICAL_SUPERSEDED = "HISTORICAL_SUPERSEDED"

# P1-P9: the already-frozen rules the policy adopts, in the component's own words. Locators are Drive IDs/headings (Contract V0.38 1neiQsQ9AG-QKdyMgOqJxXE026D0uY___yhfGaTlIJ8Y; frozen Tracker Registry 1eZThdektQNUc5uCNOM96K_rquZYOBoPMonjI3kX4CHo s12).
POLICY_V1_CLAUSES = (
    ("P1", "ONE_FINAL_OUTCOME", "One immutable final outcome per consumer, manifest/dataset binding, scope and decision-window identity; a technical retry returns the stored outcome without another evaluation."),
    ("P2", "STRICT_AVAILABILITY_FENCE", "A required dependency is eligible only if its authoritative availability time is strictly before the fence; settlement delay never widens the set."),
    ("P3", "REQUIRED_NOT_READY", "A required dependency that is missing or ineligible, including degraded-not-current, yields a non-delivery outcome with status NOT_READY_REQUIRED_DEPENDENCY and the applicable reason code unless a stronger fail-closed authority reason applies; no degraded delivery state exists."),
    ("P4", "OPTIONAL_ONLY_BY_POLICY_REF", "Optional degraded use is governed only by the optional-degraded policy reference where it already applies, and only if the manifest explicitly permits it."),
    ("P5", "HEALTH_EVIDENCE", "A required feature that is unavailable, stale, unhealthy or ineligible refuses the bind; a non-delivery decided from Health carries the bound Health resolution reference and time; a bind-time Health snapshot is immutable and records the resolver policy ID and version."),
    ("P6", "POLICY_IDENTITY", "Every outcome names the resolver policy it was decided under by exact reference (type, id, version, hash) and the ID string comes from the admitted entry."),
    ("P7", "REPLAY_KEEPS_HISTORY", "Replay keeps the exact recorded policy identity; a new decision uses the current admitted entry; a stale cached entry never authorizes."),
    ("P8", "GATEWAY_ISSUES", "ISSUER = TRACKER_CONSUMER_GATEWAY on every outcome the Gateway issues; the Gateway issues, it does not appoint an approver."),
    ("P9", "IMMUTABLE_OUTCOME", "A stored outcome and a Health snapshot are never rewritten; late data never re-resolves an expired window."),
)

@dataclass(frozen=True)
class GovernedEntry:
    """What the SUPPLIED registry port answers for one exact reference: the reference as governed (with its hash), the ID string it defines, and its state at read time."""
    ref: Ref; id_string: str; state: str
    # STEP 1 G1 (8 Dec 2026 decision): what the OWNING registry says an entry is FOR. `role` = the governed role the entry is bound to (CAUSAL_POLICY_ROLE for a causal/source/vintage policy) and `binds` = the exact subject it is bound to as
    # (consumer_id, feature_id hex, feature_version, scope, window_fence_id). `causal_link` (on a TEMPORAL CONTRACT entry) = the causal-policy reference the registry explicitly links to that contract. All three default to None = no such binding stated, which can never qualify.
    role: Optional[str] = None; binds: Optional[tuple] = None; causal_link: Optional[Ref] = None

import weakref
_ISSUED = {}      # id(object) -> weakref of every AdmittedIds this module's readback minted (identity, not equality: a look-alike built by any other means is not in it)
_MINT = object()      # module-private capability: ONLY `readback_completion_refs` (a registry readback) holds it. A caller-constructed AdmittedIds is refused, so no public completion input can confer verified status.

@dataclass(frozen=True)
class AdmittedIds:
    """The ID strings an AUTHORITATIVE completion takes from entries this module READ BACK from the supplied registry port (never from the caller), the exact references they were read for, and how each recorded version verified."""
    resolver_policy_id: str; resolver_policy_ref: Ref; causal_policy_id: str; causal_policy_ref: Ref; temporal_contract_id: str; temporal_contract_ref: Ref; verification: Tuple[Tuple[str, str], ...]
    _mint: object = field(default=None, repr=False, compare=False)
    def __post_init__(self):
        if self._mint is not _MINT: raise Refusal("admitted ids", code="ADMITTED_IDS_NOT_FROM_REGISTRY_READBACK")

def _match_key(r): return (r.ref_type, r.target_id, r.target_version)

def lookup_exact(port, ref, *, accept=(CURRENT,)) -> GovernedEntry:
    """Resolve ONE exact reference through the supplied port or refuse. `accept` lists the states that may pass (a NEW decision accepts CURRENT only; historical verification of a RECORDED version also accepts SUPERSEDED)."""
    if port is None or not callable(getattr(port, "entries_for", None)): raise Refusal("registry port", code="GOVERNED_REF_PORT_NOT_SUPPLIED_HELD")
    if type(ref) is not Ref or type(ref.ref_type) is not str or not ref.ref_type or type(ref.target_id) is not bytes or not ref.target_id: raise Refusal("ref", code="GOVERNED_REF_MALFORMED")
    if type(ref.target_version) is not bytes or not ref.target_version: raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERSIONED")          # no implicit latest
    try:
        got = port.entries_for(ref.ref_type, ref.target_id, ref.target_version)
    except Exception as e:
        raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE") from e
    if type(got) not in (list, tuple) or any(type(x) is not GovernedEntry or type(x.ref) is not Ref or type(x.ref.ref_type) is not str or type(x.ref.target_id) is not bytes or type(x.ref.target_version) is not bytes for x in got): raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE")      # R60: exact field types, so a forged-equality entry can never match the exact reference
    hits = [x for x in got if _match_key(x.ref) == _match_key(ref)]
    if not hits: raise Refusal(ref.ref_type, code="GOVERNED_REF_NOT_FOUND")
    if len(hits) > 1: raise Refusal(ref.ref_type, code="GOVERNED_REF_AMBIGUOUS")                  # never first-match, never registration order
    e = hits[0]
    if e.ref.target_hash != ref.target_hash or type(e.id_string) is not str or not e.id_string: raise Refusal(ref.ref_type, code="GOVERNED_REF_INCONSISTENT")
    if e.state not in _STATES: raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE")
    if e.state not in accept: raise Refusal(ref.ref_type, code="GOVERNED_REF_STALE" if e.state == SUPERSEDED else "GOVERNED_REF_REVOKED")
    return e

CAUSAL_POLICY_ROLE = "CAUSAL_POLICY"
SOURCE_VINTAGE_ROLE = "SOURCE_VINTAGE_BASIS"      # O-15: the source/vintage basis is verified against ITS OWN role, not as any admitted entry
def causal_subject(consumer_id, feature_id, feature_version, scope, window_fence_id, binding_id):
    """The exact subject a role-bound entry must be bound to: consumer, governed manifest/dataset binding (O-12), dependency (id + version), scope and window. Any missing part makes the subject unusable (never partially matched)."""
    fid = feature_id.hex() if isinstance(feature_id, bytes) else feature_id
    sub = (consumer_id, binding_id, fid, feature_version, scope, window_fence_id)
    if any(type(x) is not str or not x for x in sub): raise Refusal("subject", code="CAUSAL_POLICY_SUBJECT_INCOMPLETE")
    return sub
def _lookup_role(port, ref, subject, role, wrong, accept):
    e = lookup_exact(port, ref, accept=accept)
    if e.role is not None and type(e.role) is not str: raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE")      # a malformed registry answer is an unverifiable one, never a raw exception
    if e.role != role: raise Refusal(ref.ref_type, code=wrong)
    b = e.binds
    if b is not None and type(b) is not tuple and type(b) is not frozenset: raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE")
    if type(b) is frozenset and not all(type(x) is tuple for x in b): raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE")
    if b is None or not (b == tuple(subject) if type(b) is tuple else tuple(subject) in b): raise Refusal(ref.ref_type, code="CAUSAL_POLICY_NOT_BOUND_TO_SUBJECT")      # O-12: a SHARED policy (a frozenset of subjects) is usable only if the registry's own binding lists THIS exact subject
    return e
def lookup_causal(port, ref, subject, *, accept=(CURRENT,)) -> GovernedEntry:
    """G1: ONE admitted entry, resolved by its FULL governed identity (type, id, version, hash), that the registry ITSELF binds to the causal-policy ROLE and to this exact subject. A mode name, a resolver-policy entry, an arbitrary vintage artifact or an entry with no role/binding is refused (wrong role / not bound); a revoked or unknown one is refused by `lookup_exact`."""
    return _lookup_role(port, ref, subject, CAUSAL_POLICY_ROLE, "CAUSAL_POLICY_WRONG_ROLE", accept)
MIXED_VINTAGE_ALLOW_ROLE = "MIXED_VINTAGE_ALLOW_POLICY"      # G4 (8 Dec decision): the consumer's explicit allow-policy for a view that mixes data-vintage modes
def lookup_mixed_allow(port, ref, consumer, *, accept=(CURRENT,)) -> GovernedEntry:
    """The CURRENT admitted allow-policy the registry binds to the mixed-vintage role AND to exactly this consumer (a frozenset binding lists every consumer it covers)."""
    return _lookup_role(port, ref, (consumer,), MIXED_VINTAGE_ALLOW_ROLE, "MIXED_VINTAGE_POLICY_WRONG_ROLE", accept)
def lookup_source(port, ref, subject, *, accept=(CURRENT,)) -> GovernedEntry:
    """O-15: the governed source/vintage basis, resolved by its full reference and bound by the registry to the SOURCE role and this exact subject (the same port is acceptable only because every answer is role- and subject-checked)."""
    return _lookup_role(port, ref, subject, SOURCE_VINTAGE_ROLE, "SOURCE_VINTAGE_WRONG_ROLE", accept)

def select_resolver_policy(port, ref) -> Ref:
    """The resolver policy a NEW decision is made under: the CURRENT admitted entry for exactly `tracker.gateway.resolver` v1. Returns the exact governed Ref to store. Any failure refuses the new decision."""
    if type(ref) is not Ref or ref.ref_type != RESOLVER_POLICY_REF_TYPE or ref.target_id != RESOLVER_POLICY_ID.encode() or ref.target_version != RESOLVER_POLICY_VERSION.encode():
        raise Refusal("resolver policy ref", code="RESOLVER_POLICY_REF_NOT_THE_ADOPTED_ONE")
    e = lookup_exact(port, ref)
    if e.id_string != RESOLVER_POLICY_ID: raise Refusal(ref.ref_type, code="GOVERNED_REF_INCONSISTENT")
    return e.ref

def verify_recorded(port, ref, *, expect_id: Optional[str] = None):
    """HISTORICAL verification of a RECORDED version: CURRENT or SUPERSEDED passes (the recorded version is what was decided under; a superseded one is reported as historical); revoked, unknown, ambiguous, inconsistent or unverifiable refuse."""
    e = lookup_exact(port, ref, accept=(CURRENT, SUPERSEDED))
    if expect_id is not None and e.id_string != expect_id: raise Refusal(ref.ref_type, code="GOVERNED_REF_INCONSISTENT")
    return e, (CURRENT if e.state == CURRENT else HISTORICAL_SUPERSEDED)

def require_current_ref(port, ref):
    """New-decision guard for a reference the decision depends on (the dependency's temporal contract): the CURRENT admitted entry must verify exactly. EVERY lookup failure (unknown, unversioned, ambiguous, inconsistent, stale, revoked, unverifiable, no port) refuses; nothing is skipped."""
    return lookup_exact(port, ref)

def readback_completion_refs(port, o):
    """Authoritative V0.38 completion: read back, from the supplied registry port, the EXACT references the recovered decision holds (resolver policy, temporal contract, causal/source policy). Recorded versions verify historically (CURRENT or SUPERSEDED);
    a missing reference, a revoked, unknown, ambiguous, inconsistent or unavailable entry refuses (the stored decision itself is untouched). Returns AdmittedIds minted from the entries read, never from caller values."""
    if getattr(o, "created_ts", None) is None or getattr(o, "resolver_policy_ref", None) is None: raise Refusal("compact record", code="AUTHORITATIVE_COMPLETION_NOT_ADMITTED")      # NOT_RECORDED creation time or no recorded policy: never authoritative, never backfilled
    if port is None: raise Refusal("registry", code="GOVERNED_REF_PORT_NOT_SUPPLIED_HELD")
    pol, tc, ca = o.resolver_policy_ref, getattr(o, "temporal_ref", None), getattr(o, "source_or_causal_policy_ref", None)
    if type(pol) is not Ref or pol.ref_type != RESOLVER_POLICY_REF_TYPE or pol.target_id != RESOLVER_POLICY_ID.encode(): raise Refusal("resolver policy ref", code="RESOLVER_POLICY_REF_NOT_THE_ADOPTED_ONE")
    sem = getattr(o, "request_semantics", None)
    if sem is not None and (sem.basis_held or sem.causal_hold or sem.source_hold): raise Refusal(str(sem.basis_held or sem.causal_hold or sem.source_hold), code="AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD")      # G1/G4: a request basis or causal reference that did not verify at the decision keeps authority held; the compact refusal stays
    if tc is None or ca is None: raise Refusal("temporal/causal ref", code="AUTHORITATIVE_COMPLETION_REF_NOT_HELD")
    got = []
    for role, r in (("RESOLVER_POLICY", pol), ("TEMPORAL_CONTRACT", tc), ("CAUSAL_POLICY", ca)):
        e, how = verify_recorded(port, r, expect_id=RESOLVER_POLICY_ID if role == "RESOLVER_POLICY" else None); got.append((role, e, how))
    extra = ()
    if sem is not None:      # G1: the causal reference must ALSO be role-bound to this exact subject in the owning registry, historically verified (CURRENT or SUPERSEDED passes; revoked/unknown/unbound/wrong-role holds)
        try: sub = causal_subject(getattr(o, "consumer_id", None), o.feature_id, o.feature_version, getattr(o, "scope", None), getattr(o, "window_fence_id", None), getattr(o, "manifest_or_dataset_binding_id", None))
        except Refusal as e: raise Refusal(e.message if hasattr(e, "message") else "subject", code="AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD") from e
        rq = sem.request_causal_policy_ref if sem.request_causal_policy_ref is not None else (ca if sem.causal_origin == "REQUEST" else None)
        if rq is None: raise Refusal("request causal ref", code="AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD")
        e2 = lookup_causal(port, rq, sub, accept=(CURRENT, SUPERSEDED))
        if sem.source_vintage_ref is not None: lookup_source(port, sem.source_vintage_ref, sub, accept=(CURRENT, SUPERSEDED))      # the recorded source/vintage basis must still verify historically AS ITS ROLE for this subject (CURRENT or SUPERSEDED); revoked/unknown/ambiguous/wrong-role holds
        sj = (("SOURCE_VINTAGE_BASIS_JOIN", "%s@%s" % (sem.source_vintage_ref.target_id.decode(errors="replace"), sem.source_vintage_ref.target_version.decode(errors="replace"))),) if sem.source_vintage_ref is not None else ()      # O-10: the expected dependency (key mode) is joined to its governed source/vintage basis from the immutable record + the verified reference
        extra = sj + (("CAUSAL_POLICY_ORIGIN", str(sem.causal_origin)), ("REQUEST_CAUSAL_POLICY_ROLE", CURRENT if e2.state == CURRENT else HISTORICAL_SUPERSEDED))
        if sem.causal_origin == "EVALUATED_ROW" and sem.request_causal_policy_ref is not None and sem.request_causal_policy_ref != ca: raise Refusal("row provenance", code="AUTHORITATIVE_COMPLETION_CAUSAL_POLICY_HELD")      # the retained row provenance must stay compatible with the request
    return _issue(AdmittedIds(got[0][1].id_string, pol, got[2][1].id_string, ca, got[1][1].id_string, tc, tuple((role, how) for role, _, how in got) + extra, _mint=_MINT))

def _issue(x):
    _ISSUED[id(x)] = weakref.ref(x, lambda _r, _k=id(x): _ISSUED.pop(_k, None)); return x
def was_read_back(x):
    """True only for the very object `readback_completion_refs` returned (identity check): a copy, a look-alike or an object built by bypassing the constructor is not verified status."""
    r = _ISSUED.get(id(x)); return r is not None and r() is x
