"""BATCH 103 (independent finding on 3a1391d8, Manager comment item 2): the first admission is stored WITH its original governed basis: the window fence, S, the certified visibility lag and the rule revision. A restarted or competing Gateway
never substitutes its own configuration: it adopts the stored basis; an admission whose original basis is unavailable (earlier layout, malformed, unknown revision, other fence) is HELD, never decided under the reader's policy. Committed replay never reads configuration.
EVERY clock, S, lag and store here is a labelled SYNTHETIC fixture (no qualified provider, clock or certification); nothing here clears a gate."""
import json, threading, dataclasses, pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D
from tests.trk_stage_a.test_r56_step1_rev1_five_decisions import W, Clock, cc, F, S, LAG, T, CONS
from ._strict_default import strict_governed_default  # noqa: F401

def _adm_key(w): return [k for k in w.raw._d if k.startswith("final-resolution/adm/")][0]
def _other(w, s_, lag, recover=True):
    """A restarted/other Gateway over the SAME durable store with ITS OWN settlement policy (`recover=False` = a competing live writer that never loaded the store)."""
    g = w.make(w.raw); g.set_settlement_authority(G.SettlementPolicy(s_, lag))
    if recover: g.final_store.recover()
    return g

@pytest.mark.parametrize("c", CONS)
def test_a_restart_with_a_smaller_policy_does_not_finalize_a_pending_window_early(c):
    w = W(c); w.at(F - 1); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"                      # admitted at 19 under F=20, S=10, lag=5 (T=30)
    assert w.g.final_store.admission_basis_of(w.w) == (F, S, LAG, G.RULESET_REVISION)
    g2 = _other(w, 0, 0); w.at(F); assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT" and w.stored(g2) is None      # BATCH 102: finalized here under the reader's S=0; now it waits for the ORIGINAL T
    w.at(T - 1); assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT"
    nd = w.at(T).call(g2); assert (nd.admission.settlement_delay, nd.admission.certified_visibility_lag, nd.due_point, nd.rules_revision) == (S, LAG, T, G.RULESET_REVISION)      # decided at the original T, recorded under the original basis

@pytest.mark.parametrize("c", CONS)
def test_a_restart_with_a_larger_policy_does_not_delay_a_window_whose_original_basis_is_due(c):
    w = W(c, S_=0, lag=0); w.at(F - 1); cc(w.call); g2 = _other(w, 50, 5)
    nd = w.at(F).call(g2); assert (nd.admission.settlement_delay, nd.due_point) == (0, F)            # the original S=0 governs: due at F, not F+50

@pytest.mark.parametrize("c", CONS)
def test_the_unchanged_policy_control_behaves_as_before(c):
    w = W(c); w.at(F - 1); cc(w.call); g2 = w.restart(); w.at(T - 1); assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT"
    nd = w.at(T).call(g2); assert (nd.admission.settlement_delay, nd.due_point, nd.admission.admitted_at) == (S, T, F - 1)

@pytest.mark.parametrize("c", CONS)
def test_a_pending_window_is_decided_under_its_stored_basis_whatever_the_readers_certification(c):
    w = W(c); w.at(F - 1); cc(w.call); g2 = _other(w, S, None)                                       # a reader whose own certification is absent
    nd = w.at(T).call(g2); assert (nd.admission.settlement_delay, nd.admission.certified_visibility_lag, nd.due_point) == (S, LAG, T)      # the ORIGINAL certification decided; the reader's gap neither blocks nor changes it
    w2 = W(c); w2.at(F - 1); cc(w2.call); g3 = _other(w2, 3, 1); nd2 = w2.at(T).call(g3); assert nd2.admission.settlement_delay == S      # a different reader policy: still the original basis
    w3 = W(c, lag=None); w3.at(F - 1); g4 = w3.g; assert cc(w3.call) == "SETTLEMENT_BOUND_UNAVAILABLE" and g4.final_store.admission_of(w3.w) == F - 1      # BATCH 104: a FRESH identity with no certification is held, but its receipt is recorded

@pytest.mark.parametrize("c", CONS)
def test_committed_replay_does_not_depend_on_the_readers_configuration(c):
    w = W(c); w.at(F - 1); cc(w.call); nd = w.at(T).call(); n0 = w.g.final_store.evaluations
    for build in (lambda: _other(w, 0, 0), lambda: _other(w, 999, 5), lambda: w.restart()):
        g = build(); assert w.at(T + 5).call(g) == nd
    g_unwired = w.restart(); g_unwired.settlement = None; g_unwired.legacy_fixture_scope = None
    assert w.call(g_unwired) == nd                                                                    # no settlement wired at all: an immutable final decision is still replayed
    assert w.g.final_store.evaluations == n0 and w.restart().final_store.evaluations == 0

