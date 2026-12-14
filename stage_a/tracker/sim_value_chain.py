"""R81 SIMULATION-ONLY Tracker composition entry: Core admitted observation -> snapshot -> EXACT selected payload bytes -> decoded typed inputs -> candidate joint-bound program -> a value that a row step may consume.
Ownership: Tracker composition (this module), outside any test module; the ONLY fact writer remains `TrackerCore.admit_observation` (nothing here writes a fact). No new production writer, event schema, provider, registry or deployed caller; nothing is adopted. Labels: SIMULATION_ONLY, OPERATIONALLY_UNQUALIFIED.
DERIVED here (from admitted bytes): the selected observation identity, its exact payload bytes (re-hashed and re-matched to the recorded candidate id), the decoded numeric inputs, the program output, and the input hash the row cites.
SUPPLIED (never defaulted; each HELD when absent): the payload decoder (a SYNTHETIC explicit port: no wire format is adopted), the rights evidence port, the completeness and watermark ports of the adapter, the program bytes/ref/ceiling and the joint authority, the row profile, codec, step function and clocks.
Nothing here proves a production owner of the observation boundary, a real feed, provider qualification or rights adoption."""
import copy, struct
from dataclasses import dataclass
from ..errors import Refusal
from ..storage.byte_primitives import domain_hash

LABELS = ("SIMULATION_ONLY", "OPERATIONALLY_UNQUALIFIED")
RIGHTS_STATES = ("ALLOWED", "DENIED", "REVOKED")

@dataclass(frozen=True)
class RightsEvidence:
    """SUPPLIED per-observation rights evidence (no rights field exists in the Core's observation facts: unadopted). `effective_at` is when the evidence became effective; evidence effective AFTER the decision as-of never makes an earlier decision eligible."""
    state: str; effective_at: int; evidence_id: str; scope: tuple = None; version: int = None      # R83: optional monotonic evidence VERSION (the strict use basis requires it); R82 scope: optional (instrument, timeframe) the evidence is FOR; when given it must equal the selected observation's

@dataclass(frozen=True)
class Selected:
    key: str; instrument: str; timeframe: str; bar_identity: str; vintage: str; available_asof: int; payload: bytes; payload_digest: str; facts: tuple

@dataclass(frozen=True)
class Derived:
    """A derivation PINNED to its sealed member: `binding_hash` covers the resolved manifest hash, base seal, key, candidate id, payload digest, availability, vintage, scope, time, source, decoder id, rights evidence and the exact input bits. A replaced field does not match `binding_hash` on `recheck`."""
    selected: Selected; inputs: tuple; snapshot_hash: str; watermarks: tuple; query_asof: int; fence: int; rights: RightsEvidence; source_identity: tuple
    base_seal_hash: str = ""; cid: str = ""; decoder_id: str = ""; binding_hash: str = ""; required: tuple = ()
    def input_hash(self, program_digest, value_bits):
        """the 32-byte hash a row cites for this derived input: the binding hash (sealed member + inputs) + the program digest + the value's exact bits"""
        if type(program_digest) is str and program_digest: program_digest = program_digest.encode()                      # the program runtime reports a hex string: bound as its exact text bytes
        if type(program_digest) is not bytes or not program_digest or type(value_bits) is not bytes: raise Refusal("program_digest", code="SIM_INPUT_HASH_NEEDS_PROGRAM_DIGEST_AND_VALUE_BITS")
        return bytes.fromhex(domain_hash("TRK/SIM_DERIVED_INPUT_V2", repr((self.binding_hash, program_digest, value_bits)).encode()))

def _binding(d_sel, inputs, mh, bsh, cid, query_asof, fence, rights, source, decoder_id, required=()):
    return domain_hash("TRK/SIM_DERIVED_BINDING", repr((mh, bsh, d_sel.key, cid, d_sel.payload_digest, d_sel.available_asof, d_sel.vintage, d_sel.instrument, d_sel.timeframe, d_sel.bar_identity, query_asof, fence,
                                                         tuple((n, struct.pack(">d", v)) for n, v in inputs), (rights.state, rights.effective_at, rights.evidence_id, rights.scope), source, decoder_id, tuple(required))).encode())

