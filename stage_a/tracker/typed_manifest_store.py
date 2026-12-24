"""R55: GENERIC typed QuantManifest persistence/readback + independent identity check + a SUPPLIED expression<->typed binding port (CANDIDATE storage keys; NOT governed schema; no byte layout, code, grammar or default mapping invented).
Authority of a stored typed manifest = the Annex MANIFEST_HASH recomputed from the stored bytes by BOTH the producer encoder (`schema.objects`) and the independent encoder (`schema.independent`); the JSON document is a non-authoritative sidecar accepted only if the rebuilt object re-encodes to exactly the stored bytes (same pattern as `row_store`). The CodeTables are the SUPPLIED ones: while the numeric enum/ref-type codes are D3-open every hash here is PROVISIONAL.
The expression-kernel manifest hash (what `accepted_manifest` reads) is a DIFFERENT object. `TypedManifestBinding` relates the two ONLY through a supplied mapping port: unbound -> HELD (no identity mapping, no string equality, no default); a mapped typed hash that is not persisted or whose manifest disagrees with the row's feature id/version -> refused.
HELD and not built: the real expression<->typed mapping INSTANCE, program refs/grammar, the numeric code tables, the codec-conformance instance, who may write."""
import copy, json
from dataclasses import dataclass
from ..errors import Refusal, UnknownCommit
from ..schema import objects as O, independent as X
from ..schema.encoding import Ref

def key(h): return "typed-manifest/%s" % _hex(h)
def sidecar_key(h): return "typed-manifest-fields/%s" % _hex(h)
def _hex(h):
    if not (type(h) is str and len(h) == 64 and all(c in "0123456789abcdef" for c in h)): raise Refusal(repr(h), code="BAD_TYPED_MANIFEST_HASH")          # R66: EXACT str (a str subclass can lie about len/iteration/format)
    return h
def _xr(t, r): return (t.ref_types[r.ref_type], r.target_id, r.target_version, r.target_hash)
def independent_dict(t, m):
    d = dict(quant_manifest_schema_version=m.quant_manifest_schema_version, feature_id=m.feature_id, feature_version=m.feature_version, model_profile_id=m.model_profile_id, model_profile_version=m.model_profile_version,
             state_schema_version=m.state_schema_version, parameter_schema_version=m.parameter_schema_version, arithmetic_contract_version=m.arithmetic_contract_version, logical_encoding_version=m.logical_encoding_version,
             shared_evaluator_operator_set_version=m.shared_evaluator_operator_set_version, refit_mode=t.enums["REFIT_MODE"][m.refit_mode], refit_mode_is_scheduled=m.refit_mode == "SCHEDULED_REFIT",
             refit_rule_ref=None if m.refit_rule_ref is None else _xr(t, m.refit_rule_ref), parameter_generation_source_ref=None if m.parameter_generation_source_ref is None else _xr(t, m.parameter_generation_source_ref))
    for k in ("published_projection_set_ref", "verification_rule_set_ref", "golden_vector_set_ref", "health_profile_ref", "resource_ceiling_ref", "data_vintage_policy_ref", "initialization_rule_set_ref", "step_class_set_ref", "step_classifier_ref"): d[k] = _xr(t, getattr(m, k))
    for k in ("input_dependencies", "transition_program_refs", "projection_program_refs", "invariant_program_refs", "health_metric_program_refs"): d[k] = [(n, _xr(t, r)) for n, r in getattr(m, k)]
    d["program_capability_declarations"] = [dict(program_ref=_xr(t, c.program_ref), capability_class=t.enums["PROGRAM_CAPABILITY_CLASS"][c.capability_class], opcode_set_used=list(c.opcode_set_used), resource_ceiling_ref=_xr(t, c.resource_ceiling_ref)) for c in m.program_capability_declarations]
    return d
