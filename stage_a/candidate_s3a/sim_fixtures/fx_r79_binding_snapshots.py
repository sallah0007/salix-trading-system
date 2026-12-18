"""R86 SYNTHETIC FIXTURE (vendored, unchanged statements, from tests/trk_stage_a/test_r79_binding_snapshots.py at R85 head 07015e60 so that the opt-in SIM assembly runs with NO test import). NOT governed values, NOT adopted: every constant here is a test-grade placeholder (see the original comments). Isolated candidate package: no default module imports it."""
from stage_a.schema.encoding import Ref
from stage_a.candidate_s3a import scalar as Z, artifact_binding as AB
from . import fx_r76_wire_declaration as W
PA, PB2, RA, SER, OPSET, CEIL2 = W.PA, W.PB2, W.RA, W.SER, W.OPSET, W.CEIL2
RC = Ref("CEILING_REF_SYN", b"ceil-syn-1", b"c1", b"\x0c" * 32)
def art(pb=PA, ref=RA, **kw):
    d = dict(ceiling_target_version=RC.target_version, ceiling_identity=RC.target_hash); d.update(kw); return W.art(ref, pb, **d)
def cart(**kw):
    d = dict(ref_type=RC.ref_type, target_id=RC.target_id, target_version=RC.target_version, identity=RC.target_hash, current=True, revoked=False, values=dict(CEIL2)); d.update(kw); return AB.ResolvedCeilingArtifact(**d)
