"""ONE order authority: tracker_component.ClaimService (ORDER_ISSUED / ORDER_PROVENANCE / ORDER_REVOKED / CLAIM_* on the claims journal, TrustAnchor + source-binding checks, revocation, expiry, reserve/consume) which TrackerPipeline consumes.
This module is a FACADE: it runs the Composer V9 s7A intake disposition, derives the complete applicable order constraints, and appends through ClaimService. It owns no order table and no gate of its own.
UNADMITTED INPUTS (supplied, never invented here): `issued_by` and `source_binding_hash` (ClaimService verifies them against the deployment TrustAnchor at USE; the anchor's own source is an open governance decision), and `subject_key` (the mapping from a
pre-build CANDIDATE_IDENTITY to the pipeline's content-key subject is not source-defined, so it is supplied and ClaimService re-checks it at reserve). A merge or a PROCEED/ISSUED result clears no gate and starts no build."""
from ..errors import Refusal
from ..storage.byte_primitives import canonical_bytes, domain_hash
from tracker_component.claims import Refusal as ClaimRefusal, association_exact, association_state
from .intake import evaluate_intake, PROCEED, CONSUMER_LOCAL_ORDER_FIELDS, COMMON_FIELDS_ORDER

ORDER_BINDING_FIELDS = ("REQUEST_SCHEMA_VERSION", "REQUEST_CLASS", "REQUESTER_TYPE", "REQUESTER_ID", "REQUEST_ORIGIN", "TARGET_CONSUMER", "REQUEST_CONTEXT", "PURPOSE_STATEMENT", "OUTCOME_INFORMATION_ACCESS", "RESEARCH_FAMILY_REFERENCE") + COMMON_FIELDS_ORDER
INTENT_KEYS = ("REQUESTER_TYPE", "REQUESTER_ID", "REQUEST_ORIGIN", "TARGET_CONSUMER", "REQUEST_CONTEXT", "PURPOSE_STATEMENT", "REQUESTED_AT")      # R106: every declared part of who asked / for whom / why / when
NON_MATERIAL = frozenset({"REQUEST_ORIGIN", "TARGET_CONSUMER", "REQUESTER_ID", "REQUESTER_TYPE", "REQUEST_CONTEXT", "PURPOSE_STATEMENT", "REQUESTED_AT", "lookup_refs", "applicability"})      # who asked / when / why does not split or change the order

def constraints_of(rec: dict, lookups: dict, applicability: dict) -> dict:
    """Every applicable order field present on the request: s8 bindings, REQUESTED_AT, and ALL consumer-local fields (plain and FW_LOCAL:/ML_LOCAL: prefixed). Lookup refs and derived applicability are recorded alongside."""
    c = {k: rec[k] for k in ORDER_BINDING_FIELDS if k in rec}
    for k in rec:                           # only APPLICABLE local contracts are bound: plain fields when any side applies; FW_LOCAL:/ML_LOCAL: only for their own applicable side. No plain-vs-prefixed precedence is invented: keys are stored exactly as supplied.
        if k in CONSUMER_LOCAL_ORDER_FIELDS and "CONSUMER_LOCAL_REQUIRED" in (applicability.get("FW_LOCAL"), applicability.get("ML_LOCAL")): c[k] = rec[k]
        for side in ("FW_LOCAL", "ML_LOCAL"):
            if applicability.get(side) == "CONSUMER_LOCAL_REQUIRED" and k.startswith(side + ":") and k[len(side) + 1:] in CONSUMER_LOCAL_ORDER_FIELDS: c[k] = rec[k]
    c["lookup_refs"] = {k: lookups[k]["ref"] for k in sorted(lookups) if isinstance(lookups[k], dict)}
    c["applicability"] = dict(applicability)
    return c

def _already_pinned():
    from ..tracker.quant_intake_adapter import _PINNED_AT_ORDER
    return _PINNED_AT_ORDER

