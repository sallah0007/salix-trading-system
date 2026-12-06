"""R56 s32: the independent row verifier binds a reference step to the row's manifest by comparing a DECLARED hash; a str subclass with forged __eq__ made a foreign manifest's step look bound. Synthetic only."""
import dataclasses
from tests.trk_stage_a import test_r53_row_step_verifier as RV
from tests.trk_stage_a.test_r55_typed_manifest_port import store
from tests.trk_stage_a.test_r56_typed_program_runtime import manifest, step_for, _verify, H
from stage_a.tracker.verification.verification_result import PASS as VPASS, FAIL as VFAIL

class AlwaysEq(str):
    def __eq__(self, o): return True
    def __ne__(self, o): return False
    __hash__ = str.__hash__

def _world():
    row = RV.chain()[0]; s = store(); own = manifest(feature_id=row.feature_id, feature_version=row.feature_version); th = s.put(own).manifest_hash
    foreign = manifest(feature_id=row.feature_id, feature_version=row.feature_version, transition_program_refs=(("t1", __import__("tests.trk_stage_a.test_schema_annex", fromlist=["R"]).R("FOREIGN")),)); fh = s.put(foreign).manifest_hash
    row = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(th))
    def res(ref):
        if ref.target_id == b"cl": return (H, lambda prior, inputs: "C0", ref)
        if ref.target_id in (b"t", b"FOREIGN"): return (H, RV.ref_step, ref)
    return row, s, own, foreign, th, fh, res

class Wrap:
    def __init__(self, step, mh): self._s = step; self.manifest_hash = mh; self.program_identities = getattr(step, "program_identities", None)
    def __call__(self, prior, inputs): return self._s(prior, inputs)

def test_forged_equality_hash_does_not_bind_a_foreign_manifest_step():
    row, s, own, foreign, th, fh, res = _world()
    assert _verify(row, step_for(own, program_resolver=res), th, s).status == VPASS                       # positive control
    f = _verify(row, step_for(foreign, program_resolver=res), th, s); assert f.status == VFAIL             # foreign refused
    forged = Wrap(step_for(foreign, program_resolver=res), AlwaysEq(fh))
    r = _verify(row, forged, th, s); assert r.status == VFAIL and ("reference_programs_bound_to_row_manifest", False) in r.checks
