"""R56 Parent V1.2 s1 p29 (rejected/failed speculative input invalidates ONLY directly dependent staged work PROVEN BY LINEAGE; no recursive fan-out), through the EXISTING owning routes: `CommittedRowChain.step(failed_inputs=...)` (before commit), `RowAcceptor(failed_input_check=...)` (before acceptance time mint/append), `RowPublication.gate_correlation` (before publication). The lineage is an OPTIONAL SUPPLIED readback; absent = legacy unchanged; unreadable = HELD; no invalidation record/status/carrier is invented, immutable rows/history are untouched, nothing recursive is followed. The failed-input lineage INSTANCE is source-owned (no production supplier)."""
import pytest
from stage_a.errors import Refusal
from stage_a.tracker import speculation as S, row_acceptance as RA, row_publication as RP
from tests.trk_stage_a.test_r56_speculation_helper import SC, gated_chain, keys, GOOD, stage
from tests.trk_stage_a.test_r53_row_acceptance import T, CP, Time, evidence_for
from tests.trk_stage_a.test_r56_gated_acceptance import setup, dep_check, gated_ns_head
from tests.trk_stage_a.test_r53_state_rows import step_fn
from tests.trk_stage_a.test_r53_row_acceptance import kw

def boom(r): raise RuntimeError()
def test_staging_stops_only_the_directly_dependent_candidate_before_commit_and_unrelated_work_is_unaffected():
    s, rows, ch, dep = gated_chain(); before = keys(s)
    def go(fi, port=GOOD): return ch.step(step_fn, None, {"x": 1.0}, staging=port, failed_inputs=fi, gate_dependency_hash=dep, **kw(0, origin=True))
    with pytest.raises(Refusal) as e: go(lambda r: ("s1",))                                                    # g1's declared source s1 failed -> directly dependent
    assert e.value.code == "STAGED_CANDIDATE_DEPENDS_ON_FAILED_INPUT" and keys(s) == before                      # same world: NO pending row, no effect
    with pytest.raises(Refusal) as e: go(lambda r: ("g1",))                                                    # the candidate itself reported failed
    assert e.value.code == "STAGED_CANDIDATE_DEPENDS_ON_FAILED_INPUT" and keys(s) == before
    for fi, c in ((lambda r: None, "STAGING_FAILED_INPUT_LINEAGE_HELD"), (boom, "STAGING_FAILED_INPUT_PORT_RAISED"), (lambda r: ["s1"], "STAGING_FAILED_INPUT_RESULT_MALFORMED"), (lambda r: ("",), "STAGING_FAILED_INPUT_RESULT_MALFORMED"), (lambda r: (1,), "STAGING_FAILED_INPUT_RESULT_MALFORMED"),
                  (lambda r: "s1", "STAGING_FAILED_INPUT_RESULT_MALFORMED"), (lambda r: ("zz",), "STAGED_INPUT_UNKNOWN")):
        with pytest.raises(Refusal) as e: go(fi)
        assert e.value.code == c and keys(s) == before, c
    row, rc = go(lambda r: ("s2",)); assert rows.load(rc.row_hash) is not None                                  # s2 failed but g1 depends only on s1: UNRELATED, unaffected (no fan-out)
    s2, rows2, ch2, dep2 = gated_chain()
    row, rc = ch2.step(step_fn, None, {"x": 1.0}, staging=GOOD, failed_inputs=lambda r: (), gate_dependency_hash=dep2, **kw(0, origin=True)); assert rows2.load(rc.row_hash) is not None            # nothing failed
    s3, rows3, ch3, dep3 = gated_chain(); row, rc = ch3.step(step_fn, None, {"x": 1.0}, staging=GOOD, gate_dependency_hash=dep3, **kw(0, origin=True)); assert rows3.load(rc.row_hash) is not None      # legacy: no readback supplied = unchanged

def acceptor(js, rows, a0, port):
    return RA.RowAcceptor(js, rows, T, a0._time, CP(), gate_dependency_relation=lambda ref, row: True, failed_input_check=port)      # the gate relation is a labelled TEST True here: the failed-input route is what is under test
