"""R56 GATED row acceptance (Parent p236-243; Typed Annex p357-358, p415-416: GATE_DEPENDENCY_TRANSITION_REF required IFF gated). The row producer already requires GATE_DEPENDENCY_HASH for a gated row; RowAcceptor.accept now also requires the accepted gate-dependency transition ref and an OPTIONAL SUPPLIED relation port, BEFORE any time mint/append.
The ref<->GATE_DEPENDENCY_HASH relation below is a labelled TEST relation (the accepted dependency record's row_content_hash equals the gated row's GATE_DEPENDENCY_HASH); NO source read defines that equality and none is adopted by the code under test."""
import json
import pytest
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.tracker import row_acceptance as RA
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from tests.trk_stage_a.test_r53_row_acceptance import T, FX, rig, kw, acc as _acc, Time, CP, evidence_for
from tests.trk_stage_a.test_r53_state_rows import SCHEMA, enc, dec, step_fn

def dep_check(a):
    """labelled TEST verification-time relation: the gated row's GATE_DEPENDENCY_HASH names a stored row that has a genuine ROW_ACCEPTED record in its own namespace (no hash equality invented; the source-owned relation is supplied)."""
    def chk(row):
        dep = a._rows.load(row.gate_dependency_hash.hex()); j = a._j.journal(RA.row_namespace(dep))
        return any(json.loads(r.body_json)["row_content_hash"] == row.gate_dependency_hash.hex() for r in (j.read_from(1) if j.head().seq else []))
    return chk
def acc(a, h, **k):
    if a._rows.load(h).speculation_mode == "GATED_ONE_STEP" and "gate_check" not in k: k["gate_check"] = dep_check(a)
    return _acc(a, h, **k)

def setup(relation="TEST", time=None):
    s, js, rows, out, a0 = rig(time=time)
    def rel(ref, row):                                                                                   # labelled TEST relation over the ACTUAL accepted ROW_ACCEPTED records
        dep = rows.load(row.gate_dependency_hash.hex()); j = js.journal(RA.row_namespace(dep))
        return any(r.record_hash == ref.target_id.hex() and json.loads(r.body_json)["transition_hash"] == ref.target_hash.hex() and json.loads(r.body_json)["row_content_hash"] == row.gate_dependency_hash.hex() for r in (j.read_from(1) if j.head().seq else []))
    a = RA.RowAcceptor(js, rows, T, a0._time, CP(), gate_dependency_relation=(rel if relation == "TEST" else relation))
    recs = [acc(a, rc.row_hash) for _, rc in out]                                                        # genuine accepted OFF transitions (the dependency candidates)
    def ref_of(rec): b = json.loads(rec.body_json); return Ref("CANONICAL_TRANSITION_REF", bytes.fromhex(rec.record_hash), RA.VERSION_TAG.encode(), bytes.fromhex(b["transition_hash"]))
    gb = StateRowBuilder(SCHEMA, T, enc, dec, dict(FX, speculation_mode="GATED_ONE_STEP", materialization_version="gated-m")); ch = RS.CommittedRowChain(gb, rows)
    g, gc = ch.step(step_fn, None, {"x": 1.0}, gate_dependency_hash=bytes.fromhex(out[0][1].row_hash), **kw(0, origin=True))
    return s, js, rows, out, a, recs, ref_of, g, gc.row_hash, a0

def gated_ns_head(js, g): j = js.journal(RA.row_namespace(g)); return j.head().seq

def test_gated_positive_with_a_genuine_accepted_dependency_transition_is_recorded_and_OFF_rows_are_unaffected():
    s, js, rows, out, a, recs, ref_of, g, gh, _ = setup()
    r = acc(a, gh, gate_dependency_transition_ref=ref_of(recs[0])); b = json.loads(r.body_json); assert b["gate_dependency_transition_ref"] is not None and r.seq == 1
    assert [x.seq for x in recs] == [1, 2, 3] and all(json.loads(x.body_json)["gate_dependency_transition_ref"] is None for x in recs)      # OFF unaffected (no ref, no relation consulted)

def test_gated_without_the_transition_ref_is_refused_before_any_time_mint_or_append_and_restores():
    t = Time(); s, js, rows, out, a, recs, ref_of, g, gh, _ = setup(time=t); calls = t.calls
    with pytest.raises(Refusal) as e: acc(a, gh)
    assert e.value.code == "GATE_DEPENDENCY_TRANSITION_REF_REQUIRED_FOR_GATED_ROW"; assert t.calls == calls and gated_ns_head(js, g) == 0               # no time mint, no append
    assert acc(a, gh, gate_dependency_transition_ref=ref_of(recs[0])).seq == 1                                                               # exact restoration: the same row is accepted with the genuine ref

def test_a_genuine_but_foreign_same_output_transition_ref_is_refused_by_the_supplied_relation():
    t = Time(); s, js, rows, out, a, recs, ref_of, g, gh, _ = setup(time=t); calls = t.calls
    for foreign in (recs[1], recs[2]):                                                                                                       # genuine ACCEPTED transitions of OTHER rows
        with pytest.raises(Refusal) as e: acc(a, gh, gate_dependency_transition_ref=ref_of(foreign))
        assert e.value.code == "GATE_DEPENDENCY_RELATION_NOT_VERIFIED"
    assert t.calls == calls and gated_ns_head(js, g) == 0

