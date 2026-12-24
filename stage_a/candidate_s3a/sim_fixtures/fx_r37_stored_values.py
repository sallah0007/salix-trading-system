"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r37_stored_values.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
import json, hashlib
H = lambda s: hashlib.sha256(repr(s).encode()).hexdigest()
SER = [100.0 + i * 0.5 for i in range(30)]
