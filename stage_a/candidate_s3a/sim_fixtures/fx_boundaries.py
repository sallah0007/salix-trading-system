"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_boundaries.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.schema.encoding import CodeTables, Ref
from stage_a.tracker import chain_status as C
from stage_a.gateway import contracts as G
ENUMS = {"PROGRAM_CAPABILITY_CLASS": {"TRANSITION": 1}, "REFIT_MODE": {"NONE": 1}, "SPECULATION_MODE": {"OFF": 1, "GATED_ONE_STEP": 2},
         "CURRENTNESS_STATE": {"CURRENT": 1, "CATCHING_UP": 2}, "TRANSITION_STATUS_EVENT": {"ACCEPT": 1},
         "CHAIN_STATUS": {"CURRENT": 1, "CATCHING_UP": 2, "DEGRADED_NOT_CURRENT": 3, "HALTED": 4, "SUPERSEDED": 5},
         "DATA_VINTAGE_MODE": {"ORIGINAL_AS_OBSERVED": 1, "EVENTUAL": 2}, "REASON": {"NONE": 1}}
T = CodeTables(enums=ENUMS, ref_types={"R": 1})
H = bytes(range(32)); I = bytes(range(16)); J = bytes(range(16, 32)); BITS = b"\0" * 7 + b"\1"
H = bytes(range(32)); I = bytes(range(16)); J = bytes(range(16, 32)); BITS = b"\0" * 7 + b"\1"
H = bytes(range(32)); I = bytes(range(16)); J = bytes(range(16, 32)); BITS = b"\0" * 7 + b"\1"
def R(n, h=None): return Ref("R", n.encode(), b"v", h)
def _entry(opt=False, fid=I, ver="f1"):
    return G.DependencyEntry(fid, ver, G.OPTIONAL if opt else G.REQUIRED, "p", R("sc"), R("tc"), R("vp"), R("hr"), R("abs") if opt else None)
def _health(ok=True, at=4): return G.HealthSnapshot(R("hl"), at, ok)
def _row(instr=I, fid=I, avail=4, visible=4, step=3, vint="ORIGINAL_AS_OBSERVED", ver="f1"):
    return G.PublishedRow(fid, ver, H, instr, I, "m1", step, 10, "l", "p", BITS, H, R("fit"), vint, avail, visible, R("pol"), R("ct"))
def _gw(status=C.CURRENT, mvfid=I, **rowkw):
    st = C.ChainStatusAuthority(); st.append(C.StatusFact((mvfid, rowkw.get("ver", "f1"), I, I, "m1"), 1, status, 1, False))
    gw = G.SimulatedGateway(T, st, allow_uncommitted_status=True, watermark=100, allow_shape_only_health=True); gw.publish(_row(**rowkw)); return gw
NONE_ = ("ENUM", "REASON", "NONE")
