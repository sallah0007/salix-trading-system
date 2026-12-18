"""BATCH 104b (Manager direction after 92bd4e78): what a NEWLY CONSTRUCTED Gateway on the same store does after a first attempt that could not be recorded.
Guarantee implemented: ATTEMPT-FIRST TRACE. An attempt without a known receipt writes its own marker (unique id) BEFORE it reads the clock; the winning receipt names its attempt; an attempt that obtained a governed reading but did not win/record the receipt RETIRES its marker with that reading.
 - late refusal (reason ADMITTED_AT_OR_AFTER_FENCE) is issued only when the first RECORDED governed admission is at/after F, no retired attempt holds an earlier reading, and no other attempt is unretired;
 - an unretired foreign marker holds (ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD); a retired earlier reading makes the window timely.
BOUNDARY (proved below, not claimed away): an attempt whose marker could not be written leaves NO durable record; the store is then byte-identical to one that never saw the request, so a later process cannot know and records the first recorded admission. The attempt itself stops before any clock reading, the caller is told (ADMISSION_ATTEMPT_TRACE_NOT_WRITTEN_HELD) and the identity stays held in that process, also across recover().
EVERY clock, S, lag and store here is a labelled SYNTHETIC fixture (no qualified provider or atomic store); D10 (cross-journal atomicity, real provider) is untouched. Nothing here clears a gate."""
import json, pytest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.gateway import contracts as G
from stage_a.storage.object_store import InMemoryObjectStore
from tests.trk_stage_a.test_r56_step1_rev1_five_decisions import W, Flaky, cc, F, S, LAG, T, CONS
from tests.trk_stage_a.test_r56_step1_batch104_receipt_across_certification_gap import BadClock, _gw
from ._strict_default import strict_governed_default  # noqa: F401

LATE = G.LATE_ADMISSION_REASON
class Spy(InMemoryObjectStore):
    """FIXTURE store: records every put key in order and can run a callback before a put (to interleave a competing attempt deterministically)."""
    def __init__(s): super().__init__(); s.puts, s.hook = [], None
    def put_if_absent(s, key, rec):
        if s.hook is not None: h, s.hook = s.hook, None; h(key)
        r = super().put_if_absent(key, rec); s.puts.append((key, r)); return r
def _a(w, g):
    try: w.call(g)
    except Refusal: pass
def _keys(w, part): return [k for k in w.raw._d if part in k]

@pytest.mark.parametrize("c", CONS)
def test_the_attempt_marker_is_durable_before_the_clock_is_read_and_is_the_winners_own(c):
    raw = Spy(); ck = BadClock(F - 1); w = W(c, raw=raw, clock=ck); order = []; fs = w.g.final_store; orig = fs._read_time
    fs._read_time = lambda: (order.append("clock:" + str(len(_keys(w, "/unk/")))), orig())[1]
    cc(w.call)
    assert order[0] == "clock:1"                                                              # exactly one marker already durable at the first reading
    assert [k.split("/")[1] for k, _ in raw.puts][:2] == ["unk", "adm"]                       # marker first, then the receipt
    assert fs.was_unreceipted(w.w) is False                                                   # the winner's own marker is not an unknown attempt

@pytest.mark.parametrize("c", CONS)
def test_a_real_reading_whose_receipt_write_failed_is_kept_so_a_fresh_process_after_F_is_still_timely(c):
    raw = Flaky("/adm/", "drop"); ck = BadClock(F - 1); w = W(c, raw=raw, clock=ck)
    with pytest.raises(OSError): w.call()                                                     # reading F-1 taken, receipt not written: the marker was retired WITH that reading
    assert len(_keys(w, "/done/")) == 1 and not _keys(w, "/adm/")
    raw.armed = False; ck.t = F + 3; g2 = w.restart(); assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT"      # a later process records its own receipt at F+3 ...
    nd = w.at(T).call(g2); assert nd.reason != LATE and nd.admission.admitted_at == F - 1      # ... but the retired earlier reading makes the window TIMELY (arrival no later than F-1)
    assert w.at(T + 400).call(_gw(w, 1, 0)) == nd                                             # immutable replay by any reader

