"""Step 1 REVISION 1 (Trading Change Register entry "Tracker Step 1 - five Gateway decisions for D11/D12", 7 Dec 2026; implementation on PR #407 from 154d9646): the five decisions implemented TOGETHER through the ordinary Gateway entry point
(`resolve_window`) and the owning completion methods, for BOTH FW and ML callers.
 1 classify the recorded cause (exact reasons / exact chain states; stronger failures REJECTED; unknown never readiness or evidence; history keeps its interpretation)
 2 Health refusals REJECTED with the original pair and writer evidence; SOURCE_CONFIRMED = issuance + exact binding, point-of-use currentness is its OWN result (negative or unqueried)
 3 admission strictly before F is timely; F and later is late; T = F + S governs finalization; first admission is durable and first-winner
 4 no invented defaults (observed time, status-log position/reference, vintage basis, target consumer); owning sources incl. the governed request manifest on non-H1 routes
 5 a demonstrable Health-source outage AT T on a timely window = one REJECTED_FAIL_CLOSED + escalation, no pair, no grace; anything short of proof holds and escalates
EVERY time port, S, certified lag, Health source, escalation port, registry entry, manifest and store here is a labelled SYNTHETIC FIXTURE: none is a qualified provider, clock, measured delay, certified lag or grant; passing opens no gate and clears no hold."""
import dataclasses, threading, pytest
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import chain_status as CS
from stage_a.tracker.status_projection import StatusProjection
from tests.trk_stage_a import test_boundaries as B, test_r55_gateway_context_delivery as GD
from tests.trk_stage_a.test_boundaries import _entry, _health, I, R
from tests.trk_stage_a.test_r12_status_projection import jr, commit, decode
from tests.trk_stage_a.test_r11_both import lane
from tests.trk_stage_a.test_r56_step1_governed_completion_refs_and_policy_retention import fresh, reg_ok, code
from tests.trk_stage_a.test_r56_step1_adopted_policy_and_creation_time import POL
from tests.trk_stage_a.test_r56_step1_health_pair_and_provider_outage import Src, core
from tests.trk_stage_a.test_r56_response_issue import registry, manifest
from ._strict_default import strict_governed_default  # noqa: F401

F, S, LAG = 20, 10, 5; T = F + S                         # FIXTURE values: the window fence, a settlement delay and the lag it is "certified" to cover (none of them is a measured or certified value)
CONS = ("FW", "ML")
SYN = dict(causal_policy_id="c", resolver_policy_id="p", temporal_contract_id="t")

class Clock:
    """FIXTURE governed-time port (NOT a qualified Tracker clock): returns exactly the value the test sets."""
    def __init__(s, t=0): s.t = t
    def mint(s): return s.t
class Esc:
    """FIXTURE operational Health escalation port."""
    def __init__(s, fail=None): s.ev, s.fail = [], fail
    def emit(s, e):
        if s.fail is not None: raise s.fail
        s.ev.append(e)
class HSrc(Src):
    """FIXTURE Health source: `down` = the source SAYS it is unavailable (the typed signal); `attest` = its own availability record for a time (True/False/exception/None=no such method answer)."""
    def __init__(s, down=False, attest=None, crash=None, **kw): super().__init__(**kw); s.down, s.attest, s.crash, s.asked, s.calls = down, attest, crash, [], 0
    def _gate(s):
        s.calls += 1
        if s.crash is not None: raise s.crash
        if s.down: raise G.HealthSourceUnavailable("unavailable")
    def confirm_snapshot(s, h): s._gate(); return super().confirm_snapshot(h)
    def snapshot_current_at_use(s, h, f): s._gate(); return super().snapshot_current_at_use(h, f)
    def outage_attested_at(s, t):
        s.asked.append(t)
        if isinstance(s.attest, BaseException): raise s.attest
        return s.attest
class CountingRows(dict):
    n = 0
    def get(self, *a): CountingRows.n += 1; return super().get(*a)

class W:
    """One window (identity, H1/H2 for the consumer) over a durable store, a settable clock and a settlement-wired fresh Gateway."""
    def __init__(self, c, clock=None, raw=None, src=None, esc="ok", health=None, vint="REVISED", S_=S, lag=LAG, rows=None, status=CS.CURRENT, cert=True, legacy=False):
        self.c, self.clock, self.raw, self.src = c, clock or Clock(0), raw or InMemoryObjectStore(), src
        self.esc = Esc() if esc == "ok" else esc; self.health, self.vint, self.S, self.lag, self.rows, self.status, self.cert, self.legacy = health or _health(ok=True), vint, S_, lag, rows, status, cert, legacy
        r = GD.Route(); s = r.store(evs=("E1",)); self.h1 = lane(c, ml=(c == "ML"), RESOLVER_POLICY_ID="tracker.gateway.resolver", **GD.CTX); self.h2 = r.bind(s, self.h1)["h2"]
        self.w = V.FinalResolutionIdentity(c, self.h1.get("MANIFEST_OR_DATASET_BINDING_ID"), "XAUUSD", "W1"); self.rid = self.h1["REQUEST_ID"]
        self.g = self.make(self.raw)
    def make(self, raw):
        g = fresh(raw, reg_ok(), self.clock); g.scope_unverified_rows_fixture("TEST_LITERAL_ROWS_FIXTURE_REV1")      # explicit, labelled fixture scope: literal rows, no owning journal
        if self.status != CS.CURRENT:
            j = jr(); commit(j, 1, self.status); p = StatusProjection(j, decode); p.refresh(); g.status = p
        if self.rows is not None:
            g.rows.clear(); [g.publish(r) for r in self.rows]
            if not self.rows:      # FIXTURE owning source: states AFFIRMATIVE coverage of the (empty) population at the current status head (Manager 8 Dec, finding 1)
                _h = g._status_head(); _r = B._row(); g._record_row_coverage(G.RowReadCoverage((_r.feature_id, _r.feature_version, _r.instrument_id, _r.timeframe_id), _h[0], _h[1]))
        if self.cert: g.set_settlement_authority(G.SettlementPolicy(self.S, self.lag))
        elif self.legacy: g.scope_legacy_fixture("TEST_LEGACY_FIXTURE_BATCH103")      # explicit, labelled legacy scope; the default is the governed hold
        g.health_escalation = self.esc
        if self.src is not None: g.allow_shape_only_health = False; g.health_source = self.src
        return g
    def restart(self):
        g = self.make(self.raw); g.final_store.recover(); return g
    def at(self, t): self.clock.t = t; return self
    def call(self, g=None, rid=None, alias=None, **o):
        return (g or self.g).resolve_window(rid or self.rid, self.w, _entry(), I, I, 3, o.get("fence", F), o.get("health", self.health), data_vintage_mode=o.get("vint", self.vint), consumer_h1=self.h1, context_h2=self.h2, alias_of_request_id=alias)
    def stored(self, g=None): return (g or self.g).final_store.outcome_for(self.w)
    def syn(self, g=None, rid=None): return (g or self.g).complete_non_delivery(rid or self.rid, self.c, **SYN)
    def auth(self, g=None, rid=None): return (g or self.g).complete_non_delivery_authoritative(rid or self.rid, self.c)