def _decoder_id(decoder): return "%s.%s" % (getattr(decoder, "__module__", "?"), getattr(decoder, "__qualname__", "?"))

def _sealed_member(snapshot_core, mh, timeframe):
    """the EXACT sealed member for the selected parent of `timeframe`, read from the Core that sealed the snapshot (never from the payload source)"""
    body = snapshot_core.resolved_manifest(mh)
    if body is None: raise Refusal(str(mh), code="SIM_RESOLVED_MANIFEST_NOT_FOUND")
    ent = [e for e in body["entries"] if e["timeframe"] == timeframe]
    if len(ent) != 1 or ent[0]["selection_state"] != "SELECTED": raise Refusal(timeframe, code="SIM_SNAPSHOT_PARENT_NOT_SELECTED")
    seal = snapshot_core.sealed_snapshot(body["base_seal_hash"])
    if seal is None: raise Refusal(body["base_seal_hash"], code="SIM_BASE_SEAL_NOT_FOUND")
    mem = [m for m in seal["members"] if m["key"] == ent[0]["parent_id"]]
    if len(mem) != 1 or mem[0]["timeframe"] != timeframe or mem[0]["available_asof"] != ent[0]["parent_available_asof"] or mem[0]["vintage"] != ent[0]["vintage"]: raise Refusal(ent[0]["parent_id"], code="SIM_SEALED_MEMBER_DISAGREES_WITH_MANIFEST")
    return body, dict(mem[0])

def select_payload(core, key, member):
    """The EXACT admitted bytes of the SEALED member: the candidate id is recomputed from the sealed digest, availability and vintage and that one candidate is read from `core`; its bytes are re-hashed. A different store holding the same labels but other bytes is refused (R82)."""
    from ..core.tracker_core import TrackerCore
    if member["key"] != key: raise Refusal(key, code="SIM_SEALED_MEMBER_KEY_DIFFERS")
    if not core.candidates(key): raise Refusal(key, code="SIM_OBSERVATION_NOT_ADMITTED")
    if not core.observation_usable(key): raise Refusal(key, code="SIM_OBSERVATION_NOT_USABLE")                 # an ambiguity (conflicting twin) makes the key unusable
    f0 = core.observation_facts(key)
    if f0 is None: raise Refusal(key, code="SIM_OBSERVATION_NOT_USABLE")
    cid = TrackerCore._cid(member["digest"], member["available_asof"], member["vintage"]); c = core.candidates(key).get(cid)
    if c is None: raise Refusal(key, code="SIM_SEALED_MEMBER_NOT_IN_PAYLOAD_SOURCE")
    payload = bytes.fromhex(c["payload_hex"])
    if domain_hash("TRK/PAYLOAD", payload) != member["digest"] or c["digest"] != member["digest"] or (c["available_asof"], c["vintage"]) != (member["available_asof"], member["vintage"]): raise Refusal(key, code="SIM_OBSERVATION_PAYLOAD_DISAGREES_WITH_IDENTITY")
    live = [x for k, x, av, vt in core.observations_for(f0["instrument"]) if k == key]
    if not live or live[0] != c["facts"]: raise Refusal(key, code="SIM_OBSERVATION_PAYLOAD_DISAGREES_WITH_IDENTITY")
    return Selected(key, c["facts"]["instrument"], c["facts"]["timeframe"], c["facts"]["bar_identity"], member["vintage"], member["available_asof"], payload, member["digest"], tuple(sorted(c["facts"].items()))), cid

def _rights(rights_port, sel, query_asof):
    try: ev = rights_port(sel.key, dict(sel.facts), sel.available_asof, query_asof)
    except Exception as e: raise Refusal(type(e).__name__, code="SIM_RIGHTS_EVIDENCE_CALLBACK_RAISED") from e          # an unreadable authority is never "allowed"
    if type(ev) is not RightsEvidence or ev.state not in RIGHTS_STATES or type(ev.effective_at) is not int or type(ev.evidence_id) is not str or not ev.evidence_id: raise Refusal("rights", code="SIM_RIGHTS_EVIDENCE_MALFORMED")
    if ev.scope is not None and ev.scope != (sel.instrument, sel.timeframe): raise Refusal(str(ev.scope), code="SIM_RIGHTS_WRONG_SCOPE")
    if ev.state != "ALLOWED": raise Refusal(ev.state, code="SIM_RIGHTS_" + ev.state)
    if ev.effective_at > query_asof: raise Refusal(str(ev.effective_at), code="SIM_RIGHTS_NOT_YET_EFFECTIVE")             # no retroactive eligibility
    return ev

