"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r84_fw_ml_bridge.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.gateway.h1_record import TypedH1
from stage_a.ml.augmented_desk import AugmentedDesk
from . import fx_r50_h1_augmented as A
from . import fx_boundaries as B
from .fx_r28_h3 import pkg, ctx
FW_ID = FI("FW", "M1", "XAUUSD", "W1")
from stage_a.fw import outcome_desk as OD2
from stage_a.gateway.v038 import FinalResolutionStore
from stage_a.ml.augmented_desk import FWReturnRecord
from stage_a.ml import receiver as R2
from .fx_boundaries import _gw, _health, _entry, I
AUGCLS = "ML_FW_AUGMENTED"
def rig(structural="pass", cls=AUGCLS, associate=True):
    """R85: the ML request is resolved WITH its H1 (so the Gateway pin holds the ISSUED class); a FW return is recorded and rebound through the real desk"""
    gw = _gw(avail=9); gw.final_store = FinalResolutionStore(); ref = B.R("lin"); g = A.FWML(); od = OD2.OutcomeSeriesDesk(gw); fw = FW_ID
    gw.resolve_window("fw-req", fw, _entry(), I, I, 3, 10, _health()); od.register_h1(TypedH1(A.h1(REQUEST_ID="fw-req")), identity=fw)
    p, c = {"pass": (pkg(), ctx()), "undetermined": (pkg(), ctx(authorized_segments=None)), "withheld": (pkg(series_id=None), ctx())}[structural]
    out = od.request("fw-req", p, c, identity=fw)
    ml = FI("ML", "MM1", "XAUUSD", "W2"); h = A.mlh1(GENERATION_AUTHORITY_CLASS=cls); bd = gw.resolve_window("ml-rq", ml, _entry(), I, I, 3, 10, _health(), consumer_h1=h)
    desk = AugmentedDesk(gw, g, od); ret = FWReturnRecord("ret1", "fw-req", "fw", ("EVIDENCE", "LINEAGE"), ref); aug = R2.AugmentedInput(ref, ref, ref, ref, bd, ref, ref, ref)
    desk.record_fw_return(ret); desk.rebind(g["ml"], aug, A.Q, return_id="ret1")
    if associate: desk.associate("ml", TypedH1(h), ml)
    return gw, g, desk, ret, aug, ml, out
