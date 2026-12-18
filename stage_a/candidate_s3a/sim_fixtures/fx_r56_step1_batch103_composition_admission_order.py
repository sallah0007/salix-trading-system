"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r56_step1_batch103_composition_admission_order.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
class Clock:
    """FIXTURE governed-time port (NOT a qualified Tracker clock)."""
    def __init__(s, t=0): s.t = t
    def mint(s): return s.t
class Esc:
    def __init__(s): s.ev = []
    def emit(s, e): s.ev.append(e)
