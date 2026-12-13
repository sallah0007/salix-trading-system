"""R40: the fail-closed RESOLVER SLOT for the stored-value (L2) applicability scope (Registry 208-210; Master Health validity). A caller flag `required=False` plus non-empty refs is NOT a governed definition that stored-value comparison is non-applicable. This module defines no scope vocabulary, no NA rule and no admission authority; it only JUDGES what a supplied resolver returns, against the EXACT feature key/version and the exact scope+contract refs named:
  * no resolver bound                         -> UNAVAILABLE `L2_SCOPE_RESOLVER_UNBOUND_HELD`
  * resolver returns nothing / refuses        -> UNAVAILABLE `L2_SCOPE_UNKNOWN`
  * subject/version/scope/contract differ     -> UNAVAILABLE `L2_SCOPE_FOREIGN`
  * `admitted` is not True (candidate only)   -> UNAVAILABLE `L2_SCOPE_CANDIDATE_NOT_ADMITTED` (a candidate scope may be REPRESENTED but never promotes prototype recomputation into stored-value health)
  * not `current` / `revoked`                 -> UNAVAILABLE `L2_SCOPE_STALE` / `L2_SCOPE_REVOKED`
  * only an admitted, current, unrevoked, exactly-matching scope that says required=False => NOT_REQUIRED_ADMITTED; required=True => REQUIRED.
`admitted/current/revoked` are the RESOLVER's assertions about an instance a source owner must supply; nothing here mints one. Even NOT_REQUIRED_ADMITTED asserts no Health: the Core keeps its own calculation. No qualified/live claim."""
from dataclasses import dataclass
from ..errors import Refusal
@dataclass(frozen=True)
class ResolvedL2Scope:
    scope_ref: str; contract_ref: str; feature_key: str; feature_version: str; required: bool; admitted: bool; current: bool; revoked: bool
def judge_l2_scope(resolver, scope_ref, contract_ref, feature_key, feature_version):
    """Returns (state, reason): state in REQUIRED / NOT_REQUIRED_ADMITTED / UNAVAILABLE."""
    if resolver is None: return "UNAVAILABLE", "L2_SCOPE_RESOLVER_UNBOUND_HELD"
    try: s = resolver(scope_ref, contract_ref, feature_key, feature_version)
    except Refusal: return "UNAVAILABLE", "L2_SCOPE_UNKNOWN"
    except Exception: return "UNAVAILABLE", "L2_SCOPE_RESOLVER_ERROR"          # R57 amendment 11: a resolver bug is bounded to ITS subject (UNAVAILABLE), never an escape that aborts unrelated work in a pass
    if not isinstance(s, ResolvedL2Scope): return "UNAVAILABLE", "L2_SCOPE_UNKNOWN"
    if (s.scope_ref, s.contract_ref, s.feature_key, s.feature_version) != (scope_ref, contract_ref, feature_key, feature_version): return "UNAVAILABLE", "L2_SCOPE_FOREIGN"
    if s.revoked is not False: return "UNAVAILABLE", "L2_SCOPE_REVOKED"
    if s.current is not True: return "UNAVAILABLE", "L2_SCOPE_STALE"
    if s.admitted is not True: return "UNAVAILABLE", "L2_SCOPE_CANDIDATE_NOT_ADMITTED"
    if type(s.required) is not bool: return "UNAVAILABLE", "L2_SCOPE_UNKNOWN"
    return ("REQUIRED" if s.required else "NOT_REQUIRED_ADMITTED"), ""

import weakref
_MINT = object()
_ISSUED = {}          # id(proof) -> (weakref, field tuple) of every proof THIS judge issued; a copy, a dataclasses.replace() or a mutated object is not in it
@dataclass(frozen=True, eq=False)
class Adjudication:
    """R57 amendments 11/12: the typed result of ONE fresh `judge_l2_scope` that said NOT_REQUIRED_ADMITTED for this subject/version under this evaluation token, for the evaluation whose result digest is `evaluation`. The Core accepts the `L2_NOT_REQUIRED` claim only with an object THIS module issued (registry identity plus unchanged fields), whose token, evaluation digest and refs equal the record being written. ASSURANCE LIMIT: this guards against accident, copying and `dataclasses.replace`; it is not a defence against hostile code in the same process, which can reach the registry."""
    subject: str; version: str; scope_ref: str; contract_ref: str; token: int; state: str; evaluation: str = None; _mint: object = None
    def __post_init__(self):
        if self._mint is not _MINT: raise Refusal("adjudication", code="L2_ADJUDICATION_NOT_ISSUED_BY_THE_JUDGE")
def _fields(p): return (p.subject, p.version, p.scope_ref, p.contract_ref, p.token, p.state, p.evaluation)
def issued(p) -> bool:
    """True only for an object `adjudicate` returned, with its fields still as issued."""
    e = _ISSUED.get(id(p))
    return e is not None and e[0]() is p and e[1] == _fields(p)
def adjudicate(resolver, scope_ref, contract_ref, subject, version, token, evaluation=None):
    """Runs the judge NOW and returns (state, reason, Adjudication|None); the proof exists only for NOT_REQUIRED_ADMITTED."""
    state, why = judge_l2_scope(resolver, scope_ref, contract_ref, subject, version)
    if state != "NOT_REQUIRED_ADMITTED": return state, why, None
    p = Adjudication(subject, version, scope_ref, contract_ref, token, state, evaluation, _MINT); k = id(p)
    _ISSUED[k] = (weakref.ref(p, lambda _r, k=k: _ISSUED.pop(k, None)), _fields(p)); return state, why, p
