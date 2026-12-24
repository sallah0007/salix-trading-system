"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r70_candidate_adapter.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
META = {"feature_id": "f1", "feature_version": "v1", "instrument": "XAUUSD", "timeframe": "H4"}
def decl(m): 
    from stage_a.composer.expression.capability import extract_opcodes
    return {"PROGRAM_CAPABILITY_CLASS": "SCALAR_CLOSED_FORM_RATIO", "OPCODE_SET_USED": extract_opcodes(m), "RESOURCE_CEILING_REF": "ceil-syn-1", "PROGRAM_REF": "prog-syn-1"}
