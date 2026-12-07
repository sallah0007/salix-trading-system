"""Step 1 (BATCH 100; Manager review of c4492eed): (1) Contract V0.38 NON_DELIVERY_RESOLUTION 'BOUND_HEALTH_RESOLUTION_REF and BOUND_HEALTH_RESOLVED_AT where Health resolution is part of the failure decision' is the CONDITIONAL rule
(Health-informed failures carry BOTH, together, from the Gateway's own Health reading; failures Health did not inform carry NEITHER). It is distinct from the ORDINARY H1 rule (both REQUIRED on every authority-bearing ordinary delivery, no exemption).
(2) A provider exception is a TECHNICAL hold (`*_PORT_RAISED_HELD`), never a Health status, a package or a stored outcome.
EVERY Health snapshot, Health source, registry entry, clock, store and source here is a SYNTHETIC FIXTURE: none is a qualified provider/clock, an admitted instance or a gate; passing opens no gate."""
import dataclasses, pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, v038 as V
from stage_a.core.tracker_core import CoreHealthSnapshot
from stage_a.storage.object_store import InMemoryObjectStore
from tests.trk_stage_a.test_boundaries import _entry, _health, I, R
from tests.trk_stage_a.test_r56_step1_governed_completion_refs_and_policy_retention import held, fresh, reg_ok, code, IDF
from tests.trk_stage_a.test_r56_step1_adopted_policy_and_creation_time import Tick
from tests.trk_stage_a.test_r11_both import lane
from tests.trk_stage_a import test_r55_gateway_context_delivery as GD

class Src:
    """FIXTURE Health source: journal-confirmation and current-at-use answers are set per test; counts calls."""
    def __init__(s, confirm=True, current=True): s.confirm, s.current, s.n = confirm, current, 0
    def confirm_snapshot(s, h): s.n += 1; return s._ans(s.confirm)
    def snapshot_current_at_use(s, h, f): s.n += 1; return s._ans(s.current)
    @staticmethod
    def _ans(a):
        if isinstance(a, BaseException): raise a
        return a
def core(ok=False, at=4, ref="hl"):
    e = _entry(); return CoreHealthSnapshot(R(ref), at, ok, binding=G.HealthBinding(e.feature_id, e.feature_version, I, I))

