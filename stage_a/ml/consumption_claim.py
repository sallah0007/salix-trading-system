"""ML Integration Binding Addendum V1 (Matrix V3 current) section 5 FAMILY LEDGER BINDING and section 7 FEED ERA / REVOCATION, generic and ML-side only.
 s5: every authority-bearing ML consumption/claim references the immutable FAMILY_LEDGER_STATE_REF actually consulted, INCLUDING ledger version, hash and AVAILABLE_ASOF; later family exposure never rewrites the historical binding.
 s7: DATA_FEED_ERA_ID is load-bearing for era isolation; contributor revocation propagates through generation/derived lineage (CONTRIBUTOR_LATER_REVOKED / DERIVED_FROM_REVOKED_GENERATION_ID where applicable).
Not source-defined, so NOT invented: the family-ledger content/hash encoding, which claims are 'authority-bearing' beyond the caller declaring the claim authority-bearing, the era vocabulary, and any era-compatibility relation beyond EXACT EQUALITY of supplied era ids. The reason-code split below is the AUTHOR'S READING
(direct contributor revoked -> CONTRIBUTOR_LATER_REVOKED; revoked further up the derived chain -> DERIVED_FROM_REVOKED_GENERATION_ID) and is labelled so. Unresolved lineage is UNKNOWN (fail closed), never clean. Nothing here is qualified and nothing admits a claim."""
from dataclasses import dataclass
from typing import Optional
from ..errors import Refusal
def _s(x): return isinstance(x, str) and bool(x)
def _i(x): return type(x) is int and x >= 0

@dataclass(frozen=True)
class FamilyLedgerRef:
    state_ref: str; version: str; ledger_hash: str; available_asof: int
    def __post_init__(self):
        if not (_s(self.state_ref) and _s(self.version) and _s(self.ledger_hash) and _i(self.available_asof)): raise Refusal("family ledger ref", code="FAMILY_LEDGER_REF_INCOMPLETE")

@dataclass(frozen=True)
class ConsumptionClaim:
    claim_id: str; consumer_binding_id: str; manifest_id: str; claim_ts: int; authority_bearing: bool; feed_era_id: Optional[str]; family_ledger: Optional[FamilyLedgerRef]