@pytest.mark.parametrize("c", CONS)
def test_an_unreadable_clock_with_a_durable_trace_makes_the_next_process_hold_never_a_late_refusal(c):
    ck = BadClock(F - 1); w = W(c, clock=ck); ck.down = True; assert cc(w.call) == "ADMISSION_CLOCK_UNAVAILABLE"
    ck.down = False; ck.t = T + 1; g2 = w.restart()
    assert cc(w.call, g2) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD" and w.stored(g2) is None and g2.final_store.outcome_for(w.w) is None      # nothing final is written
    g3 = _gw(w, recover=False); assert cc(w.call, g3) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD"      # an unrecovered third process sees the same marker through the store

@pytest.mark.parametrize("c", CONS)
def test_after_an_unreadable_clock_a_later_reading_before_F_is_still_timely_with_the_marker_present(c):
    ck = BadClock(F - 5); w = W(c, clock=ck); ck.down = True; assert cc(w.call) == "ADMISSION_CLOCK_UNAVAILABLE"
    ck.down = False; ck.t = F - 1; g2 = w.restart(); assert cc(w.call, g2) == "RESOLUTION_BEFORE_SETTLEMENT"      # a reading BEFORE F proves a timely arrival whatever happened earlier
    nd = w.at(T).call(g2); assert nd.reason != LATE and nd.admission.admitted_at == F - 1

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("failing", ["final-resolution/"])
def test_boundary_with_no_durable_trace_a_new_process_cannot_know_and_the_attempt_itself_was_told_to_hold(c, failing):
    raw = Flaky(failing, "drop"); ck = BadClock(F - 1); w = W(c, raw=raw, clock=ck); before = dict(raw._d)
    with pytest.raises(Refusal) as e: w.call()
    assert e.value.code == "ADMISSION_ATTEMPT_TRACE_NOT_WRITTEN_HELD" and w.g.final_store.admission_of(w.w) is None      # told to hold, no clock reading taken
    assert raw._d == before                                                                   # the store is IDENTICAL to one that never saw the request: nothing durable to recover
    raw.armed = False; assert cc(w.call) == "FINAL_RESOLUTION_RECOVERY_REQUIRED"              # held in this process
    w.g.final_store.recover(); ck.t = T + 1; assert cc(w.call) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD"      # ... also across recover()
    g2 = w.restart(); nd = w.call(g2)                                                         # a NEW process: indistinguishable from a request first seen now
    assert nd.reason == LATE and nd.admission.admitted_at == T + 1                            # the late refusal states exactly what is known: the first RECORDED admission

# ---------- the named race: receipt vs marker ----------
@pytest.mark.parametrize("c", CONS)
def test_an_attempt_that_began_before_a_late_receipt_and_never_got_a_time_holds_it(c):
    ck = BadClock(F - 1); w = W(c, clock=ck); ck.down = True; assert cc(w.call) == "ADMISSION_CLOCK_UNAVAILABLE"      # B: marker durable, no time
    ck.down = False; ck.t = F + 6; gA = _gw(w, recover=False)      # A (never loaded the store) records a LATE receipt after B's marker
    assert cc(w.call, gA) == "ADMISSION_FIRST_RECEIPT_UNKNOWN_HELD" and gA.final_store.admission_of(w.w) == F + 6      # NECESSARY: B's arrival may precede F and the store orders nothing but the keys

@pytest.mark.parametrize("c", CONS)
def test_a_competing_attempt_with_an_earlier_reading_that_lost_the_write_race_makes_the_window_timely(c):
    raw = Spy(); ck = BadClock(F - 1); w = W(c, raw=raw, clock=ck); gA = _gw(w, recover=False)
    def interleave(key):                                                                      # B has read F-1 and is about to write its receipt: A (clock F+2) writes first
        if "/adm/" in key: ck.t = F + 2; _a(w, gA)
    raw.hook = lambda key: None
    orig = w.g.final_store._read_time
    def b_read(): t = orig(); raw.hook = interleave; return t
    w.g.final_store._read_time = b_read; w.at(F - 1)
    try: cc(w.call)
    except Exception: pass
    assert gA.final_store.admission_of(w.w) == F + 2 and _keys(w, "/done/")                   # A won with the LATER reading; B retired with its earlier one
    ck.t = T; g3 = _gw(w); nd = w.call(g3); assert nd.reason != LATE and nd.admission.admitted_at == F - 1      # the earlier governed reading governs

