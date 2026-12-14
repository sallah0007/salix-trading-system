"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r83_recording_policy.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.candidate_s3a import sim_recording as R
P2 = (("XAUUSD", "H1"), ("XAUUSD", "H4")); POL = R.SimPolicy("POLICY-SIM-1", 1, P2, "AUTOMATIC", (10, 20, 30), 25, (20,))
P2 = (("XAUUSD", "H1"), ("XAUUSD", "H4")); POL = R.SimPolicy("POLICY-SIM-1", 1, P2, "AUTOMATIC", (10, 20, 30), 25, (20,))
def ap(kind, t=None, i="AP-1", subject="", **o):
    d = dict(kind=kind, policy_ref="POLICY-SIM-1", version=1, scope=(("XAUUSD", "H1"),), approval_id=i, original_time=t, subject=subject); d.update(o); return R.Approval(**d)