def test_acceptance_refuses_a_gated_row_with_a_failed_direct_input_with_no_effect_and_unrelated_rows_are_unaffected():
    s, js, rows, out, a, recs, ref_of, g, gh, a0 = setup(); ref = ref_of(recs[0]); head = gated_ns_head(js, g)
    seen = []
    def accept(port, h=gh, **k):
        a2 = acceptor(js, rows, a0, port); res, ev = evidence_for(a2, h, dep_check(a2) if h == gh else None)
        return a2.accept(h, verification_result=res, verification_evidence_ref=ev, currentness_state="CURRENT", status_event="PUBLISHABLE", **k)
    for port, c in ((lambda r: True, "GATED_ROW_DEPENDS_ON_FAILED_SPECULATIVE_INPUT"), (lambda r: None, "GATED_ROW_FAILED_INPUT_LINEAGE_HELD"), (boom, "GATED_ROW_FAILED_INPUT_PORT_RAISED"), (lambda r: 1, "GATED_ROW_FAILED_INPUT_RESULT_MALFORMED"), (lambda r: "False", "GATED_ROW_FAILED_INPUT_RESULT_MALFORMED")):
        with pytest.raises(Refusal) as e: accept(port, gate_dependency_transition_ref=ref)
        assert e.value.code == c and gated_ns_head(js, g) == head, c                                            # SAME journal before/after: nothing appended, no time minted for it
    with pytest.raises(Refusal) as e: RA.RowAcceptor(js, rows, T, a0._time, CP(), failed_input_check=3)
    assert e.value.code == "FAILED_INPUT_CHECK_PORT_INVALID"
    r = accept(lambda r: seen.append(r.speculation_mode) or False, gate_dependency_transition_ref=ref); assert r.seq == 1 and seen == ["GATED_ONE_STEP"]       # restoration: no failed input -> accepted, port read once
    n = []                                                                                                      # an UNRELATED ungated OFF row (the port is never consulted for it)
    s2, js2, rows2, out2, a02 = __import__("tests.trk_stage_a.test_r53_row_acceptance", fromlist=["rig"]).rig(); a3 = RA.RowAcceptor(js2, rows2, T, a02._time, CP(), failed_input_check=lambda r: n.append(1) or True)
    res, ev = evidence_for(a3, out2[0][1].row_hash); rec = a3.accept(out2[0][1].row_hash, verification_result=res, verification_evidence_ref=ev, currentness_state="CURRENT", status_event="PUBLISHABLE"); assert rec.seq == 1 and n == []

def test_publication_refuses_a_gated_accepted_row_whose_direct_input_failed_and_ungated_rows_never_consult_the_port():
    s, js, rows, out, a, recs, ref_of, g, gh, a0 = setup(); ref = ref_of(recs[0])
    def rp(port): return RP.RowPublication(object(), object(), object(), object(), object(), gate_dependency_relation=lambda r, row: True, failed_input_check=port)
    rp(lambda r: False).gate_correlation(g, gh, ref)                                                            # genuine: passes
    for port, c in ((lambda r: True, "GATED_ROW_DEPENDS_ON_FAILED_SPECULATIVE_INPUT"), (lambda r: None, "GATED_ROW_FAILED_INPUT_LINEAGE_HELD"), (boom, "GATED_ROW_FAILED_INPUT_PORT_RAISED"), (lambda r: 0, "GATED_ROW_FAILED_INPUT_RESULT_MALFORMED")):
        with pytest.raises(Refusal) as e: rp(port).gate_correlation(g, gh, ref)
        assert e.value.code == c, c
    n = []; off = rows.load(out[0][1].row_hash); rp(lambda r: n.append(1) or True).gate_correlation(off, out[0][1].row_hash, None); assert n == []
    with pytest.raises(Refusal) as e: RP.RowPublication(object(), object(), object(), object(), object(), failed_input_check="x")
    assert e.value.code == "ROW_PUBLICATION_FAILED_INPUT_PORT_INVALID"
    rp(lambda r: False).gate_correlation(g, gh, ref)                                                            # restoration


# ---- Root #306: an explicit failed-input opt-in can never silently become the legacy no-lineage commit
from tests.trk_stage_a import test_r56_typed_staging as TS
def _plain(failed, staging):
    s, rows, ch, dep = gated_chain(); before = keys(s)
    return s, rows, before, lambda fi=failed, st=staging: ch.step(step_fn, None, {"x": 1.0}, **({} if st is Ellipsis else {"staging": st}), failed_inputs=fi, gate_dependency_hash=dep, **kw(0, origin=True))
def _typed():
    w, ch = TS.world(); before = w.keys()
    return w, w.rows, before, lambda fi, st=Ellipsis: ch.step_typed(w.route, None, {"x": 1.0}, **({} if st is Ellipsis else {"staging": st}), failed_inputs=fi, gate_dependency_hash=TS.DEP, **kw(0, origin=True)), (lambda: w.keys())
