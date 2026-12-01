"""R56 gated row PUBLICATION correlation (Parent p236-243; Typed Annex p415-416). `RowPublication.gate_correlation` is called by `_derive` before a gated/ungated accepted record is turned into a status fact. The relation port is the same labelled TEST relation the acceptor used (record hash + transition hash + dependency row) (no source-defined ref<->GATE_DEPENDENCY_HASH relation is adopted)."""
import json, pytest
from stage_a.errors import Refusal
from stage_a.tracker import row_publication as RP
from tests.trk_stage_a.test_r56_gated_acceptance import setup, acc
def rp(rel): return RP.RowPublication(object(), object(), object(), object(), object(), gate_dependency_relation=rel)
def test_correlation_positive_negative_and_restoration_over_real_accepted_gated_and_ungated_rows():
    s, js, rows, out, a, recs, ref_of, g, gh, _ = setup(); good = ref_of(recs[0]); acc(a, gh, gate_dependency_transition_ref=good)
    rel = lambda ref, row: any(r.record_hash == ref.target_id.hex() and json.loads(r.body_json)["transition_hash"] == ref.target_hash.hex() and json.loads(r.body_json)["row_content_hash"] == row.gate_dependency_hash.hex() for r in js.journal(__import__("stage_a.tracker.row_acceptance", fromlist=["x"]).row_namespace(rows.load(row.gate_dependency_hash.hex()))).read_from(1))
    gated = rows.load(gh); off = rows.load(out[0][1].row_hash)
    rp(rel).gate_correlation(gated, gh, good); rp(None).gate_correlation(off, out[0][1].row_hash, None)                       # genuine gated + relation / ungated without a ref and without any port (unaffected)
    for r, row, h, ref, code in ((rp(rel), gated, gh, None, "ROW_PUBLICATION_GATE_REF_INCONSISTENT_WITH_SPECULATION_MODE"), (rp(rel), off, "o", good, "ROW_PUBLICATION_GATE_REF_INCONSISTENT_WITH_SPECULATION_MODE"), (rp(None), gated, gh, good, "ROW_PUBLICATION_GATE_RELATION_NOT_SUPPLIED_HELD"),
                                 (rp(rel), gated, gh, ref_of(recs[1]), "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED"), (rp(lambda a, b: 1), gated, gh, good, "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED"), (rp(lambda a, b: (_ for _ in ()).throw(RuntimeError())), gated, gh, good, "ROW_PUBLICATION_GATE_RELATION_PORT_RAISED")):
        with pytest.raises(Refusal) as e: r.gate_correlation(row, h, ref)
        assert e.value.code == code, code
    rp(rel).gate_correlation(gated, gh, good)                                                                                  # exact restoration
    with pytest.raises(Refusal) as e: rp(3)
    assert e.value.code == "ROW_PUBLICATION_GATE_RELATION_PORT_INVALID"

# ---- OWNING PATH: actual RowPublication.publish over the real accepted feature manifest/rows/journals of test_r53_row_publication.rig (SIM, source mapping unadmitted)
import dataclasses
from stage_a.schema.encoding import Ref
from stage_a.tracker import row_acceptance as RA
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from tests.trk_stage_a import test_r53_row_publication as P53
from tests.trk_stage_a.test_r53_row_acceptance import T, FX, CP, Time, kw, acc, SCHEMA, enc, dec, step_fn
from tests.trk_stage_a.test_boundaries import I as BI

def _world():
    r, fk, fj, path, rows, out, a, p = P53.rig(); h = [rc.row_hash for _r, rc in out]; deps = [acc(a, x) for x in h]
    def ref_of(rec): b = json.loads(rec.body_json); return Ref("CANONICAL_TRANSITION_REF", bytes.fromhex(rec.record_hash), RA.VERSION_TAG.encode(), bytes.fromhex(b["transition_hash"]))
    def rel(ref, row):                                                                                      # the SAME labelled TEST relation as the acceptor tests (record hash AND transition hash AND the dependency row); NOT source-defined
        j = r.journals.journal(RA.row_namespace(rows.load(row.gate_dependency_hash.hex())))
        return any(x.record_hash == ref.target_id.hex() and json.loads(x.body_json)["transition_hash"] == ref.target_hash.hex() and json.loads(x.body_json)["row_content_hash"] == row.gate_dependency_hash.hex() for x in (j.read_from(1) if j.head().seq else []))
    fixed = dict(FX, feature_id=bytes(range(16, 32)), feature_version=fk.feature_version, quant_manifest_hash=out[0][0].quant_manifest_hash, instrument_id=BI, timeframe_id=BI, speculation_mode="GATED_ONE_STEP")
    def gated(mv, dep_idx, ref_rec, port):
        gb = StateRowBuilder(SCHEMA, T, enc, dec, dict(fixed, materialization_version=mv)); g, gc = RS.CommittedRowChain(gb, rows).step(step_fn, None, {"x": 1.0}, gate_dependency_hash=bytes.fromhex(h[dep_idx]), **kw(0, origin=True))
        acc_ = RA.RowAcceptor(r.journals, rows, T, Time(), CP(), gate_dependency_relation=port); acc(acc_, gc.row_hash, gate_dependency_transition_ref=ref_of(ref_rec)); return gc.row_hash
    return r, fk, path, rows, h, deps, rel, gated

def test_owning_publish_gated_positive_and_every_missing_false_foreign_nonbool_raising_relation_refuses_before_the_side_append_with_restoration():
    r, fk, path, rows, h, deps, rel, gated = _world()
    good = gated("g1", 0, deps[0], rel); foreign = gated("g2", 0, deps[1], lambda ref, row: True)       # g2 was ACCEPTED with a genuine ref of ANOTHER accepted row (permissive test acceptor), so only the publication-time relation can catch it
    mk = lambda port: RP.RowPublication(path, r.journals, rows, T, r.store, gate_dependency_relation=port); head = path._sj.head()
    for port, hh, code in ((None, good, "ROW_PUBLICATION_GATE_RELATION_NOT_SUPPLIED_HELD"), (lambda a, b: False, good, "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED"), (lambda a, b: 1, good, "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED"), (lambda a, b: "True", good, "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED"),
                           (lambda a, b: (_ for _ in ()).throw(RuntimeError()), good, "ROW_PUBLICATION_GATE_RELATION_PORT_RAISED"), (rel, foreign, "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED")):
        assert P53.codeof(P53.pub, mk(port), fk, hh) == code, code; assert path._sj.head() == head and path._sj.read_from(1) == []      # refused BEFORE any side-journal append; HEAD preserved
    side = P53.pub(mk(rel), fk, good); b = json.loads(side.body_json); assert b["origin"]["row_content_hash"] == good and b["row"]["canonical_transition_ref"][3] == json.loads(r.journals.journal(RA.row_namespace(rows.load(good))).read_from(1)[0].body_json)["transition_hash"]
    proj = path.status_projection(); assert proj.authoritative and proj.simulation and path.feed(P53.gw(proj)) == 1                                  # the StatusProjection/Gateway reads the genuine gated publication
    assert P53.pub(mk(rel), fk, good) == side and len(path._sj.read_from(1)) == 1                                                                   # replay is the same record
    assert P53.codeof(P53.pub, mk(rel), fk, foreign) == "ROW_PUBLICATION_GATE_RELATION_NOT_VERIFIED" and len(path._sj.read_from(1)) == 1
    off = P53.pub(mk(None), fk, h[0], sequence=2); assert json.loads(off.body_json)["origin"]["row_content_hash"] == h[0] and len(path._sj.read_from(1)) == 2     # an OFF/unrelated row publishes with NO port, unchanged