def _rj(r): return None if r is None else [r.ref_type, r.target_id.hex(), r.target_version.hex(), None if r.target_hash is None else r.target_hash.hex()]
def _ro(j): return None if j is None else Ref(j[0], bytes.fromhex(j[1]), bytes.fromhex(j[2]), None if j[3] is None else bytes.fromhex(j[3]))
_REFS = ("refit_rule_ref", "parameter_generation_source_ref", "initialization_rule_set_ref", "step_class_set_ref", "step_classifier_ref", "published_projection_set_ref", "verification_rule_set_ref", "golden_vector_set_ref", "health_profile_ref", "resource_ceiling_ref", "data_vintage_policy_ref")
_KEYED = ("input_dependencies", "transition_program_refs", "projection_program_refs", "invariant_program_refs", "health_metric_program_refs")
_STR = ("quant_manifest_schema_version", "feature_version", "model_profile_id", "model_profile_version", "state_schema_version", "parameter_schema_version", "arithmetic_contract_version", "logical_encoding_version", "shared_evaluator_operator_set_version", "refit_mode")
def _to_json(m):
    d = {k: getattr(m, k) for k in _STR}; d["feature_id"] = m.feature_id.hex(); d.update({k: _rj(getattr(m, k)) for k in _REFS})
    d.update({k: [[n, _rj(r)] for n, r in getattr(m, k)] for k in _KEYED}); d["caps"] = [[_rj(c.program_ref), c.capability_class, list(c.opcode_set_used), _rj(c.resource_ceiling_ref)] for c in m.program_capability_declarations]
    return json.dumps(d, sort_keys=True, separators=(",", ":")).encode()
def _from_json(raw):
    d = json.loads(raw); kw = {k: d[k] for k in _STR}; kw["feature_id"] = bytes.fromhex(d["feature_id"]); kw.update({k: _ro(d[k]) for k in _REFS})
    kw.update({k: tuple((n, _ro(r)) for n, r in d[k]) for k in _KEYED}); kw["program_capability_declarations"] = tuple(O.ProgramCapability(_ro(a), b, tuple(c), _ro(e)) for a, b, c, e in d["caps"])
    return O.QuantManifest(**kw)

def _plain(cond, what): 
    if not cond: raise Refusal(what, code="TYPED_MANIFEST_INPUT_NOT_PLAIN")
def _snap_ref(r, name, optional=False):
    if r is None and optional: return None
    _plain(type(r) is Ref and type(r.ref_type) is str and type(r.target_id) is bytes and type(r.target_version) is bytes and (r.target_hash is None or type(r.target_hash) is bytes), name)
    return Ref(r.ref_type, r.target_id, r.target_version, r.target_hash)
def _snap_keyed(v, name):
    _plain(type(v) in (tuple, list), name); out = []
    for e in v:
        _plain(type(e) is tuple and len(e) == 2 and type(e[0]) is str, name); out.append((e[0], _snap_ref(e[1], name)))
    return tuple(out)
def snapshot_manifest(m):
    """R66 (TR-04): ONE exact, detached, plain copy of a caller-supplied typed manifest, taken ONCE before any encoding, hashing or storage. Every nested container must be an EXACT tuple or list (no subclass that can yield different items on a second read), every leaf an exact str / bytes / int / None, every Ref an exact Ref. Nothing later in `put` reads the caller's object again, so a callback or a second iteration cannot make the bytes, the hash and the sidecar describe different manifests."""
    _plain(type(m) is O.QuantManifest, "manifest")
    kw = {}
    for k in _STR: _plain(type(getattr(m, k)) is str, k); kw[k] = getattr(m, k)
    _plain(type(m.feature_id) is bytes, "feature_id"); kw["feature_id"] = m.feature_id
    for k in _REFS: kw[k] = _snap_ref(getattr(m, k), k, optional=k in ("refit_rule_ref", "parameter_generation_source_ref"))
    for k in _KEYED: kw[k] = _snap_keyed(getattr(m, k), k)
    caps = m.program_capability_declarations; _plain(type(caps) in (tuple, list), "program_capability_declarations"); out = []
    for c in caps:
        _plain(type(c) is O.ProgramCapability and type(c.capability_class) is str and type(c.opcode_set_used) in (tuple, list) and all(type(x) is int for x in c.opcode_set_used), "program_capability_declarations")
        out.append(O.ProgramCapability(_snap_ref(c.program_ref, "program_ref"), c.capability_class, tuple(c.opcode_set_used), _snap_ref(c.resource_ceiling_ref, "resource_ceiling_ref")))
    kw["program_capability_declarations"] = tuple(out)
    return O.QuantManifest(**kw)