def test_explicit_failed_inputs_without_the_staging_lineage_is_HELD_never_the_legacy_commit_plain_and_typed():
    for mk in ("plain", "typed"):
        if mk == "plain":
            s, rows, before, go = _plain(None, None); keysof = lambda s=s: keys(s); calls = []; failed = lambda r: calls.append(1) or ("s1",)
            run = lambda st: go(failed, st)
        else:
            w, rows, before, go, keysof = _typed(); calls = []; failed = lambda r: calls.append(1) or ("s1",)
            run = lambda st: go(failed, st)
        for st, c in ((Ellipsis, "STAGING_LINEAGE_NOT_SUPPLIED_HELD"), (None, "STAGING_LINEAGE_NOT_SUPPLIED_HELD"), (lambda r: None, "STAGING_LINEAGE_NOT_SUPPLIED_HELD"), (boom, "STAGING_LINEAGE_PORT_RAISED"), (lambda r: "x", "STAGING_LINEAGE_MALFORMED")):
            with pytest.raises(Refusal) as e: run(st)
            assert e.value.code == c and keysof() == before, (mk, c)                                                        # SAME world: nothing committed, whichever way the lineage is missing
        with pytest.raises(Refusal) as e: run(GOOD)                                                                         # genuine lineage + the failed ('s1',) = the ACTUAL direct dependent: stopped
        assert e.value.code == "STAGED_CANDIDATE_DEPENDS_ON_FAILED_INPUT" and keysof() == before
        with pytest.raises(Refusal) as e: go(lambda r: ("zz",), GOOD)                                                       # foreign/unknown failed id: refused, not 'no failed input'
        assert e.value.code == "STAGED_INPUT_UNKNOWN" and keysof() == before
        row, rc = go(lambda r: ("s2",), GOOD); assert rows.load(rc.row_hash) is not None and len(keysof()) > len(before)    # unrelated failed input: the dependent proceeds
def test_restoration_empty_failed_set_and_legacy_and_OFF_rows_are_unchanged_plain_and_typed():
    s, rows, ch, dep = gated_chain(); before = keys(s)
    with pytest.raises(Refusal): ch.step(step_fn, None, {"x": 1.0}, failed_inputs=lambda r: (), gate_dependency_hash=dep, **kw(0, origin=True))     # opt-in without lineage: held even when nothing failed
    assert keys(s) == before
    row, rc = ch.step(step_fn, None, {"x": 1.0}, staging=GOOD, failed_inputs=lambda r: (), gate_dependency_hash=dep, **kw(0, origin=True)); assert rows.load(rc.row_hash) is not None      # restoration: lineage + empty failed set commits
    s2, rows2, ch2, dep2 = gated_chain(); row, rc = ch2.step(step_fn, None, {"x": 1.0}, gate_dependency_hash=dep2, **kw(0, origin=True)); assert rows2.load(rc.row_hash) is not None            # no port at all: legacy unchanged
    from tests.trk_stage_a.test_r53_row_acceptance import rig, FX
    from stage_a.tracker.materialization import row_store as RS
    from stage_a.tracker.materialization.state_rows import StateRowBuilder
    from tests.trk_stage_a.test_r53_state_rows import SCHEMA, enc, dec
    s4, js4, rows4, out4, a4 = rig(); off = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, dict(FX, materialization_version="off-m")), rows4); seen = []
    r4, rc4 = off.step(step_fn, None, {"x": 1.0}, failed_inputs=lambda r: seen.append(1) or ("s1",), **kw(0, origin=True)); assert rows4.load(rc4.row_hash) is not None and seen == []      # OFF row: never consults the port
    w, ch3 = TS.world(); before3 = w.keys()
    with pytest.raises(Refusal) as e: ch3.step_typed(w.route, None, {"x": 1.0}, failed_inputs=lambda r: (), gate_dependency_hash=TS.DEP, **kw(0, origin=True))
    assert e.value.code == "STAGING_LINEAGE_NOT_SUPPLIED_HELD" and w.keys() == before3
    row, rc = ch3.step_typed(w.route, None, {"x": 1.0}, staging=TS.GOOD, failed_inputs=lambda r: (), gate_dependency_hash=TS.DEP, **kw(0, origin=True)); assert w.rows.load(rc.row_hash) is not None

# ---- the ACTUAL RowPublication.publish for the failed-input port (not only gate_correlation)
def test_actual_publish_refuses_a_gated_row_with_a_failed_direct_input_before_any_side_append_and_the_genuine_row_and_OFF_rows_publish():
    import json
    from tests.trk_stage_a import test_r53_row_publication as P53
    from tests.trk_stage_a.test_r56_gated_publication import _world
    r, fk, path, rows, h, deps, rel, gated = _world(); good = gated("g1", 0, deps[0], rel)
    mk = lambda port, st=None: RP.RowPublication(path, r.journals, rows, T, r.store, gate_dependency_relation=rel, failed_input_check=port, failed_input_status=st); head = path._sj.head()
    for port, c in ((lambda x: True, "GATED_ROW_DEPENDS_ON_FAILED_SPECULATIVE_INPUT"), (lambda x: None, "GATED_ROW_FAILED_INPUT_LINEAGE_HELD"), (boom, "GATED_ROW_FAILED_INPUT_PORT_RAISED"), (lambda x: 1, "GATED_ROW_FAILED_INPUT_RESULT_MALFORMED")):
        assert P53.codeof(P53.pub, mk(port), fk, good) == c, c; assert path._sj.head() == head and path._sj.read_from(1) == []        # refused BEFORE any side-journal append; same HEAD
    side = P53.pub(mk(lambda x: False), fk, good); assert json.loads(side.body_json)["origin"]["row_content_hash"] == good and len(path._sj.read_from(1)) == 1         # restoration: no failed input publishes
    n = []; off = P53.pub(mk(lambda x: n.append(1) or True), fk, h[0], sequence=2); assert json.loads(off.body_json)["origin"]["row_content_hash"] == h[0] and n == [] and len(path._sj.read_from(1)) == 2     # unrelated OFF row: never consulted

