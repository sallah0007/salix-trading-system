"""R40: generic per-subject EXPECTATION carry/validation (Master Health V3 B0 p60: EXPECTED | NOT_EXPECTED | EXPECTATION_UNKNOWN; p80 validity is load-bearing; D117-123: unknown is not not-expected; silence is interpreted only under a governed expectation; expired absence is never healthy). CORRECTS the E03 row-48 claim that the rule is undefined: the enum and the silence derivation exist (`envelope.derive_silence`); the ONLY missing input is the per-subject/profile/time ADMITTED expectation instance, which a source owner must supply.
This module defines no producer, profile, threshold or admission. An assertion is usable only if (a) it names exactly this subject, (b) the instant lies inside its validity window (half-open [valid_from, valid_until)), (c) its `admitted_ref` RESOLVES through the SUPPLIED resolver. Anything else, a conflict between two usable assertions, or no assertion => EXPECTATION_UNKNOWN (never NOT_EXPECTED, never EXPECTED). Facts only; no Health verdict."""
from dataclasses import dataclass
from ..errors import Refusal
from ..timestamps import is_ts
from .envelope import EXPECTATION, derive_silence
@dataclass(frozen=True)
class ExpectationAssertion:
    subject: str; state: str; valid_from: int; valid_until: int; admitted_ref: str
    def __post_init__(self):
        if not (type(self.subject) is str and self.subject and type(self.state) is str and self.state in EXPECTATION and is_ts(self.valid_from) and is_ts(self.valid_until) and self.valid_from < self.valid_until and type(self.admitted_ref) is str and self.admitted_ref): raise Refusal("assertion", code="EXPECTATION_ASSERTION_INVALID")
@dataclass(frozen=True)
class ResolvedExpectation:
    """What the admitted-instance owner's resolver returns for an `admitted_ref`: the instance's OWN payload plus its admission/currentness/revocation state. (R42) The supplied assertion is accepted only if it equals this payload field for field; a known ref is not authority."""
    admitted_ref: str; subject: str; state: str; valid_from: int; valid_until: int; admitted: bool; current: bool; revoked: bool
def _matches(a, r):
    return (isinstance(r, ResolvedExpectation) and all(type(x) is str for x in (r.admitted_ref, r.subject, r.state)) and is_ts(r.valid_from) and is_ts(r.valid_until) and (r.admitted_ref, r.subject, r.state, r.valid_from, r.valid_until) == (a.admitted_ref, a.subject, a.state, a.valid_from, a.valid_until) and r.admitted is True and r.current is True and r.revoked is False)
def expectation_for(assertions, subject, at, resolver):
    """-> (state, reason). `resolver(admitted_ref) -> ResolvedExpectation | None` (R42: the instance itself; a bool or any other value is never usable)."""
    if not is_ts(at) or type(subject) is not str or not subject: raise Refusal("input", code="EXPECTATION_INPUT_INVALID")
    usable = []
    for a in assertions or ():
        if not isinstance(a, ExpectationAssertion) or a.subject != subject or not (a.valid_from <= at < a.valid_until): continue
        try: ok = resolver is not None and _matches(a, resolver(a.admitted_ref))        # R42: payload/scope/window/currentness correlation, not ref existence
        except Refusal: ok = False
        if ok: usable.append(a)
    if not usable: return "EXPECTATION_UNKNOWN", "NO_ADMITTED_VALID_ASSERTION_FOR_SUBJECT_AT_TIME"
    if len({a.state for a in usable}) > 1: return "EXPECTATION_UNKNOWN", "CONFLICTING_ASSERTIONS"
    return usable[0].state, ""
def silence_for(now, validity_expires_at, subject, assertions, resolver):
    """derive_silence under the RESOLVED expectation; returns (silence_state_or_None, expectation, reason)."""
    exp, why = expectation_for(assertions, subject, now, resolver)
    return derive_silence(now, validity_expires_at, exp), exp, why
