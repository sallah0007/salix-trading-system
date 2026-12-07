"""Adopted Gateway resolver policy `tracker.gateway.resolver` v1 and the exact-version reference lookup (Step 1; Trading Change Register decision of 7 Dec 2026, delegated Manager approval; recorded in docs/closeout/TRK-STAGE-A-STEP1-DECISION-PROPOSAL.md).

SCOPE OF THE ADOPTION. This module carries the COMPONENT rules only: the policy identity, its clauses P1-P9 (own wording of already-frozen Contract V0.38 / Integrated Blueprint V1.2 / Registry s12 / Build Plan 5.5A rules; no source text is copied) and the lookup mechanics.
It supplies NO runtime reference instance, NO registry provider, NO clock provider, NO atomic primitive, NO binary reference type, NO grant or principal appointment and NO D13 hash bytes: the registry is a SUPPLIED port (`entries_for`) and every instance in a test is a FIXTURE.
The stronger fail-closed reason mapping, the generic Health-unacceptable status and D12-prime stay with their recorded owners.

LOOKUP (each call reads the port; nothing is cached, so a stale cached entry can never authorize): the key is the FULL governed reference (type, id, version, applicable hash). The ID string comes ONLY from the matched entry. Refused, each with its own code:
unknown, unversioned, ambiguous, inconsistent (hash or ID text), stale (SUPERSEDED), revoked, and unverifiable (no port, a port that raises, or an answer that is not a list of entries)."""
from dataclasses import dataclass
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

@dataclass(frozen=True)
class AdmittedIds:
    """The ID strings an AUTHORITATIVE completion takes from verified entries (never from the caller), with how each recorded version verified."""
    resolver_policy_id: str; resolver_policy_ref: Ref; causal_policy_id: str; temporal_contract_id: str; verification: Tuple[Tuple[str, str], ...]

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
    if type(got) not in (list, tuple) or any(type(x) is not GovernedEntry or type(x.ref) is not Ref for x in got): raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE")
    hits = [x for x in got if _match_key(x.ref) == _match_key(ref)]
    if not hits: raise Refusal(ref.ref_type, code="GOVERNED_REF_NOT_FOUND")
    if len(hits) > 1: raise Refusal(ref.ref_type, code="GOVERNED_REF_AMBIGUOUS")                  # never first-match, never registration order
    e = hits[0]
    if e.ref.target_hash != ref.target_hash or type(e.id_string) is not str or not e.id_string: raise Refusal(ref.ref_type, code="GOVERNED_REF_INCONSISTENT")
    if e.state not in _STATES: raise Refusal(ref.ref_type, code="GOVERNED_REF_UNVERIFIABLE")
    if e.state not in accept: raise Refusal(ref.ref_type, code="GOVERNED_REF_STALE" if e.state == SUPERSEDED else "GOVERNED_REF_REVOKED")
    return e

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

def refuse_if_stale(port, ref):
    """New-decision guard for a reference already held (e.g. the dependency's temporal contract): SUPERSEDED or REVOKED refuses; any other lookup failure is not decided here (it is held until completion, the decision itself is preserved)."""
    try: lookup_exact(port, ref)
    except Refusal as e:
        if e.code in ("GOVERNED_REF_STALE", "GOVERNED_REF_REVOKED"): raise
