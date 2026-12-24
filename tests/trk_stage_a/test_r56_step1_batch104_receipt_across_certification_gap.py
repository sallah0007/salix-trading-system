"""BATCH 104 (Manager direction after 9e1076eb, item 1): the RETRY time does not establish when the original request arrived.
A first attempt whose certification is missing still has its RECEIPT recorded durably (first writer wins). Authoritative settlement is HELD until the original policy and certification are established from the owning source
(the supplied `historical_policy` port, asked for the RECORDED receipt time); the newly supplied current policy is never assumed to have been in force, and an earlier known receipt is never converted to REQUEST_AFTER_CUTOFF
because certification returned after F. A first attempt whose clock could not be read is remembered durably: a later reading at/after F is then not proof of lateness (held), while a reading before F is still timely.
A genuinely new request after F keeps the existing cutoff rule (ordinary late control). Also: a non-iterable stored basis is a controlled IntegrityFailure on recovery.
EVERY clock, S, lag, historical-policy port and store is a labelled SYNTHETIC fixture; nothing here clears a gate."""
import json, threading, pytest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D
from tests.trk_stage_a.test_r56_step1_rev1_five_decisions import W, Clock, Flaky, cc, F, S, LAG, T, CONS
from ._strict_default import strict_governed_default  # noqa: F401

REV = G.RULESET_REVISION
def _gw(w, s_=S, lag=LAG, hist=None, recover=True):
    """A restarted/other Gateway over the SAME durable store with ITS OWN current policy and (optionally) an owning-source historical-policy port."""
    g = w.make(w.raw); g.set_settlement_authority(G.SettlementPolicy(s_, lag, hist))
    if recover: g.final_store.recover()
    return g
class Hist:
    """FIXTURE owning-source port: answers with a fixed value (or raises) and records what it was asked."""
    def __init__(s, ans=(S, LAG, REV), exc=None): s.ans, s.exc, s.asked = ans, exc, []
    def __call__(s, t):
        s.asked.append(t)
        if s.exc is not None: raise s.exc
        return s.ans
class BadClock:
    """FIXTURE governed-time port that can be made unreadable."""
    def __init__(s, t=0): s.t, s.down = t, False
    def mint(s):
        if s.down: raise OSError("clock unavailable")
        return s.t
def _gap(c, **k):
    """A window whose FIRST attempt (at F-1) met a missing certification: held, receipt recorded, no basis."""
    w = W(c, lag=None, **k); w.at(F - 1); assert cc(w.call) == "SETTLEMENT_BOUND_UNAVAILABLE"
    fs = w.g.final_store; assert fs.admission_of(w.w) == F - 1 and fs.admission_basis_of(w.w) is None and w.stored() is None
    return w

@pytest.mark.parametrize("c", CONS)
def test_a_receipt_before_F_survives_a_certification_gap_and_is_not_made_late_by_restoration_after_F(c):
    w = _gap(c); g2 = _gw(w); w.at(F + 7)                                                    # certification restored AFTER F; no owning-source history available
    assert cc(w.call, g2) == "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD" and w.stored(g2) is None      # held: neither decided, nor late, nor backdated
    assert g2.final_store.admission_of(w.w) == F - 1 and g2.final_store.admission_basis_of(w.w) is None      # the known receipt stays; the current policy was NOT adopted as the original basis
    w.at(T + 500); assert cc(w.call, g2) == "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD" and w.stored(g2) is None      # time passing changes nothing

@pytest.mark.parametrize("c", CONS)
def test_the_owning_source_establishes_the_original_basis_and_the_window_is_decided_as_timely(c):
    w = _gap(c); h = Hist((S, LAG, REV)); g2 = _gw(w, 3, 1, h); w.at(F + 7)                  # the CURRENT policy (3, 1) differs from the one in force at the receipt (S, LAG)
    assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT" and h.asked == [F - 1]            # asked for the RECORDED receipt time, not the retry time, the fence or a caller value
    assert g2.final_store.admission_basis_of(w.w) == (F, S, LAG, REV)
    nd = w.at(T).call(g2); assert nd.reason != "ADMITTED_AT_OR_AFTER_FENCE" and (nd.admission.admitted_at, nd.admission.settlement_delay, nd.admission.certified_visibility_lag, nd.due_point) == (F - 1, S, LAG, T)      # decided as TIMELY at the ORIGINAL T
    assert nd.reason == "DATA_VINTAGE_MODE_MISMATCH"                                         # the ordinary evaluation (fixture vintage mismatch), not the cutoff refusal

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("ans,exc,expect", [
    (None, None, "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD"), (None, RuntimeError("down"), "ADMISSION_HISTORICAL_POLICY_PORT_RAISED_HELD"),
    ([S, LAG, REV], None, "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"), ((S, LAG), None, "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"),
    ((3, 5, REV), None, "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"), ((-1, 0, REV), None, "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"), ((S, LAG, ""), None, "ADMISSION_HISTORICAL_POLICY_MALFORMED_HELD"),
    ((S, LAG, "SOME_OTHER_REVISION"), None, "ADMISSION_BASIS_RULES_REVISION_UNKNOWN_HELD")])
