"""BATCH 104 (Manager direction after 9e1076eb, item 2).
(a) A settled record in the EXACT 3a1391d8 (BATCH 102) layout - rules revision and admission recorded, `due_point` and `outage_reported_at` absent - stays READABLE and its immutable decision REPLAYS unchanged; its synthetic projection still reads;
    authoritative completion HOLDS (`AUTHORITATIVE_COMPLETION_DUE_POINT_NOT_RECORDED_HELD`) because the original due-point evidence is absent: it is never re-derived from a current policy.
(b) The request-id route `SimulatedGateway.resolve` has no admission, fence gate or settlement. It is a bounded LEGACY FIXTURE route: a fresh evaluation through it holds unless the gateway is explicitly scoped; replay of a stored outcome is unchanged;
    the governed route (`resolve_window`, used by Composition.deliver / deliver_ml) is unaffected.
EVERY clock, S, lag and store here is a labelled SYNTHETIC fixture; nothing here clears a gate."""
import json, pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, v038 as V
from tests.trk_stage_a.test_boundaries import _entry, _health, I
from tests.trk_stage_a.test_r56_step1_rev1_five_decisions import W, cc, F, S, LAG, T, CONS, _ow
from ._strict_default import strict_governed_default  # noqa: F401

def _strip_to_v6(w):
    """Rewrite the stored identity record into the EXACT 3a1391d8 layout: the encoded outcome without `due_point` and `outage_reported_at`."""
    k = [k for k in w.raw._d if k.startswith("final-resolution/id/")][0]; d = json.loads(w.raw._d[k][0]); f = d["outcome"]["f"]
    assert "due_point" in f and "outage_reported_at" in f; f.pop("due_point"); f.pop("outage_reported_at"); f.pop("request_semantics", None)
    w.raw._d[k] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[k][1:])
def _decide(c, kind):
    if kind == "outage":
        w, src = _ow(c); w.at(F - 1); cc(w.call); src.down = True; src.attest = True; w.at(T); nd = w.call(); assert nd.reason == G.HEALTH_OUTAGE_REASON; return w, nd
    w = W(c); w.at(F if kind == "late" else F - 1); cc(w.call); nd = w.at(T).call()
    assert (nd.reason == G.LATE_ADMISSION_REASON) == (kind == "late"); return w, nd

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("kind", ["timely", "late", "outage"])
def test_an_exact_batch102_layout_record_replays_and_its_authoritative_completion_holds(c, kind):
    w, nd = _decide(c, kind)
    if kind != "late":      # the control: with the due point recorded, authoritative completion of the same record SUCCEEDS (timely and outage kinds)
        assert w.auth().authoritative is True
    _strip_to_v6(w); g2 = w.restart(); n = g2.final_store.evaluations; old = g2.final_store.outcome_for(w.w)
    assert old.due_point is None and old.outage_reported_at is None and old.reason == nd.reason and old.admission == nd.admission and old.rules_revision == nd.rules_revision and old.fence == nd.fence      # readable; the two new facts are NOT RECORDED, nothing is invented
    assert w.at(T + 900).call(g2) == old and g2.final_store.evaluations == n                    # immutable replay: the same stored decision, no new evaluation, whatever the current clock/policy
    want = "AUTHORITATIVE_COMPLETION_REF_NOT_HELD" if kind == "late" else "AUTHORITATIVE_COMPLETION_DUE_POINT_NOT_RECORDED_HELD"      # a late refusal has no evaluated dependency: it already holds on the retained G1 source-owner hold (no authoritative reference), which is checked before the due point
    with pytest.raises(Refusal) as e: w.auth(g2)
    assert e.value.code == want                                                                  # held, never completed from a re-derived or current T
    assert w.syn(g2).reason_codes == (nd.reason,) and w.syn(g2).authoritative is False            # the synthetic projection of the old record still reads, unchanged
    g3 = w.make(w.raw); g3.set_settlement_authority(G.SettlementPolicy(1, 0)); g3.final_store.recover()      # a reader with a DIFFERENT current policy gets the same held result
    with pytest.raises(Refusal) as e3: w.auth(g3)
    assert e3.value.code == want

# ---------- legacy request-id route ----------
def _legacy_gw(w, scoped):
    g = w.make(w.raw)
    if scoped: g.scope_legacy_fixture("TEST_LEGACY_ROUTE_BATCH104")
    return g
def test_the_request_id_route_holds_a_fresh_evaluation_unless_explicitly_scoped():
    w = W("FW"); g = _legacy_gw(w, False); n = g.final_store.evaluations
    with pytest.raises(Refusal) as e: g.resolve("legacy-rq", _entry(), I, I, 3, 50, _health(), True)
    assert e.value.code == "LEGACY_REQUEST_ID_ROUTE_NOT_SCOPED_HELD" and "legacy-rq" not in g._outcomes and g.final_store.evaluations == n
    gw = G.SimulatedGateway.__new__(G.SimulatedGateway); assert G.SimulatedGateway.legacy_fixture_scope is None      # the shipped class default is the governed behaviour
    gs = _legacy_gw(w, True); out = gs.resolve("legacy-rq", _entry(), I, I, 3, 50, _health(), True); assert out is not None and "legacy-rq" in gs._outcomes      # the explicit, labelled fixture scope still decides
def test_replay_of_a_stored_request_id_outcome_is_unchanged_when_the_scope_is_withdrawn():
    w = W("FW"); gs = _legacy_gw(w, True); out = gs.resolve("legacy-rq", _entry(), I, I, 3, 50, _health(), True)
    gs.legacy_fixture_scope = None; assert gs.resolve("legacy-rq", _entry(), I, I, 3, 50, _health(), True) is out      # an already stored outcome is replayed, never re-evaluated or withheld
    with pytest.raises(Refusal) as e: gs.resolve("another-rq", _entry(), I, I, 3, 50, _health(), True)
    assert e.value.code == "LEGACY_REQUEST_ID_ROUTE_NOT_SCOPED_HELD"
@pytest.mark.parametrize("c", CONS)
def test_a_wired_settlement_does_not_open_the_request_id_route_and_the_governed_route_is_unaffected(c):
    w = W(c); g = _legacy_gw(w, False); g.set_settlement_authority(G.SettlementPolicy(S, LAG))
    with pytest.raises(Refusal) as e: g.resolve("legacy-rq", _entry(), I, I, 3, 50, _health(), True)
    assert e.value.code == "LEGACY_REQUEST_ID_ROUTE_NOT_SCOPED_HELD"                             # the governed gateway has no unscoped way around admission
    g.final_store.recover(); w.at(F - 1); assert cc(w.call, g) == "RESOLUTION_BEFORE_SETTLEMENT"; assert w.at(T).call(g).admission.admitted_at == F - 1      # resolve_window: ordinary behaviour
