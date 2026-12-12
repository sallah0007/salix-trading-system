"""D16: SETTLEMENT_DELAY certification record validation (V0.38: final resolution at fence + SETTLEMENT_DELAY; delay must cover the certified max visibility lag).
No value is defined or defaulted here: the measured value, its unit/clock domain and its certifier are SOURCE/OPERATING inputs (Manager/Owner with the Time/clock function). This module only refuses a delay that arrives WITHOUT its
certification metadata (value, unit, clock domain, certifier ref, evidence ref), or whose unit/clock domain differ from what the caller expects, and then applies the existing `v038.check_settlement` unchanged.
A supplied record is NOT qualified; a pass is not acceptance.
Gateway integration: `contracts.SettlementPolicy.certified(...)` is the ONLY connector (R57). It validates this metadata at wiring and carries the (unit, clock) basis so a historical-policy answer must be a certified record too. The STORED admission basis stays the existing 4-tuple (fence, S, lag, revision): persisting certification metadata would need an operative byte layout no source supplies, so it is verified at wiring/recovery time and not stored."""
from dataclasses import dataclass
from ..errors import Refusal
from .v038 import check_settlement

@dataclass(frozen=True)
class SettlementCertification:
    settlement_delay: int
    certified_max_visibility_lag: int
    unit: str
    clock_domain: str
    certifier_ref: str
    evidence_ref: str

def _s(x): return type(x) is str and bool(x.strip())

def validate_certification(cert, expected_unit, expected_clock_domain):
    """Metadata gate only (no arithmetic): type, completeness, and equality with the expected unit/clock domain SUPPLIED by the caller (the owning source's basis; never defaulted here)."""
    if type(cert) is not SettlementCertification: raise Refusal("certification", code="SETTLEMENT_CERTIFICATION_MISSING")
    if not (_s(cert.unit) and _s(cert.clock_domain) and _s(cert.certifier_ref) and _s(cert.evidence_ref)): raise Refusal("certification fields", code="SETTLEMENT_CERTIFICATION_INCOMPLETE")
    if not (_s(expected_unit) and _s(expected_clock_domain)): raise Refusal("expected basis", code="SETTLEMENT_EXPECTED_BASIS_MISSING")
    if cert.unit != expected_unit or cert.clock_domain != expected_clock_domain: raise Refusal("unit/clock", code="SETTLEMENT_CERTIFICATION_BASIS_MISMATCH")

def check_certified_settlement(fence, cert, resolution_time, *, expected_unit, expected_clock_domain):
    validate_certification(cert, expected_unit, expected_clock_domain)
    return check_settlement(fence, cert.settlement_delay, cert.certified_max_visibility_lag, resolution_time)