def cc(f, *a, **k): return code(f, *a, **k)

# =============================== DECISION 3: admission, F, S, T ===============================
@pytest.mark.parametrize("c", CONS)
def test_admitted_before_F_is_timely_pending_until_T_then_one_final_decision_at_T(c):
    w = W(c); w.at(F - 1)
    assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT" and w.stored() is None and w.g.final_store.admission_of(w.w) == F - 1      # F-1: admitted, TIMELY, nothing final before T
    w.at(T - 1); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT" and w.stored() is None and w.g.final_store.admission_of(w.w) == F - 1      # the first admission is never re-minted
    w.at(T); nd = w.call()                                                                                                      # T: evaluated as a TIMELY request
    assert nd.reason == "DATA_VINTAGE_MODE_MISMATCH" and nd.admission == G.AdmissionFacts(F - 1, S, LAG) and nd.rules_revision == G.RULESET_REVISION and nd.resolver_observed_time == T and nd.created_ts == T
    n = w.g.final_store.evaluations; assert w.call(rid="other-request-id", alias=w.rid) == nd and w.at(T + 500).call() == nd and w.g.final_store.evaluations == n      # retry / second request id / much later: the stored outcome, no second evaluation (held attempts before T were evaluator entries, not decisions)

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("first_seen,final_at", [(F, T), (F + 1, T), (T - 1, T), (T, T), (T + 1, T + 1), (T + 500, T + 500)])
def test_a_window_first_admitted_at_or_after_F_is_late_one_request_after_cutoff_at_or_after_T_with_no_dependency_evaluation(c, first_seen, final_at):
    src = HSrc(); w = W(c, src=src, health=core(ok=True)); CountingRows.n = 0; w.g.rows = CountingRows(w.g.rows); st = []; orig = w.g.status.status_at; w.g.status.status_at = lambda *a, **k: (st.append(a), orig(*a, **k))[1]
    w.at(first_seen)
    if first_seen < T: assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT" and w.stored() is None and w.g.final_store.admission_of(w.w) == first_seen      # recorded as pending, not final
    nd = w.at(final_at).call()
    assert nd.reason == G.LATE_ADMISSION_REASON and nd.admission.admitted_at == first_seen and w.syn().status == V.AFTER_CUTOFF and w.syn().reason_codes == (G.LATE_ADMISSION_REASON,)      # REQUEST_AFTER_CUTOFF, single final non-delivery
    assert cc(w.auth) == "AUTHORITATIVE_COMPLETION_REF_NOT_HELD"      # GENUINE RESIDUAL (named in the return): with no dependency evaluated the Gateway holds no causal-policy reference (today the selected row's), so the authoritative LABEL is held; the final decision and its synthetic projection stand
    assert CountingRows.n == 0 and st == [] and src.calls == 0 and src.n == 0 and nd.bound_health_resolution_ref is None and nd.observed_available_asof is None      # NO dependency evaluation: no row, status or Health read
    n = w.g.final_store.evaluations; assert w.call(rid="again", alias=w.rid) == nd and w.at(final_at + 99).call() == nd and w.g.final_store.evaluations == n

@pytest.mark.parametrize("c", CONS)
def test_S_zero_makes_T_equal_F_and_equality_is_still_late(c):
    w = W(c, S_=0, lag=0); w.at(F - 1); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"                                       # timely, T = F not reached
    assert w.at(F).call().reason == "DATA_VINTAGE_MODE_MISMATCH" and w.stored().admission.admitted_at == F - 1                    # at T = F the TIMELY pending window settles
    z = W(c, S_=0, lag=0); nd = z.at(F).call(); assert nd.reason == G.LATE_ADMISSION_REASON and nd.admission.admitted_at == F      # a fresh identity first seen at F = T: late, final in one call (equality with F is late)

@pytest.mark.parametrize("c", CONS)
def test_a_timely_pending_window_stays_timely_after_restart_another_caller_and_a_late_worker_and_decides_at_T_not_at_the_late_clock(c):
    row = B._row(avail=4, visible=T + 1)                                                                                        # visible only AFTER T: invisible under the certified settlement point
    w = W(c, rows=[row], vint="ORIGINAL_AS_OBSERVED"); w.at(F - 1); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"
    g2 = w.restart(); assert g2.final_store.admission_of(w.w) == F - 1                                                           # durable: the restarted process holds the SAME first admission
    other = w.restart(); assert cc(w.at(T - 1).call, other) == "RESOLUTION_BEFORE_SETTLEMENT"                                    # another caller attempt before T: still pending, admission unchanged
    nd = w.at(T + 10_000).call(g2)                                                                                              # the late worker (far after T): TIMELY, observed at T, not at its own clock
    assert nd.reason == "LATE_VISIBILITY" and nd.resolver_observed_time == T + 10_000 and nd.due_point == T and nd.admission.admitted_at == F - 1 and w.syn(g2).status == V.NOT_READY      # BATCH 103: the recorded observation is the delayed worker's ACTUAL reading; T is its own recorded fact (the evidence cutoff)
    ok = W(c, rows=[B._row(avail=4, visible=T - 1)], vint="ORIGINAL_AS_OBSERVED"); ok.at(F - 1); cc(ok.call); assert type(ok.at(T + 10_000).call()) is G.Binding      # visible before T: the same late worker delivers (the delay never changes the answer)

@pytest.mark.parametrize("c", CONS)
def test_a_late_window_stays_late_after_restart_and_a_later_clock(c):
    w = W(c); w.at(F + 2); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"
    g2 = w.restart(); nd = w.at(T + 700).call(g2); assert nd.reason == G.LATE_ADMISSION_REASON and nd.admission.admitted_at == F + 2