# ---------------- the CONDITIONAL non-delivery rule: Health-informed failure carries both fields from the Gateway's own reading ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_health_informed_failure_stores_the_snapshots_ref_and_time_and_they_survive_restart_and_completion(consumer):
    snap = core(ok=False, at=4, ref="hl"); raw = InMemoryObjectStore(); tick = Tick()
    g, raw, w, nd = held(consumer, reg_ok(), tick, raw=raw, hs=(snap, Src()))
    assert nd.reason == "HEALTH_UNACCEPTABLE" and (nd.bound_health_resolution_ref, nd.bound_health_resolved_at) == (R("hl"), 4)      # from the snapshot the Gateway evaluated, not from any caller completion value
    g2 = fresh(raw, reg_ok(), Tick(9000)); g2.final_store.recover(); back = g2.final_store.outcome_for(w)
    assert (back.bound_health_resolution_ref, back.bound_health_resolved_at) == (R("hl"), 4) and g2.final_store.evaluations == 0            # durable, replay without re-evaluation
    syn = g.complete_non_delivery(nd.request_id, consumer, causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t")
    assert (syn.bound_health_resolution_ref, syn.bound_health_resolved_at, syn.authoritative) == (R("hl"), 4, False)                          # synthetic projection carries the held pair
    auth = g.complete_non_delivery_authoritative(nd.request_id, consumer)                                                                    # journal-confirmed Health + registry readback
    assert (auth.bound_health_resolution_ref, auth.bound_health_resolved_at, auth.authoritative) == (R("hl"), 4, True)

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_a_caller_cannot_supply_or_replace_the_health_pair_at_completion(consumer):
    g, raw, w, nd = held(consumer, reg_ok(), Tick(), hs=(core(), Src()))
    for kw in ({"bound_health_resolution_ref": R("x")}, {"bound_health_resolved_at": 1}):
        for f in (g.complete_non_delivery, g.complete_non_delivery_authoritative):
            with pytest.raises(TypeError): f(nd.request_id, consumer, **kw)                       # not a completion input at all (technical misuse, not a Health fact); stored decision untouched
    assert g.final_store.outcome_for(w).bound_health_resolved_at == 4

def test_authoritative_completion_is_refused_when_the_pair_cannot_be_shown_to_come_from_confirmed_health_evidence():
    g, raw, w, nd = held("FW", reg_ok(), Tick(), ok=False)                                         # FIXTURE: the shape-only harness reading (a plain snapshot proves nothing about any subject)
    assert nd.reason == "HEALTH_UNACCEPTABLE" and nd.bound_health_resolved_at == 4
    assert code(g.complete_non_delivery_authoritative, nd.request_id, "FW") == "AUTHORITATIVE_COMPLETION_HEALTH_EVIDENCE_NOT_SOURCE_CONFIRMED"
    assert g.complete_non_delivery(nd.request_id, "FW", causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t").authoritative is False and g.final_store.outcome_for(w) == nd         # stored decision unchanged; the synthetic projection stays available

def test_the_pair_is_required_together_for_a_health_informed_reason_and_never_half_present():
    from tests.trk_stage_a.test_boundaries import _gw
    from tests.trk_stage_a.test_v038_conformance import IDN, KEY, WM
    n = _gw(avail=4).resolve("a", _entry(), I, I, 3, 10, _health(ok=False, at=4)); assert n.reason == "HEALTH_UNACCEPTABLE"
    assert V.to_v038(n, IDN, KEY, WM, "FW", "c", "p", "t", 11).bound_health_resolved_at == 4
    for strip, want in (({"bound_health_resolution_ref": None}, "NON_DELIVERY_HEALTH_EVIDENCE_REQUIRED"), ({"bound_health_resolved_at": None}, "NON_DELIVERY_HEALTH_EVIDENCE_REQUIRED"), ({"bound_health_resolution_ref": None, "bound_health_resolved_at": None}, "NON_DELIVERY_HEALTH_EVIDENCE_REQUIRED")):
        assert code(V.to_v038, dataclasses.replace(n, **strip), IDN, KEY, WM, "FW", "c", "p", "t", 11) == want        # a record that lost either field never completes as a Health-informed decision (older/compact layout included)

# ---------------- no-Health case and Health-unavailable reasons ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_a_failure_health_did_not_inform_carries_neither_field_and_still_completes_authoritatively(consumer):
    g, raw, w, nd = held(consumer, reg_ok(), Tick())                                               # default fixture failure: vintage mismatch, decided BEFORE Health
    assert nd.reason == "DATA_VINTAGE_MODE_MISMATCH" and nd.bound_health_resolution_ref is None and nd.bound_health_resolved_at is None
    a = g.complete_non_delivery_authoritative(nd.request_id, consumer)
    assert a.authoritative is True and a.bound_health_resolution_ref is None and a.bound_health_resolved_at is None         # no Health pair is invented for a failure Health did not decide
    pre = fresh(InMemoryObjectStore(), reg_ok(), Tick()).resolve_window("w", IDF, _entry(fid=b"\x09" * 16), I, I, 3, 10, _health()); assert pre.bound_health_resolution_ref is None

@pytest.mark.parametrize("hs,reason", [("not-a-snapshot", "HEALTH_SNAPSHOT_MALFORMED")])
def test_when_no_usable_health_reading_exists_no_pair_is_invented(hs, reason):
    nd = fresh(InMemoryObjectStore(), reg_ok(), Tick()).resolve_window("w", IDF, _entry(), I, I, 3, 10, hs)
    assert nd.reason == reason and nd.bound_health_resolution_ref is None and nd.bound_health_resolved_at is None
    g = fresh(InMemoryObjectStore(), reg_ok(), Tick()); g.allow_shape_only_health = False
    nd = g.resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=False)); assert nd.reason == "HEALTH_SNAPSHOT_SHAPE_ONLY_NOT_ACCEPTED" and nd.bound_health_resolved_at is None
    g = fresh(InMemoryObjectStore(), reg_ok(), Tick()); g.allow_shape_only_health = False; g.health_source = Src(confirm=False)
    nd = g.resolve_window("w2", IDF, _entry(), I, I, 3, 10, core()); assert nd.reason == "HEALTH_SNAPSHOT_NOT_CONFIRMED" and nd.bound_health_resolution_ref is None

# ---------------- ORDINARY H1 rule is different: both REQUIRED, no exemption ----------------
def test_the_ordinary_h1_rule_requires_both_fields_while_a_non_delivery_requires_them_only_when_health_informed():
    ok = lane("FW", **GD.CTX); V.check_h1(ok)
    for f in ("BOUND_HEALTH_RESOLUTION_REF", "BOUND_HEALTH_RESOLVED_AT"):
        bad = dict(ok); bad.pop(f)
        with pytest.raises(Refusal): V.check_h1(bad)                                               # ordinary delivery: unconditional
    b = fresh(InMemoryObjectStore(), reg_ok(), Tick()).resolve_window("w", IDF, _entry(), I, I, 3, 10, _health(ok=True))
    assert type(b) is G.Binding and b.entry.bound_health_resolution_ref == R("hl") and b.entry.bound_health_resolved_at == 4        # a delivered binding always carries the pair