@pytest.mark.parametrize("c", CONS)
def test_competing_writers_with_different_policies_adopt_the_first_stored_basis(c):
    w = W(c); w.at(F - 1)
    gA, gB = w.make(w.raw), _other(w, 0, 0, recover=False); out, errs = {}, []
    bar = threading.Barrier(2)
    def run(name, g):
        try: bar.wait(); out[name] = cc(w.call, g)
        except Exception as e: errs.append(e)
    th = [threading.Thread(target=run, args=("A", gA)), threading.Thread(target=run, args=("B", gB))]; [t.start() for t in th]; [t.join() for t in th]
    assert errs == []
    bases = {gA.final_store.admission_basis_of(w.w), gB.final_store.admission_basis_of(w.w)}; assert len(bases) == 1                # both processes hold the SAME stored basis
    (basis,) = bases; assert basis in ((F, S, LAG, G.RULESET_REVISION), (F, 0, 0, G.RULESET_REVISION))
    stored = D.DurableFinalResolutionStore(w.raw, time_port=w.clock); stored.recover(); assert stored.admission_basis_of(w.w) == basis      # and so does a third reader recovering from the durable record
    due = F + basis[1]; w.at(due)
    na, nb = w.call(gA), w.call(gB); assert na == nb and na.admission.settlement_delay == basis[1]                                  # one decision under the winner's basis, for both writers

@pytest.mark.parametrize("c", CONS)
def test_an_admission_recorded_without_its_original_basis_is_held_never_decided_under_the_readers_policy(c):
    w = W(c); w.at(F - 1); cc(w.call); k = _adm_key(w); d = json.loads(w.raw._d[k][0]); d.pop("basis")
    w.raw._d[k] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[k][1:])      # an earlier layout: time but no basis
    g2 = w.restart(); w.at(T + 100); e0 = g2.final_store.evaluations
    assert cc(w.call, g2) == "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD" and w.stored(g2) is None and g2.final_store.outcome_for(w.w) is None      # the original fence/S/lag/revision cannot be established: held, no decision, no re-minted time
    assert g2.final_store.admission_of(w.w) == F - 1

@pytest.mark.parametrize("c", CONS)
def test_a_malformed_or_foreign_stored_basis_is_never_adopted(c):
    w = W(c); w.at(F - 1); cc(w.call); k = _adm_key(w); good = w.raw._d[k]; d = json.loads(good[0])
    def put(basis):
        dd = dict(d); dd["basis"] = basis; w.raw._d[k] = (json.dumps(dd, sort_keys=True, separators=(",", ":")).encode(),) + tuple(good[1:])
    for bad in ([F, S, LAG], [F, -1, LAG, G.RULESET_REVISION], [F, S, LAG, ""], "x", [True, S, LAG, G.RULESET_REVISION]):
        put(bad)
        with pytest.raises(Exception): w.restart()                                                    # recovery refuses (integrity failure), never silently drops the basis
    put([F, S, LAG, "SOME_LATER_RULESET_REVISION"]); g2 = w.restart(); w.at(T + 1)
    assert cc(w.call, g2) == "ADMISSION_BASIS_RULES_REVISION_UNKNOWN_HELD" and w.stored(g2) is None  # a rule revision this code cannot apply
    put([F + 1, S, LAG, G.RULESET_REVISION]); g3 = w.restart()
    assert cc(w.call, g3) == "ADMISSION_BASIS_FENCE_DIFFERS" and w.stored(g3) is None                # admitted for another fence

@pytest.mark.parametrize("c", CONS)
def test_the_in_memory_store_keeps_the_first_basis_too(c):
    clock = Clock(F - 1); st = V.FinalResolutionStore(time_port=clock); i = V.FinalResolutionIdentity("FW", None, "S", "W")
    b1 = (F, S, LAG, G.RULESET_REVISION); b2 = (F, 0, 0, G.RULESET_REVISION)
    assert st.admit(i, b1)[0] == F - 1 and st.admission_basis_of(i) == b1; clock.t = F + 4; assert st.admit(i, b2)[0] == F - 1 and st.admission_basis_of(i) == b1      # first writer wins, basis included
    with pytest.raises(Refusal): st.admit(V.FinalResolutionIdentity("FW", None, "S", "W2"), (F, S, LAG))      # not a basis