def _decode(decoder, sel, input_names):
    got = decoder(sel.payload, dict(sel.facts))
    if type(got) is not dict or set(got) != set(input_names) or any(type(v) is not float for v in got.values()): raise Refusal("decoder", code="SIM_DECODED_INPUTS_NOT_EXACT")
    return tuple((n, got[n]) for n in input_names)

def _build(core, snapshot_core, mh, *, instrument, timeframe, query_asof, fence, decoder, rights_port, input_names, required=()):
    """ONE construction used by BOTH a fresh derivation and a pinned re-derivation (so they cannot drift)"""
    if not callable(decoder): raise Refusal("decoder", code="SIM_PAYLOAD_DECODER_UNBOUND_HELD")
    if not callable(rights_port): raise Refusal("rights", code="SIM_RIGHTS_EVIDENCE_UNBOUND_HELD")
    body, member = _sealed_member(snapshot_core, mh, timeframe)
    if body["instrument"] != instrument or body["query_asof"] != query_asof or body["fence"] != fence: raise Refusal(mh, code="SIM_MANIFEST_SCOPE_DIFFERS")
    for rt in required:                                                                                  # a DECLARED dependency on another timeframe's view: it must be a selected parent of THIS manifest, or the derivation is held
        if not any(e["timeframe"] == rt and e["selection_state"] == "SELECTED" for e in body["entries"]): raise Refusal(rt, code="SIM_REQUIRED_TIMEFRAME_VIEW_MISSING_HELD")
    sel, cid = select_payload(core, member["key"], member)
    if (sel.instrument, sel.timeframe) != (instrument, timeframe) or sel.available_asof >= fence: raise Refusal(sel.key, code="SIM_SELECTED_OBSERVATION_OUTSIDE_SCOPE")
    ev = _rights(rights_port, sel, query_asof); inputs = _decode(decoder, sel, input_names); facts = dict(sel.facts)
    src = (facts["source_provider"], facts["raw_source_version"], facts["schema_version"]); did = _decoder_id(decoder)
    wm = tuple(sorted((e["timeframe"], e["watermark"]) for e in body["entries"]))
    return Derived(sel, inputs, mh, wm, query_asof, fence, ev, src, body["base_seal_hash"], cid, did, _binding(sel, inputs, mh, body["base_seal_hash"], cid, query_asof, fence, ev, src, did, tuple(required)), tuple(required))

def derive_inputs(core, adapter, *, instrument, timeframe, query_asof, fence, held_inputs, decoder, rights_port, input_names, segmentation=None, required=()):
    """snapshot -> the SEALED member of `timeframe` -> its exact payload (read from `core`, which must hold the sealed bytes) -> decoded inputs. Held (Refusal) when the snapshot is not RESOLVED, a port is missing, rights are absent/denied/revoked/not yet effective, or the payload does not match the sealed member."""
    if not callable(decoder): raise Refusal("decoder", code="SIM_PAYLOAD_DECODER_UNBOUND_HELD")
    if not callable(rights_port): raise Refusal("rights", code="SIM_RIGHTS_EVIDENCE_UNBOUND_HELD")
    r = adapter.resolve(instrument=instrument, query_asof=query_asof, fence=fence, timeframe=timeframe, held_inputs=held_inputs, segmentation=segmentation)
    if r["state"] != "RESOLVED" or r["manifest"] is None: raise Refusal(str(r["state"]), code="SIM_SNAPSHOT_NOT_RESOLVED_HELD")
    return _build(core, adapter.core, r["resolved_manifest_hash"], instrument=instrument, timeframe=timeframe, query_asof=query_asof, fence=fence, decoder=decoder, rights_port=rights_port, input_names=input_names, required=tuple(required))

