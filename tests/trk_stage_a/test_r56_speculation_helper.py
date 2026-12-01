"""R56 staging helper (Parent p23-28, Annex p20-29): ONE non-speculative staged source, own canonical inputs PUBLISHABLE, depth<=1 BEFORE a candidate exists. Existing helper only: owning-path integration (StateRowBuilder/CommittedRowChain/TypedRowRoute) is still OPEN."""
import pytest
from stage_a.errors import Refusal
from stage_a.tracker import speculation as S
SC = S.StagedCandidate
def known():
    k = {}
    for i in ("s1", "s2"): k[i] = S.admit(SC(i, S.CANONICAL_ONLY, 0), k)
    return k
def code(c, k):
    with pytest.raises(Refusal) as e: S.admit(c, k)
    return e.value.code
def test_genuine_canonical_and_one_source_positives_pass_and_the_registry_is_not_mutated():
    k = known(); n = dict(k)
    assert S.admit(SC("c0", S.CANONICAL_ONLY, 0), k).candidate_id == "c0" and S.admit(SC("c1", S.ONE_HOP, 1, ("s1",)), k).candidate_id == "c1" and k == n      # admit has no candidate-creation effect
def test_two_staged_sources_or_a_duplicated_source_is_refused_before_a_candidate_exists():
    k = known()
    assert code(SC("two", S.ONE_HOP, 1, ("s1", "s2")), k) == "ONE_HOP_NOT_EXACTLY_ONE_STAGED_SOURCE" and code(SC("dup", S.ONE_HOP, 1, ("s1", "s1")), k) == "ONE_HOP_NOT_EXACTLY_ONE_STAGED_SOURCE"
    assert "two" not in k and S.admit(SC("one", S.ONE_HOP, 1, ("s2",)), k)                                                      # restoration: the one-source form is admitted
def test_a_false_publishable_declaration_is_refused_for_canonical_only_one_source_one_hop_target_is_admitted_never_rewritten():
    k = known()
    assert code(SC("nc", S.CANONICAL_ONLY, 0, (), False), k) == "CANDIDATE_CONTENT_INPUTS_NOT_PUBLISHABLE" and S.admit(SC("nh", S.ONE_HOP, 1, ("s1",), False), k).candidate_id == "nh" and code(SC("nh2", S.ONE_HOP, 1, ("s1", "s2"), False), k) == "ONE_HOP_NOT_EXACTLY_ONE_STAGED_SOURCE"      # original one-source target with flag False is NOT refused (permitted staged input); two-source still is
    k2 = known(); k2["sf"] = SC("sf", S.CANONICAL_ONLY, 0, (), False); k2["d1"] = SC("d1", S.ONE_HOP, 1, ("s1",)); assert code(SC("t", S.ONE_HOP, 1, ("sf",), False), k2) == "SPECULATIVE_SOURCE_NOT_ELIGIBLE" and code(SC("t", S.ONE_HOP, 1, ("d1",), True), k2) == "SPECULATIVE_SOURCE_NOT_ELIGIBLE"      # SOURCE flag False / depth 2 still refuse
    assert S.admit(SC("ok", S.CANONICAL_ONLY, 0, (), True), k).all_content_inputs_publishable is True
def test_malformed_candidates_are_refused_without_coercion():
    k = known()
    for bad in (SC("b", S.CANONICAL_ONLY, True), SC("b", S.ONE_HOP, 1, ["s1"]), SC("b", S.ONE_HOP, 1, "s1"), SC("", S.CANONICAL_ONLY, 0), SC("b", S.CANONICAL_ONLY, 0, (), 1), SC(3, S.CANONICAL_ONLY, 0), SC("b", S.ONE_HOP, 1, (1,)), "not-a-candidate"):
        assert code(bad, k) == "STAGED_CANDIDATE_MALFORMED"
def test_the_existing_closure_and_depth_checks_are_unchanged():
    k = known(); k["b"] = S.admit(SC("b", S.ONE_HOP, 1, ("s1",)), k)
    assert code(SC("c", S.ONE_HOP, 1, ("b",)), k) == "SPECULATIVE_SOURCE_NOT_ELIGIBLE" and code(SC("d", S.ONE_HOP, 0, ("s1",)), k) == "DEPTH_UNDERSTATED" and code(SC("e", S.ONE_HOP, 1, ("zz",)), k) == "STAGED_INPUT_UNKNOWN"
    assert S.effective_depth("b", k) == 1