def test_a_missing_raising_malformed_or_unknown_revision_historical_answer_holds(c, ans, exc, expect):
    w = _gap(c); g2 = _gw(w, hist=Hist(ans, exc)); w.at(F + 7)
    assert cc(w.call, g2) == expect and w.stored(g2) is None and g2.final_store.admission_of(w.w) == F - 1      # held; the receipt is untouched; the current policy is not used
    w.at(T + 5); assert cc(w.call, g2) == expect and w.stored(g2) is None

@pytest.mark.parametrize("c", CONS)
def test_the_established_basis_is_durable_first_writer_wins_and_survives_restart_and_a_changed_policy(c):
    w = _gap(c); g2 = _gw(w, 3, 1, Hist((S, LAG, REV))); w.at(F + 1); assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT"
    g3 = _gw(w, 99, 50, Hist((1, 0, REV))); w.at(F + 2)                                      # a restarted reader with other policy AND other history: adopts the stored original basis
    assert cc(w.call, g3) == "RESOLUTION_BEFORE_SETTLEMENT" and g3.final_store.admission_basis_of(w.w) == (F, S, LAG, REV)
    g4 = _gw(w, S, LAG, None); nd = w.at(T).call(g4); assert (nd.admission.admitted_at, nd.due_point) == (F - 1, T)      # even a reader with NO history port decides under the stored basis
    assert w.at(T + 9).call(_gw(w, 1, 0, None)) == nd                                         # committed replay, independent of reader configuration

@pytest.mark.parametrize("c", CONS)
def test_competing_retries_during_the_gap_share_one_receipt_and_one_established_basis(c):
    w = _gap(c); hs = [Hist((S, LAG, REV)), Hist((2, 0, REV)), Hist((S, LAG, REV))]
    gs = [_gw(w, 3, 1, h, recover=False) for h in hs]; w.at(F + 3); out = [None] * 6
    for g in gs: g.final_store.recover()
    def run(i): out[i] = cc(w.call, gs[i % 3])
    ts = [threading.Thread(target=run, args=(i,)) for i in range(6)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert set(out) <= {"RESOLUTION_BEFORE_SETTLEMENT"} and all(g.final_store.admission_of(w.w) == F - 1 for g in gs)
    bases = {g.final_store.admission_basis_of(w.w) for g in gs}; assert len(bases) == 1 and bases <= {(F, S, LAG, REV), (F, 2, 0, REV)}      # whichever answer was durably first, everyone adopts it
    n = _gw(w, 3, 1, None); assert n.final_store.admission_basis_of(w.w) in bases and n.final_store.admission_of(w.w) == F - 1

@pytest.mark.parametrize("c", CONS)
def test_an_admission_recorded_by_an_earlier_layout_without_a_basis_is_established_the_same_way(c):
    w = W(c); w.at(F - 1); cc(w.call); k = [k for k in w.raw._d if k.startswith("final-resolution/adm/")][0]; d = json.loads(w.raw._d[k][0]); d.pop("basis")
    w.raw._d[k] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[k][1:])
    g2 = _gw(w, 50, 40); w.at(T + 1); assert cc(w.call, g2) == "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD"      # a valid current policy is NOT assumed for it
    g3 = _gw(w, 50, 40, Hist((S, LAG, REV))); nd = w.call(g3); assert (nd.admission.admitted_at, nd.admission.settlement_delay) == (F - 1, S)

