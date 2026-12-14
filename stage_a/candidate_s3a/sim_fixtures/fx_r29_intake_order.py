"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r29_intake_order.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.composer import intake as IN
def rec(**k):
    d = dict(REQUEST_SCHEMA_VERSION="1", REQUESTER_TYPE="MANAGER", REQUESTER_ID="mgr-1", REQUEST_CLASS="GOVERNED_INTAKE_REQUEST", TARGET_CONSUMER="FORWARD_WALK", REQUEST_CONTEXT="MANUAL_CHECKUP",
             PURPOSE_STATEMENT="bounded purpose", OUTCOME_INFORMATION_ACCESS="FORBIDDEN", REQUESTED_AT=5, IDEA_ORIGIN="o", IDEA_BASIS="b", EXPECTED_DELIVERY_CONTRACT="edc1", CANDIDATE_IDENTITY="cand-1")
    for f in IN.CONSUMER_LOCAL_ORDER_FIELDS: d[f] = "x"
    d.update(k); return d
def lk(**drop): return {l: {"state": "DONE", "ref": "r-" + l} for l in IN.COMMON_LOOKUPS if l not in drop}
from stage_a.composer import order_authority as OA
SRC = "SRC-BINDING-1"
def issue(claims, r=None, l=None, **k): return OA.issue_order(claims, r or rec(), lk() if l is None else l, **dict(dict(subject_key="SUBJ-1", source_binding_hash=SRC, issued_by="MANAGER"), **k))
def br(**k): return dict(dict((f, "x") for f in IN.CONSUMER_LOCAL_ORDER_FIELDS), **dict(dict(CANDIDATE_IDENTITY="cand-1", EXPECTED_DELIVERY_CONTRACT="edc1", OUTCOME_INFORMATION_ACCESS="FORBIDDEN"), **k))