@dataclass(frozen=True)
class TypedManifestReceipt:
    manifest_hash: str; key: str; byte_length: int; independent_hash_equal: bool

class TypedManifestStore:
    def __init__(self, store, tables):
        if store is None or tables is None: raise Refusal("port", code="TYPED_MANIFEST_STORE_PART_MISSING")
        self._st, self._t = store, copy.deepcopy(tables)          # SNAPSHOT of the supplied code tables: a later caller mutation of the nested enum/ref-type maps cannot reinterpret stored or new operations (a different store/config is a different instance)
    def _ensure(self, k, data, attempts=3):
        """put_if_absent with read-back: returns the bytes that are PERSISTED under `k` (never overwriting). An UnknownCommit that landed is found by the read-back; one that did not is re-attempted; a write that never lands refuses."""
        for _ in range(attempts):
            try: self._st.put_if_absent(k, data)
            except UnknownCommit: pass
            got = self._st.get(k)
            if got is not None:
                if type(got) is not tuple or not got or type(got[0]) is not bytes: raise Refusal(k, code="TYPED_MANIFEST_READBACK_DIFFERS")          # R66: a persisted value must be exact bytes
                return got[0]
        raise Refusal(k, code="TYPED_MANIFEST_WRITE_NOT_LANDED")
    def put(self, m):
        """Persist ONE typed manifest content-addressed by its Annex hash. R66: the caller's manifest is read ONCE (`snapshot_manifest`); the raw bytes, the hash, the independent hash and the matching sidecar are all derived from that detached copy and cross-checked BEFORE anything is written; nothing is written for a manifest that does not agree with itself. A re-put is idempotent; a different manifest cannot land on the same key (it would have a different hash); existing conflicting bytes are never overwritten."""
        s = snapshot_manifest(m)
        raw = O.manifest_bytes(self._t, s); h = O.manifest_hash(self._t, s)
        if type(raw) is not bytes or type(h) is not bytes or O.sha256(raw) != h: raise Refusal("manifest", code="TYPED_MANIFEST_BYTES_HASH_MISMATCH")          # the hash is the hash of the EXACT raw bytes that will be stored
        try: xh = X.manifest_hash(independent_dict(self._t, s), self._t.enums)
        except (ValueError, KeyError, TypeError) as e: raise Refusal(str(e), code="TYPED_MANIFEST_INDEPENDENT_ENCODING_REFUSED")
        if xh != h: raise Refusal(h.hex(), code="TYPED_MANIFEST_INDEPENDENT_HASH_DIFFERS")
        side = _to_json(s)
        try: ok = O.manifest_bytes(self._t, _from_json(side)) == raw          # the sidecar is prepared and validated against the bytes BEFORE any write
        except (ValueError, KeyError, TypeError, IndexError): ok = False
        if not ok: raise Refusal(h.hex(), code="TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES")
        k = key(h.hex())
        if self._ensure(k, raw) != raw: raise Refusal(h.hex(), code="TYPED_MANIFEST_KEY_CONFLICT")                 # existing bytes are never overwritten
        self._ensure(sidecar_key(h.hex()), side)                                                                    # an existing sidecar is judged by the exact readback below, never replaced to hide corruption
        back = self.load(h.hex())                                                                                  # exact persisted readback BEFORE any success claim (conflicting/unreadable sidecar => no receipt)
        if O.manifest_bytes(self._t, back) != raw: raise Refusal(h.hex(), code="TYPED_MANIFEST_READBACK_DIFFERS")
        return TypedManifestReceipt(h.hex(), k, len(raw), True)
    def load(self, manifest_hash):
        """Read back by hash. The stored bytes are re-hashed, the sidecar object is rebuilt and must re-encode to exactly the stored bytes, and the independent encoder must agree; anything else is refused (never returned partially)."""
        h = _hex(manifest_hash); got = self._st.get(key(h)); side = self._st.get(sidecar_key(h))
        if got is None or side is None: raise Refusal(h, code="TYPED_MANIFEST_NOT_PERSISTED")
        raw = got[0]
        if O.sha256(raw).hex() != h: raise Refusal(h, code="TYPED_MANIFEST_BYTES_HASH_MISMATCH")
        try: m = _from_json(side[0]); ok = O.manifest_bytes(self._t, m) == raw and X.manifest_hash(independent_dict(self._t, m), self._t.enums).hex() == h
        except (ValueError, KeyError, TypeError, IndexError): ok = False
        if not ok: raise Refusal(h, code="TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES")
        return m