def rederive_pinned(core, snapshot_core, pin, *, decoder, rights_port, input_names):
    """Re-derive from the PINNED sealed manifest (never a fresh selection): later admissions cannot change what a past decision saw. `pin` = (resolved_manifest_hash, instrument, timeframe, query_asof, fence)."""
    mh, inst, tf, asof, fence, req = pin
    return _build(core, snapshot_core, mh, instrument=inst, timeframe=tf, query_asof=asof, fence=fence, decoder=decoder, rights_port=rights_port, input_names=input_names, required=tuple(req))

def recheck(core, snapshot_core, derived, *, decoder, rights_port, input_names):
    """Recheck BEFORE USE: re-derive from the pin and require every captured value, identity and the binding hash to be equal to the held `Derived` (a replaced input, payload, rights or pin is refused; rights are asked again, so a later revocation is seen)."""
    if type(derived) is not Derived: raise Refusal("derived", code="SIM_DERIVED_NOT_EXACT_TYPE")
    fresh = rederive_pinned(core, snapshot_core, (derived.snapshot_hash, derived.selected.instrument, derived.selected.timeframe, derived.query_asof, derived.fence, derived.required), decoder=decoder, rights_port=rights_port, input_names=input_names)
    if fresh != derived or fresh.binding_hash != derived.binding_hash: raise Refusal(derived.selected.key, code="SIM_DERIVED_DIFFERS_FROM_PINNED_RECHECK")
    return fresh

def pin_id(d, i):
    """the durable input ref id a row cites (all strings: survives reopen): manifest hash, instrument, timeframe, query as-of, fence, step"""
    return ("%s|%s|%s|%d|%d|%s|%d" % (d.snapshot_hash, d.selected.instrument, d.selected.timeframe, d.query_asof, d.fence, ",".join(d.required), i)).encode()
def parse_pin_id(rid):
    """R83 STRICT: exact bytes, strict UTF-8, exactly seven fields, canonical non-negative decimals (no sign, no leading zeros), a non-empty distinct required list; anything else is a typed refusal (the caller re-encodes and requires byte equality)"""
    if type(rid) is not bytes: raise Refusal("pin", code="SIM_PIN_ID_MALFORMED")
    try: txt = rid.decode("utf-8")
    except UnicodeDecodeError as e: raise Refusal("pin", code="SIM_PIN_ID_MALFORMED") from e
    f = txt.split("|")
    if len(f) != 7 or not all(x for x in f[:5]): raise Refusal("pin", code="SIM_PIN_ID_MALFORMED")
    mh, inst, tf, asof, fence, req, i = f
    def num(x):
        if not (x.isascii() and x.isdigit() and str(int(x)) == x): raise Refusal("pin", code="SIM_PIN_ID_MALFORMED")
        return int(x)
    r = tuple(x for x in req.split(",") if x)
    if len(set(r)) != len(r) or ",".join(r) != req: raise Refusal("pin", code="SIM_PIN_ID_MALFORMED")
    return (mh, inst, tf, num(asof), num(fence), r), num(i)

def rights_basis(derived, rights_port):
    """R83: the rights evidence for the selected member as ONE comparable tuple (state, effective_at, evidence_id, scope, version); the STRICT use basis requires a version"""
    ev = _rights(rights_port, derived.selected, derived.query_asof)
    return (ev.state, ev.effective_at, ev.evidence_id, ev.scope, ev.version)

