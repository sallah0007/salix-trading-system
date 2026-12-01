"""R56: Decision Context V2 s8 / V4 E three required views over a SUPPLIED set of envelopes (derived, AUTHORITATIVE=False). No store/selection owner is decided; a correction fork is REPORTED, never resolved."""
import pytest
from stage_a.errors import Refusal
from stage_a.context import decision_context as D


def c(i, created, avail=None, **k): return dict(DECISION_CONTEXT_ID=i, CREATED_AT=created, AVAILABLE_ASOF=created if avail is None else avail, **k)


def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code


def test_as_known_then_uses_created_and_available_never_effective_and_corrections_keep_the_original():
    ctxs = [c("A", 1, EFFECTIVE_AT=0, DECISION_EFFECTIVE_AT=0), c("B", 5, CORRECTS_CONTEXT_ID="A"), c("L", 3, avail=9)]
    v = D.context_views(ctxs, 4)
    assert v["AS_KNOWN_THEN"] == ["A"] and v["AUTHORITATIVE"] is False              # B not yet created; L created but not yet available; A's effective time irrelevant
    assert D.context_views(ctxs, 9)["AS_KNOWN_THEN"] == ["A", "B", "L"]
    assert v["CURRENT_CORRECTED"]["A"] == {"tips": ["B"], "status": "SINGLE"} and v["CURRENT_CORRECTED"]["B"]["tips"] == ["B"]
    assert v["CURRENT_GOVERNING"] == ["A", "B", "L"]                                # correction does NOT remove the original from governing


def test_supersession_removes_from_governing_but_correction_chain_tips_follow_chains_and_forks_are_reported():
    v = D.context_views([c("A", 1), c("B", 2, CORRECTS_CONTEXT_ID="A"), c("B2", 3, CORRECTS_CONTEXT_ID="B"), c("S", 4, SUPERSEDES_CONTEXT_ID="A"), c("R", 5, RESPONDS_TO_CONTEXT_ID="A")], 10)
    assert v["CURRENT_GOVERNING"] == ["B", "B2", "R", "S"] and v["CURRENT_CORRECTED"]["A"]["tips"] == ["B2"]
    f = D.context_views([c("A", 1), c("B", 2, CORRECTS_CONTEXT_ID="A"), c("D", 3, CORRECTS_CONTEXT_ID="A")], 10)["CURRENT_CORRECTED"]["A"]
    assert f == {"tips": ["B", "D"], "status": "AMBIGUOUS_FORK"}                      # no tip is chosen
    assert D.context_views([c("A", 1), c("R", 2, RESPONDS_TO_CONTEXT_ID="A")], 10)["CURRENT_GOVERNING"] == ["A", "R"]      # responds-to affects no view


def test_malformed_sets_fail_closed():
    assert code(D.context_views, [c("A", 1), c("A", 2)], 5) == "CONTEXT_ID_MISSING_OR_DUPLICATE"
    assert code(D.context_views, [dict(CREATED_AT=1, AVAILABLE_ASOF=1)], 5) == "CONTEXT_ID_MISSING_OR_DUPLICATE"
    assert code(D.context_views, [c("B", 2, CORRECTS_CONTEXT_ID="NOPE")], 5) == "CONTEXT_LINEAGE_TARGET_UNKNOWN"
    assert code(D.context_views, [c("A", 5), c("B", 2, CORRECTS_CONTEXT_ID="A")], 9) == "CONTEXT_LINEAGE_CREATED_BEFORE_TARGET"
    assert code(D.context_views, [c("A", 1, CORRECTS_CONTEXT_ID="B"), c("B", 1, CORRECTS_CONTEXT_ID="A")], 9) == "CONTEXT_LINEAGE_CYCLE"
    assert code(D.context_views, [c("A", 1, SUPERSEDES_CONTEXT_ID="A")], 9) == "CONTEXT_LINEAGE_SELF_REFERENCE"
    assert code(D.context_views, [c("A", 1)], True) == "AS_OF_TIMESTAMP_MALFORMED"
    assert code(D.context_views, [c("A", 1), c("B", "x", CORRECTS_CONTEXT_ID="A")], 5) == "AS_OF_TIMESTAMP_MALFORMED"


def test_generator_that_mutates_a_prior_yielded_envelope_cannot_mix_bases_views_use_the_snapshots_as_yielded():
    a = c("A", 1)
    def gen():
        yield a
        a["DECISION_CONTEXT_ID"] = "B"; a["AVAILABLE_ASOF"] = 999                 # mutate the SAME live dict after it was yielded
        yield c("B", 2)
    v = D.context_views(gen(), 10)
    assert v["AS_KNOWN_THEN"] == ["A", "B"] and sorted(v["CURRENT_CORRECTED"]) == ["A", "B"] and v["CURRENT_GOVERNING"] == ["A", "B"]   # exactly the as-yielded snapshots, one coherent population
    assert a["DECISION_CONTEXT_ID"] == "B"                                          # caller's own object is untouched by the helper


def test_generator_lineage_mutation_after_yield_is_ignored_and_source_is_consumed_once():
    a, b = c("A", 1), c("B", 2, CORRECTS_CONTEXT_ID="A")
    n = {"it": 0}
    class Once:
        def __iter__(self): n["it"] += 1; assert n["it"] == 1; return iter([a, b])
    v = D.context_views(Once(), 10); assert n["it"] == 1
    def gen():
        yield a; yield b; a["SUPERSEDES_CONTEXT_ID"] = "B"
    assert D.context_views(gen(), 10)["CURRENT_GOVERNING"] == ["A", "B"]            # late supersession edit on a yielded dict is not seen
    assert v["CURRENT_CORRECTED"]["A"]["tips"] == ["B"]


def test_stable_own_duplicate_fork_and_source_immutability_controls_and_non_dict_refused():
    src = [c("A", 1), c("B", 2, CORRECTS_CONTEXT_ID="A"), c("D", 3, CORRECTS_CONTEXT_ID="A")]
    import copy; before = copy.deepcopy(src)
    assert D.context_views(iter(src), 10)["CURRENT_CORRECTED"]["A"]["status"] == "AMBIGUOUS_FORK" and src == before
    assert code(D.context_views, iter([c("B", 2), c("B", 3)]), 5) == "CONTEXT_ID_MISSING_OR_DUPLICATE"
    assert code(D.context_views, ["A"], 5) == "CONTEXT_ID_MISSING_OR_DUPLICATE"