def intent_check(rr, oc, fail, require=True):
    """R106 (strict SIM pins only; default unchanged): the package's declared request must be the EXACT original order intent or an EXACT authorised association (`ORDER_ASSOCIATIONS` view of the attached provenance). A changed requester, purpose, context, target, time, origin or REQUEST_CLASS is not an authorised association."""
    from ..storage.byte_primitives import canonical_bytes
    def same(x, y):
        try: return canonical_bytes(x) == canonical_bytes(y)
        except Exception: return False
    if "REQUEST_CLASS" in oc and "REQUEST_CLASS" in rr and not same(rr["REQUEST_CLASS"], oc["REQUEST_CLASS"]): fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:REQUEST_CLASS")
    if "REQUESTER_ID" not in oc: return      # legacy order that bound no intent
    for k in ORDER_BINDING_FIELDS:      # R118 (item 2): the order-level fields outside the intent (IDEA_ORIGIN, IDEA_BASIS, contract, identity ...) are exact: presence AND typed value; a legacy order that never recorded one is not compared (never upgraded)
        if k in INTENT_KEYS or k == "REQUEST_CLASS" or k in _already_pinned() or k not in oc: continue      # the fields the adapter already compares (R81/R82) keep their own codes
        if k not in rr:
            if require: fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:" + k)      # the package record must carry it; a build request that states no part of it (require False) is compared on what it states
        elif not same(rr[k], oc[k]): fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:" + k)
    ri = {k: rr[k] for k in INTENT_KEYS if k in rr}
    if not ri and not require: return      # a build request that states no intent of its own (the build gate; the package record is checked at admission)
    if intent_matches(ri, {k: oc[k] for k in INTENT_KEYS if k in oc}): return
    if any(type(a) is dict and intent_matches(ri, {k: a[k] for k in INTENT_KEYS if k in a}) for a in oc.get("ORDER_ASSOCIATIONS", ())): return
    fail("REQUEST_RECORD", "ORDER_INTENT_NOT_THE_ORIGINAL_OR_AN_AUTHORISED_ASSOCIATION")

def intent_matches(a: dict, b: dict) -> bool:
    """R107: SYMMETRIC typed comparison of two intents: the SAME key set (a key present on one side only, e.g. REQUEST_ORIGIN removed or added, is a difference) and canonical-byte-equal typed values."""
    from ..storage.byte_primitives import canonical_bytes
    if set(a) != set(b): return False
    try: return all(canonical_bytes(a[k]) == canonical_bytes(b[k]) for k in a)
    except Exception: return False

def local_family(k) -> bool:
    return k in CONSUMER_LOCAL_ORDER_FIELDS or (isinstance(k, str) and k.partition(":")[0] in ("FW_LOCAL", "ML_LOCAL") and k.partition(":")[2] in CONSUMER_LOCAL_ORDER_FIELDS)

def ambiguous_local(d: dict) -> list:
    """Fields carried both plain and side-prefixed with different values. Which one governs is not source-defined here, so it is never resolved: it is reported."""
    return sorted(f for f in CONSUMER_LOCAL_ORDER_FIELDS if f in d and any(s + ":" + f in d and d[s + ":" + f] != d[f] for s in ("FW_LOCAL", "ML_LOCAL")))

def order_id_for(candidate_identity) -> str:
    return domain_hash("TRK/CONSTRUCTION_ORDER_PROTOTYPE", canonical_bytes({"identity": candidate_identity}))       # INTERNAL prototype digest: no source-defined ORDER_ID composition; candidate identity alone, TARGET_CONSUMER excluded

def _inactive(claims, oid):
    """R120 (item 2): a POSITIVE acknowledgement (idempotent / attached) is only given while the order verifies NOW at the claim head (anchored issuer and source, not revoked, not expired); otherwise the retry is reviewed and nothing is acknowledged"""
    try: claims.verified_order(oid); return None
    except ClaimRefusal as e: return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_NOT_ACTIVE:" + str(e.code)], "order_id": oid}

def _same_association(p, ctx) -> bool:
    """R118/R119 (item 2): an EXACT retry needs a stored association whose typed context (requester, target, constraints, intent AND the authority it was attached under) equals this request's; OPTIONAL legacy fields (outer requester keys, constraints) may be absent; an entry with another or absent authority is never this request's retry"""
    return association_exact(p, ctx)