def common_identity_check(row, th, m):
    """The row's (or a row PROFILE's fixed) typed identity fields against the mapped, persisted, re-verified typed manifest `m` (hash `th`): quant_manifest_hash, feature_id/version and the source-named common identity fields. Shared by `TypedManifestBinding.check_row_declared` (verification) and the typed row route (BEFORE any commit), so both apply ONE relation."""
    if row.quant_manifest_hash != bytes.fromhex(th): raise Refusal(th, code="ROW_QUANT_MANIFEST_HASH_NOT_THE_MAPPED_TYPED_MANIFEST")
    if row.feature_id != m.feature_id or row.feature_version != m.feature_version: raise Refusal(th, code="ROW_FEATURE_IDENTITY_NOT_THE_TYPED_MANIFESTS")
    for f in ("state_schema_version", "logical_encoding_version", "arithmetic_contract_version"):       # source-named common identity fields (Parent p455-475): the row's state/encoding/arithmetic contract must be the typed manifest's own
        if getattr(row, f, None) != getattr(m, f): raise Refusal(f, code="ROW_" + f.upper() + "_NOT_THE_TYPED_MANIFESTS")

class TypedManifestBinding:
    """expression-kernel manifest hash (hex) -> typed manifest hash (hex) ONLY through the SUPPLIED `mapping` port. No port, or a port with no entry, is HELD; a mapped value is trusted only after the typed manifest is loaded and re-verified from the store."""
    def __init__(self, store, mapping=None):
        if not isinstance(store, TypedManifestStore): raise Refusal("store", code="TYPED_MANIFEST_BINDING_STORE_MISSING")
        self._s, self._m = store, mapping
    def typed_hash_for(self, expression_manifest_hash):
        if not callable(self._m): raise Refusal(str(expression_manifest_hash), code="TYPED_MANIFEST_MAPPING_PORT_UNBOUND_HELD")
        th = self._m(expression_manifest_hash)
        if th is None: raise Refusal(str(expression_manifest_hash), code="TYPED_MANIFEST_MAPPING_ABSENT_HELD")
        return _hex(th), self._s.load(th)
    def check_row(self, row, expression_manifest_hash): return self.check_row_declared(row, expression_manifest_hash)[0]
    def check_row_declared(self, row, expression_manifest_hash):
        """(typed hash, the manifest's own DECLARED invariant refs) from ONE load. Declared refs are carried as the manifest states them (INVARIANT_ID, Ref); no equality with any schema-component ref namespace is assumed. The row's typed identity fields against the mapped, persisted, re-verified typed manifest: quant_manifest_hash, feature_id and feature_version must all agree."""
        th, m = self.typed_hash_for(expression_manifest_hash)
        common_identity_check(row, th, m)
        return th, tuple(m.invariant_program_refs)
