"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r81_fw_ml_matrix.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from . import fx_r81_world as W
from .fx_r53_row_route_delivery import I
def snap(w, fence):
    r = w.adapter().resolve(instrument="XAUUSD", query_asof=fence, fence=fence, timeframe="H1", held_inputs=W.HI)
    return dict(core=w.obs, resolved_manifest_hash=r["resolved_manifest_hash"], instrument_of=lambda b: "XAUUSD" if b == I else None, timeframe_of=lambda b: "H1" if b == I else None, manifest=r["manifest"])