# ---------------- provider outage: technical hold, zero effects, no guessed Health status ----------------
@pytest.mark.parametrize("where", ["confirm", "current"])
def test_a_health_provider_exception_is_a_technical_hold_with_no_stored_outcome_and_a_retry_decides_normally(where):
    raw = InMemoryObjectStore(); g = fresh(raw, reg_ok(), Tick()); g.allow_shape_only_health = False
    boom = Src(confirm=RuntimeError("provider down") if where == "confirm" else True, current=RuntimeError("provider down") if where == "current" else True); g.health_source = boom
    before = dict(raw._d); snap = core(ok=(where == "current"))
    assert code(g.resolve_window, "w1", IDF, _entry(), I, I, 3, 10, snap) == "HEALTH_SOURCE_PORT_RAISED_HELD"
    new = {k for k in raw._d if k not in before or raw._d[k] != before[k]}
    assert g.final_store.outcome_for(IDF) is None and all(k.startswith("final-resolution/pin/") for k in new) and not any("/id/" in k or "outcome" in k for k in raw._d)      # no Health status, no non-delivery outcome, no identity commit: the window stays undecided (the only write is the pre-existing pin of the window's own fixed inputs, written before any evaluation)
    g.health_source = Src(); out = g.resolve_window("w1", IDF, _entry(), I, I, 3, 10, snap)            # source back: the same request now decides on real evidence
    assert out.reason == "HEALTH_UNACCEPTABLE" if where == "confirm" else type(out) is G.Binding

def test_a_refusal_the_health_source_raises_itself_passes_through_unchanged():
    g = fresh(InMemoryObjectStore(), reg_ok(), Tick()); g.allow_shape_only_health = False; g.health_source = Src(confirm=Refusal("x", code="SOURCE_OWN_REFUSAL"))
    assert code(g.resolve_window, "w1", IDF, _entry(), I, I, 3, 10, core()) == "SOURCE_OWN_REFUSAL"