# ---- Root #117: the source-defined NON-AUTHORITATIVE candidate-status event (Annex p361-370) is the evidence carrier; every value is SUPPLIED
from stage_a.tracker import candidate_status as CS
def test_failed_input_stop_records_a_non_authoritative_candidate_status_event_bound_to_the_row_hash_with_only_supplied_values():
    s, js, rows, out, a, recs, ref_of, g, gh, a0 = setup(); ref = ref_of(recs[0]); head = gated_ns_head(js, g); ev_log = []
    src = lambda row: ("SUPPLIED-TEST-ROW-KEY-TYPE", "SUPPLIED-TEST-REASON", 12345)
    def accept(port, status, **k):
        a2 = RA.RowAcceptor(js, rows, T, a0._time, CP(), gate_dependency_relation=lambda r, row: True, failed_input_check=port, failed_input_status=status); res, e = evidence_for(a2, gh, dep_check(a2))
        return a2.accept(gh, verification_result=res, verification_evidence_ref=e, currentness_state="CURRENT", status_event="PUBLISHABLE", gate_dependency_transition_ref=ref)
    with pytest.raises(Refusal) as e: accept(lambda r: True, CS.FailedInputStatusWiring(src, ev_log.append))
    assert e.value.code == "GATED_ROW_DEPENDS_ON_FAILED_SPECULATIVE_INPUT" and gated_ns_head(js, g) == head                           # still stopped; nothing accepted
    (ev,) = ev_log; assert (ev.row_candidate_status, ev.gate_state, ev.reason_code, ev.recorded_at) == ("REJECTED", "FAILED", "SUPPLIED-TEST-REASON", 12345)
    assert ev.target_row_key.target_hash == bytes.fromhex(gh) and ev.target_row_key.target_id == bytes.fromhex(gh) and ev.AUTHORITATIVE is False         # bound to the row CONTENT HASH, not a selected string; evidence not authority
    for st, c in ((CS.FailedInputStatusWiring(lambda r: None, ev_log.append), "GATED_ROW_FAILED_STATUS_SOURCE_HELD"), (CS.FailedInputStatusWiring(boom, ev_log.append), "GATED_ROW_FAILED_STATUS_SOURCE_RAISED"),
                  (CS.FailedInputStatusWiring(src, boom), "GATED_ROW_FAILED_STATUS_SINK_RAISED"), (CS.FailedInputStatusWiring(lambda r: ("T", "", 1), ev_log.append), "CANDIDATE_STATUS_REASON_CODE_MALFORMED"),
                  (CS.FailedInputStatusWiring(lambda r: ("T", "R", True), ev_log.append), "CANDIDATE_STATUS_RECORDED_AT_MALFORMED"), (CS.FailedInputStatusWiring(lambda r: ("", "R", 1), ev_log.append), "CANDIDATE_STATUS_TARGET_ROW_KEY_MALFORMED"),
                  (CS.FailedInputStatusWiring(lambda r: ("T", "R"), ev_log.append), "CANDIDATE_STATUS_EVENT_MALFORMED")):
        n = len(ev_log)
        with pytest.raises(Refusal) as e: accept(lambda r: True, st)
        assert e.value.code == c and gated_ns_head(js, g) == head and len(ev_log) == n, c                                           # a missing/malformed supplied value is refused, never defaulted; the row is never accepted
    n = len(ev_log); assert accept(lambda r: False, CS.FailedInputStatusWiring(src, ev_log.append)).seq == 1 and len(ev_log) == n          # restoration: no failed input -> accepted, NO event
    with pytest.raises(Refusal): CS.FailedInputStatusWiring(1, ev_log.append)
    for bad in (CS.CandidateStatusEvent(ev.target_row_key, "INVALIDATED", "FAILED", "R", 1), CS.CandidateStatusEvent(ev.target_row_key, "REJECTED", "BROKEN", "R", 1), "x"):
        with pytest.raises(Refusal): CS.validate(bad)                                                                              # no invented INVALIDATED / unknown gate state
