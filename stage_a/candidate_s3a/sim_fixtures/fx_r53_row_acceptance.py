"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r53_row_acceptance.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
import hashlib, json, struct
from stage_a.schema import independent as X
from stage_a.schema.encoding import Ref
from stage_a.schema.candidate_code_tables import candidate_tables
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.materialization import row_store as RS
from .fx_r53_state_rows import SCHEMA, FIXED, H
T = candidate_tables()
def R(t, n): return Ref(t, n.encode(), b"v1", None)
FX = dict(FIXED, step_class_ref=R("STEP_CLASS_SET_REF", "sc"), speculation_mode="OFF")
def kw(i, origin=False): return dict(step_index=i, event_time=1000 + i, input_refs_and_hashes=((R("INPUT_REF", "in%d" % i), H),), **({"state_origin_ref": R("STATE_ORIGIN_REF", "o")} if origin else {}))
class Time:
    def __init__(self, start=100, hook=None): self.n = start; self.calls = 0; self.hook = hook
    def mint(self):
        self.calls += 1; self.n += 1
        if self.hook: self.hook(self.calls)
        return self.n
class CP:                                                         # SIM commit-point rule (NOT source-defined)
    def derive(self, h): return hashlib.sha256(b"SIM" + h.encode()).digest()[:16]
def _ref_step(prior, inputs):
    acc_ = (0.0 if prior is None else prior["acc"]) + inputs["x"]; return {"acc": acc_, "vec": [acc_, acc_ * 2.0]}
def _i_enc(st): return struct.pack(">3d", st["acc"], *st["vec"])
def _i_dec(b): v = struct.unpack(">3d", b); return {"acc": v[0], "vec": [v[1], v[2]]}
def evidence_for(a, h, gate_check=None):
    """ACTUAL independent verification of the stored row against its stored predecessor; returns (result, evidence ref naming it)."""
    row = a._rows.load(h); pred = None if row.predecessor_row_hash is None else a._rows.load(row.predecessor_row_hash.hex()); xs = {"in0": 1.0, "in1": 2.0, "in2": 4.0}
    res = VR.verify_row_step(row=row, predecessor=pred, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc,
        resolve_inputs=lambda d: {"declared": [(r, hh, xs[r.target_id.decode()]) for r, hh in d]}, input_symbols={"x": 0},
        recompute_row_hash=lambda r: X.row_hash(RS.independent_dict(T, r), T.enums).hex(), expect_row_hash=h, schema_registry=lambda v: __import__('copy').deepcopy(SCHEMA), gate_dependency_check=gate_check)
    return res, Ref("VERIFICATION_EVIDENCE_REF", b"row-step", b"v1", bytes.fromhex(res.result_hash))
def acc(a, h, **kw):
    res, ev = evidence_for(a, h, kw.pop("gate_check", None))
    d = dict(verification_result=res, verification_evidence_ref=ev, currentness_state="CURRENT", status_event="PUBLISHABLE"); d.update(kw)
    return a.accept(h, **d)