# ---------------- BATCH 101: authoritative completion rests on what the ORIGINAL decision verified, before and after recovery ----------------
import json, pathlib
from stage_a.gateway import durable_final_store as D
from tests.trk_stage_a.test_r56_step1_governed_completion_refs_and_policy_retention import GD
FIX = json.loads((pathlib.Path(__file__).parent / "fixtures" / "r56_batch100_writer.json").read_text())
SYN = dict(causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t")
def reread(raw, tick=None):
    """The ACTUAL fresh Gateway: new process, empty memory, the durable store recovered; its reading configuration is the harness default (shape-only ACCEPTED), i.e. deliberately NOT what the writer used."""
    g = fresh(raw, reg_ok(), tick or Tick(9000)); g.final_store.recover(); return g
def decide(consumer, kind, reason="HEALTH_UNACCEPTABLE"):
    """(gateway, raw, identity, stored outcome) for a decision whose Health reading is journal-confirmed ('confirmed') or a plain shape-only snapshot ('shape'), for one of the three Health-informed reasons."""
    if kind == "confirmed":
        snap = {"HEALTH_UNACCEPTABLE": core(ok=False), "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE": core(ok=True, at=4), "HEALTH_NOT_RESOLVED_BEFORE_FENCE": core(ok=True, at=20)}[reason]
        src = Src(current=(reason != "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE"))
        return held(consumer, reg_ok(), Tick(), hs=(snap, src))
    snap = {"HEALTH_UNACCEPTABLE": G.HealthSnapshot(R("hl"), 4, False), "HEALTH_NOT_RESOLVED_BEFORE_FENCE": G.HealthSnapshot(R("hl"), 20, True)}[reason]
    return held(consumer, reg_ok(), Tick(), hs=(snap, None))

@pytest.mark.parametrize("consumer", ["FW", "ML"])
@pytest.mark.parametrize("reason", ["HEALTH_UNACCEPTABLE", "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE", "HEALTH_NOT_RESOLVED_BEFORE_FENCE"])
def test_confirmed_health_decision_completes_authoritatively_on_the_fresh_gateway_whatever_it_is_configured_to_accept(consumer, reason):
    g, raw, w, nd = decide(consumer, "confirmed", reason); assert nd.reason == reason and nd.health_evidence_class == "SOURCE_CONFIRMED"
    before = dict(raw._d); g2 = reread(raw); assert g2.allow_shape_only_health is True            # the reader would accept shape-only; that must not matter in either direction
    back = g2.final_store.outcome_for(w); assert back == nd and back.health_evidence_class == "SOURCE_CONFIRMED" and g2.final_store.evaluations == 0
    a = g2.complete_non_delivery_authoritative(nd.request_id, consumer)
    assert a.authoritative and (a.bound_health_resolution_ref, a.bound_health_resolved_at) == (nd.bound_health_resolution_ref, nd.bound_health_resolved_at) and raw._d == before and g2.final_store.evaluations == 0
    assert g.complete_non_delivery_authoritative(nd.request_id, consumer).authoritative                   # and on the original Gateway (before recovery)

@pytest.mark.parametrize("consumer", ["FW", "ML"])
@pytest.mark.parametrize("reason", ["HEALTH_UNACCEPTABLE", "HEALTH_NOT_RESOLVED_BEFORE_FENCE"])
def test_a_shape_only_health_decision_is_never_authoritative_on_any_reader_before_or_after_recovery(consumer, reason):
    g, raw, w, nd = decide(consumer, "shape", reason); assert nd.reason == reason and nd.health_evidence_class == "SHAPE_ONLY"
    before = dict(raw._d); g2 = reread(raw)
    for reader in (g, g2):
        for strict in (False, True):
            reader.allow_shape_only_health = not strict                                              # a stricter OR a looser reader changes nothing: the writer's verification decides
            assert code(reader.complete_non_delivery_authoritative, nd.request_id, consumer) == "AUTHORITATIVE_COMPLETION_HEALTH_EVIDENCE_NOT_SOURCE_CONFIRMED"
    syn = g2.complete_non_delivery(nd.request_id, consumer, **SYN)
    assert syn.authoritative is False and (syn.bound_health_resolution_ref, syn.bound_health_resolved_at) == (nd.bound_health_resolution_ref, nd.bound_health_resolved_at)      # synthetic readback stays available
    assert raw._d == before and g2.final_store.outcome_for(w) == nd and g2.final_store.evaluations == 0

@pytest.mark.parametrize("consumer", ["FW", "ML"])
@pytest.mark.parametrize("kind", ["confirmed", "shape_only"])
def test_genuine_earlier_writer_health_decisions_stay_retrievable_unchanged_and_are_held_for_authority(consumer, kind):
    d = FIX[consumer + "/" + kind]; raw = InMemoryObjectStore()
    for k, (hx, ver) in d["raw"].items(): raw._d[k] = (bytes.fromhex(hx), ver)
    assert all("health_evidence_class" not in bytes.fromhex(v[0]).decode() for v in d["raw"].values())      # REAL bytes of the previous writer: no class recorded
    before = dict(raw._d); g2 = reread(raw)
    assert code(g2.complete_non_delivery_authoritative, d["request_id"], consumer) == "AUTHORITATIVE_COMPLETION_HEALTH_EVIDENCE_NOT_SOURCE_CONFIRMED"      # ambiguous history: certification held, even for the confirmed one (unprovable)
    syn = g2.complete_non_delivery(d["request_id"], consumer, **SYN)
    assert syn.reason_codes == ("HEALTH_UNACCEPTABLE",) and syn.bound_health_resolved_at == 4 and syn.authoritative is False        # still readable
    assert raw._d == before and g2.final_store.evaluations == 0                                                   # bytes unchanged, nothing re-evaluated

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_a_failure_health_did_not_decide_is_unaffected_before_and_after_recovery_including_earlier_writer_bytes(consumer):
    g, raw, w, nd = held(consumer, reg_ok(), Tick()); assert nd.health_evidence_class is None and nd.bound_health_resolution_ref is None
    assert reread(raw).complete_non_delivery_authoritative(nd.request_id, consumer).authoritative
    d = FIX[consumer + "/not_health"]; raw2 = InMemoryObjectStore()
    for k, (hx, ver) in d["raw"].items(): raw2._d[k] = (bytes.fromhex(hx), ver)
    a = reread(raw2).complete_non_delivery_authoritative(d["request_id"], consumer); assert a.authoritative and a.bound_health_resolution_ref is None

def test_the_health_evidence_class_is_only_recorded_with_a_pair_and_has_no_other_values():
    g, raw, w, nd = held("FW", reg_ok(), Tick(), ok=True); assert type(nd) is not G.NonDeliveryResolution or nd.health_evidence_class is None
    for kind in ("confirmed", "shape"):
        n = decide("FW", kind)[3]; assert n.bound_health_resolution_ref is not None and n.health_evidence_class in ("SOURCE_CONFIRMED", "SHAPE_ONLY")