class ClaimLedger:
    def __init__(self): self._c = {}; self._order = []
    def record(self, claim: ConsumptionClaim, *, manifest_feed_era_id: Optional[str] = None, family_ledger_readback=None, holdout_relation=None) -> ConsumptionClaim:
        c = claim
        if not (isinstance(c, ConsumptionClaim) and _s(c.claim_id) and _s(c.consumer_binding_id) and _s(c.manifest_id) and _i(c.claim_ts) and type(c.authority_bearing) is bool): raise Refusal("claim", code="CONSUMPTION_CLAIM_MALFORMED")
        if c.authority_bearing:
            if not isinstance(c.family_ledger, FamilyLedgerRef): raise Refusal(c.claim_id, code="AUTHORITY_BEARING_CLAIM_WITHOUT_FAMILY_LEDGER_REF")
            if c.family_ledger.available_asof > c.claim_ts: raise Refusal(c.claim_id, code="FAMILY_LEDGER_NOT_AVAILABLE_AT_CLAIM_TIME")      # a ledger state first available after the claim cannot have been consulted
        elif c.family_ledger is not None and not isinstance(c.family_ledger, FamilyLedgerRef): raise Refusal(c.claim_id, code="FAMILY_LEDGER_REF_INCOMPLETE")
        if not _s(c.feed_era_id): raise Refusal(c.claim_id, code="FEED_ERA_ID_MISSING")
        if manifest_feed_era_id is None: raise Refusal(c.claim_id, code="MANIFEST_FEED_ERA_UNSUPPLIED_HELD")                          # era isolation cannot be checked without the manifest's era: held, not assumed equal
        if manifest_feed_era_id != c.feed_era_id: raise Refusal(c.claim_id, code="FEED_ERA_MISMATCH")
        # R56 BATCH 51 (Root221): the supplied holdout relation's ports and this claim's identity are PINNED (and the port shape validated) BEFORE the FIRST callback of any kind, including the family-ledger readback below. EXECUTED before repair (Root221): a family readback that replaced the PUBLIC blockers entry made the same exploratory claim record; the pin used to happen only after that callback.
        h_rb = h_bl = h_cid = h_mid = None
        if holdout_relation is not None and c.authority_bearing:
            if not (isinstance(holdout_relation, dict) and callable(holdout_relation.get("readback")) and callable(holdout_relation.get("blockers"))): raise Refusal(c.claim_id, code="HOLDOUT_RELATION_PORT_INVALID")
            h_rb, h_bl, h_cid, h_mid = holdout_relation["readback"], holdout_relation["blockers"], c.claim_id, c.manifest_id
        if family_ledger_readback is not None and c.authority_bearing:
            # OPT-IN CANDIDATE consultation (s5: the ledger state ref must be the one ACTUALLY consulted): a SUPPLIED readback(state_ref) must return a FamilyLedgerRef EXACTLY equal to the claimed one
            # (version, hash, AVAILABLE_ASOF). The real governed ledger, its encoding and admission are held; no readback = legacy behaviour (shape/time checks only, NOT proof of consultation).
            if not callable(family_ledger_readback): raise Refusal(c.claim_id, code="FAMILY_LEDGER_READBACK_PORT_INVALID")
            try: got = family_ledger_readback(c.family_ledger.state_ref)
            except Exception: raise Refusal(c.claim_id, code="FAMILY_LEDGER_READBACK_RAISED")
            if got is None: raise Refusal(c.claim_id, code="FAMILY_LEDGER_STATE_NOT_FOUND")
            if type(got) is not FamilyLedgerRef: raise Refusal(c.claim_id, code="FAMILY_LEDGER_READBACK_MALFORMED")
            if got != c.family_ledger: raise Refusal(c.claim_id, code="FAMILY_LEDGER_STATE_DIFFERS_FROM_CLAIMED")
        if h_rb is not None:
            # R56 BATCH 48 (MLCore p276-p281; Root219): OPT-IN SUPPLIED holdout/generation/use relation for an AUTHORITY-BEARING (confirmatory) claim. `holdout_relation` = {"readback": callable(claim_id, manifest_id) -> {"CLAIM_ID","MANIFEST_ID","HOLDOUT_ID","GENERATION_ID"}, "blockers": callable(holdout_id, generation_id) -> list (e.g. `HoldoutLedger.confirmatory_blockers`)}.
            # The ports and claim identity were pinned BEFORE any callback (above); a port replaced/disabled by an EARLIER callback (family readback) or by the holdout readback itself refuses; the record must echo THIS claim and manifest; a non-empty blocker list (consumed holdout, or the generation exploratory for that holdout) refuses; missing/raising/malformed/foreign = HELD/refused BEFORE the claim is recorded. EXPOSED alone is not forbidden. The generation binding is SUPPLIED (no source-defined dataset->generation key); an empty blocker list is ledger-local, never proof the holdout is untouched in the world or independent of cross-program exposure (p281).
            rb, bl, cid, mid = h_rb, h_bl, h_cid, h_mid
            if holdout_relation.get("readback") is not rb or holdout_relation.get("blockers") is not bl: raise Refusal(cid, code="HOLDOUT_RELATION_PORT_CHANGED_BY_READBACK")
            try: rec = rb(cid, mid)
            except Exception: raise Refusal(cid, code="HOLDOUT_RELATION_READBACK_RAISED")
            if rec is None: raise Refusal(cid, code="HOLDOUT_RELATION_HELD:NO_RECORD")
            if type(rec) is not dict: raise Refusal(cid, code="HOLDOUT_RELATION_MALFORMED")
            if holdout_relation.get("readback") is not rb or holdout_relation.get("blockers") is not bl: raise Refusal(cid, code="HOLDOUT_RELATION_PORT_CHANGED_BY_READBACK")
            if rec.get("CLAIM_ID") != cid or rec.get("MANIFEST_ID") != mid: raise Refusal(cid, code="HOLDOUT_RELATION_FOREIGN_CLAIM")
            hid, gid = rec.get("HOLDOUT_ID"), rec.get("GENERATION_ID")
            if not (_s(hid) and _s(gid)): raise Refusal(cid, code="HOLDOUT_RELATION_HELD:HOLDOUT_OR_GENERATION_MISSING")
            try: blockers = bl(hid, gid)
            except Exception: raise Refusal(cid, code="HOLDOUT_RELATION_BLOCKERS_RAISED")
            if not (type(blockers) is list and all(isinstance(x, str) and x for x in blockers)): raise Refusal(cid, code="HOLDOUT_RELATION_BLOCKERS_MALFORMED")
            if blockers: raise Refusal(cid, code="HOLDOUT_CONFIRMATORY_BLOCKED:" + ",".join(blockers))
        old = self._c.get(c.claim_id)
        if old is not None:
            if old != c: raise Refusal(c.claim_id, code="CONSUMPTION_CLAIM_IMMUTABLE")           # later exposure/ledger changes never rewrite the historical binding
            return old
        self._c[c.claim_id] = c; self._order.append(c.claim_id); return c
    def bound_ledger(self, claim_id): c = self._c.get(claim_id); return None if c is None else c.family_ledger
    def claims(self): return tuple(self._c[i] for i in self._order)