# ---------- unknown clock at the first attempt ----------
@pytest.mark.parametrize("c", CONS)
def test_a_first_attempt_with_an_unreadable_clock_makes_a_later_reading_at_or_after_F_unprovable_not_late(c):
    ck = BadClock(F - 1); w = W(c, clock=ck); ck.down = True
    assert cc(w.call) == "ADMISSION_CLOCK_UNAVAILABLE" and w.g.final_store.admission_of(w.w) is None and w.g.final_store.was_unreceipted(w.w)
    ck.down = False; ck.t = F + 4                                                            # the clock returns AFTER F: the arrival time of the first attempt is unknown
    assert cc(w.call) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD" and w.stored() is None      # NOT REQUEST_AFTER_CUTOFF: uncertainty kept explicit
    g2 = w.restart(); assert g2.final_store.was_unreceipted(w.w) and cc(w.call, g2) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD"      # durable across restart
    ck.t = T + 50; assert cc(w.call, g2) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD" and w.stored(g2) is None

@pytest.mark.parametrize("c", CONS)
def test_after_an_unreadable_clock_a_reading_before_F_is_still_timely(c):
    ck = BadClock(F - 5); w = W(c, clock=ck); ck.down = True; assert cc(w.call) == "ADMISSION_CLOCK_UNAVAILABLE"
    ck.down = False; ck.t = F - 1; assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT" and w.g.final_store.admission_of(w.w) == F - 1      # a receipt before F proves the arrival was before F whatever happened earlier
    nd = w.at(T).call(); assert nd.reason != "ADMITTED_AT_OR_AFTER_FENCE" and nd.admission.admitted_at == F - 1

@pytest.mark.parametrize("c", CONS)
def test_an_attempt_whose_trace_cannot_be_written_stops_before_any_clock_reading_and_holds_the_identity(c):
    raw = Flaky("/unk/", "drop"); ck = BadClock(F - 1); w = W(c, raw=raw, clock=ck); reads = []; orig = w.g.final_store._read_time
    w.g.final_store._read_time = lambda: (reads.append(1), orig())[1]
    assert cc(w.call) == "ADMISSION_ATTEMPT_TRACE_NOT_WRITTEN_HELD" and reads == []          # NO governed reading is taken without a trace
    assert cc(w.call) == "FINAL_RESOLUTION_RECOVERY_REQUIRED" and reads == [] and w.g.final_store.admission_of(w.w) is None

# ---------- ordinary late control ----------
@pytest.mark.parametrize("c", CONS)
def test_a_genuinely_new_request_at_or_after_F_with_no_history_is_the_ordinary_single_late_refusal(c):
    w = W(c); w.at(F); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"                  # first admission AT F is late (equality included) but nothing is final before T
    nd = w.at(T).call(); assert nd.reason == "ADMITTED_AT_OR_AFTER_FENCE" and nd.admission.admitted_at == F
    w2 = W(c); w2.at(T + 40); nd2 = w2.call(); assert nd2.reason == "ADMITTED_AT_OR_AFTER_FENCE" and nd2.admission.admitted_at == T + 40      # a brand-new request long after: late, settled at once
    assert w2.at(T + 90).call() == nd2                                                       # replay returns the one stored refusal

# ---------- recovery integrity (item 2) ----------
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("bad", [7, "abc", None.__class__.__name__, {"a": 1}, [1, 2], [F, S, LAG, 5], [F, -1, LAG, REV]])
def test_a_malformed_or_non_iterable_stored_basis_is_a_controlled_integrity_failure_on_recovery(c, bad):
    w = W(c); w.at(F - 1); cc(w.call); k = [k for k in w.raw._d if k.startswith("final-resolution/adm/")][0]; d = json.loads(w.raw._d[k][0]); d["basis"] = bad
    w.raw._d[k] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[k][1:])
    g2 = w.make(w.raw)
    with pytest.raises(IntegrityFailure): g2.final_store.recover()                            # never a raw TypeError/ValueError, never silently dropped

@pytest.mark.parametrize("c", CONS)
def test_a_malformed_separate_basis_record_is_a_controlled_integrity_failure_on_recovery(c):
    w = _gap(c); g2 = _gw(w, 3, 1, Hist((S, LAG, REV))); w.at(F + 1); cc(w.call, g2)
    k = [k for k in w.raw._d if k.startswith("final-resolution/admbasis/")][0]; d = json.loads(w.raw._d[k][0]); d["basis"] = 12
    w.raw._d[k] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[k][1:])
    with pytest.raises(IntegrityFailure): w.make(w.raw).final_store.recover()