# ---- owning row path: CommittedRowChain.step(staging=...) BEFORE the staged row is committed (Parent p21-29)
from stage_a.schema.encoding import Ref
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from tests.trk_stage_a.test_r53_row_acceptance import T, FX, rig, kw
from tests.trk_stage_a.test_r53_state_rows import SCHEMA, enc, dec, step_fn
def gated_chain():
    s, js, rows, out, a0 = rig(); gb = StateRowBuilder(SCHEMA, T, enc, dec, dict(FX, speculation_mode="GATED_ONE_STEP", materialization_version="gated-m"))
    return s, rows, RS.CommittedRowChain(gb, rows), bytes.fromhex(out[0][1].row_hash)
def keys(s): return sorted(s.list_prefix(""))
GOOD = lambda row: (SC("g1", S.ONE_HOP, 1, ("s1",)), {"s1": SC("s1", S.CANONICAL_ONLY, 0), "s2": SC("s2", S.CANONICAL_ONLY, 0)})
def stage(ch, dep, port): return ch.step(step_fn, None, {"x": 1.0}, staging=port, gate_dependency_hash=dep, **kw(0, origin=True))
def test_a_gated_row_is_committed_only_after_the_staging_lineage_is_admitted_and_each_negative_commits_nothing():
    s, rows, ch, dep = gated_chain(); before = keys(s)
    for port, c in ((lambda r: None, "STAGING_LINEAGE_NOT_SUPPLIED_HELD"), (lambda r: (_ for _ in ()).throw(RuntimeError()), "STAGING_LINEAGE_PORT_RAISED"), (lambda r: "x", "STAGING_LINEAGE_MALFORMED"), (lambda r: [SC("g", S.ONE_HOP, 1, ("s1",)), {}], "STAGING_LINEAGE_MALFORMED"),
                    (lambda r: (SC("g1", S.ONE_HOP, 1, ("s1", "s2")), GOOD(r)[1]), "ONE_HOP_NOT_EXACTLY_ONE_STAGED_SOURCE"), (lambda r: (SC("g1", S.ONE_HOP, 1, ("zz",)), GOOD(r)[1]), "STAGED_INPUT_UNKNOWN"),
                    (lambda r: (SC("g1", S.ONE_HOP, 1, ("s1",)), {"s1": SC("s1", S.CANONICAL_ONLY, 0, (), False)}), "SPECULATIVE_SOURCE_NOT_ELIGIBLE"),     # the DIRECTLY DEPENDENT source was invalidated/not publishable
                    (lambda r: (SC("g1", S.ONE_HOP, 1, ("b",)), {"b": SC("b", S.ONE_HOP, 1, ("s1",)), "s1": SC("s1", S.CANONICAL_ONLY, 0)}), "SPECULATIVE_SOURCE_NOT_ELIGIBLE"),                      # depth 2 closure
                    (lambda r: (SC("g1", S.CANONICAL_ONLY, 0), {}), "GATED_ROW_CANDIDATE_NOT_ONE_HOP")):
        with pytest.raises(Refusal) as e: stage(ch, dep, port)
        assert e.value.code == c and keys(s) == before, c                                                                           # NO pending row, no effect
    row, rc = stage(ch, dep, GOOD); assert rows.load(rc.row_hash) is not None and len(keys(s)) > len(before)                       # restoration: the genuine lineage commits
def test_an_unrelated_candidate_is_unaffected_ungated_rows_never_consult_the_port_and_legacy_has_no_port():
    s2, rows2, ch2, dep2 = gated_chain(); known = {"s1": SC("s1", S.CANONICAL_ONLY, 0, (), False), "s2": SC("s2", S.CANONICAL_ONLY, 0)}       # s1 invalidated; s2 unrelated
    with pytest.raises(Refusal) as e: stage(ch2, dep2, lambda r: (SC("g1", S.ONE_HOP, 1, ("s1",)), known))
    assert e.value.code == "SPECULATIVE_SOURCE_NOT_ELIGIBLE"
    row, rc = stage(ch2, dep2, lambda r: (SC("g2", S.ONE_HOP, 1, ("s2",)), known)); assert rows2.load(rc.row_hash) is not None                      # the unrelated s2-based candidate is positive
    s3, rows3, ch3, dep3 = gated_chain(); row3, rc3 = ch3.step(step_fn, None, {"x": 1.0}, gate_dependency_hash=dep3, **kw(0, origin=True)); assert rows3.load(rc3.row_hash) is not None                # legacy: no port = unchanged (a gated row still commits; the ACCEPTOR holds it)
    s4, js4, rows4, out4, a4 = rig(); off = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, dict(FX, materialization_version="off-m")), rows4); seen = []
    r4, c4 = off.step(step_fn, None, {"x": 1.0}, staging=lambda r: seen.append(r), **kw(0, origin=True)); assert seen == [] and rows4.load(c4.row_hash) is not None                          # an UNGATED row never consults the port
