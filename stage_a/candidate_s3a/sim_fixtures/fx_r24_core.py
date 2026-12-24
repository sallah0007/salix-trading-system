"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r24_core.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.core.tracker_core import OBS_FACTS_CANDIDATE
from .fx_boundaries import NONE_
def facts(**o):
    f = {k: k + "-v" for k in OBS_FACTS_CANDIDATE}; f.update(instrument="XAUUSD", timeframe="H4"); f.update(o); return f
def adm(c, p=b"p", av=5, v="V1", **fo): return c.admit_observation(facts(**fo), p, av, v)
def ver(c, s="K", version="1", req="REQUIRED", l2="PASS", l1="PASS", at=10, age=5, **k): c.record_verification(s, version, req, l2, l1, at, age, "verifier-1", "digest-1", **k)
