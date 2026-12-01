"""R56 gated row PUBLICATION correlation (Parent p236-243; Typed Annex p415-416). `RowPublication.gate_correlation` is called by `_derive` before a gated/ungated accepted record is turned into a status fact. The relation port is the same labelled TEST relation the acceptor used (no source-defined ref<->GATE_DEPENDENCY_HASH relation is adopted)."""
import json, pytest
from stage_a.errors import Refusal
from stage_a.tracker import row_publication as RP
from tests.trk_stage_a.test_r56_gated_acceptance import setup, acc
def rp(rel): return RP.RowPublication(object(), object(), object(), object(), object(), gate_dependency_relation=rel)
def test_correlation_positive_negative_and_restoration_over_real_accepted_gated_and_ungated_rows():
    s, js, rows, out, a, recs, ref_of, g, gh, _ = setup(); good = ref_of(recs[0]); acc(a, gh, gate_dependency_transition_ref=good)
    rel = lambda ref, row: any(r.record_hash == ref.target_id.hex() and json.loads(r.body_json)["row_content_hash"] == row.gate_dependency_hash.hex() for r in js.journal(__import__("stage_a.tracker.row_acceptance", fromlist=["x"]).row_namespace(rows.load(row.gate_dependency_hash.hex()))).read_from(1))
    gated = rows.load(gh); off = rows.load(out[0][1].row_hash)
    rp(rel).gate_correlation(gated, gh, good); rp(None).gate_correlation(off, out[0][1].row_hash, None)                       # genuine gated + relation / ungated without a ref and without any port (unaffected)
    for r, row, h, ref, code in ((rp(rel), gated, gh, None, "ROW_PUBLICATION_GATE_REF_INCONSISTENT_WITH_SPECULATION_MODE"), (rp(rel), off, "o", good, "ROW_PUBLICATION_GATE_REF_INCONSISTENT_WITH_SPECULATION_MODE"), (rp(None), gated, gh, good, "ROW_PUBLICATION_GATE_RELATION_NOT_SUPPLIED_HELD"),
                                 (rp(rel), gated, gh, ref_of(recs[1]), "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED"), (rp(lambda a, b: 1), gated, gh, good, "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED"), (rp(lambda a, b: (_ for _ in ()).throw(RuntimeError())), gated, gh, good, "ROW_PUBLICATION_GATE_RELATION_PORT_RAISED")):
        with pytest.raises(Refusal) as e: r.gate_correlation(row, h, ref)
        assert e.value.code == code, code
    rp(rel).gate_correlation(gated, gh, good)                                                                                  # exact restoration
    with pytest.raises(Refusal) as e: rp(3)
    assert e.value.code == "ROW_PUBLICATION_GATE_RELATION_PORT_INVALID"
