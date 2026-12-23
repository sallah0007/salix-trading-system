"""R81 SIM chain, candidate-package half: the joint-bound evaluation of the derived inputs and the deterministic SIMULATION joint source. Lives INSIDE the isolated candidate package so no default module imports it (test_r70 default isolation). NON-AUTHORITATIVE; SIMULATION_ONLY."""
import copy, threading
from ..errors import Refusal
from ..storage.byte_primitives import domain_hash
from . import adapter as CA, artifact_binding as AB, scalar as Z

def evaluate(derived, *, recheck=None, program_bytes, meta, decl, ceiling_ref, ceiling_values, wire_declared, opcode_mapping, program_ref, operator_set_version, joint_resolver, ceiling_pin, expected_program_ref_type, expected_ceiling_ref_type, class_compat_accepted=("SCALAR_CLOSED_FORM_RATIO",)):
    """the existing R80 joint-bound candidate path over the derived single-bar series; returns (value, report). The value is the evaluator's output, never a supplied number."""
    if not callable(recheck): raise Refusal("recheck", code="SIM_RECHECK_UNBOUND_HELD")                    # R82: a held Derived is never evaluated on its own say-so
    recheck(derived)                                                                                       # raises (refuses) when the pinned member, payload, rights or inputs differ
    series = {n: [v] for n, v in derived.inputs}
    rep = CA.run_candidate_program_bound_joint(program_bytes, meta, series, decl, ceiling_ref, ceiling_values, class_compat_accepted, wire_declared, opcode_mapping, program_ref, operator_set_version, joint_resolver, ceiling_pin, expected_program_ref_type, expected_ceiling_ref_type)
    vals = rep["values"]
    if type(vals) is not list or len(vals) != 1 or type(vals[0]) is not float: raise Refusal("values", code="SIM_PROGRAM_OUTPUT_NOT_ONE_FLOAT")
    return vals[0], rep

_TL = threading.local()
class _Section:
    """context manager over the coordinator lock that marks THIS thread as inside the critical section (R87)"""
    def __init__(self, lock, fences=None): self._l = lock; self._f = fences
    def __enter__(self):
        self._l.acquire(); _TL.depth = getattr(_TL, "depth", 0) + 1
        if self._f:      # R130: the cross-process tick fence of a bound journal is part of EVERY critical section of this coordinator (lock order: coordinator, then fence)
            import contextlib
            self._st = contextlib.ExitStack()
            try:
                for f in list(self._f): self._st.enter_context(f())
            except BaseException:
                _TL.depth -= 1; self._l.release(); raise
        return self
    def __exit__(self, *a):
        st = getattr(self, "_st", None); self._st = None
        try:
            if st is not None: st.close()
        finally: _TL.depth -= 1; self._l.release()
        return False
    def acquire(self, *a, **k): return self._l.acquire(*a, **k)
    def release(self): return self._l.release()

class SimJointAuthority:
    """DETERMINISTIC SIMULATION joint source (no adopted source exists; Manager 72 decision). ONE in-memory store under ONE lock: `put_*` DETACH (deep copy) what the caller passed, so a later change to the caller's object cannot change the stored artifact; `resolve` returns detached copies of program, ceiling and the sequence read TOGETHER under the lock; the joint version is a hash over the FULL content of both artifacts plus the sequence, so two answers with different content never share a version. Labelled SELF-ASSERTED: nothing here proves the answer true and no cross-authority guarantee is claimed."""
    def __init__(self): self._p, self._c, self._seq, self._lock = {}, {}, 0, threading.RLock(); self._fences = []
    def add_fence(self, f):
        """R130: register a context-manager factory entered inside every `hold()` (idempotent per object)"""
        if f not in self._fences: self._fences.append(f)
    def _bump(self): self._seq += 1
    def hold(self):
        """R86 the ONE SIM serialization coordinator: every mutation of this authority (program, ceiling, and any rights change routed through `serialized`) takes this same re-entrant lock, so a conditional effect executed under `hold()` is totally ordered against them: the mutation lands entirely BEFORE the effect (the effect's own re-check then refuses, no new effect) or entirely AFTER it (the commit wins; the history is retained and means 'valid at the commit instant'). SCOPE: this process, this authority object, and mutators that use it; an independent production authority is not covered"""
        return _Section(self._lock, self._fences)
    def _guard_mutation(self):
        """R87: a mutation attempted by the SAME thread while it is inside the coordinator's critical section (an irrevocable commit: the final store's identity put, the recording save, any callback they run) is REJECTED, not applied re-entrantly: otherwise the commit would land and then read back as REPLAY_STALE (Manager R86 reproduction: revoking inside `final_store._put('/id/')` still gave FRESH). A mutation from ANOTHER thread simply blocks on the lock until the section ends (ordered after the commit)."""
        if getattr(_TL, "depth", 0) > 0: raise Refusal("authority mutation inside an irrevocable commit", code="SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD")
    def serialized(self, fn):
        """run a state change of a dependency (e.g. a rights evidence version) under the same coordinator"""
        with self._lock: return fn()
    def put_program(self, art):
        self._guard_mutation()
        with self._lock: self._p[(art.ref_type, art.target_id)] = copy.deepcopy(art); self._bump()
    def put_ceiling(self, art):
        self._guard_mutation()
        with self._lock: self._c[(art.ref_type, art.target_id)] = copy.deepcopy(art); self._bump()
    def mutate_program(self, ref, **kw):
        import dataclasses as dc
        self._guard_mutation()
        with self._lock: k = (ref.ref_type, ref.target_id); self._p[k] = dc.replace(self._p[k], **kw); self._bump()
    def mutate_ceiling(self, pin, **kw):
        import dataclasses as dc
        self._guard_mutation()
        with self._lock: k = (pin.ref_type, pin.target_id); self._c[k] = dc.replace(self._c[k], **kw); self._bump()
    def resolve(self, program_ref, ceiling_pin):
        with self._lock:
            p = copy.deepcopy(self._p.get((program_ref.ref_type, program_ref.target_id))); c = copy.deepcopy(self._c.get((ceiling_pin.ref_type, ceiling_pin.target_id))); seq = self._seq
        ver = bytes.fromhex(domain_hash("TRK/SIM_JOINT_V2", repr((seq, None if p is None else _full(p), None if c is None else _full(c))).encode()))
        return AB.JointResolved(p, c, ver, seq)

