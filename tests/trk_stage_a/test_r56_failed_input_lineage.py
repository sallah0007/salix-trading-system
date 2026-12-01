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
