"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r76_wire_declaration.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.candidate_s3a import scalar as Z
from . import fx_r70_candidate_adapter as T
from . import fx_r70_fixtures as X
IN = lambda i, n: {"id": i, "op": "input", "name": n}
def _p(nodes, out, fits=(), ins=("x", "y")): return Z.encode_program({"inputs": list(ins), "nodes": nodes, "output": out, "fit_refs": list(fits)})
XY = [IN("nx", "x"), IN("ny", "y")]
PA = _p(XY + [{"id": "o", "op": "add", "args": ["nx", "ny"]}], "o")                                          # x+y
PB2 = _p(XY + [{"id": "a", "op": "add", "args": ["nx", "ny"]}, {"id": "o", "op": "add", "args": ["a", "nx"]}], "o")      # (x+y)+x
def man(pb): return Z.to_manifest(Z.decode_program(pb), T.META)
from stage_a.schema.encoding import Ref
from stage_a.candidate_s3a import artifact_binding as AB
SER = {"x": [2.0], "y": [3.0]}; OPSET = "OPSET-SYN-1"; CEIL2 = dict(X.SYN_CEIL, MAX_OPCODE_COUNT_PER_PROGRAM=2)
SER = {"x": [2.0], "y": [3.0]}; OPSET = "OPSET-SYN-1"; CEIL2 = dict(X.SYN_CEIL, MAX_OPCODE_COUNT_PER_PROGRAM=2)
SER = {"x": [2.0], "y": [3.0]}; OPSET = "OPSET-SYN-1"; CEIL2 = dict(X.SYN_CEIL, MAX_OPCODE_COUNT_PER_PROGRAM=2)
def ref_for(tid, h=None): return Ref("PROGRAM_REF_SYN", tid, b"v1", h if h is not None else bytes([len(tid)]) * 32)
def art(ref, pb, **kw):
    d = dict(ref_type=ref.ref_type, target_id=ref.target_id, target_version=ref.target_version, identity=ref.target_hash, program_bytes=pb, current=True, revoked=False, ceiling_ref="ceil-syn-1", ceiling_values=dict(CEIL2), operator_set_version=OPSET); d.update(kw)
    return AB.ResolvedProgramArtifact(**d)
RA, RB = ref_for(b"prog-syn-1"), ref_for(b"prog-syn-2", b"\x02" * 32)
def decl_of(pb, name): return dict(T.decl(man(pb)), PROGRAM_REF=name)
