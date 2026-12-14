"""R81 SIMULATION-ONLY Tracker composition entry: Core admitted observation -> snapshot -> EXACT selected payload bytes -> decoded typed inputs -> candidate joint-bound program -> a value that a row step may consume.
Ownership: Tracker composition (this module), outside any test module; the ONLY fact writer remains `TrackerCore.admit_observation` (nothing here writes a fact). No new production writer, event schema, provider, registry or deployed caller; nothing is adopted. Labels: SIMULATION_ONLY, OPERATIONALLY_UNQUALIFIED.
DERIVED here (from admitted bytes): the selected observation identity, its exact payload bytes (re-hashed and re-matched to the recorded candidate id), the decoded numeric inputs, the program output, and the input hash the row cites.
SUPPLIED (never defaulted; each HELD when absent): the payload decoder (a SYNTHETIC explicit port: no wire format is adopted), the rights evidence port, the completeness and watermark ports of the adapter, the program bytes/ref/ceiling and the joint authority, the row profile, codec, step function and clocks.
Nothing here proves a production owner of the observation boundary, a real feed, provider qualification or rights adoption."""
import copy
from dataclasses import dataclass
from ..errors import Refusal
from ..storage.byte_primitives import domain_hash
from ..candidate_s3a import adapter as CA, artifact_binding as AB

LABELS = ("SIMULATION_ONLY", "OPERATIONALLY_UNQUALIFIED")
RIGHTS_STATES = ("ALLOWED", "DENIED", "REVOKED")

@dataclass(frozen=True)
class RightsEvidence:
    """SUPPLIED per-observation rights evidence (no rights field exists in the Core's observation facts: unadopted). `effective_at` is when the evidence became effective; evidence effective AFTER the decision as-of never makes an earlier decision eligible."""
    state: str; effective_at: int; evidence_id: str

@dataclass(frozen=True)
class Selected:
    key: str; instrument: str; timeframe: str; bar_identity: str; vintage: str; available_asof: int; payload: bytes; payload_digest: str; facts: tuple

@dataclass(frozen=True)
class Derived:
    selected: Selected; inputs: tuple; snapshot_hash: str; watermarks: tuple; query_asof: int; fence: int; rights: RightsEvidence; source_identity: tuple
    def input_hash(self, program_digest, value_bits):
        """the 32-byte hash a row cites for this derived input: observation key + exact payload digest + snapshot hash + program digest + the value's exact bits"""
        s = self.selected
        return bytes.fromhex(domain_hash("TRK/SIM_DERIVED_INPUT", repr((s.key, s.payload_digest, self.snapshot_hash, program_digest, value_bits, self.query_asof, self.fence)).encode()))

def select_payload(core, key):
    """The EXACT admitted bytes of one currently usable observation, through PUBLIC read-only Core calls (`observations_for`, `candidates`, `observation_usable`), re-verified here: digest recomputed from the bytes and the recorded candidate matched by availability and vintage. Anything else is a Refusal; never a replacement."""
    f0 = core.observation_facts(key)
    if f0 is None: raise Refusal(key, code="SIM_OBSERVATION_NOT_ADMITTED")
    for k, facts, avail, vint in core.observations_for(f0["instrument"]):
        if k != key: continue
        if not core.observation_usable(key): raise Refusal(key, code="SIM_OBSERVATION_NOT_USABLE")
        match = [c for c in core.candidates(key).values() if c["available_asof"] == avail and c["vintage"] == vint]
        if len(match) != 1: raise Refusal(key, code="SIM_OBSERVATION_CANDIDATE_NOT_EXACT")
        c = match[0]; payload = bytes.fromhex(c["payload_hex"])
        if domain_hash("TRK/PAYLOAD", payload) != c["digest"] or c["facts"] != facts: raise Refusal(key, code="SIM_OBSERVATION_PAYLOAD_DISAGREES_WITH_IDENTITY")
        return Selected(key, facts["instrument"], facts["timeframe"], facts["bar_identity"], vint, avail, payload, c["digest"], tuple(sorted(facts.items())))
    raise Refusal(key, code="SIM_OBSERVATION_NOT_ADMITTED")