# ---------- the in-memory store keeps the same rules ----------
def _mem(ck):
    return V.FinalResolutionStore(ck), V.FinalResolutionIdentity("FW", "b-FW", "XAUUSD", "W1")
def test_the_in_memory_store_records_a_receipt_without_a_basis_and_completes_it_first_writer_wins():
    ck = BadClock(F - 1); fs, ident = _mem(ck)
    with pytest.raises(Refusal): fs.complete_basis(ident, (F, S, LAG, REV))                   # nothing admitted: nothing to complete
    assert fs.admit(ident, None) == (F - 1, F - 1) and fs.admission_basis_of(ident) is None
    ck.t = F + 9; assert fs.admit(ident, (F, 3, 1, REV)) == (F - 1, F + 9) and fs.admission_basis_of(ident) is None      # a later offer never becomes the original basis
    assert fs.complete_basis(ident, (F, S, LAG, REV)) == (F, S, LAG, REV)
    assert fs.complete_basis(ident, (F, 1, 0, REV)) == (F, S, LAG, REV) and fs.admission_basis_of(ident) == (F, S, LAG, REV)      # first writer wins
    with pytest.raises(Refusal): fs.complete_basis(ident, (F, "x", 0, REV))
def test_the_in_memory_store_remembers_an_attempt_whose_clock_was_unreadable_only_until_the_first_receipt():
    ck = BadClock(F - 1); ck.down = True; fs, ident = _mem(ck)
    with pytest.raises(Refusal): fs.admit(ident, None)
    assert fs.was_unreceipted(ident); ck.down = False; assert fs.admit(ident, None)[0] == F - 1 and fs.was_unreceipted(ident)
    ck2 = BadClock(F - 1); fs2, i2 = _mem(ck2); fs2.admit(i2, None); ck2.down = True
    with pytest.raises(Refusal): fs2.admit(i2, None)                                          # a later unreadable clock after a receipt exists leaves no marker
    assert not fs2.was_unreceipted(i2)

# ---------- review of 69d381c2: fence binding, cross-process marker, lost marker ----------
def _call_nofence_route(w, g, fence):
    """The non-H1 governed route (as Composition uses it): the caller supplies the fence."""
    from tests.trk_stage_a.test_boundaries import _entry, I
    return g.resolve_window(w.rid, w.w, _entry(), I, I, 3, fence, w.health, data_vintage_mode="REVISED")
@pytest.mark.parametrize("c", CONS)
def test_a_receipt_recorded_in_a_gap_is_bound_to_its_fence_a_retry_cannot_reframe_a_late_request_as_timely(c):
    w = W(c, lag=None); w.at(F + 3)
    with pytest.raises(Refusal): _call_nofence_route(w, w.g, F)                              # first attempt AT/AFTER F with no certification: receipt F+3 recorded for fence F
    assert w.g.final_store.admission_of(w.w) == F + 3 and w.g.final_store.admission_fence_of(w.w) == F and w.g.final_store.admission_basis_of(w.w) is None
    g2 = _gw(w, 3, 1, Hist((S, LAG, REV))); w.at(F + 4)
    with pytest.raises(Refusal) as e: _call_nofence_route(w, g2, F + 100)                     # the retry names ANOTHER fence
    assert e.value.code == "ADMISSION_BASIS_FENCE_DIFFERS" and w.stored(g2) is None
    with pytest.raises(Refusal) as e2: _call_nofence_route(w, g2, F)
    assert e2.value.code == "RESOLUTION_BEFORE_SETTLEMENT"; w.at(T + 1); nd = _call_nofence_route(w, g2, F)
    assert nd.reason == G.LATE_ADMISSION_REASON and nd.admission.admitted_at == F + 3          # still the late refusal under its own fence

