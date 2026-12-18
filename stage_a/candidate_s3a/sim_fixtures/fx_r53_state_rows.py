"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r53_state_rows.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
import struct, math
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
I = bytes(range(16)); H = bytes(range(32))
I = bytes(range(16)); H = bytes(range(32))
def R(n): return Ref("RULE", n.encode(), b"v1", None)
SCHEMA = [dict(COMPONENT_NAME="acc", COMPONENT_TYPE="BINARY64_SCALAR", SHAPE_RANK=0, SHAPE_DIMENSIONS=[], PUBLISHED=True),
          dict(COMPONENT_NAME="vec", COMPONENT_TYPE="FIXED_VECTOR_BINARY64", SHAPE_RANK=1, SHAPE_DIMENSIONS=[2], PUBLISHED=False)]
FIXED = dict(feature_id=I, feature_version="f1", quant_manifest_hash=H, instrument_id=I, timeframe_id=I, materialization_version="m1",
             state_schema_version="s1", logical_encoding_version="l1", arithmetic_contract_version="a1", fit_generation_ref=None,
             step_class_ref=R("sc"), speculation_mode="NONE", materializer_implementation_id=I)
def enc(st):                       # SIM codec (UNADMITTED): schema-order big-endian doubles, no framing
    d = st.as_dict(); return struct.pack(">d", d["acc"].data) + b"".join(struct.pack(">d", x) for x in d["vec"].data)
def dec(b):
    if len(b) != 24: raise Refusal("len", code="SIM_BAD_LEN")
    v = struct.unpack(">3d", b); return {"acc": v[0], "vec": [v[1], v[2]]}
def step_fn(prior, inputs):        # SIM declared program: acc += x ; vec = [acc, acc*2]
    acc = (0.0 if prior is None else prior["acc"].data) + inputs["x"]
    return {"acc": acc, "vec": [acc, acc * 2]}