def derive_inputs(core, adapter, *, instrument, timeframe, query_asof, fence, held_inputs, decoder, rights_port, input_names, segmentation=None):
    """snapshot -> the selected parent of `timeframe` -> its exact payload -> decoded inputs. Held (Refusal) when the snapshot is not RESOLVED, a port is missing, rights are absent/denied/revoked/not yet effective, or the decoder's answer is not exactly the declared names."""
    if not callable(decoder): raise Refusal("decoder", code="SIM_PAYLOAD_DECODER_UNBOUND_HELD")
    if not callable(rights_port): raise Refusal("rights", code="SIM_RIGHTS_EVIDENCE_UNBOUND_HELD")
    r = adapter.resolve(instrument=instrument, query_asof=query_asof, fence=fence, timeframe=timeframe, held_inputs=held_inputs, segmentation=segmentation)
    if r["state"] != "RESOLVED" or r["manifest"] is None: raise Refusal(str(r["state"]), code="SIM_SNAPSHOT_NOT_RESOLVED_HELD")
    m = r["manifest"]; sel = select_payload(core, m.canonical_bar_or_event_identity)
    if (sel.instrument, sel.timeframe) != (instrument, timeframe) or sel.available_asof >= fence: raise Refusal(sel.key, code="SIM_SELECTED_OBSERVATION_OUTSIDE_SCOPE")
    ev = rights_port(sel.key, dict(sel.facts), sel.available_asof, query_asof)
    if type(ev) is not RightsEvidence or ev.state not in RIGHTS_STATES or type(ev.effective_at) is not int or type(ev.evidence_id) is not str or not ev.evidence_id: raise Refusal("rights", code="SIM_RIGHTS_EVIDENCE_MALFORMED")
    if ev.state != "ALLOWED": raise Refusal(ev.state, code="SIM_RIGHTS_" + ev.state)
    if ev.effective_at > query_asof: raise Refusal(str(ev.effective_at), code="SIM_RIGHTS_NOT_YET_EFFECTIVE")             # no retroactive eligibility
    got = decoder(sel.payload, dict(sel.facts))
    if type(got) is not dict or set(got) != set(input_names) or any(type(v) is not float for v in got.values()): raise Refusal("decoder", code="SIM_DECODED_INPUTS_NOT_EXACT")
    facts = dict(sel.facts)
    return Derived(sel, tuple((n, got[n]) for n in input_names), r["resolved_manifest_hash"], tuple(m.timeframe_watermarks), query_asof, fence, ev, (facts["source_provider"], facts["raw_source_version"], facts["schema_version"]))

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

def consumed_row_problems(entry, derived, value, *, step_index, program_digest=None):
    """EXTERNAL bridge (the public consumer signatures carry no derivation): checks that a delivered entry (FW Binding.entry or ML Binding.entry) is the row derived from THIS derivation: the published projection bits are the exact IEEE-754 big-endian bits of the evaluated value and the step is the expected one. Returns a tuple of problem codes (empty = consistent). It proves consistency of the delivered bytes with the derivation, not production provenance."""
    import struct
    out = []
    if type(value) is not float: out.append("SIM_VALUE_NOT_FLOAT")
    elif entry.published_projection_bits != struct.pack(">d", value): out.append("SIM_DELIVERED_PROJECTION_DIFFERS_FROM_DERIVED_VALUE")
    if entry.step_index != step_index: out.append("SIM_DELIVERED_STEP_DIFFERS")
    if entry.available_asof is not None and entry.available_asof < derived.selected.available_asof: out.append("SIM_DELIVERED_AVAILABLE_BEFORE_OBSERVATION")
    return tuple(out)
