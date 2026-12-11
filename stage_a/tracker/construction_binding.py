"""D1 (prepared for review, NOT installed): the protected explicit composition binding between the baseline's single construction-authority seam and the freshly synced ClaimService.
It composes `authority_bridge.make_construction_authority_resolver` (claim validity, order revocation, one-shot consumption, journal-synced concurrency/recovery are ClaimService behaviour, already tested) and adds
the one missing precondition as an EXPLICIT HOLD: the accepted principal/source ADMISSION (who may sign a construction order) is source-owned and unbound.
  * a QUALIFIED claim service -> the resolver is ALWAYS False: typed status HELD_PRINCIPAL_SOURCE_ADMISSION_UNBOUND, or HELD_ADMISSION_CALLER_ASSERTED_UNVERIFIED when a carrier is supplied (an asserted carrier never releases it; R23);
  * a SIMULATION claim service resolves for explicit simulation evidence only (status SIMULATION_EVIDENCE);
  * `installed` is ALWAYS False: replacing tracker_identity.store._governed_construction_authority is a governance decision (D1) recorded by the Manager, never by this repository code. The baseline function
    stays hard-False; no globally true resolver, no flag, no Manager-issued ordinary order shortcut; the Tracker stays sole ordinary construction-order issuer."""
import copy
from dataclasses import dataclass
from ..errors import Refusal
from ..storage.authority_class import authority_class_of, QUALIFIED
from .authority_bridge import make_construction_authority_resolver

@dataclass(frozen=True)
class PrincipalSourceAdmission:
    """Carrier for the (unbound) accepted principal/source admission record. A non-empty carrier is CALLER-ASSERTED, not verification."""
    record_ref: str
    admitted_principal: str
    def __post_init__(self):
        if not isinstance(self.record_ref, str) or not self.record_ref or not isinstance(self.admitted_principal, str) or not self.admitted_principal:
            raise Refusal("admission", code="ADMISSION_INCOMPLETE")

HELD_ADMISSION = "HELD_PRINCIPAL_SOURCE_ADMISSION_UNBOUND"
SIMULATION_EVIDENCE = "SIMULATION_EVIDENCE"
ADMISSION_ASSERTED = "HELD_ADMISSION_CALLER_ASSERTED_UNVERIFIED"      # R23: a carrier is NOT the accepted admission; it never releases the resolver

RELATION_AGREES = "ADMISSION_RELATION_SUPPLIED_AGREES_UNQUALIFIED"       # a supplied predicate agrees on ONE head's claim+order; it NEVER releases the resolver, qualifies anything or installs
RELATION_DISAGREES = "ADMISSION_RELATION_SUPPLIED_DISAGREES"
RELATION_UNKNOWN = "ADMISSION_RELATION_UNKNOWN_HELD"
class ConstructionAuthorityBinding:
    installed = False
    def __init__(self, claim_service, admission=None, admission_relation=None):
        if admission_relation is not None and not callable(admission_relation): raise Refusal("relation", code="ADMISSION_RELATION_NOT_CALLABLE")
        self._rel = admission_relation
        if admission is not None and not isinstance(admission, PrincipalSourceAdmission):
            raise Refusal(type(admission).__name__, code="ADMISSION_NOT_TYPED")
        self._svc = claim_service; self._cls = authority_class_of(claim_service); self._adm = admission
        self._inner = make_construction_authority_resolver(claim_service)
    def status(self) -> str:
        if self._cls != QUALIFIED: return SIMULATION_EVIDENCE
        return HELD_ADMISSION if self._adm is None else ADMISSION_ASSERTED
    def relation_status(self, verified):
        """CANDIDATE READBACK ONLY. Reads the claim and its verified order from ONE head (`claim_order_snapshot`) and asks the SUPPLIED `admission_relation(snapshot, admission) -> True | False | None` whether the presented admission carrier stands in the supplied relation to that existing order/claim (order_id, subject_key, source_binding_hash,
        issued_by, constraints are the existing candidate order fields; no new normative field is defined and the relation's content is the supplier's). Anything but an exact bool, an exception, no admission, no relation, a non-BOUND claim or an order that does not verify at that head is UNKNOWN (HELD). Returns (status, reason, head_seq, head_hash).
        It changes nothing: `status()` and `resolver()` stay as they were (a qualified service still resolves False even when the supplied relation agrees); the real accepted principal/source/scope instances and the install decision stay HELD."""
        if self._adm is None: return RELATION_UNKNOWN, "ADMISSION_NOT_PRESENTED", None, None
        if self._rel is None: return RELATION_UNKNOWN, "RELATION_NOT_SUPPLIED", None, None
        try: key, rid = verified["content_key_composite"], verified["request_id"]
        except Exception: return RELATION_UNKNOWN, "VERIFIED_MALFORMED", None, None
        try: snap = self._svc.claim_order_snapshot_state(key, rid)
        except Exception as e: return RELATION_UNKNOWN, "SNAPSHOT_REFUSED:" + str(getattr(e, "args", [type(e).__name__])[0])[:60], None, None
        if snap["claim"].get("state") != "BOUND": return RELATION_UNKNOWN, "CLAIM_NOT_BOUND", snap["head_seq"], snap["head_hash"]
        if snap.get("order_state") != "OPEN": return RELATION_UNKNOWN, "ORDER_NOT_OPEN:" + str(snap.get("order_state")), snap["head_seq"], snap["head_hash"]
        snap.pop("order_state", None)          # the supplied relation keeps receiving the unchanged R56 snapshot shape      # accepted/review-paused order: a BOUND claim row is not eligibility
        try: got = self._rel(copy.deepcopy(snap), self._adm)
        except Exception as e: return RELATION_UNKNOWN, "RELATION_RAISED:" + type(e).__name__, snap["head_seq"], snap["head_hash"]
        if got is True: return RELATION_AGREES, "", snap["head_seq"], snap["head_hash"]
        if got is False: return RELATION_DISAGREES, "", snap["head_seq"], snap["head_hash"]
        return RELATION_UNKNOWN, "RELATION_ANSWER_NOT_BOOL", snap["head_seq"], snap["head_hash"]
    def resolver(self, verified) -> bool:
        """Qualified: ALWAYS False. No verifier exists that resolves an admission record and binds its principal/source/scope to the order, and none is invented; a caller-supplied carrier proves nothing.
        Only a SIMULATION claim service delegates, as explicit simulation evidence."""
        if self.status() != SIMULATION_EVIDENCE: return False
        return self._inner(verified) is True

# PREPARED WRAPPER vs INSTALLED PATH: this wrapper is not installed. An installed composition would additionally need (a) the accepted admission resolved from its governed source and bound to the order's
# principal/source/scope, (b) atomic registration of the resolver at the baseline seam together with its acceptance record, and (c) the Manager recording the install. Those are source-owned and unbound.