def consumed_row_problems(entry, derived, value, *, step_index, program_digest, row, projection_bits=None):
    """EXTERNAL bridge (the public consumer signatures carry no derivation): checks that a delivered entry (FW Binding.entry or ML Binding.entry) AND the stored row it came from are the row derived from THIS pinned derivation: projection bits equal the big-endian double of the value, step index, availability, and the row's cited input
    hash equals `derived.input_hash(program_digest, bits)` (so a wrong program digest, input, sealed member or pin is a problem). The canonical transition ref is carried as evidence (`transition_ref`) but its derivation from the row is NOT independently checked here."""
    out = []
    if type(derived) is not Derived: return ("SIM_DERIVED_NOT_EXACT_TYPE",)
    if type(value) is not float: return ("SIM_VALUE_NOT_FLOAT",)
    bits = struct.pack(">d", value)
    pbits = bits if projection_bits is None else projection_bits           # R85: DEFAULT = the historical equality of the projection with the formula value; an AUTHORIZED distinct projection (a cumulative state projection) is bound by the caller from the ACTUAL committed row and compared exactly - the two quantities are never silently forced equal
    if projection_bits is not None and type(projection_bits) is not bytes: return ("SIM_PROJECTION_BITS_NOT_BYTES",)
    if entry.published_projection_bits != pbits: out.append("SIM_DELIVERED_PROJECTION_DIFFERS_FROM_DERIVED_VALUE")
    if row.published_projection_bits != pbits: out.append("SIM_ROW_PROJECTION_DIFFERS_FROM_DERIVED_VALUE")
    if entry.step_index != step_index or row.step_index != step_index: out.append("SIM_DELIVERED_STEP_DIFFERS")
    if entry.available_asof is not None and entry.available_asof < derived.selected.available_asof: out.append("SIM_DELIVERED_AVAILABLE_BEFORE_OBSERVATION")
    want = derived.input_hash(program_digest, bits); rid = pin_id(derived, step_index)
    if not any(r.target_id == rid and h == want for r, h in row.input_refs_and_hashes): out.append("SIM_ROW_INPUT_BINDING_DIFFERS")
    return tuple(out)


_PUB_FIELDS = ("feature_id", "instrument_id", "timeframe_id", "materialization_version", "step_index", "event_time", "logical_encoding_version", "published_projection_name", "published_projection_bits",
               "published_projection_hash", "fit_generation_ref", "data_vintage_mode", "available_asof", "visible_at", "source_or_causal_policy_ref", "canonical_transition_ref")

def published_row_problems(published, authoritative, derived, value, *, step_index, program_digest, row, projection_bits=None):
    """R83: BEFORE a durable consumer decision, the ACTUAL immutable published row (from the publication path's own records) is compared with (a) the row inputs the publication path re-derives from the committed row and its ACCEPTED record (`RowPublication.authoritative_inputs`, never a caller-supplied pair) and (b) THIS chain's pinned derivation and value: identity, name, bits, step, vintage, availability, canonical transition ref (type, record id, version and verified transition hash) and the exact input binding. -> tuple of problem codes (empty = consistent)."""
    out = []
    if published is None: return ("SIM_PUBLISHED_ROW_NOT_FOUND",)
    for f in _PUB_FIELDS:
        if getattr(published, f, _MISSING) != getattr(authoritative, f, _MISSING): out.append("SIM_PUBLISHED_ROW_DIFFERS_FROM_ACCEPTED_RECORD:" + f)
    out.extend(consumed_row_problems(published, derived, value, step_index=step_index, program_digest=program_digest, row=row, projection_bits=projection_bits))
    return tuple(out)

def delivered_entry_problems(entry, published):
    """R83: a delivered entry (FW Binding.entry or ML MLRow.bindings[i].entry) must equal the immutable published row on every identity field, INCLUDING the canonical transition ref; a transition ref from another world's accepted record is a problem even when value, bits and step agree."""
    out = []
    if entry is None: return ("SIM_DELIVERED_ENTRY_ABSENT",)
    if type(entry).__name__ != "DeliveredFeatureEntry": return ("SIM_DELIVERED_ENTRY_NOT_THE_DELIVERED_ENTRY_TYPE",)      # R85: exact class of the owning schema object; a look-alike (e.g. a transition-ref-only object) is not a delivered entry
    for f in _PUB_FIELDS:
        if f == "visible_at" and not hasattr(entry, f): continue      # the delivered entry class carries every published field EXCEPT the publication-only `visible_at`
        if not hasattr(entry, f): out.append("SIM_DELIVERED_ENTRY_FIELD_ABSENT:" + f)      # R85: a partial object (e.g. a transition ref only) is not a delivered published entry
        elif type(getattr(entry, f)) is not type(getattr(published, f, _MISSING)) or getattr(entry, f) != getattr(published, f, _MISSING): out.append("SIM_DELIVERED_ENTRY_DIFFERS_FROM_PUBLISHED:" + f)
    if not hasattr(entry, "canonical_transition_ref"): out.append("SIM_DELIVERED_ENTRY_HAS_NO_TRANSITION_REF")
    return tuple(out)

_MISSING = object()