@pytest.mark.parametrize("c", CONS)
def test_duplicate_and_concurrent_attempts_share_one_admission_and_one_final_evaluation(c):
    w = W(c); w.at(F - 1); res = []
    def go(): res.append(cc(w.call))
    ts = [threading.Thread(target=go) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert res == ["RESOLUTION_BEFORE_SETTLEMENT"] * 8 and w.g.final_store.admission_of(w.w) == F - 1
    w.at(T); out = []; n0 = w.g.final_store.evaluations
    def go2():
        try: out.append(w.call())
        except Refusal as e: out.append(e.code)
    ts = [threading.Thread(target=go2) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert len({repr(o) for o in out}) == 1 and out[0].admission.admitted_at == F - 1 and w.g.final_store.evaluations == n0 + 1      # exactly ONE evaluation among eight concurrent callers
    assert w.restart().final_store.outcome_for(w.w) == out[0]

class Flaky(InMemoryObjectStore):
    """FIXTURE object store whose put of keys containing `mark` can fail: after='store' (lost ack: written, then raises), before='drop' (not written, raises); `blind` makes get fail too (unreadable read-back)."""
    def __init__(s, mark, mode, blind=False): super().__init__(); s.mark, s.mode, s.blind, s.armed = mark, mode, blind, True
    def put_if_absent(s, key, rec):
        if s.armed and s.mark in key:
            if s.mode == "lost_ack": super().put_if_absent(key, rec); raise OSError("lost ack")
            raise OSError("not written")
        return super().put_if_absent(key, rec)
    def get(s, key):
        if s.armed and s.blind and s.mark in key: raise OSError("unreadable")
        return super().get(key)

@pytest.mark.parametrize("c", CONS)
def test_an_uncertain_admission_write_is_resolved_first_never_re_admitted_with_a_second_time(c):
    raw = Flaky("/adm/", "lost_ack"); w = W(c, raw=raw); w.at(F - 1); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"      # raised but committed: the read-back finds the exact record = admitted at F-1
    assert w.g.final_store.admission_of(w.w) == F - 1 and w.at(T).call().admission.admitted_at == F - 1
    raw = Flaky("/adm/", "lost_ack", blind=True); w = W(c, raw=raw); w.at(F - 1)
    assert cc(w.call) == "FINAL_RESOLUTION_RECOVERY_REQUIRED"                                                                    # unknown commit and no read-back: HELD
    w.at(T + 5); assert cc(w.call) == "FINAL_RESOLUTION_RECOVERY_REQUIRED" and w.g.final_store.admission_of(w.w) is None          # no second admission time is minted while the first is uncertain
    raw.armed = False; g2 = w.restart(); assert g2.final_store.admission_of(w.w) == F - 1 and w.call(g2).reason == "DATA_VINTAGE_MODE_MISMATCH"      # recovery finds the FIRST admission: still timely at T+5
    raw = Flaky("/adm/", "drop"); w = W(c, raw=raw); w.at(F - 1)
    with pytest.raises(OSError): w.call()                                                                                        # proven not written: nothing admitted, the original error is the answer
    assert w.g.final_store.admission_of(w.w) is None      # BATCH 104b: the attempt's trace stays; its reading F-1 was retired with the marker, so a retry AFTER F is not turned into a late request (see test_r56_step1_batch104b_receipt_trace)
    raw.armed = False; w.at(F + 3); assert cc(w.call) == "RESOLUTION_BEFORE_SETTLEMENT"; assert w.at(T).call().admission.admitted_at == F - 1

@pytest.mark.parametrize("c", CONS)
def test_missing_time_or_certification_holds_and_never_defaults(c):
    n = W(c, lag=None); n.at(F - 1); assert cc(n.call) == "SETTLEMENT_BOUND_UNAVAILABLE" and n.stored() is None and n.g.final_store.admission_of(n.w) == F - 1 and n.g.final_store.admission_basis_of(n.w) is None      # BATCH 104 (supersedes the BATCH 103 residual): the RECEIPT is recorded even with no certification; there is no basis to store with it, so the window holds and the current policy is never assumed
    n.at(T + 1); assert cc(n.call) == "SETTLEMENT_BOUND_UNAVAILABLE" and n.stored() is None
    sm = W(c, S_=3, lag=5); sm.at(T); assert cc(sm.call) == "SETTLEMENT_DELAY_TOO_SMALL" and sm.stored() is None
    nt = W(c, clock=Clock(F - 1)); nt.g.final_store._time = None
    assert cc(nt.call) == "ADMISSION_TIME_NOT_CERTIFIED_HELD" and nt.stored() is None                                            # no governed time port: held, no admission, no caller or fence value substituted

@pytest.mark.parametrize("c", CONS)
def test_a_malformed_fence_is_refused_without_admission_or_a_final_record_and_a_caller_observed_time_cannot_replace_T(c):
    w = W(c)
    for bad in (True, 20.0, float("nan"), -1, None, "20"):
        w.at(F - 1); assert cc(w.call, None, None, fence=bad) in ("SETTLEMENT_INPUT_MALFORMED", "CONTEXT_CUTOFF_DIFFERS_FROM_RESOLUTION_FENCE") and w.stored() is None and w.g.final_store.admission_of(w.w) is None
    w.at(T); g = w.g
    assert cc(g.resolve_window, w.rid, w.w, _entry(), I, I, 3, F, w.health, observed_at=F + 1, data_vintage_mode="REVISED", consumer_h1=w.h1, context_h2=w.h2) == "OBSERVED_AT_IS_NOT_THE_SETTLEMENT_POINT"
    assert g.resolve_window(w.rid, w.w, _entry(), I, I, 3, F, w.health, observed_at=T, data_vintage_mode="REVISED", consumer_h1=w.h1, context_h2=w.h2).resolver_observed_time == T      # equal to T is the same fact, not a label

def test_without_the_settlement_route_a_fresh_governed_identity_holds_and_only_a_scoped_legacy_fixture_decides_as_before():
    w = W("FW", cert=False)                                                                                                     # no SettlementPolicy wired, no legacy scope: the ordinary/default Gateway
    n0 = w.g.final_store.evaluations; w.at(5); assert cc(w.call) == "SETTLEMENT_NOT_WIRED_HELD" and w.stored() is None and w.g.final_store.pin_of(w.w) is None      # nothing pinned, nothing decided, no admission minted
    assert w.g.final_store.admission_of(w.w) is None and G.SimulatedGateway.legacy_fixture_scope is None                          # the class default is the governed one (strict module)
    lg = W("FW", cert=False, legacy=True); nd = lg.at(5).call()
    assert nd.reason == "DATA_VINTAGE_MODE_MISMATCH" and nd.rules_revision is None and nd.admission is None and lg.g.final_store.admission_of(lg.w) is None      # the explicitly scoped legacy fixture: labelled by NOT carrying the revision, never relabelled later
    lg.g.legacy_fixture_scope = None; assert lg.at(9).call() == nd                                                               # an immutable prior final decision is REPLAYED even when the scope is gone (the hold applies to fresh identities only)
    with pytest.raises(Refusal): lg.g.scope_legacy_fixture("")                                                                  # the scope needs a label

@pytest.mark.parametrize("c", CONS)
def test_a_missing_time_port_or_certification_holds_a_fresh_identity_and_never_selects_the_legacy_route(c):
    nc = W(c, lag=None); nc.at(F - 1); assert cc(nc.call) == "SETTLEMENT_BOUND_UNAVAILABLE" and nc.stored() is None             # settlement wired but not certified: held (BATCH 102 behaviour kept)
    nt = W(c); nt.g.final_store._time = None; assert cc(nt.call) == "ADMISSION_TIME_NOT_CERTIFIED_HELD" and nt.stored() is None  # no governed time port: held, never defaulted

def test_optional_input_rules_still_apply_on_the_settlement_route():
    w = W("FW", rows=[]); e = _entry(opt=True); w.at(F - 1)
    with pytest.raises(Refusal): w.g.resolve_window(w.rid, w.w, e, I, I, 3, F, w.health, data_vintage_mode="REVISED", consumer_h1=w.h1, context_h2=w.h2)
    out = w.at(T).g.resolve_window(w.rid, w.w, e, I, I, 3, F, w.health, data_vintage_mode="REVISED", consumer_h1=w.h1, context_h2=w.h2)
    assert type(out) is G.AbsenceApplied and out.absence_handling_applied_ref == e.absence_rule_ref                              # optional absence = only the governed absence rule, decided at T like any window

# =============================== DECISION 1: classification ===============================
@pytest.mark.parametrize("reason,status", [
    ("REQUIRED_DEPENDENCY_ABSENT", V.NOT_READY), ("NOT_AVAILABLE_BEFORE_FENCE", V.NOT_READY), ("LATE_VISIBILITY", V.NOT_READY),
    ("CHAIN_STATUS_NOT_CURRENT:CATCHING_UP", V.NOT_READY), ("CHAIN_STATUS_NOT_CURRENT:DEGRADED_NOT_CURRENT", V.NOT_READY), ("CHAIN_STATUS_NOT_CURRENT:HALTED", V.NOT_READY), ("CHAIN_STATUS_NOT_CURRENT:SUPERSEDED", V.NOT_READY),
    ("CHAIN_STATUS_NOT_CURRENT:WEIRD", V.REJECTED), ("CHAIN_STATUS_NOT_CURRENT:", V.REJECTED), ("CHAIN_STATUS_NOT_CURRENT:halted", V.REJECTED), ("CHAIN_STATUS_NOT_CURRENT:CURRENT", V.REJECTED), ("CHAIN_STATUS_NOT_CURRENT:HALTED ", V.REJECTED),
    ("REQUIRED_DEPENDENCY_ABSENT ", V.REJECTED), ("required_dependency_absent", V.REJECTED), ("SOMETHING_NEW", V.REJECTED), ("", V.REJECTED), (None, V.REJECTED), (7, V.REJECTED),
    ("STALE_WATERMARK", V.REJECTED), ("MULTIPLE_CANDIDATES", V.REJECTED), ("DATA_VINTAGE_MODE_MISMATCH", V.REJECTED), ("CROSS_INSTRUMENT_DENIED", V.REJECTED), ("NO_STATUS_AUTHORITY_FACT", V.REJECTED),
    ("HEALTH_UNACCEPTABLE", V.REJECTED), ("HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE", V.REJECTED), ("HEALTH_NOT_RESOLVED_BEFORE_FENCE", V.REJECTED), (G.HEALTH_OUTAGE_REASON, V.REJECTED), (G.LATE_ADMISSION_REASON, V.AFTER_CUTOFF)])
def test_revision_1_maps_exact_reasons_and_exact_chain_states_only(reason, status):
    assert V.status_for_reason(reason, G.RULESET_REVISION) == status

@pytest.mark.parametrize("reason,status", [("CHAIN_STATUS_NOT_CURRENT:WEIRD", V.NOT_READY), ("CHAIN_STATUS_NOT_CURRENT:", V.NOT_READY), ("LATE_VISIBILITY", V.NOT_READY), ("HEALTH_UNACCEPTABLE", V.REJECTED), (G.LATE_ADMISSION_REASON, V.REJECTED), (None, V.REJECTED)])
def test_a_record_without_the_revision_keeps_its_ORIGINAL_interpretation(reason, status):
    assert V.status_for_reason(reason) == status == V.status_for_reason(reason, None)                                           # history is never relabelled by the new mapping

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("state", ["CATCHING_UP", "DEGRADED_NOT_CURRENT", "HALTED", "SUPERSEDED"])
def test_each_exact_non_current_chain_state_decided_by_the_real_gateway_is_not_ready_with_its_original_reason(c, state):
    w = W(c, status=state, vint="ORIGINAL_AS_OBSERVED"); w.at(F - 1); cc(w.call); nd = w.at(T).call()
    assert nd.reason == "CHAIN_STATUS_NOT_CURRENT:" + state and nd.observed_state == state and w.syn().status == V.NOT_READY and w.syn().reason_codes == ("CHAIN_STATUS_NOT_CURRENT:" + state,)
    a = w.auth(); assert a.authoritative and a.status == V.NOT_READY and a.omissions[0].observed_state == state and w.restart().complete_non_delivery_authoritative(w.rid, c) == a

@pytest.mark.parametrize("c", CONS)
def test_required_input_readiness_reasons_decided_by_the_real_gateway_are_not_ready(c):
    absent = W(c, rows=[], vint="ORIGINAL_AS_OBSERVED"); absent.at(F - 1); cc(absent.call); assert absent.at(T).call().reason == "REQUIRED_DEPENDENCY_ABSENT" and absent.syn().status == V.NOT_READY
    assert cc(absent.auth) == "AUTHORITATIVE_COMPLETION_REF_NOT_HELD"      # pre-existing limit kept (no row = no causal-policy reference held): the NOT_READY status stands, the authoritative label is held
    late = W(c, rows=[B._row(avail=F, visible=F)], vint="ORIGINAL_AS_OBSERVED"); late.at(F - 1); cc(late.call); assert late.at(T).call().reason == "NOT_AVAILABLE_BEFORE_FENCE" and late.auth().status == V.NOT_READY      # equality with the fence is excluded
    vis = W(c, rows=[B._row(avail=4, visible=T)], vint="ORIGINAL_AS_OBSERVED"); vis.at(F - 1); cc(vis.call); assert vis.at(T).call().reason == "LATE_VISIBILITY" and vis.auth().status == V.NOT_READY

def _forge(w, reason, rev=G.RULESET_REVISION, **over):
    """FIXTURE: a stored compact record with a reason the Gateway does not write, committed through the store's own path so the ordinary completion methods read it."""
    base = w.g.final_store.outcome_for(w.w) if w.g.final_store.outcome_for(w.w) is not None else None
    assert base is not None
    ident = dataclasses.replace(w.w, window_fence_id="FORGED"); nd = dataclasses.replace(base, request_id="forged-rq", reason=reason, rules_revision=rev, window_fence_id="FORGED", created_ts=None, **over)
    w.g.final_store.resolve("forged-rq", ident, lambda: nd); return ident, nd

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("reason", ["CHAIN_STATUS_NOT_CURRENT:WEIRD", "CHAIN_STATUS_NOT_CURRENT:", "UNKNOWN_REASON_X", "REQUIRED_DEPENDENCY_ABSENT "])
def test_an_unknown_reason_or_suffix_never_certifies_and_never_passes_as_readiness(c, reason):
    w = W(c); w.at(F - 1); cc(w.call); w.at(T).call(); ident, nd = _forge(w, reason)
    s = w.g.complete_non_delivery("forged-rq", c, **SYN); assert s.reason_codes == (reason,) and s.status == V.REJECTED and s.authoritative is False             # readable; the original reason is preserved; never readiness
    assert cc(w.g.complete_non_delivery_authoritative, "forged-rq", c) == "AUTHORITATIVE_COMPLETION_REASON_NOT_RECOGNISED_HELD"

@pytest.mark.parametrize("c", CONS)
def test_historical_records_keep_their_status_and_cannot_acquire_a_new_one_or_a_new_label(c):
    w = W(c); w.at(F - 1); cc(w.call); w.at(T).call()
    base = w.stored(); ident = dataclasses.replace(w.w, window_fence_id="OLD")
    old = dataclasses.replace(base, request_id="old-rq", reason="CHAIN_STATUS_NOT_CURRENT:WEIRD", window_fence_id="OLD", rules_revision=None, admission=None, created_ts=None)       # an earlier-layout decision (no revision): the ORIGINAL prefix interpretation
    w.g.final_store.resolve("old-rq", ident, lambda: old)
    assert w.g.complete_non_delivery("old-rq", c, **SYN).status == V.NOT_READY                                                  # historical classification preserved on synthetic readback
    assert cc(w.g.complete_non_delivery_authoritative, "old-rq", c) == "AUTHORITATIVE_COMPLETION_REASON_NOT_RECOGNISED_HELD"      # but an unrecognised reason never gains an authoritative label
    for k, (bad, want) in enumerate(((dict(admission=base.admission), "AUTHORITATIVE_COMPLETION_REV1_FACTS_WITHOUT_REVISION_HELD"), (dict(reason=G.LATE_ADMISSION_REASON), "AUTHORITATIVE_COMPLETION_REV1_FACTS_WITHOUT_REVISION_HELD"), (dict(rules_revision="SOME_LATER_REVISION"), "AUTHORITATIVE_COMPLETION_RULESET_REVISION_UNKNOWN_HELD"))):
        i2 = dataclasses.replace(w.w, window_fence_id="OLD%d" % k); n2 = dataclasses.replace(base, request_id="rq" + i2.window_fence_id, window_fence_id=i2.window_fence_id, created_ts=None, **{**dict(rules_revision=None, admission=None), **bad})
        w.g.final_store.resolve(n2.request_id, i2, lambda n2=n2: n2); assert cc(w.g.complete_non_delivery_authoritative, n2.request_id, c) == want

# =============================== DECISION 2: Health refusals ===============================
def _hw(c, reason, kind="confirmed", **kw):
    snap = {"HEALTH_UNACCEPTABLE": core(ok=False), "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE": core(ok=True, at=4), "HEALTH_NOT_RESOLVED_BEFORE_FENCE": core(ok=True, at=F)}[reason]
    src = HSrc(current=(reason != "HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE"))
    if kind == "shape": snap, src = {"HEALTH_UNACCEPTABLE": G.HealthSnapshot(R("hl"), 4, False), "HEALTH_NOT_RESOLVED_BEFORE_FENCE": G.HealthSnapshot(R("hl"), F, True)}[reason], None
    return W(c, src=src, health=snap, vint="ORIGINAL_AS_OBSERVED", **kw), src

@pytest.mark.parametrize("c", CONS)
@pytest.mark.parametrize("reason,currentness", [("HEALTH_UNACCEPTABLE", "NOT_QUERIED"), ("HEALTH_SNAPSHOT_NOT_CURRENT_AT_USE", "NOT_CURRENT"), ("HEALTH_NOT_RESOLVED_BEFORE_FENCE", "CURRENT")])
def test_health_refusals_are_rejected_fail_closed_with_the_original_pair_and_writer_evidence_and_currentness_is_its_own_result(c, reason, currentness):
    w, src = _hw(c, reason); w.at(F - 1); cc(w.call); nd = w.at(T).call()
    assert nd.reason == reason and w.syn().status == V.REJECTED and nd.health_evidence_class == "SOURCE_CONFIRMED" and nd.health_currentness == currentness
    assert (nd.bound_health_resolution_ref, nd.bound_health_resolved_at) == (R("hl"), nd.bound_health_resolved_at) and nd.bound_health_resolved_at is not None
    a = w.auth(); assert a.authoritative and a.status == V.REJECTED and a.bound_health_resolution_ref == R("hl") and a.bound_health_resolved_at == nd.bound_health_resolved_at
    assert w.restart().complete_non_delivery_authoritative(w.rid, c) == a                                                      # after recovery: same evidence, same status
    if reason == "HEALTH_UNACCEPTABLE": assert src.n == 1                                                                       # confirmed + bound ONLY: currentness at use was never asked, and the refusal does not claim it

@pytest.mark.parametrize("c", CONS)
def test_a_shape_only_health_refusal_is_rejected_records_not_queried_currentness_and_is_held_for_authority(c):
    w, _ = _hw(c, "HEALTH_UNACCEPTABLE", "shape"); w.at(F - 1); cc(w.call); nd = w.at(T).call()
    assert nd.health_evidence_class == "SHAPE_ONLY" and nd.health_currentness == "NOT_QUERIED" and w.syn().status == V.REJECTED
    assert cc(w.auth) == "AUTHORITATIVE_COMPLETION_HEALTH_EVIDENCE_NOT_SOURCE_CONFIRMED"

@pytest.mark.parametrize("c", CONS)
def test_no_health_pair_or_currentness_is_invented_for_a_failure_health_did_not_inform(c):
    w = W(c); w.at(F - 1); cc(w.call); nd = w.at(T).call()
    assert (nd.bound_health_resolution_ref, nd.bound_health_resolved_at, nd.health_evidence_class, nd.health_currentness, nd.outage_basis) == (None,) * 5 and w.auth().authoritative

# =============================== DECISION 4: no invented defaults; owning sources ===============================
def _nonh1(c, rid="rq1", registered=True, **kw):
    """Non-H1 route (no consumer H1/H2): the governed request manifest is the owning source of the target consumer."""
    clock = Clock(F - 1); raw = InMemoryObjectStore(); g = fresh(raw, reg_ok(), clock); g.scope_unverified_rows_fixture("TEST_LITERAL_ROWS_FIXTURE_REV1"); g.set_settlement_authority(G.SettlementPolicy(S, LAG)); g.health_escalation = Esc()
    reg = registry(); g.request_manifests = reg
    if registered: reg.register(rid, manifest(consumer=c, **dict(dict(purpose="RESEARCH_CORRECTED"), **kw)))
    w = V.FinalResolutionIdentity(c, "M1", "XAUUSD", "W9")
    def call(): return g.resolve_window(rid, w, _entry(), I, I, 3, F, _health(ok=True), data_vintage_mode="REVISED")
    return clock, g, w, call, rid

@pytest.mark.parametrize("c", CONS)
def test_on_a_route_without_an_h1_the_governed_manifest_supplies_the_target_consumer_and_a_missing_one_holds_authority(c):
    clock, g, w, call, rid = _nonh1(c); assert cc(call) == "RESOLUTION_BEFORE_SETTLEMENT"; clock.t = T; nd = call()
    assert nd.target_consumer == c and nd.consumer_id == c
    a = g.complete_non_delivery_authoritative(rid, c); assert a.authoritative and a.target_consumer == c
    clock2, g2, w2, call2, rid2 = _nonh1(c, registered=False); cc(call2); clock2.t = T; nd2 = call2()
    assert nd2.target_consumer is None and g2.complete_non_delivery(rid2, c, **SYN, target_consumer="FW").unbound_inputs.count("target_consumer") == 1      # a caller label is a labelled unbound input on the synthetic projection...
    assert cc(g2.complete_non_delivery_authoritative, rid2, c) == "TO_V038_HELD_INPUT_NOT_SUPPLIED"                              # ...and authoritative completion HOLDS: nothing guesses the consumer
    assert cc(g2.complete_non_delivery_authoritative, rid2, c, target_consumer=c) == "AUTHORITATIVE_COMPLETION_HAS_UNBOUND_INPUTS"      # a supplied (even correct-looking) value is not the original owning source

@pytest.mark.parametrize("c", CONS)
def test_contradictory_owning_sources_preserve_the_evidence_and_hold_authoritative_completion(c):
    w = W(c); other = "ML" if c == "FW" else "FW"
    g = w.g; reg = registry(); g.request_manifests = reg; reg.register(w.rid, manifest(consumer=c, purpose="RESEARCH_CORRECTED")); w.h1["TARGET_CONSUMER"] = other      # H1 names another target than the governed manifest
    w.at(F - 1); cc(w.call); nd = w.at(T).call()
    assert nd.target_consumer is None and nd.source_conflicts == ("target_consumer",) and nd.reason == "DATA_VINTAGE_MODE_MISMATCH"                      # neither value recorded as the fact; the contradiction is
    assert cc(w.syn) == "TO_V038_HELD_INPUT_NOT_SUPPLIED" and cc(w.auth) == "TO_V038_HELD_INPUT_NOT_SUPPLIED"                    # neither completion invents or picks a target
    assert "target_consumer" in w.g.complete_non_delivery(w.rid, c, **SYN, target_consumer=other).unbound_inputs
    assert cc(w.g.complete_non_delivery_authoritative, w.rid, c, target_consumer=other) in ("AUTHORITATIVE_COMPLETION_HAS_UNBOUND_INPUTS", "AUTHORITATIVE_COMPLETION_SOURCE_EVIDENCE_CONTRADICTORY_HELD")
    w2 = W(c); reg2 = registry(); w2.g.request_manifests = reg2; reg2.register(w2.rid, manifest(consumer=c, purpose="RESEARCH_CORRECTED")); w2.h1["TARGET_CONSUMER"] = "BOTH"; w2.at(F - 1); cc(w2.call); assert w2.at(T).call().source_conflicts is None      # 'BOTH' names either consumer: no contradiction

def test_the_observed_time_status_log_position_and_vintage_basis_are_never_defaulted_from_the_fence_the_clock_or_the_caller():
    from tests.trk_stage_a.test_v038_conformance import IDN, KEY, WM
    w = W("FW", cert=False, legacy=True, rows=[B._row(avail=F, visible=F)]); nd = w.call(vint=None)                                          # pre-rev-1 route, no observed time supplied, no vintage basis supplied
    assert nd.resolver_observed_time is None and nd.data_vintage_mode is None                                                    # nothing was defaulted at write time
    assert cc(w.g.complete_non_delivery_authoritative, w.rid, "FW") == "TO_V038_HELD_INPUT_NOT_SUPPLIED"                          # held, not completed from the fence / the current clock
    wm = V.VisibilityWatermark(nd.status_log_position or 0, nd.fence, None)
    assert cc(w.g.complete_non_delivery_authoritative, w.rid, "FW", wm=wm, key=KEY) in ("TO_V038_HELD_INPUT_NOT_SUPPLIED", "AUTHORITATIVE_COMPLETION_HAS_UNBOUND_INPUTS")      # a fence-valued watermark / a supplied key is a caller label, never the historical fact
    s = w.g.complete_non_delivery(w.rid, "FW", **SYN, wm=wm, key=KEY); assert s.authoritative is False and {"watermark.observed_time", "expected_key.data_vintage_mode"} & set(s.unbound_inputs)

def test_a_genuine_recorded_zero_is_a_valid_value_not_a_missing_one():
    raw = InMemoryObjectStore(); j = jr(); st = B.C.ChainStatusAuthority(); w = W("FW", cert=False, legacy=True)
    nd = w.g.resolve_window("rz", dataclasses.replace(w.w, window_fence_id="Z"), _entry(), I, I, 3, F, w.health, observed_at=0, data_vintage_mode="ORIGINAL_AS_OBSERVED", consumer_h1=None, context_h2=None)
    assert nd.resolver_observed_time == 0 and nd.reason == "LATE_VISIBILITY"                                                    # recorded 0 (visible_at 4 >= 0), kept as 0
    assert nd.status_log_position is not None and type(nd.status_log_position) is int

def test_without_an_authoritative_status_projection_no_log_position_is_recorded_or_invented():
    g = B._gw(avail=4); g.scope_legacy_fixture("TEST_LEGACY_FIXTURE_BATCH103"); g.final_store = V.FinalResolutionStore(time_port=Clock(5)); nd = g.resolve_window("rq", V.FinalResolutionIdentity("FW", None, "S", "W"), _entry(), I, I, 3, 10, _health(ok=True), observed_at=21, data_vintage_mode="REVISED")
    assert nd.status_log_position is None and nd.status_log_ref is None and nd.resolver_observed_time == 21

# =============================== DECISION 5: Health-source outage at T ===============================
def _ow(c, **kw):
    src = HSrc(down=False); w = W(c, src=src, health=core(ok=True), vint="ORIGINAL_AS_OBSERVED", **kw); return w, src

@pytest.mark.parametrize("c", CONS)
def test_an_outage_observed_at_T_on_a_timely_window_is_one_rejected_refusal_with_escalation_no_pair_and_no_grace(c):
    w, src = _ow(c); w.at(F - 1); cc(w.call); src.down = True
    assert cc(w.at(T - 1).call) == "RESOLUTION_BEFORE_SETTLEMENT" and src.calls == 0 and w.esc.ev == []                              # before T nothing is asked of the Health source and nothing is escalated
    nd = w.at(T).call()
    assert nd.reason == G.HEALTH_OUTAGE_REASON and nd.outage_basis == "OBSERVED_AT_SETTLEMENT_POINT" and nd.created_ts == T and nd.admission.admitted_at == F - 1
    assert (nd.bound_health_resolution_ref, nd.bound_health_resolved_at, nd.health_evidence_class, nd.health_currentness) == (None,) * 4        # NO Health pair, no judgement
    assert [e.kind for e in w.esc.ev] == ["OUTAGE_FINAL_REFUSAL"] and w.esc.ev[0].due == T and w.esc.ev[0].fence == F and w.esc.ev[0].consumer_id == c
    s = w.syn(); assert s.status == V.REJECTED and s.reason_codes == (G.HEALTH_OUTAGE_REASON,) and w.auth().authoritative and w.auth().bound_health_resolution_ref is None
    n = w.g.final_store.evaluations; src.down = False; assert w.at(T + 1).call() == nd and src.calls == 1 and w.g.final_store.evaluations == n                  # a recovered provider cannot reopen the final refusal (one Health read in total: the failed one)
    assert w.restart().complete_non_delivery_authoritative(w.rid, c).reason_codes == (G.HEALTH_OUTAGE_REASON,)

@pytest.mark.parametrize("c", CONS)
def test_a_late_observation_needs_the_providers_own_attestation_for_T_otherwise_hold_and_escalate(c):
    for attest, held in ((None, True), (False, True), (RuntimeError("log unavailable"), True), (1, True), (True, False)):
        w, src = _ow(c); w.at(F - 1); cc(w.call); src.down = True; src.attest = attest; w.at(T + 40)                           # observed 40 after T
        if held:
            assert cc(w.call) == "HEALTH_OUTAGE_AT_SETTLEMENT_UNPROVEN_HELD" and w.stored() is None and [e.kind for e in w.esc.ev] == ["OUTAGE_UNPROVEN_HOLD"]
            src.down = False; src.attest = None; rec = w.call()      # the provider recovers: the held window now decides ON EVIDENCE (a hold is not a decision)
            assert w.stored() == rec and getattr(rec, "reason", None) != G.HEALTH_OUTAGE_REASON and type(rec) is G.Binding
        else:
            nd = w.call(); assert nd.reason == G.HEALTH_OUTAGE_REASON and nd.outage_basis == "ATTESTED_AT_SETTLEMENT_POINT" and src.asked == [T] and nd.admission.admitted_at == F - 1      # attested for T itself, not for 'now'
            assert [e.kind for e in w.esc.ev] == ["OUTAGE_FINAL_REFUSAL"]

@pytest.mark.parametrize("c", CONS)
def test_a_programming_exception_or_a_failed_store_write_or_missing_certification_never_establishes_an_outage(c):
    w, src = _ow(c); w.at(F - 1); cc(w.call); src.crash = TypeError("bug"); w.at(T)
    assert cc(w.call) == "HEALTH_SOURCE_PORT_RAISED_HELD" and w.stored() is None and w.esc.ev == []                                   # a programming exception: technical hold, no escalation claiming an outage, never the outage reason
    src.crash = None; src.down = True; src.attest = True; raw = Flaky("/id/", "drop"); w2 = W(c, raw=raw, src=src, health=core(ok=True), vint="ORIGINAL_AS_OBSERVED"); w2.at(F - 1); cc(w2.call); w2.at(T)
    with pytest.raises(OSError): w2.call()                                                                                      # the final write failed: no outage is recorded; the escalation sent before the write is the only trace
    assert w2.stored() is None; raw.armed = False; nd = w2.call(); assert nd.reason == G.HEALTH_OUTAGE_REASON and nd.created_ts == T
    nc = W(c, src=HSrc(down=True, attest=True), health=core(ok=True), lag=None, vint="ORIGINAL_AS_OBSERVED"); nc.at(F - 1); cc(nc.call); nc.at(T)
    assert cc(nc.call) == "SETTLEMENT_BOUND_UNAVAILABLE" and nc.stored() is None                                                  # no time certification: held before any outage question exists

@pytest.mark.parametrize("c", CONS)
def test_a_source_raised_refusal_carrying_the_outage_code_is_not_the_typed_outage_signal(c):
    from stage_a.gateway.contracts import Refusal
    w, src = _ow(c); w.at(F - 1); cc(w.call); src.crash = Refusal("x", code="HEALTH_SOURCE_UNAVAILABLE_HELD"); src.attest = True; w.at(T)   # a forged code string, not HealthSourceUnavailable
    assert cc(w.call) == "HEALTH_SOURCE_UNAVAILABLE_HELD" and w.stored() is None and w.esc.ev == []                                    # a hold: no final outage record, no OUTAGE_FINAL_REFUSAL

@pytest.mark.parametrize("c", CONS)
def test_the_outage_refusal_needs_an_escalation_sent_first_and_a_late_admitted_window_never_reaches_it(c):
    for esc in (None, Esc(fail=RuntimeError("pager down"))):
        w, src = _ow(c, esc=esc); w.at(F - 1); cc(w.call); src.down = True; src.attest = True; w.at(T)
        assert cc(w.call) in ("HEALTH_ESCALATION_PORT_NOT_SUPPLIED_HELD", "HEALTH_ESCALATION_PORT_RAISED_HELD") and w.stored() is None      # no escalation path = no recorded outage refusal
    w, src = _ow(c); src.down = True; src.attest = True; w.at(F); cc(w.call); nd = w.at(T).call()
    assert nd.reason == G.LATE_ADMISSION_REASON and src.calls == 0 and w.esc.ev == []                                            # a late admission is REQUEST_AFTER_CUTOFF with no Health read at all

@pytest.mark.parametrize("c", CONS)
def test_concurrent_callers_at_T_during_an_outage_finalize_once_and_the_escalation_is_de_duplicable(c):
    w, src = _ow(c); w.at(F - 1); cc(w.call); src.down = True; w.at(T); out = []; n0 = w.g.final_store.evaluations
    def go():
        try: out.append(w.call())
        except Refusal as e: out.append(e.code)
    ts = [threading.Thread(target=go) for _ in range(8)]; [t.start() for t in ts]; [t.join() for t in ts]
    assert len({repr(o) for o in out}) == 1 and out[0].reason == G.HEALTH_OUTAGE_REASON and w.g.final_store.evaluations == n0 + 1 and len({e.key for e in w.esc.ev}) == 1

def test_the_outage_is_not_an_authority_for_a_forged_or_contradictory_record():
    w, src = _ow("FW"); w.at(F - 1); cc(w.call); src.down = True; nd = w.at(T).call(); assert w.auth().authoritative
    for i, over in enumerate((dict(outage_basis=None), dict(outage_basis="BECAUSE_I_SAY_SO"), dict(bound_health_resolution_ref=R("hl"), bound_health_resolved_at=4), dict(admission=G.AdmissionFacts(F, S, LAG)), dict(resolver_observed_time=T - 1), dict(due_point=None), dict(outage_basis="OBSERVED_AT_SETTLEMENT_POINT", outage_reported_at=T + 3), dict(outage_reported_at=T - 1), dict(admission=None))):
        ident = dataclasses.replace(w.w, window_fence_id="X%d" % i); f = dataclasses.replace(nd, request_id="x%d" % i, window_fence_id=ident.window_fence_id, created_ts=None, **over)
        w.g.final_store.resolve(f.request_id, ident, lambda f=f: f); got = cc(w.g.complete_non_delivery_authoritative, f.request_id, "FW"); assert got.endswith("_HELD") or got == "AUTHORITATIVE_COMPLETION_HEALTH_EVIDENCE_NOT_SOURCE_CONFIRMED"      # fail closed on each contradiction; the stored forgery stays readable synthetically

# =============================== first-winner admission on both stores; previous-layout records ===============================
def test_the_in_memory_store_also_keeps_the_first_admission_and_the_gateway_runs_the_same_rules_over_it():
    clock = Clock(F - 1); st = V.FinalResolutionStore(time_port=clock); i = V.FinalResolutionIdentity("FW", None, "S", "W")
    assert st.admit(i) == (F - 1, F - 1); clock.t = F + 5; assert st.admit(i) == (F - 1, F + 5) and st.admission_of(i) == F - 1                  # first writer wins; `now` is this attempt's own reading
    assert cc(V.FinalResolutionStore().admit, i) == "ADMISSION_TIME_NOT_CERTIFIED_HELD"
    g = B._gw(avail=4); g.scope_unverified_rows_fixture("TEST_LITERAL_ROWS_FIXTURE_REV1"); g.final_store = V.FinalResolutionStore(time_port=Clock(F - 1)); g.set_settlement_authority(G.SettlementPolicy(S, LAG)); j = V.FinalResolutionIdentity("FW", None, "S", "W2")
    assert cc(g.resolve_window, "rq", j, _entry(), I, I, 3, F, _health(ok=True), data_vintage_mode="REVISED") == "RESOLUTION_BEFORE_SETTLEMENT"
    g.final_store._time.t = T; nd = g.resolve_window("rq", j, _entry(), I, I, 3, F, _health(ok=True), data_vintage_mode="REVISED"); assert nd.admission.admitted_at == F - 1 and nd.created_ts is not None

@pytest.mark.parametrize("c", CONS)
def test_a_second_process_that_never_recovered_adopts_the_stored_first_admission_instead_of_minting_its_own(c):
    w = W(c); w.at(F - 1); cc(w.call)
    other = w.make(w.raw); w.at(F + 7)                                                                                           # a fresh process over the SAME durable store, memory empty, no recover()
    assert cc(w.call, other) == "RESOLUTION_BEFORE_SETTLEMENT" and other.final_store.admission_of(w.w) == F - 1                  # the put collided; the stored record won; the window is still TIMELY
    assert w.at(T).call(other).admission.admitted_at == F - 1

@pytest.mark.parametrize("c", CONS)
def test_a_record_in_the_previous_layout_decodes_unchanged_is_never_relabelled_and_cannot_acquire_the_new_facts(c):
    import json
    w = W(c); w.at(F - 1); cc(w.call); nd = w.at(T).call(); key = [k for k in w.raw._d if k.startswith("final-resolution/id/")][0]
    d = json.loads(w.raw._d[key][0]); [d["outcome"]["f"].pop(n) for n in ("rules_revision", "admission", "health_currentness", "outage_basis", "source_conflicts", "due_point", "outage_reported_at", "request_semantics")]
    w.raw._d[key] = (json.dumps(d, sort_keys=True, separators=(",", ":")).encode(),) + tuple(w.raw._d[key][1:])      # the same decision as an earlier writer stored it
    g2 = w.restart(); back = g2.final_store.outcome_for(w.w)
    assert back == dataclasses.replace(nd, rules_revision=None, admission=None, health_currentness=None, outage_basis=None, source_conflicts=None, due_point=None, outage_reported_at=None) and g2.final_store.evaluations == 0      # decodes with the new facts NOT RECORDED
    assert g2.complete_non_delivery(w.rid, c, **SYN).status == V.REJECTED and g2.complete_non_delivery_authoritative(w.rid, c).authoritative      # original interpretation and original authority (it never relied on the new facts); nothing was rewritten

# =============================== the actual consumers: FW receiver and ML row builder read the new final outcomes unchanged ===============================
def _fresh_outcomes(c):
    """(window, late outcome, outage outcome, plain non-delivery) for consumer c, each a separate window decided through the settlement route."""
    late = W(c); late.at(F); cc(late.call); l = late.at(T).call()
    out, src = _ow(c); out.at(F - 1); cc(out.call); src.down = True; o = out.at(T).call()
    plain = W(c); plain.at(F - 1); cc(plain.call); p = plain.at(T).call()
    return (late, l), (out, o), (plain, p)

def test_the_fw_receiver_refuses_every_new_final_non_delivery_with_its_own_reason_and_rejects_another_consumers_copy():
    from stage_a.fw import receiver as FWR
    for (w, nd), reason in zip(_fresh_outcomes("FW"), (G.LATE_ADMISSION_REASON, G.HEALTH_OUTAGE_REASON, "DATA_VINTAGE_MODE_MISMATCH")):
        with pytest.raises(Refusal) as e: FWR.receive_verified(nd, _entry(), I, I, B.T, w.g)
        assert e.value.code == "NON_DELIVERY" and reason in str(e.value)                                                         # no delivery, no relabel: the Gateway's own stored reason reaches the consumer
        forged = dataclasses.replace(nd, reason="HEALTH_UNACCEPTABLE")
        with pytest.raises(Refusal) as e2: FWR.receive_verified(forged, _entry(), I, I, B.T, w.g)
        assert e2.value.code == "OUTCOME_NOT_FROM_GATEWAY"                                                                       # a doctored copy of a final outcome is not the stored immutable one

def test_the_ml_row_builder_excludes_a_required_row_on_each_new_final_non_delivery_and_never_includes_it():
    from stage_a.ml import receiver as ML
    tag = ("ENUM", "EXCLUSION", "NOT_DELIVERED")
    for (w, nd), reason in zip(_fresh_outcomes("ML"), (G.LATE_ADMISSION_REASON, G.HEALTH_OUTAGE_REASON, "DATA_VINTAGE_MODE_MISMATCH")):
        row = ML.build_row("r", R("gen"), [_entry()], [nd], w.g, "ORIGINAL_AS_OBSERVED", ("ENUM", "ELIG", "OK"), lambda o: tag, tables=B.T)
        assert row.included is False
        assert cc(ML.build_row, "r", R("gen"), [_entry()], [dataclasses.replace(nd, reason="STALE_WATERMARK")], w.g, "ORIGINAL_AS_OBSERVED", ("ENUM", "ELIG", "OK"), lambda o: tag, tables=B.T) == "OUTCOME_NOT_FROM_GATEWAY"
