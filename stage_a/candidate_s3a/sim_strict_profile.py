"""R107 decision 1 (SIM; CODER_AUTHORED; `qualified` False; imports nothing from fw/ml/tests): ONE versioned strict connected SIM profile `SIM_STRICT_CONNECTED_V1`. `enter` binds, in ONE call and with no optional part, the independent source contract (planned steps), the independent source facts and the full typed expected delivery of the receivers on a CONNECTED feed on a STRICT recovery basis; `reopen` composes a connected feed from images and enters the profile atomically. From then on `run` and `resume` refuse (typed, before any effect) if any required port is absent. Historical profiles stay isolated: a feed that never enters the profile behaves exactly as before (named gap, not a pass), and entering is one-way for the object. LIMITS: the contract, facts and expectation are SUPPLIED synthetic values, not governed sources; the ManifestRegistry requirement of items 10/11 is NOT part of this profile yet (OPEN)."""
from ..errors import Refusal
PROFILE_ID = "SIM_STRICT_CONNECTED_V1"
def enter(feed, *, steps, facts, expected_delivery):
    if getattr(feed, "connected", False) is not True or getattr(getattr(feed, "rec", None), "strict_loss", None) is not True: raise Refusal("feed", code="SIM_STRICT_PROFILE_NEEDS_A_CONNECTED_STRICT_FEED_HELD")
    pl = feed.plan() if hasattr(feed, "plan") else None
    if pl is not None and (pl.get("config") or {}).get("profile") != PROFILE_ID: raise Refusal("plan", code="SIM_STRICT_PROFILE_NOT_IN_THE_DURABLE_PLAN_HELD")      # R108: reopening a plan that does not record the profile (historical, or stripped) is never upgraded in place
    if pl is None:
        import types; feed.cfg = types.MappingProxyType(dict(feed.cfg, profile=PROFILE_ID))      # R108: a fresh strict feed records the profile in its plan at the first write
    if not callable(expected_delivery): raise Refusal("expected_delivery", code="SIM_STRICT_PROFILE_NEEDS_THE_FULL_EXPECTED_DELIVERY_HELD")
    feed.bind_source_contract(steps); feed.bind_source_facts(facts); feed.r.ports["expected_delivery"] = expected_delivery; feed.r.ports["require_expected_delivery"] = True; feed._profile = PROFILE_ID; return feed
def reopen(cls, images, *, historical, witness_source, steps, facts, expected_delivery, **kw):
    return enter(cls.compose_connected(images, historical=historical, witness_source=witness_source, expect_strict_loss=True, **kw), steps=steps, facts=facts, expected_delivery=expected_delivery)
