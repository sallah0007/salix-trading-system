"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r53_real_assembly_base.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from .fx_r50_status_emitter import boundary, AUD
EM = lambda: dict(boundary_evidence=boundary(), context_known=True, audit_fields=AUD)
FA, FB = bytes(range(16, 32)), bytes(range(48, 64))
