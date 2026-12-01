"""R56 BATCH 20: candidate_code_tables has no refusal sites, so refusal-removal mutation cannot reach it. These tests pin
its CONTENT (a proposal, NOT admitted: any change must be deliberate and re-reviewed) and its structural invariants.
Nothing here admits a table or assigns an identity; D3 numbering stays the author's provisional proposal."""
import hashlib, json
from stage_a.schema.candidate_code_tables import candidate_tables

SIZES = {"INPUT_SPECULATION_CLASS": 2, "PRIORITY_CLASS": 3, "PROGRAM_CAPABILITY_CLASS": 5, "REFIT_MODE": 2, "COMPONENT_TYPE": 3,
         "SPECULATION_MODE": 2, "ROW_CANDIDATE_STATUS": 5, "GATE_STATE": 4, "RESULT": 2, "FIT_GENERATION_CHECK_RESULT": 3,
         "CURRENTNESS_STATE": 5, "CHAIN_STATUS": 5, "TRANSITION_STATUS_EVENT": 1, "REQUIREMENT_CLASS": 2, "VALUE_TYPE": 2}
PIN = "b9a09c913b7d480b948937ad7c3c6c0f5c7a5e8769e74d37f50498e264ff0cb5"


def test_structure_contiguous_from_one_unique_and_zero_reserved():
    t = candidate_tables()
    assert t.provisional and t.admitted_source is None
    assert {k: len(v) for k, v in t.enums.items()} == SIZES
    for name, m in t.enums.items():
        assert sorted(m.values()) == list(range(1, len(m) + 1)), name       # 1..n, no gaps, 0 reserved/invalid
        assert len(set(m)) == len(m)
    assert sorted(t.ref_types.values()) == list(range(1, 31)) and len(t.ref_types) == 30
    assert all(n.endswith("_REF") for n in t.ref_types)


def test_chain_status_and_currentness_state_share_one_symbol_order():
    t = candidate_tables()
    assert t.enums["CHAIN_STATUS"] == t.enums["CURRENTNESS_STATE"]


def test_content_pin_any_symbol_or_number_change_is_deliberate():
    t = candidate_tables()
    got = hashlib.sha256(json.dumps([t.enums, t.ref_types], sort_keys=True).encode()).hexdigest()
    assert got == PIN
