"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r50_status_emitter.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
MAP = {"CANONICAL_ACCEPTED": "SIM_CUR"}                       # TEST mapping supplied by the test; nothing in the repository defines one
def boundary(**o):
    d = {k: "x" for k in ("SUBJECT_TYPE", "MACHINE_REASON_CODE", "MACHINE_REASON_CODE_VERSION", "DECISION_CONTEXT_ID", "AUTHORITY_STATE")}
    d.update(PRIOR_STATE="TEST_INITIAL_STATE", CREATED_AT=1, AVAILABLE_ASOF=1, EFFECTIVE_AT=1, RELATED_EVIDENCE_REFS=["e"]); d.update(o); return d
AUD = dict(actor_service_identity="svc", idempotency_key="k1", epoch_fence=1, decision_accepted_timestamp=5, available_as_of=5, evidence_refs=("r",))
