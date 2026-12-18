"""Composer build start gate (V9 s7A: COMPOSER_BUILD_AUTHORITY = TRACKER_ORDER_ONLY; s38.2 build package != registry entry). The gate reads the order from the ONE order authority (tracker_component.ClaimService journal) by id and VERIFIES it now
(anchored issuer/source binding, unrevoked, unexpired): with an unadmitted anchor a qualified deployment refuses. The build request must restate EVERY stored order constraint that governs a build (identity, contract, outcome access, consumer-local
scope/causal boundary/temporal contract/vintage/availability/allowed/forbidden inputs); an omitted or contradicting field is refused. Candidate gate: it starts no build; the order is then consumed by TrackerPipeline through ClaimService.reserve."""
from ..errors import Refusal
from tracker_component.claims import Refusal as ClaimRefusal
from .order_authority import local_family
from ..storage.byte_primitives import canonical_bytes

def _same(a, b) -> bool:
    """R56 Stage 2: value equality by canonical bytes. `!=` on caller-supplied objects trusts a forged __eq__/__ne__; anything not canonically encodable is a difference (fail closed)."""
    try: return canonical_bytes(a) == canonical_bytes(b)
    except Exception: return False


BUILD_BOUND = ("CANDIDATE_IDENTITY", "EXPECTED_DELIVERY_CONTRACT", "OUTCOME_INFORMATION_ACCESS", "RESEARCH_FAMILY_REFERENCE")

def accept_build_start(claims, order_id, build_request: dict, *, pin_policy=None) -> dict:
    if type(order_id) is not str or not order_id: raise Refusal(type(order_id).__name__, code="COMPOSER_BUILD_NEEDS_TRACKER_ORDER_ID")       # an order OBJECT is not an order
    if not hasattr(claims, "verified_open_order"): raise Refusal(type(claims).__name__, code="COMPOSER_BUILD_NEEDS_CLAIM_AUTHORITY")      # fail closed: an authority that cannot verify AND state-check at one basis cannot start a build
    try: o = claims.verified_open_order(order_id)      # ONE pinned basis for anchor/revocation/grant/expiry AND lifecycle (read-time validation only; this gate starts no build and is not an atomic admission proof)
    except ClaimRefusal as e: raise Refusal(order_id, code="COMPOSER_BUILD_WITHOUT_TRACKER_ORDER" if e.code == "NO_ORDER" else "COMPOSER_BUILD_ORDER_NOT_VERIFIED:" + e.code)
    cons = o.constraints
    if cons is None: raise Refusal(order_id, code="COMPOSER_BUILD_ORDER_CARRIES_NO_CONSTRAINTS")
    if not isinstance(build_request, dict): raise Refusal("build request", code="COMPOSER_BUILD_REQUEST_MALFORMED")
    if pin_policy is not None and pin_policy != "SIM_STRICT_PINS_V1": raise Refusal(str(pin_policy), code="COMPOSER_BUILD_PIN_POLICY_UNKNOWN_HELD")      # R82: explicit versioned strict SIM applicability; unknown labels are held
    for k in BUILD_BOUND:
        if k not in cons:
            if k in build_request and k != "RESEARCH_FAMILY_REFERENCE": raise Refusal(k, code="COMPOSER_BUILD_DIFFERS_FROM_ORDER")        # the build asserts a constraint the order never bound
            continue
        if k not in build_request: raise Refusal(k, code="COMPOSER_BUILD_OMITS_ORDER_CONSTRAINT")
        if not _same(build_request[k], cons[k]): raise Refusal(k, code="COMPOSER_BUILD_DIFFERS_FROM_ORDER")
    if "REQUEST_SCHEMA_VERSION" in cons:       # R81 F03: schema version pinned by the order at creation; compared only when the order bound it and the build input restates it (legacy orders unchanged)
        if pin_policy is not None and "REQUEST_SCHEMA_VERSION" not in build_request: raise Refusal("REQUEST_SCHEMA_VERSION", code="COMPOSER_BUILD_OMITS_ORDER_CONSTRAINT")
        if "REQUEST_SCHEMA_VERSION" in build_request and not _same(build_request["REQUEST_SCHEMA_VERSION"], cons["REQUEST_SCHEMA_VERSION"]): raise Refusal("REQUEST_SCHEMA_VERSION", code="COMPOSER_BUILD_DIFFERS_FROM_ORDER")
    stored = sorted(k for k in cons if local_family(k))                    # the actual APPLICABLE local contract, in whatever plain / FW_LOCAL: / ML_LOCAL: shape it was stored
    for k in stored:
        if k not in build_request: raise Refusal(k, code="COMPOSER_BUILD_OMITS_ORDER_CONSTRAINT")
        if not _same(build_request[k], cons[k]): raise Refusal(k, code="COMPOSER_BUILD_DIFFERS_FROM_ORDER")
    extra = sorted(k for k in build_request if local_family(k) and k not in cons)
    if extra: raise Refusal(",".join(extra), code="COMPOSER_BUILD_DIFFERS_FROM_ORDER")          # a local constraint (or another consumer's) the order never bound
    if pin_policy is not None:      # R106 (strict SIM pins only): a build request that states its own intent must state the ORIGINAL order intent or an AUTHORISED association
        from .order_authority import intent_check
        bad = []; intent_check(build_request, cons, lambda d, c: bad.append(c), require=False)
        if bad: raise Refusal(bad[0], code="COMPOSER_BUILD_DIFFERS_FROM_ORDER")
    return o