@pytest.mark.parametrize("c", CONS)
def test_a_receipt_with_neither_basis_nor_recorded_fence_is_held_never_tied_to_a_callers_fence(c):
    w = W(c); w.at(F - 1); cc(w.call); k = [k for k in w.raw._d if k.startswith("final-resolution/adm/")][0]; d = json.loads(w.raw._d[k][0]); d.pop("basis"); d.pop("fence")
    w.raw._d[k] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[k][1:])      # the exact BATCH 102/103 layout: time only
    g2 = _gw(w, 3, 1, Hist((S, LAG, REV))); w.at(T + 1)
    assert cc(w.call, g2) == "ADMISSION_ORIGINAL_BASIS_NOT_ESTABLISHED_HELD" and w.stored(g2) is None      # even with a historical answer: the window of that receipt is unknown

@pytest.mark.parametrize("c", CONS)
def test_the_unreceipted_marker_is_read_from_the_store_at_decision_time_by_another_unrecovered_process(c):
    ck = BadClock(F - 1); w = W(c, clock=ck); ck.down = True; assert cc(w.call) == "ADMISSION_CLOCK_UNAVAILABLE"      # process A leaves a durable marker
    ck.down = False; ck.t = T + 1; gB = _gw(w, recover=False)                                 # process B over the same store, never recovered
    assert cc(w.call, gB) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD" and w.stored(gB) is None   # NOT the late refusal
@pytest.mark.parametrize("c", CONS)
def test_a_marker_written_after_another_process_recovered_is_still_seen(c):
    ck = BadClock(F - 1); w = W(c, clock=ck); gB = _gw(w); ck.down = True; assert cc(w.call) == "ADMISSION_CLOCK_UNAVAILABLE"      # B recovered BEFORE A wrote the marker
    ck.down = False; ck.t = T + 1; assert cc(w.call, gB) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD"
@pytest.mark.parametrize("c", CONS)
def test_an_unreadable_store_for_the_marker_is_a_hold_not_no_marker(c):
    raw = Flaky("/unk/", "drop", blind=True); ck = BadClock(F - 1); w = W(c, raw=raw, clock=ck); ck.t = T + 1
    assert cc(w.call) == "FINAL_RESOLUTION_RECOVERY_REQUIRED" and w.stored() is None

@pytest.mark.parametrize("c", CONS)
def test_a_trace_that_could_not_be_written_survives_recovery_in_the_same_process(c):
    raw = Flaky("/unk/", "drop"); ck = BadClock(F - 1); w = W(c, raw=raw, clock=ck)
    assert cc(w.call) == "ADMISSION_ATTEMPT_TRACE_NOT_WRITTEN_HELD"; raw.armed = False; ck.t = T + 1; w.g.final_store.recover()      # the store is back and the hold is released ...
    assert cc(w.call) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD" and w.stored() is None        # ... but the uncertainty is not: still never the late refusal, in this process

@pytest.mark.parametrize("c", CONS)
def test_a_transient_clock_failure_in_a_process_that_has_not_loaded_an_existing_receipt_leaves_no_marker(c):
    ck = BadClock(F + 3); w = W(c, clock=ck); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"      # a genuinely late FIRST receipt (F+3) exists in the store
    gB = _gw(w, recover=False); ck.down = True; assert cc(w.call, gB) == "ADMISSION_CLOCK_UNAVAILABLE"      # B never loaded it; its failed reading is not a first attempt
    ck.down = False; ck.t = T + 5; nd = w.call(gB); assert nd.reason == G.LATE_ADMISSION_REASON and nd.admission.admitted_at == F + 3      # still the ordinary late refusal, not a permanent unknown-receipt hold

# ---------- re-review of 8af50cce: garbled fence, in-memory parity ----------
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("bad", [True, "20", 2.5, [20]])
def test_a_garbled_stored_fence_is_a_controlled_integrity_failure_on_recovery(c, bad):
    w = _gap(c); k = [k for k in w.raw._d if k.startswith("final-resolution/adm/")][0]; d = json.loads(w.raw._d[k][0]); assert d["fence"] == F; d["fence"] = bad
    w.raw._d[k] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[k][1:])
    with pytest.raises(IntegrityFailure): w.make(w.raw).final_store.recover()
def test_the_in_memory_store_records_the_fence_with_the_first_receipt_only():
    ck = BadClock(F + 3); fs, ident = _mem(ck); assert fs.admission_fence_of(ident) is None
    fs.admit(ident, None, F); assert fs.admission_fence_of(ident) == F and fs.admit(ident, None, F + 100) == (F + 3, F + 3) and fs.admission_fence_of(ident) == F      # first writer wins; a later fence is ignored