CONTRIBUTOR_LATER_REVOKED, DERIVED_FROM_REVOKED = "CONTRIBUTOR_LATER_REVOKED", "DERIVED_FROM_REVOKED_GENERATION_ID"
def revocation_report(manifest_id, derived_from: dict, is_revoked) -> dict:
    """Walk `derived_from` {manifest_id: [contributor manifest ids]} (ML-owned lineage, supplied). is_revoked(mid) MUST return exactly True, False or None (None = unknown); ANY other result (a truthy/falsy non-bool, a string, a dict, 1, 0) is a contract
    violation and REFUSES (`REVOCATION_CALLBACK_RESULT_INVALID`): it can never be read as CLEAN. Status: CLEAN only if every reachable ancestor resolved and none is revoked; AFFECTED with the revoked ancestors; UNKNOWN if any ancestor is unresolved or unknown
    (fail closed). PATH FACTS are preserved and ORDER-INDEPENDENT: for each revoked ancestor `affected[mid]` carries `direct` (it is a listed contributor of the root) and `transitive` (it is reachable through at least one intermediate generation), so a shared ancestor that is both reports both;
    the source names two codes but does NOT state a priority or a direct/transitive split, so `codes` lists every code whose AUTHOR-READING condition holds and NO single winner is chosen. A cycle or a non-list lineage entry refuses."""
    if not isinstance(derived_from, dict) or not callable(is_revoked) or not _s(manifest_id): raise Refusal("inputs", code="REVOCATION_INPUT_INVALID")
    state = {}; order = []; unknown = set()
    def entries(mid):
        ps = derived_from[mid]
        if not isinstance(ps, (list, tuple)) or not all(_s(p) for p in ps): raise Refusal(mid, code="LINEAGE_ENTRY_MALFORMED")
        return ps
    def visit(mid):
        if state.get(mid) == 1: raise Refusal(mid, code="LINEAGE_CYCLE")
        if state.get(mid) == 2: return
        state[mid] = 1
        if mid in derived_from:
            for p in entries(mid): visit(p)
        state[mid] = 2; order.append(mid)
    visit(manifest_id)
    if manifest_id not in derived_from: unknown.add(manifest_id)                       # the root itself has no lineage entry: unresolved
    direct = set(entries(manifest_id)) if manifest_id in derived_from else set()
    deep = set(); stack = [q for p in direct if p in derived_from for q in entries(p)]
    while stack:
        q = stack.pop()
        if q in deep: continue
        deep.add(q); stack.extend(entries(q) if q in derived_from else [])
    affected = {}
    for mid in sorted(set(order) - {manifest_id}):
        if mid not in derived_from: unknown.add(mid)
        r = is_revoked(mid)
        if r is None: unknown.add(mid)
        elif r is True:
            codes = tuple(sorted(({CONTRIBUTOR_LATER_REVOKED} if mid in direct else set()) | ({DERIVED_FROM_REVOKED} if mid in deep else set())))
            affected[mid] = {"direct": mid in direct, "transitive": mid in deep, "codes": codes}
        elif r is not False: raise Refusal(mid, code="REVOCATION_CALLBACK_RESULT_INVALID")
    status = "AFFECTED" if affected else ("UNKNOWN" if unknown else "CLEAN")
    return {"manifest_id": manifest_id, "status": status, "affected": dict(sorted(affected.items())), "unresolved": tuple(sorted(unknown)), "reason_code_split": "AUTHOR_READING_NO_PRIORITY", "qualified": False}