def stream_b_requester_problems(rec, resolver):
    if not callable(resolver): return ["STREAM_B_REQUESTER_AUTHORITY_NOT_SUPPLIED"]
    try: a = resolver(rec.get("REQUESTER_ID"))
    except Exception: return ["STREAM_B_REQUESTER_AUTHORITY_UNREADABLE"]
    if type(a) is not dict: return ["STREAM_B_REQUESTER_NOT_REGISTERED"]
    out = []
    if a.get("status") != "REGISTERED": out.append("STREAM_B_REQUESTER_NOT_REGISTERED:" + str(a.get("status")))
    if a.get("requester_id") != rec.get("REQUESTER_ID") or a.get("requester_type") != "FORWARD_WALK" or rec.get("REQUESTER_TYPE") != "FORWARD_WALK": out.append("STREAM_B_REQUESTER_NOT_A_REGISTERED_FORWARD_WALK")
    if a.get("fw_conversion") is not True: out.append("STREAM_B_REQUESTER_HAS_NO_REGISTERED_FW_CONVERSION")
    for k, f in (("scope", "SCOPE"), ("purpose", "PURPOSE_STATEMENT"), ("hypothesis", "IDEA_BASIS"), ("original_issue", "IDEA_ORIGIN")):
        if type(rec.get(f)) is not str or a.get(k) != rec.get(f): out.append("STREAM_B_REQUESTER_" + k.upper() + "_NOT_THE_REGISTERED_ONE")
    return out