def _full(a):
    """deterministic full-content image of an artifact (every dataclass field, recursively; dict keys sorted)"""
    import dataclasses as dc
    if dc.is_dataclass(a) and not isinstance(a, type): return (type(a).__name__, tuple((f.name, _full(getattr(a, f.name))) for f in dc.fields(a)))
    if isinstance(a, dict): return tuple(sorted((repr(k), _full(v)) for k, v in a.items()))
    if isinstance(a, (list, tuple)): return tuple(_full(x) for x in a)
    return a


class SimValueChain:
    """R82 reusable OPT-IN SIMULATION path (outside tests; candidate package, so no default Tracker module imports it). Joins validation BEFORE effect: sealed member -> exact payload -> decoded inputs -> rights -> recheck -> joint-bound evaluation -> row input reference bound to the pin -> verifier re-derivation FROM THE PIN. No writer, no production caller, no adopted wire format; every port is supplied."""
    def __init__(self, *, core, adapter, decoder, rights_port, input_names, authority, eval_kw, program_digest, held_inputs, required=(), strict=False):
        self.strict = strict is True
        self.core, self.adapter, self.decoder, self.rights, self.names, self.auth, self.kw, self.pd, self.held = core, adapter, decoder, rights_port, tuple(input_names), authority, dict(eval_kw), program_digest, held_inputs
        self.frozen = {}; self.required = tuple(required)
        pb = self.kw.get("program_bytes")
        try: actual = Z.program_digest_of_bytes(pb)[1]
        except Exception as e: raise Refusal("program", code="SIM_CHAIN_PROGRAM_BYTES_UNREADABLE_HELD") from e
        pd = self.pd.decode("ascii", "strict") if isinstance(self.pd, bytes) else self.pd
        if pd != actual: raise Refusal("program digest", code="SIM_CHAIN_PROGRAM_DIGEST_DIFFERS_HELD")          # R83: the digest bound into every row input hash is COMPUTED from the program bytes that are evaluated, never a caller label
        self.pd = actual
    def derive(self, fence, asof=None, tf="H1", instrument="XAUUSD", new_view=False):
        from ..tracker import sim_value_chain as V
        d = V.derive_inputs(self.core, self.adapter, instrument=instrument, timeframe=tf, query_asof=fence if asof is None else asof, fence=fence, held_inputs=self.held, decoder=self.decoder, rights_port=self.rights, input_names=self.names, required=self.required)
        k = (instrument, tf, d.query_asof, d.fence); old = self.frozen.get(k)
        if old is not None and old != d.snapshot_hash and not new_view: raise Refusal(str(k), code="SIM_HISTORICAL_VIEW_CHANGED_HELD")     # later admissions changed the selection of a decided view: held, never silently re-selected (no admission timestamp is invented)
        return d
    def freeze(self, d): self.frozen[(d.selected.instrument, d.selected.timeframe, d.query_asof, d.fence)] = d.snapshot_hash
    def hold(self):
        h = getattr(self.auth, "hold", None)
        if not callable(h): raise Refusal("authority", code="SIM_COORDINATOR_NOT_AVAILABLE_HELD")
        return h()
    def recheck(self, d):
        from ..tracker import sim_value_chain as V
        return V.recheck(self.core, self.adapter.core, d, decoder=self.decoder, rights_port=self.rights, input_names=self.names)
    def evaluate(self, d, **over):
        kw = dict(self.kw); kw.update(over); return evaluate(d, recheck=self.recheck, joint_resolver=self.auth.resolve, **kw)
    def row_ref(self, d, i, value):
        import struct
        from ..schema.encoding import Ref
        from ..tracker import sim_value_chain as V
        return Ref("INPUT_REF", V.pin_id(d, i), b"sim-derived-v0", None), d.input_hash(self.pd, struct.pack(">d", value))
    def resolve_inputs(self, decl):
        """the verifier's source: re-derive from each row ref's own PIN (durable ids), never from a fresh selection; None when anything differs. R83 STRICT: exact `Ref` type, ref_type INPUT_REF, version b"sim-derived-v0", no target hash, the id parses strictly AND re-encodes to the identical bytes (|020| is not |20|), no duplicate refs, and the returned value is the one just VERIFIED"""
        from ..schema.encoding import Ref
        from ..tracker import sim_value_chain as V
        out = []; seen = set()
        for item in decl:
            try: r, hh = item
            except (TypeError, ValueError): return None
            if type(r) is not Ref or r.ref_type != "INPUT_REF" or r.target_version != b"sim-derived-v0" or r.target_hash is not None or type(hh) is not bytes or len(hh) != 32 or r.target_id in seen: return None
            seen.add(r.target_id)
            try:
                pin, i = V.parse_pin_id(r.target_id); d = V.rederive_pinned(self.core, self.adapter.core, pin, decoder=self.decoder, rights_port=self.rights, input_names=self.names); v, _ = (self.evaluate_strict if self.strict else self.evaluate)(d)
            except Refusal: return None
            if V.pin_id(d, i) != r.target_id or self.row_ref(d, i, v)[1] != hh: return None
            out.append((r, hh, v))
        return {"declared": out}

    def _capture(self, d):
        """R83: ONE coherent supplied basis at the use edge: joint answer (looked up twice around the rights read, so a change between lookups is seen whichever side it lands on), rights evidence (VERSIONED), the pinned binding, the COMPUTED program digest and the ceiling content. No versioned basis -> hold."""
        from ..tracker import sim_value_chain as V
        pr, cp = self.kw["program_ref"], self.kw["ceiling_pin"]
        j1 = self.auth.resolve(pr, cp); rb = V.rights_basis(d, self.rights); j2 = self.auth.resolve(pr, cp)
        for j in (j1, j2):
            if getattr(j, "program", None) is None or getattr(j, "ceiling", None) is None or type(getattr(j, "joint_version", None)) is not bytes or not j.joint_version or type(getattr(j, "decision_seq", None)) is not int: raise Refusal("joint", code="SIM_USE_BASIS_UNVERSIONED_HELD")
        if type(rb[4]) is not int: raise Refusal("rights", code="SIM_USE_BASIS_UNVERSIONED_HELD")
        if (j1.joint_version, j1.decision_seq) != (j2.joint_version, j2.decision_seq): raise Refusal("joint", code="SIM_USE_BASIS_MOVED_HELD")
        return j2, (j2.joint_version, j2.decision_seq, rb, d.binding_hash, self.pd, repr(sorted(self.kw["ceiling_values"].items())))
    def evaluate_strict(self, d, **over):
        """R83: capture the coherent basis, recheck, evaluate WITH THE CAPTURED joint answer, capture again and require the identical basis (rights, joint version/sequence, pin, program, ceiling): a change during the evaluation refuses and returns NO value. A change AFTER the final capture is a later state (the route rechecks again before commit and before the consumers)."""
        ja, b1 = self._capture(d); kw = dict(self.kw); kw.update(over)
        v, rep = evaluate(d, recheck=self.recheck, joint_resolver=lambda *a, **k: ja, **kw)
        _, b2 = self._capture(d)
        if b1 != b2: raise Refusal("basis", code="SIM_USE_BASIS_MOVED_HELD")
        return v, rep

    def snapshot_guard(self, snapshot, d):
        """BEFORE any consumer effect: the snapshot a consumer is given must be PROVED to contain the derivation's sealed member. Relation proved: same Core-sealed manifest read, same instrument and timeframe, the same selected parent whose sealed member (key, digest, availability, vintage) equals the pinned one, and the snapshot fence is not before the derivation fence. A snapshot from another store, an earlier or different selection, or a different member is refused."""
        from ..tracker import sim_value_chain as V
        try: core, mh = snapshot["core"], snapshot["resolved_manifest_hash"]
        except (KeyError, TypeError): raise Refusal("snapshot", code="SIM_SNAPSHOT_SHAPE_NOT_EXACT")
        if core is not self.adapter.core: raise Refusal("snapshot", code="SIM_SNAPSHOT_FROM_ANOTHER_CORE")
        body, m = V._sealed_member(core, mh, d.selected.timeframe)
        if body["instrument"] != d.selected.instrument or body["fence"] < d.fence or body["query_asof"] < d.query_asof: raise Refusal(mh, code="SIM_SNAPSHOT_SCOPE_BEFORE_DERIVATION")
        if (m["key"], m["digest"], m["available_asof"], m["vintage"]) != (d.selected.key, d.selected.payload_digest, d.selected.available_asof, d.selected.vintage): raise Refusal(mh, code="SIM_SNAPSHOT_MEMBER_DIFFERS_FROM_DERIVATION")
        return True
