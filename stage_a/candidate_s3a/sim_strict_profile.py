"""R107 decision 1 (SIM; CODER_AUTHORED; `qualified` False; imports nothing from fw/ml/tests): ONE versioned strict connected SIM profile `SIM_STRICT_CONNECTED_V1`. `enter` binds, in ONE call and with no optional part, the independent source contract (planned steps), the independent source facts and the full typed expected delivery of the receivers on a CONNECTED feed on a STRICT recovery basis; `reopen` composes a connected feed from images and enters the profile atomically. From then on `run` and `resume` refuse (typed, before any effect) if any required port is absent. Historical profiles stay isolated: a feed that never enters the profile behaves exactly as before (named gap, not a pass), and entering is one-way for the object. LIMITS: the contract, facts and expectation are SUPPLIED synthetic values, not governed sources; the ManifestRegistry requirement of items 10/11 is NOT part of this profile yet (OPEN)."""
from ..errors import Refusal
PROFILE_ID = "SIM_STRICT_CONNECTED_V1"
PROFILE_V6 = "SIM_STRICT_CONNECTED_V6"      # R112: V5 + the declared operation principals (principal + child finals bound up front); V5 stays valid and isolated
PROFILE_V5 = "SIM_STRICT_CONNECTED_V5"      # R111: V4 + ONE SUPPLIED response gate called before every consumer effect (V4 stays valid and isolated)
PROFILE_V4 = "SIM_STRICT_CONNECTED_V4"      # R110: V3 + the SUPPLIED dependency closure for the failed-subject check (replaces the fixture-only closure; V3 stays valid and isolated)
PROFILE_V3 = "SIM_STRICT_CONNECTED_V3"      # R109: V2 + ONE shared failed-subject source bound to the feed and to every consumer of its world (V1/V2 stay valid and isolated)
PROFILE_V2 = "SIM_STRICT_CONNECTED_V2"      # R108: V1 + the independent scoped source receipts (V1 plans stay valid and isolated; V2 is a different durable identity)
def enter(feed, *, steps, facts, expected_delivery, receipts=None, contracts=None, failed_subjects=None, failed_closure=None, response_gate=None, principals=None, settled_parent=None):
    if settled_parent is not None:      # R112: the parent-settlement port supplies the gate AND the declared principals; nothing else may also supply them
        if response_gate is not None or principals is not None: raise Refusal("settled_parent", code="SIM_STRICT_PROFILE_V6_SETTLEMENT_PORT_IS_THE_ONLY_SOURCE_HELD")
        response_gate, principals = settled_parent.gate, settled_parent.principals()
    if principals is not None and settled_parent is None: raise Refusal("principals", code="SIM_STRICT_PROFILE_V6_REQUIRES_THE_SETTLEMENT_PORT_HELD")      # R113 (1): no free-standing Boolean gate plus self-declared principals
    if principals is not None and any(not v.get("children") for v in principals.values()): raise Refusal("principals", code="SIM_STRICT_PROFILE_V6_CHILDREN_REQUIRED_HELD")
    pid = PROFILE_V6 if principals is not None else PROFILE_V5 if response_gate is not None else PROFILE_V4 if failed_closure is not None else PROFILE_V3 if failed_subjects is not None else PROFILE_ID if receipts is None else PROFILE_V2
    if response_gate is not None and failed_closure is None: raise Refusal("response_gate", code="SIM_STRICT_PROFILE_V5_NEEDS_THE_V4_CLOSURE_HELD")
    if principals is not None and response_gate is None: raise Refusal("principals", code="SIM_STRICT_PROFILE_V6_NEEDS_THE_V5_GATE_HELD")
    if failed_closure is not None and failed_subjects is None: raise Refusal("failed_closure", code="SIM_STRICT_PROFILE_V4_NEEDS_THE_FAILED_SUBJECT_SOURCE_HELD")
    if failed_subjects is not None and receipts is None: raise Refusal("failed_subjects", code="SIM_STRICT_PROFILE_V3_NEEDS_THE_V2_RECEIPTS_HELD")
    if (receipts is None) != (contracts is None): raise Refusal("receipts", code="SIM_STRICT_PROFILE_RECEIPTS_AND_CONTRACTS_TOGETHER_HELD")
    if getattr(feed, "connected", False) is not True or getattr(getattr(feed, "rec", None), "strict_loss", None) is not True: raise Refusal("feed", code="SIM_STRICT_PROFILE_NEEDS_A_CONNECTED_STRICT_FEED_HELD")
    pl = feed.plan() if hasattr(feed, "plan") else None
    if pl is not None and (pl.get("config") or {}).get("profile") != pid: raise Refusal("plan", code="SIM_STRICT_PROFILE_NOT_IN_THE_DURABLE_PLAN_HELD")      # R108: reopening a plan that does not record the profile (historical, or stripped) is never upgraded in place
    if pl is not None and failed_closure is not None and (pl.get("config") or {}).get("closure_digest") != feed.closure_digest(failed_closure): raise Refusal("failed_closure", code="SIM_STRICT_PROFILE_V4_CLOSURE_DIFFERS_FROM_THE_PLAN_HELD")      # R111: reopening binds the SAME closure the plan recorded
    if pl is not None and principals is not None and (pl.get("config") or {}).get("principals_digest") != feed.principals_digest({k: (v["principal"], tuple(sorted(v["children"]))) for k, v in principals.items()}): raise Refusal("principals", code="SIM_STRICT_PROFILE_V6_PRINCIPALS_DIFFER_FROM_THE_PLAN_HELD")
    if pl is None:
        import types; feed.cfg = types.MappingProxyType(dict(feed.cfg, profile=pid, **({"closure_digest": feed.closure_digest(failed_closure)} if failed_closure is not None else {}), **({"principals_digest": feed.principals_digest({k: (v["principal"], tuple(sorted(v["children"]))) for k, v in principals.items()})} if principals is not None else {})))      # R108: a fresh strict feed records the profile in its plan at the first write
    if not callable(expected_delivery): raise Refusal("expected_delivery", code="SIM_STRICT_PROFILE_NEEDS_THE_FULL_EXPECTED_DELIVERY_HELD")
    feed.bind_source_contract(steps); feed.bind_source_facts(facts); feed.r.ports["expected_delivery"] = expected_delivery; feed.r.ports["require_expected_delivery"] = True; feed._profile = pid
    if receipts is not None: feed.bind_source_receipts(receipts, contracts)
    if failed_subjects is not None: feed.bind_failed_subjects(failed_subjects, failed_closure)
    if response_gate is not None: feed.bind_response_gate(response_gate)
    if principals is not None: feed.bind_operation_principals(principals)
    if settled_parent is not None: feed.w.settlement = settled_parent
    return feed
def reopen(cls, images, *, historical, witness_source, steps, facts, expected_delivery, receipts=None, contracts=None, failed_subjects=None, failed_closure=None, response_gate=None, principals=None, settled_parent=None, **kw):
    return enter(cls.compose_connected(images, historical=historical, witness_source=witness_source, expect_strict_loss=True, **kw), steps=steps, facts=facts, expected_delivery=expected_delivery, receipts=receipts, contracts=contracts, failed_subjects=failed_subjects, failed_closure=failed_closure, response_gate=response_gate, principals=principals, settled_parent=settled_parent)