@pytest.mark.parametrize("c", CONS)
def test_a_loser_whose_reading_is_also_late_does_not_cancel_the_late_refusal(c):
    raw = Spy(); ck = BadClock(F + 1); w = W(c, raw=raw, clock=ck); gA = _gw(w, recover=False)
    def interleave(key):
        if "/adm/" in key: ck.t = F + 2; _a(w, gA)
    orig = w.g.final_store._read_time
    def b_read(): t = orig(); raw.hook = interleave; return t
    w.g.final_store._read_time = b_read
    try: cc(w.call)
    except Exception: pass
    ck.t = T + 1; nd = w.call(_gw(w)); assert nd.reason == LATE and nd.admission.admitted_at == F + 1      # both readings are at/after F: the ordinary late refusal (earliest known reading)

@pytest.mark.parametrize("c", CONS)
def test_a_process_that_has_not_loaded_an_existing_late_receipt_adopts_it_and_leaves_no_marker(c):
    ck = BadClock(F + 3); w = W(c, clock=ck); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"; n = len(_keys(w, "/unk/"))
    gB = _gw(w, recover=False); ck.down = True; assert cc(w.call, gB) == "ADMISSION_CLOCK_UNAVAILABLE" and len(_keys(w, "/unk/")) == n      # a retry finds the receipt first: no new attempt trace
    ck.down = False; ck.t = T + 5; nd = w.call(gB); assert nd.reason == LATE and nd.admission.admitted_at == F + 3

@pytest.mark.parametrize("c", CONS)
def test_the_proven_fresh_late_control_and_immutable_replay_are_unchanged(c):
    w = W(c); w.at(T + 40); nd = w.call(); assert nd.reason == LATE and nd.admission.admitted_at == T + 40      # a genuinely new request long after F, no history: single late refusal
    w2 = W(c); w2.at(F - 1); cc(w2.call); nd2 = w2.at(T).call(); assert w2.at(T + 77).call(w2.restart()) == nd2      # a decided window replays byte-identically in a fresh process

# ---------- recovery integrity of the new records ----------
@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("part,patch", [("/unk/", {"attempt_id": 5}), ("/unk/", {"attempt_id": "x"}), ("/done/", {"reading": "x"}), ("/done/", {"reading": -1}), ("/done/", {"attempt_id": "other"})])
def test_a_garbled_attempt_or_retired_record_is_a_controlled_integrity_failure_on_recovery(c, part, patch):
    ck = BadClock(F - 1); raw = Flaky("/adm/", "drop"); w = W(c, raw=raw, clock=ck)
    with pytest.raises(OSError): w.call()
    k = _keys(w, part)[0]; d = json.loads(w.raw._d[k][0]); d.update(patch); w.raw._d[k] = (json.dumps(d).encode(),) + tuple(w.raw._d[k][1:])
    with pytest.raises(IntegrityFailure): w.make(w.raw).final_store.recover()

class ListFail(InMemoryObjectStore):
    """FIXTURE store whose attempt-record listing can fail."""
    def __init__(s): super().__init__(); s.fail = False
    def list_prefix(s, p):
        if s.fail and "/unk/" in p: raise OSError("listing unavailable")
        return super().list_prefix(p)
@pytest.mark.parametrize("c", CONS)
def test_a_loser_with_a_LATER_reading_never_moves_the_receipt_later(c):
    raw = Spy(); ck = BadClock(F + 1); w = W(c, raw=raw, clock=ck); gA = _gw(w, recover=False); n = []
    def interleave(key):
        if "/unk/" in key and not n: n.append(1); _a(w, gA)                                   # A (clock F+1) completes its whole first attempt while B is about to start
    raw.hook = interleave; orig = w.g.final_store._read_time
    def b_read(): ck.t = F + 3; return orig()                                                 # B's own reading is LATER (F+3)
    w.g.final_store._read_time = b_read
    try: cc(w.call)
    except Exception: pass
    assert _keys(w, "/done/") and gA.final_store.admission_of(w.w) == F + 1
    ck.t = T + 1; nd = w.call(_gw(w)); assert nd.reason == LATE and nd.admission.admitted_at == F + 1      # the earliest reading stays F+1, never F+3
@pytest.mark.parametrize("c", CONS)
def test_an_unreadable_attempt_listing_at_decision_time_holds_never_decides_late(c):
    raw = ListFail(); ck = BadClock(F + 3); w = W(c, raw=raw, clock=ck); cc(w.call); raw.fail = True; ck.t = T + 1
    assert cc(w.call, _gw(w, recover=False)) == "FINAL_RESOLUTION_RECOVERY_REQUIRED" and w.stored() is None      # cannot establish whether another attempt exists: hold
    raw.fail = False; assert w.call(_gw(w)).reason == LATE                                    # readable again: the ordinary late refusal