def issue_order(claims, rec: dict, lookups: dict, *, subject_key: str, source_binding_hash: str, issued_by: str, valid_until_seq=None, strict_ack=False, requester_authority=None) -> dict:
    from tracker_component.order import ConstructionOrder
    for n, v in (("subject_key", subject_key), ("source_binding_hash", source_binding_hash), ("issued_by", issued_by)):
        if not (type(v) is str and v): raise Refusal(n, code="ORDER_AUTHORITY_INPUT_MISSING")          # Root269-sweep: EXACT str (a str subclass with a forged __bool__/__len__ could write an empty or forged identity into the one-per-candidate order slot and poison it)
    if valid_until_seq is not None and not (type(valid_until_seq) is int and valid_until_seq >= 0): raise Refusal("valid_until_seq", code="ORDER_AUTHORITY_INPUT_INVALID")          # a non-int / bool / negative bound would be journaled and later make the order read raise instead of refuse
    import copy as _copy
    try: rec = _copy.deepcopy(rec); lookups = _copy.deepcopy(lookups); canonical_bytes(rec); canonical_bytes(lookups)      # R107 02b: ONE owned, validated snapshot taken BEFORE intake; constraints, intent, provenance, matching and read-back all use it, so a caller mutating the shared request mid-issue cannot split constraints from intent
    except Exception: raise Refusal("request", code="ORDER_AUTHORITY_INPUT_NOT_SNAPSHOTTABLE")
    d = evaluate_intake(rec, "ORDER", lookups)
    if d.disposition != PROCEED: return {"status": d.disposition, "reasons": list(d.reasons), "order_id": None}
    if rec.get("REQUEST_CLASS") == "STREAM_B_EXPLORATION_REQUEST":      # R125: the requester of a Stream B exploration is resolved INDEPENDENTLY of the record it appears in (a SIM port, no production authority): a registered Forward Walk conversion whose scope, purpose, hypothesis and original issue ARE the record's
        why = stream_b_requester_problems(rec, requester_authority)
        if why: return {"status": "REVIEW_REQUIRED", "reasons": why, "order_id": None}
    amb = ambiguous_local(rec)
    if amb: return {"status": "REVIEW_REQUIRED", "reasons": ["CONSUMER_LOCAL_AMBIGUOUS_PLAIN_VS_PREFIXED:" + ",".join(amb)], "order_id": None}
    cons = constraints_of(rec, lookups, d.field_applicability); oid = order_id_for(rec["CANDIDATE_IDENTITY"])
    for _ in range(2):
        ex = claims.order(oid)
        if ex is None:
            try: claims.issue_order(ConstructionOrder(oid, subject_key, source_binding_hash, issued_by, valid_until_seq, cons))
            except ClaimRefusal as e:
                if e.code == "ORDER_ID_EXISTS": continue               # raced: re-read and coalesce
                raise
            return {"status": "ISSUED", "order_id": oid, "reasons": list(d.reasons)}
        ec = ex.get("constraints")
        if ec is None: return {"status": "REVIEW_REQUIRED", "reasons": ["EXISTING_ORDER_CARRIES_NO_CONSTRAINTS"], "order_id": None}
        mc = {k: v for k, v in cons.items() if k not in NON_MATERIAL}; me = {k: v for k, v in ec.items() if k not in NON_MATERIAL}
        diff = sorted(k for k in set(mc) | set(me) if (k in mc) != (k in me) or mc.get(k) != me.get(k))       # symmetric: added, removed or changed material fields are all reviewed, never discarded
        if diff or ex["subject_key"] != subject_key: return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_CONSTRAINTS_CONFLICT:" + ",".join(diff or ["subject_key"])], "order_id": oid}         # never silently coalesce a changed contract
        adiff = sorted(n for n, a, b in (("issued_by", ex.get("issued_by"), issued_by), ("source_binding_hash", ex.get("source_binding_hash"), source_binding_hash), ("valid_until_seq", ex.get("valid_until_seq"), valid_until_seq)) if a != b or type(a) is not type(b))
        if adiff: return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_AUTHORITY_DIFFERS:" + ",".join(adiff)], "order_id": oid}      # R115 (02a/b): a request reusing an existing order under ANOTHER issuer, source binding or validity bound is neither an exact retry nor an association of that order: it is reviewed, never attached and never answered idempotently
        intent = {k: rec[k] for k in INTENT_KEYS if k in rec}      # R106: the WHOLE declared intent, not requester + target only
        ctx = {"requester_id": rec["REQUESTER_ID"], "requester_type": rec["REQUESTER_TYPE"], "target_consumer": rec["TARGET_CONSUMER"], "constraints": cons, "intent": intent, "authority": {"issued_by": issued_by, "source_binding_hash": source_binding_hash, "valid_until_seq": valid_until_seq}}      # R115: the association records the authority it was attached under
        orig = {k: ec[k] for k in INTENT_KEYS if k in ec}      # R107: presence AND value, symmetric (a REQUEST_ORIGIN removed at retry is NOT an idempotent retry)
        if intent_matches(intent, orig): return _inactive(claims, oid) or {"status": "ATTACHED_EXISTING_IDEMPOTENT", "order_id": oid, "reasons": list(d.reasons)}
        st = association_state(claims.order_provenance(oid), ctx)
        if st == "CONFLICT": return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_ASSOCIATION_HISTORY_CONFLICT"], "order_id": oid}      # R119: conflicting same-intent history is reviewed BEFORE any mutation, never turned into authority by appending a clean record
        if st == "EXACT": return _inactive(claims, oid) or {"status": "ATTACHED_EXISTING_IDEMPOTENT", "order_id": oid, "reasons": list(d.reasons)}
        try: wrote = claims.attach_provenance(oid, ctx, guard=True)      # the same classification again AT the append head (a conflicting entry landing since the read)
        except ClaimRefusal as e:
            if e.code == "ORDER_ASSOCIATION_HISTORY_CONFLICT": return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_ASSOCIATION_HISTORY_CONFLICT"], "order_id": oid}
            raise
        ca = getattr(claims, "commit_authorship", None); au = ca() if callable(ca) else None      # R107: the authorship of THIS thread's last commit
        if wrote is not None and strict_ack and au != "WON": return ({"status": "ATTACHED_ACK_INDETERMINATE", "order_id": oid, "reasons": list(d.reasons)} if au in (None, "INDETERMINATE") else (_inactive(claims, oid) or {"status": "ATTACHED_EXISTING_IDEMPOTENT", "order_id": oid, "reasons": list(d.reasons)}))      # strict: no invented winner
        if wrote is None or au == "OBSERVED": return _inactive(claims, oid) or {"status": "ATTACHED_EXISTING_IDEMPOTENT", "order_id": oid, "reasons": list(d.reasons)}
        return _inactive(claims, oid) or {"status": "ATTACHED_AS_PROVENANCE", "order_id": oid, "reasons": list(d.reasons)}
    raise Refusal(oid, code="ORDER_ISSUE_RACE_EXHAUSTED")
