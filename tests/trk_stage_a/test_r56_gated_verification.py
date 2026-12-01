"""R56 gated row INDEPENDENT VERIFICATION (Typed Annex p357-358 / p415-416: GATE_DEPENDENCY_HASH required IFF gated; Parent p236-243 acceptance binds the accepted gate dependency). `verify_row_step` now carries the gated condition: presence IFF gated is checked directly; the VALUE relation between the hash and an accepted dependency is source-owned, so only a SUPPLIED `gate_dependency_check(row)` can decide it - a gated row with no such port is INSUFFICIENT_EVIDENCE (never PASS on presence alone). No hash equality, norm or opcode is invented; the test relation is labelled TEST. Ungated rows never consult the port."""
import dataclasses, json, pytest
from stage_a.errors import Refusal
from stage_a.schema import independent as X
from stage_a.tracker import row_acceptance as RA
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.materialization import row_store as RS
from tests.trk_stage_a.test_r53_row_acceptance import T, SCHEMA, _ref_step, _i_dec, _i_enc
from tests.trk_stage_a.test_r56_gated_acceptance import setup, dep_check, acc, gated_ns_head

def verify(a, h, *, row=None, gate=None, lie=False):
    row = row or a._rows.load(h); pred = None if row.predecessor_row_hash is None else a._rows.load(row.predecessor_row_hash.hex()); xs = {"in0": 1.0, "in1": 2.0, "in2": 4.0}
    rec = (lambda r: h) if lie else (lambda r: X.row_hash(RS.independent_dict(T, r), T.enums).hex())
    return VR.verify_row_step(row=row, predecessor=pred, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc, resolve_inputs=lambda d: {"declared": [(r, hh, xs[r.target_id.decode()]) for r, hh in d]},
                              input_symbols={"x": 0}, recompute_row_hash=rec, expect_row_hash=h, schema_registry=lambda v: __import__("copy").deepcopy(SCHEMA), gate_dependency_check=gate)

def test_gated_row_never_passes_on_presence_alone_and_the_supplied_relation_decides_the_rest():
    s, js, rows, out, a, recs, ref_of, g, gh, _ = setup()
    r = verify(a, gh); assert r.status == "INSUFFICIENT_EVIDENCE" and any(x.startswith("gate_dependency_verified") for x in r.reasons)                    # no port: HELD, not PASS
    seen = []; r = verify(a, gh, gate=lambda row: seen.append(row.gate_dependency_hash) or True); assert r.status == "PASS" and seen == [g.gate_dependency_hash]       # read once
    r = verify(a, gh, gate=dep_check(a)); assert r.status == "PASS"                                                                                          # labelled TEST relation over the ACTUAL accepted dependency
    for bad in (lambda row: False, lambda row: 1, lambda row: "True", lambda row: (_ for _ in ()).throw(RuntimeError())):
        r = verify(a, gh, gate=bad); assert r.status == "FAIL" and any(x.startswith("gate_dependency_verified") for x in r.reasons)
    r = verify(a, gh, gate=lambda row: None); assert r.status == "INSUFFICIENT_EVIDENCE"                                                                     # a port with no verdict is HELD
    # the owning acceptance path: a held/failed gate verification can never be accepted, nothing is appended
    for res in (verify(a, gh), verify(a, gh, gate=lambda row: False)):
        with pytest.raises(Refusal) as e: a.accept(gh, verification_result=res, verification_evidence_ref=__import__("tests.trk_stage_a.test_r53_row_acceptance", fromlist=["x"]).EVID, currentness_state="CURRENT", status_event="PUBLISHABLE", gate_dependency_transition_ref=ref_of(recs[0]))
        assert e.value.code == "VERIFICATION_NOT_PASS" and gated_ns_head(js, g) == 0
    assert acc(a, gh, gate_dependency_transition_ref=ref_of(recs[0])).seq == 1                                                                               # restoration through the actual path

def test_ungated_rows_never_consult_the_port_and_presence_inconsistency_is_a_direct_FAIL():
    s, js, rows, out, a, recs, ref_of, g, gh, _ = setup(); h0 = out[0][1].row_hash
    seen = []; r = verify(a, h0, gate=lambda row: seen.append(1) or False); assert r.status == "PASS" and seen == [] and dict(r.subject).get("gate_dependency") is None       # OFF row: unaffected, port unread
    assert verify(a, h0).status == "PASS"
    bad_g = dataclasses.replace(g, gate_dependency_hash=None)                                                                                                 # gated without a hash (a lying hash port cannot hide it)
    r = verify(a, gh, row=bad_g, lie=True, gate=lambda row: True); assert r.status == "FAIL" and any(x.startswith("gate_presence_consistent") for x in r.reasons)
    off = rows.load(h0); bad_o = dataclasses.replace(off, gate_dependency_hash=b"\x01" * 32)                                                                  # ungated WITH a hash
    r = verify(a, h0, row=bad_o, lie=True); assert r.status == "FAIL" and any(x.startswith("gate_presence_consistent") for x in r.reasons)
    bad_len = dataclasses.replace(g, gate_dependency_hash=b"\x01" * 5); r = verify(a, gh, row=bad_len, lie=True, gate=lambda row: True); assert r.status == "FAIL" and any(x.startswith("gate_presence_consistent") for x in r.reasons)
    assert verify(a, gh, row=g, gate=lambda row: True).status == "PASS"                                                                                       # restoration