def test_missing_false_nonbool_raising_relation_port_and_malformed_refs_are_HELD_or_refused_without_effects():
    for rel, code in ((None, "GATE_DEPENDENCY_RELATION_NOT_SUPPLIED_HELD"), (lambda r, w: False, "GATE_DEPENDENCY_RELATION_NOT_VERIFIED"), (lambda r, w: 1, "GATE_DEPENDENCY_RELATION_NOT_VERIFIED"), (lambda r, w: "True", "GATE_DEPENDENCY_RELATION_NOT_VERIFIED"), (lambda r, w: (_ for _ in ()).throw(RuntimeError()), "GATE_DEPENDENCY_RELATION_PORT_RAISED")):
        t = Time(); s, js, rows, out, a, recs, ref_of, g, gh, _ = setup(relation=rel, time=t); calls = t.calls
        with pytest.raises(Refusal) as e: acc(a, gh, gate_dependency_transition_ref=ref_of(recs[0]))
        assert e.value.code == code and t.calls == calls and gated_ns_head(js, g) == 0, code
    s, js, rows, out, a, recs, ref_of, g, gh, _ = setup()
    good = ref_of(recs[0])
    for bad in (object(), Ref("CANONICAL_TRANSITION_REF", good.target_id, good.target_version, None), Ref("CANONICAL_TRANSITION_REF", b"", good.target_version, good.target_hash), Ref("CANONICAL_TRANSITION_REF", good.target_id, good.target_version, b"x" * 31)):
        with pytest.raises(Refusal) as e: acc(a, gh, gate_dependency_transition_ref=bad)
        assert e.value.code == "GATE_DEPENDENCY_TRANSITION_REF_MALFORMED"
    assert gated_ns_head(js, g) == 0 and acc(a, gh, gate_dependency_transition_ref=good).seq == 1

def test_an_ungated_row_must_not_carry_a_gate_dependency_transition_ref_without_effects_and_restores():
    t = Time(); s, js, rows, out, a0 = rig(time=t); a = RA.RowAcceptor(js, rows, T, t, CP(), gate_dependency_relation=lambda r, w: True)
    s2, js2, rows2, out2, a2, recs2, ref2, *_ = setup(); h = out[0][1].row_hash; calls = t.calls
    with pytest.raises(Refusal) as e: acc(a, h, gate_dependency_transition_ref=ref2(recs2[0]))                                               # a genuine ref on an UNGATED (OFF) row
    assert e.value.code == "GATE_DEPENDENCY_TRANSITION_REF_NOT_ALLOWED_FOR_UNGATED_ROW" and t.calls == calls and js.journal(RA.row_namespace(out[0][0])).head().seq == 0
    assert acc(a, h).seq == 1                                                                                                                  # restoration: the legacy OFF acceptance is unchanged

def test_retrying_an_ALREADY_accepted_gated_row_returns_the_record_only_for_the_SAME_request_and_a_non_callable_port_is_refused():
    s, js, rows, out, a, recs, ref_of, g, gh, _ = setup(); r = acc(a, gh, gate_dependency_transition_ref=ref_of(recs[0])); head = gated_ns_head(js, g)
    assert acc(a, gh, gate_dependency_transition_ref=ref_of(recs[0])).record_hash == r.record_hash and gated_ns_head(js, g) == head          # exact replay: the SAME record, no new time/record
    # REPAIRED (was DISCLOSED): a retry that omits or changes the gate ref / currentness / status event is NOT answered with a record that does not reflect it
    for k in (dict(), dict(gate_dependency_transition_ref=ref_of(recs[1])), dict(gate_dependency_transition_ref=ref_of(recs[0]), currentness_state="CATCHING_UP"), dict(gate_dependency_transition_ref=ref_of(recs[0]), status_event="OTHER")):
        with pytest.raises(Refusal) as e: acc(a, gh, **k)
        assert e.value.code == "ROW_ACCEPTANCE_REPLAY_DIFFERS_FROM_RECORD" and gated_ns_head(js, g) == head
    res, ev = evidence_for(a, gh, dep_check(a)); other = type(ev)(ev.ref_type, b"row-step-other", ev.target_version, ev.target_hash)
    with pytest.raises(Refusal) as e: a.accept(gh, verification_result=res, verification_evidence_ref=other, currentness_state="CURRENT", status_event="PUBLISHABLE", gate_dependency_transition_ref=ref_of(recs[0]))
    assert e.value.code == "ROW_ACCEPTANCE_REPLAY_DIFFERS_FROM_RECORD" and gated_ns_head(js, g) == head
    assert acc(a, gh, gate_dependency_transition_ref=ref_of(recs[0])).record_hash == r.record_hash                                           # restoration
    with pytest.raises(Refusal) as e2: RA.RowAcceptor(js, rows, T, Time(), CP(), gate_dependency_relation=42)
    assert e2.value.code == "GATE_DEPENDENCY_RELATION_PORT_INVALID"
