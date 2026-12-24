"""R55: composition point (outside the Gateway and outside the Context package) that binds a stored Event/Context store to the Gateway's SUPPLIED resolver port. The Gateway never imports the Context package (D14), and the Context package never imports the Gateway (TR-12): this ops module is the only place both meet.
The resolver reads ONLY through `EventContextStore.get_for_semantic_use` (no raw-get fallback). Supplied-port candidate wiring; real codec (D13), real factual-semantics validator and provider appointment remain HELD."""
from functools import partial
from ..context import news_hub_v2 as N
def store_resolver(store, source_policy=None, coverage_members=None):      # R132 item 6: the independent SIM source policy and the source-owned member coverage are bound by the COMPOSER, never read from the daily record
    def resolver(requirement, daily_ident, event_idents, decision_cutoff, governed_revision_rule, cutoff_kind, **kw):
        if source_policy is not None: kw = dict(kw, source_policy=source_policy, coverage_members=coverage_members)
        return N.resolve_context_from_store(store, requirement, daily_ident, event_idents, decision_cutoff, governed_revision_rule, cutoff_kind, **kw)
    return resolver
