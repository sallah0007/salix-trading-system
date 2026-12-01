"""R56 typed staging +/-: the optional `staging=` lineage port forwarded by CommittedRowChain.step_typed (typed manifest/certification/projection route) is enforced BEFORE the commit exactly like the plain step. TEST typed programs/profile, SUPPLIED lineage; no qualified typed program and no source-defined candidate carrier."""
import pytest
from stage_a.errors import Refusal
from stage_a import tracker  # noqa
from stage_a.tracker import speculation as S
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from tests.trk_stage_a.test_r56_typed_row_route import W
from tests.trk_stage_a.test_r53_row_acceptance import T, kw, SCHEMA, enc, dec
from tests.trk_stage_a.test_r56_speculation_helper import SC
DEP = b"\x07" * 32
def world():
    w = W(); gb = StateRowBuilder(SCHEMA, T, enc, dec, dict(w.fx, speculation_mode="GATED_ONE_STEP", materialization_version="gated-m")); return w, RS.CommittedRowChain(gb, w.rows)
GOOD = lambda row: (SC("g1", S.ONE_HOP, 1, ("s1",)), {"s1": SC("s1", S.CANONICAL_ONLY, 0), "s2": SC("s2", S.CANONICAL_ONLY, 0)})
def stage(w, ch, port): return ch.step_typed(w.route, None, {"x": 1.0}, staging=port, gate_dependency_hash=DEP, **kw(0, origin=True))
def test_typed_route_commits_a_gated_row_only_after_the_staging_lineage_is_admitted_each_negative_commits_nothing_and_restoration_commits():
    w, ch = world(); before = w.keys()
    for port, c in ((lambda r: None, "STAGING_LINEAGE_NOT_SUPPLIED_HELD"), (lambda r: (_ for _ in ()).throw(RuntimeError()), "STAGING_LINEAGE_PORT_RAISED"), (lambda r: "x", "STAGING_LINEAGE_MALFORMED"),
                    (lambda r: (SC("g1", S.ONE_HOP, 1, ("s1", "s2")), GOOD(r)[1]), "ONE_HOP_NOT_EXACTLY_ONE_STAGED_SOURCE"), (lambda r: (SC("g1", S.ONE_HOP, 1, ("s1",)), {"s1": SC("s1", S.CANONICAL_ONLY, 0, (), False)}), "SPECULATIVE_SOURCE_NOT_ELIGIBLE"),
                    (lambda r: (SC("g1", S.ONE_HOP, 1, ("b",)), {"b": SC("b", S.ONE_HOP, 1, ("s1",)), "s1": SC("s1", S.CANONICAL_ONLY, 0)}), "SPECULATIVE_SOURCE_NOT_ELIGIBLE"), (lambda r: (SC("g1", S.CANONICAL_ONLY, 0), {}), "GATED_ROW_CANDIDATE_NOT_ONE_HOP")):
        with pytest.raises(Refusal) as e: stage(w, ch, port)
        assert e.value.code == c and w.keys() == before, c                                                    # no pending row on the typed route either
    row, rc = stage(w, ch, GOOD); assert w.rows.load(rc.row_hash) is not None and len(w.keys()) > len(before)
    assert row.published_projection_name == "p1"                                                              # the typed projection route was the one that produced it
def test_typed_ungated_rows_and_the_typed_route_without_a_port_are_unchanged():
    w = W(); out = w.run(); assert len(out) == 3 and all(w.rows.load(rc.row_hash) is not None for _r, rc in out)       # legacy typed route, no port
    w2, ch2 = world(); r, rc = ch2.step_typed(w2.route, None, {"x": 1.0}, gate_dependency_hash=DEP, **kw(0, origin=True)); assert w2.rows.load(rc.row_hash) is not None      # gated without a port: unchanged legacy (staging lineage not consulted)
