"""R81 SIM chain, candidate-package half: the joint-bound evaluation of the derived inputs and the deterministic SIMULATION joint source. Lives INSIDE the isolated candidate package so no default module imports it (test_r70 default isolation). NON-AUTHORITATIVE; SIMULATION_ONLY."""
import copy
from ..errors import Refusal
from ..storage.byte_primitives import domain_hash
from . import adapter as CA, artifact_binding as AB

def evaluate(derived, *, program_bytes, meta, decl, ceiling_ref, ceiling_values, wire_declared, opcode_mapping, program_ref, operator_set_version, joint_resolver, ceiling_pin, expected_program_ref_type, expected_ceiling_ref_type, class_compat_accepted=("SCALAR_CLOSED_FORM_RATIO",)):
    """the existing R80 joint-bound candidate path over the derived single-bar series; returns (value, report). The value is the evaluator's output, never a supplied number."""
    series = {n: [v] for n, v in derived.inputs}
    rep = CA.run_candidate_program_bound_joint(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, opcode_mapping, program_ref, operator_set_version, joint_resolver, ceiling_pin, expected_program_ref_type, expected_ceiling_ref_type)
    vals = rep["values"]
    if type(vals) is not list or len(vals) != 1 or type(vals[0]) is not float: raise Refusal("values", code="SIM_PROGRAM_OUTPUT_NOT_ONE_FLOAT")
    return vals[0], rep

class SimJointAuthority:
    """DETERMINISTIC SIMULATION joint source (no adopted source exists; Manager 72 decision): ONE lock-free in-memory store whose single answer carries program, ceiling, a version derived from the exact content of both and a sequence that advances on EVERY mutation (an A-B-A change therefore never repeats a sequence). It is self-asserted: it proves nothing about a real registry."""
    def __init__(self): self._p, self._c, self._seq = {}, {}, 0
    def _bump(self): self._seq += 1
    def put_program(self, art): self._p[(art.ref_type, art.target_id)] = art; self._bump()
    def put_ceiling(self, art): self._c[(art.ref_type, art.target_id)] = art; self._bump()
    def mutate_program(self, ref, **kw):
        import dataclasses as dc
        k = (ref.ref_type, ref.target_id); self._p[k] = dc.replace(self._p[k], **kw); self._bump()
    def mutate_ceiling(self, pin, **kw):
        import dataclasses as dc
        k = (pin.ref_type, pin.target_id); self._c[k] = dc.replace(self._c[k], **kw); self._bump()
    def resolve(self, program_ref, ceiling_pin):
        p = self._p.get((program_ref.ref_type, program_ref.target_id)); c = self._c.get((ceiling_pin.ref_type, ceiling_pin.target_id))
        p, c = copy.deepcopy(p), copy.deepcopy(c); ver = bytes.fromhex(domain_hash("TRK/SIM_JOINT", repr((self._seq, None if p is None else (p.identity, p.current, p.revoked), None if c is None else (c.identity, c.current, c.revoked))).encode()))
        return AB.JointResolved(p, c, ver, self._seq)

