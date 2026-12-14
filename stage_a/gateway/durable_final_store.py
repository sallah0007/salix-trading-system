"""DURABLE FinalResolutionStore over the existing ObjectStore port (generic recovery logic; real provider qualification stays HELD - InMemoryObjectStore/SimulationStore only here).
`DurableFinalResolutionStore(store)` write-through persists, per final resolution identity, ONE immutable record (identity + the stored outcome) with `put_if_absent`, and one request-binding record per (consumer_id, request_id); `recover()` rebuilds the in-memory
maps from `list_prefix`, so a restarted process returns the SAME stored outcome for a new request id on the same identity and never re-evaluates. An identity record that already exists with DIFFERENT bytes is an IntegrityFailure (no overwrite).
ENCODING STATUS: key names and the tagged-JSON outcome codec below are CANDIDATE, UNADMITTED internal encodings (FINAL_RESOLUTION_HASH / PACKAGE_HASH canonical bytes are open item D13). The codec only (de)serialises the closed set of Gateway outcome dataclasses
it names; an unknown tag, a field-set mismatch or a type outside the set refuses (fail closed). Single process only (D10): this does not provide cross-process atomicity.
Crash windows: outcome record is written BEFORE the request binding; a crash between them leaves an identity with no binding, which recover() accepts (a later request id simply binds); a binding whose identity record is absent is an IntegrityFailure on recover."""
import contextlib, copy, dataclasses, hashlib, json, os
from ..errors import Refusal, IntegrityFailure
from ..schema.encoding import Ref
from ..schema import objects as O
from . import contracts as C
from . import v038 as V

_CLASSES = {c.__name__: c for c in (C.Binding, C.NonDeliveryResolution, C.AdmissionFacts, C.AbsenceApplied, O.DeliveredFeatureEntry, Ref, V.FinalResolutionIdentity, V.NonDeliveryResolutionV038, V.StructuredOmission, V.VisibilityWatermark, V.ExpectedDependencyKey, C.RequestBasisFacts)}

_ND_V0 = frozenset(("request_id", "feature_id", "feature_version", "reason", "fence"))                                       # compact outcome as first stored
_ND_V1 = _ND_V0 | frozenset(("observed_state", "observed_available_asof", "dependency_ref", "bound_health_resolution_ref", "bound_health_resolved_at"))      # BATCH 86 layout
_ND_V2 = _ND_V1 | frozenset(("consumer_id", "target_consumer", "manifest_or_dataset_binding_id", "scope", "window_fence_id", "step_index", "data_vintage_mode", "vintage_ref", "instrument_id", "timeframe_id", "status_log_position", "status_log_ref", "resolver_observed_time"))      # layout of #407 at 11be3522
_V038_V0 = frozenset(("request_id", "identity", "status", "target_consumer", "eligibility_as_of_t", "causal_policy_id", "resolver_policy_id", "temporal_contract_id", "watermark", "omissions", "reason_codes", "created_ts", "issuer", "bound_health_resolution_ref", "bound_health_resolved_at"))      # before the two retained policy Refs
_V038_V1 = _V038_V0 | frozenset(("causal_policy_ref", "temporal_contract_ref"))      # with the retained Refs, before `unbound_inputs`
_ND_V3 = _ND_V2 | frozenset(("temporal_ref", "source_or_causal_policy_ref"))      # layout of #407 at 867e31ff (before the adopted policy reference and the creation time)
_ND_V4 = _ND_V3 | frozenset(("resolver_policy_ref", "created_ts"))      # layout before `health_evidence_class` (BATCH 101): decodes with the class NOT RECORDED, bytes untouched
_ND_V5 = _ND_V4 | frozenset(("health_evidence_class",))      # layout before the Step 1 revision 1 fields (rules_revision, admission, health_currentness, outage_basis, source_conflicts): decodes with them NOT RECORDED, bytes untouched, original interpretation kept
_ND_V6 = _ND_V5 | frozenset(("rules_revision", "admission", "health_currentness", "outage_basis", "source_conflicts"))      # layout of 3a1391d8 (BATCH 102): before due_point / outage_reported_at. Such a record is still READABLE and its immutable decision replays unchanged (bytes untouched); the two fields decode as NOT RECORDED. BATCH 104: authoritative completion of such a record HOLDS (`AUTHORITATIVE_COMPLETION_DUE_POINT_NOT_RECORDED_HELD`) because the ORIGINAL due point was never recorded and is not re-derived from any current policy; the earlier wording that it 'can complete only as before' was wrong. The synthetic projection is unchanged (tests: test_r56_step1_batch104_old_layout_and_legacy_routes)
_ND_V7 = _ND_V6 | frozenset(("due_point", "outage_reported_at"))      # layout before `request_semantics` (STEP 1 G1/G4, 8 Dec 2026): decodes with it NOT RECORDED, bytes untouched, original interpretation kept (no request basis, no causal origin)
_V038_V2 = _V038_V1 | frozenset(("unbound_inputs",))      # before resolver_policy_ref / authoritative / verification
_BIND_V0 = frozenset(("request_id", "entry", "delivered_feature_hash", "fence"))      # delivered Binding before the retained policy reference
_BIND_V1 = _BIND_V0 | frozenset(("resolver_policy_ref",))      # layout before `request_semantics` (STEP 1 G4): decodes with it NOT RECORDED, bytes untouched
_ABS_V0 = frozenset(("request_id", "feature_id", "feature_version", "absence_handling_applied_ref"))      # absence before the retained policy reference
_BIND_V2 = _BIND_V1 | frozenset(("request_semantics",))      # layout before `era` (Contract V0.38 Backfill/Live Era Disclosure): decodes with era NOT MARKED, bytes untouched
_LEGACY_FIELD_SETS = {C.Binding: (_BIND_V0, _BIND_V1, _BIND_V2), C.AbsenceApplied: (_ABS_V0,), C.NonDeliveryResolution: (_ND_V0, _ND_V1, _ND_V2, _ND_V3, _ND_V4, _ND_V5, _ND_V6, _ND_V7), V.NonDeliveryResolutionV038: (_V038_V0, _V038_V1, _V038_V2), V.VisibilityWatermark: (frozenset(("status_log_position", "observed_time")),)}      # the ONLY historical layouts that still decode; every other class/field set must match exactly

def encode(x):
    if isinstance(x, bool) or x is None or isinstance(x, (int, str)): return x
    if isinstance(x, bytes): return {"$b": x.hex()}
    if isinstance(x, tuple): return {"$tu": [encode(i) for i in x]}
    if isinstance(x, list): return [encode(i) for i in x]
    if dataclasses.is_dataclass(x) and type(x).__name__ in _CLASSES and _CLASSES[type(x).__name__] is type(x):
        return {"$t": type(x).__name__, "f": {f.name: encode(getattr(x, f.name)) for f in dataclasses.fields(x)}}
    raise Refusal(type(x).__name__, code="FINAL_OUTCOME_CODEC_TYPE_NOT_ALLOWED")
def decode(j):
    if j is None or isinstance(j, (bool, int, str)): return j
    if isinstance(j, list): return [decode(i) for i in j]
    if isinstance(j, dict):
        if set(j) == {"$b"} and isinstance(j["$b"], str): return bytes.fromhex(j["$b"])
        if set(j) == {"$tu"} and isinstance(j["$tu"], list): return tuple(decode(i) for i in j["$tu"])
        if set(j) == {"$t", "f"} and j["$t"] in _CLASSES and isinstance(j["f"], dict):
            cls = _CLASSES[j["$t"]]
            _names = {f.name for f in dataclasses.fields(cls)}
            if set(j["f"]) != _names and frozenset(j["f"]) not in _LEGACY_FIELD_SETS.get(cls, ()):      # exact field set for EVERY class; the single exception is the identified historical layout of the compact NonDeliveryResolution (before its optional evidence fields), whose omitted fields take their declared defaults. A partial new layout or any other record missing a field (e.g. a V0.38 record without ISSUER) refuses
                raise Refusal(j["$t"], code="FINAL_OUTCOME_CODEC_FIELDS_MISMATCH")
            return cls(**{k: decode(v) for k, v in j["f"].items()})
    raise Refusal("tag", code="FINAL_OUTCOME_CODEC_UNKNOWN_TAG")
def _expand_historical(j):
    """Expand ONLY the documented historical layout defaults of an ENCODED record: a tagged class whose field set is exactly one of its known historical layouts gains each missing field at its declared default (encoded). Everything else is returned
    unchanged, so a record that is merely missing fields (any other set) is never completed. Works on the encoded JSON tree; no object equality is involved."""
    if isinstance(j, list): return [_expand_historical(i) for i in j]
    if isinstance(j, dict):
        if set(j) == {"$tu"} and isinstance(j["$tu"], list): return {"$tu": [_expand_historical(i) for i in j["$tu"]]}
        if set(j) == {"$t", "f"} and j["$t"] in _CLASSES and isinstance(j["f"], dict):
            cls = _CLASSES[j["$t"]]; f = {k: _expand_historical(v) for k, v in j["f"].items()}
            if frozenset(f) in _LEGACY_FIELD_SETS.get(cls, ()):
                for fld in dataclasses.fields(cls):
                    if fld.name not in f:
                        if fld.default is dataclasses.MISSING: raise Refusal(j["$t"], code="FINAL_OUTCOME_CODEC_FIELDS_MISMATCH")
                        f[fld.name] = encode(fld.default)
            return {"$t": j["$t"], "f": f}
    return j

def _decision_only(j):
    """The encoded outcome with the attempt-time facts neutralised so two attempts at the SAME decision compare equal: the selected policy reference on every outcome kind, and the creation reading on a compact refusal."""
    if isinstance(j, dict) and isinstance(j.get("f"), dict):
        if j.get("$t") == "NonDeliveryResolution": return {"$t": j["$t"], "f": dict(j["f"], created_ts=None, resolver_policy_ref=None)}
        if j.get("$t") in ("Binding", "AbsenceApplied"): return {"$t": j["$t"], "f": dict(j["f"], resolver_policy_ref=None)}
    return j
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode()
def _ident_key(identity): return "final-resolution/id/" + hashlib.sha256(_dump(encode(identity))).hexdigest()
def _adm_key(identity): return "final-resolution/adm/" + hashlib.sha256(_dump(encode(identity))).hexdigest()
def _idh(identity): return hashlib.sha256(_dump(encode(identity))).hexdigest()
def _unk_prefix(identity): return "final-resolution/unk/" + _idh(identity) + "/"
def _unk_key(identity, aid): return _unk_prefix(identity) + aid      # BATCH 104b: ONE record per ATTEMPT, written BEFORE the attempt reads the clock (attempt-first trace)
def _done_prefix(identity): return "final-resolution/done/" + _idh(identity) + "/"
def _done_key(identity, aid): return _done_prefix(identity) + aid      # an attempt that obtained a governed reading but did not win the receipt (or could not record it) retires its marker WITH that reading
def _bas_key(identity): return "final-resolution/admbasis/" + hashlib.sha256(_dump(encode(identity))).hexdigest()
def _pin_key(identity): return "final-resolution/pin/" + hashlib.sha256(_dump(encode(identity))).hexdigest()
def _req_key(consumer_id, request_id): return "final-resolution/req/" + hashlib.sha256(_dump([consumer_id, request_id])).hexdigest()

@contextlib.contextmanager
def _malformed(kind):
    """R83 (item 7): a malformed PERSISTED record (unparseable bytes, wrong shape or type, missing field) is a scoped IntegrityFailure with the cause kept. Narrow: only the parse/shape error classes; a Refusal or IntegrityFailure raised inside passes through unchanged."""
    try: yield
    except (ValueError, KeyError, TypeError) as e: raise IntegrityFailure("malformed persisted %s record" % kind) from e

class FinalResolutionWriteNotCommitted(Exception):
    """Internal: the durable write failed and a read-back PROVED the record is absent. The caller's original exception is chained."""
class DurableFinalResolutionStore(V.FinalResolutionStore):
    """Phase-aware write-through. Phases: (1) pin, (2) final-resolution identity record = THE COMMIT POINT of a final outcome, (3) request binding.
    A failure BEFORE the commit point (read-back proves the record absent) rolls the provisional memory state back; the original error is re-raised and nothing was published.
    A write that RAISED but whose read-back finds the exact record is treated as committed. If the read-back itself fails the identity is HELD (`FINAL_RESOLUTION_RECOVERY_REQUIRED`): no second evaluation, no outcome, until `recover()` rebuilds from the store.
    A failure AFTER the commit point (request binding) keeps the committed identity and outcome in memory (a retry returns it, never re-evaluates) and removes only the request binding it created."""
    def __init__(self, store, expected_commit=None, time_port=None):
        """`expected_commit(request_id, identity) -> bool` is an OPTIONAL SUPPLIED readback (e.g. over the existing durable issued-package records) saying whether a final resolution for this request was ALREADY committed. For an identity this store does not hold: True = the committed record is MISSING (deleted/lost) -> refused BEFORE evaluation and consume; False = genuinely fresh; anything else (non-bool, raising) = HELD. Absent port = legacy behaviour, unchanged. No global sentinel, no blanket deny."""
        super().__init__(time_port); self._o = store; self._held = set(); self._unconfirmed = set(); self._adm_attempt = {}
        if expected_commit is not None and not callable(expected_commit): raise Refusal("expected_commit", code="FINAL_RESOLUTION_EXPECTED_COMMIT_PORT_INVALID")
        self._expected = expected_commit
    def _put(self, key, rec, equal=None):
        try:
            if self._o.put_if_absent(key, rec): return
            got = self._o.get(key)
        except Exception as e:
            try: got = self._o.get(key)
            except Exception: raise Refusal(key, code="FINAL_RESOLUTION_RECOVERY_REQUIRED") from e                # unknown commit and no read-back: hold
            if got is None: raise FinalResolutionWriteNotCommitted() from e
        if got is None or not (equal(got[0]) if equal else got[0] == rec): raise IntegrityFailure("record differs from the stored one")
    def _check_held(self, identity):
        if identity in self._held: raise Refusal(identity, code="FINAL_RESOLUTION_RECOVERY_REQUIRED")
    def set_pin(self, identity, pin, facts=None):
        with self._lock:
            self._check_held(identity); had = identity in self._pins
            super().set_pin(identity, pin, facts)
            rec = _dump({"identity": encode(identity), "pin": self._pins[identity], "facts": self._facts[identity]}); k = _pin_key(identity)
            def same(b):
                try: d = json.loads(b); return _dump(d["identity"]) == _dump(encode(identity)) and _dump(d["pin"]) == _dump(pin)      # type-preserving
                except Exception: return False
            try: self._put(k, rec, same)
            except FinalResolutionWriteNotCommitted as e:
                if not had: self._pins.pop(identity, None); self._facts.pop(identity, None)
                raise (e.__cause__ or e)
            except Refusal:
                if not had: self._pins.pop(identity, None); self._facts.pop(identity, None)
                self._held.add(identity); raise
            except BaseException:
                if not had: self._pins.pop(identity, None); self._facts.pop(identity, None)
                raise
    def admit(self, identity, basis=None, fence=None):
        """Durable FIRST admission (put_if_absent, first writer wins; a restarted process returns the stored time, basis AND fence). BATCH 104b: ATTEMPT-FIRST TRACE. Before an attempt without a known receipt reads the clock it durably writes its own attempt marker (unique id); if that write is not confirmed the attempt stops and the identity is held, so no reading is ever taken without a trace.
        The winning admission record names the attempt that wrote it; any OTHER marker that was never retired (with a governed reading) is an attempt whose arrival time is unknown. The late refusal needs that to be empty (`was_unreceipted`).
        An unreadable earlier write holds the identity until `recover()`."""
        if type(identity) is not V.FinalResolutionIdentity: raise Refusal("admit input", code="FINAL_RESOLUTION_INPUT_NOT_EXACT")
        with self._lock:
            self._check_held(identity)
            if basis is not None: self.check_basis(basis)
            if fence is not None: self._check_fence(fence)
            if identity in self._adm or self._adopt_existing(identity): return self._adm[identity], self._read_time()      # a receipt exists (here or written by another process): no new attempt trace is needed
            aid = os.urandom(8).hex()
            try: self._put(_unk_key(identity, aid), _dump({"identity": encode(identity), "attempt_id": aid}), lambda b: json.loads(b).get("attempt_id") == aid)
            except BaseException as e:      # the trace could not be confirmed: NO clock reading is taken, the identity is held (in this process, even across recover()) and the caller sees a hold
                self._held.add(identity); self._unconfirmed.add(identity)
                if isinstance(e, Refusal): raise
                raise Refusal("attempt trace", code="ADMISSION_ATTEMPT_TRACE_NOT_WRITTEN_HELD") from e
            now = self._read_time()      # an unreadable clock raises here: the marker stays UNRETIRED, which is the durable fact "an attempt happened and its time is unknown"
            k = _adm_key(identity); body = {"identity": encode(identity), "admitted_at": now, "attempt_id": aid}
            if basis is not None: body["basis"] = list(basis)
            if fence is not None: body["fence"] = fence
            rec = _dump(body); winner = []
            def same(b):
                try:
                    d = json.loads(b)
                    if _dump(d["identity"]) != _dump(encode(identity)): return False
                    v = d["admitted_at"]
                    if type(v) is not int or not 0 <= v <= 2**63 - 1: return False      # a stored value that is not a valid time is never adopted
                    wb = d.get("basis"); wb = None if wb is None else self.check_basis(tuple(wb))      # a stored basis that is not a valid basis is never adopted (Refusal -> not the winner)
                    wf = d.get("fence"); wf = None if wf is None else self._check_fence(wf)
                    wa = d.get("attempt_id"); wa = wa if type(wa) is str else None
                    winner.append((v, wb, wf, wa)); return True
                except Exception: return False
            try: self._put(k, rec, same)
            except FinalResolutionWriteNotCommitted as e:
                self._retire(identity, aid, now); raise (e.__cause__ or e)      # the reading was real but could not be recorded as the receipt: keep it with the retired marker if the store allows
            except Refusal:
                self._held.add(identity); raise
            at, wb, wf, wa = winner[0] if winner else (now, basis, fence, aid); self._adm[identity] = at; self._adm_attempt[identity] = wa
            if wb is not None: self._adm_basis[identity] = wb
            if wf is not None: self._adm_fence[identity] = wf
            if wa != aid: self._retire(identity, aid, now)      # lost the race with a readable clock: its reading is recorded
            return at, now
    def _adopt_existing(self, identity):
        """A process that has not loaded the store adopts an EXISTING receipt (time, basis, fence, attempt) before it writes any attempt marker. An unreadable read is not adoption (the atomic put decides). True if adopted."""
        try: got = self._o.get(_adm_key(identity))
        except Exception: return False      # only an optimisation: an unreadable store simply proceeds to the atomic put_if_absent path below (which holds if the outcome cannot be established)
        if got is None: return False
        with _malformed("admission"): d = json.loads(got[0]); same = _dump(d["identity"]) == _dump(encode(identity)); at = d.get("admitted_at")
        if not same or type(at) is not int or not 0 <= d["admitted_at"] <= 2**63 - 1: raise IntegrityFailure("admission record differs from its key")
        wb = d.get("basis"); wb = None if wb is None else self.check_basis(tuple(wb)); wf = d.get("fence"); wf = None if wf is None else self._check_fence(wf)
        self._adm[identity] = d["admitted_at"]; self._adm_attempt[identity] = d.get("attempt_id") if type(d.get("attempt_id")) is str else None
        if wb is not None: self._adm_basis[identity] = wb
        if wf is not None: self._adm_fence[identity] = wf
        return True
    def _retire(self, identity, aid, reading):
        """Best effort: record that this attempt DID obtain a governed reading. Failure leaves the marker unretired, which holds a late decision (fail-closed)."""
        try: self._put(_done_key(identity, aid), _dump({"identity": encode(identity), "attempt_id": aid, "reading": reading}), lambda b: json.loads(b).get("attempt_id") == aid)
        except BaseException: pass
    @staticmethod
    def _check_fence(f):
        from ..timestamps import is_ts
        if not is_ts(f): raise Refusal("fence", code="ADMISSION_FENCE_MALFORMED")
        return f
    def _attempts(self, identity):
        """(markers, retired {attempt_id: reading}) read from the STORE now; an unreadable store is a hold, never 'nothing there'."""
        try:
            marks = {}; done = {}
            for k in self._o.list_prefix(_unk_prefix(identity)):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed attempt marker unreadable")
                d = json.loads(got[0]); marks[d["attempt_id"]] = k
            for k in self._o.list_prefix(_done_prefix(identity)):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed retired attempt unreadable")
                d = json.loads(got[0]); done[d["attempt_id"]] = d["reading"]
            return marks, done
        except Refusal: raise
        except Exception as e: raise Refusal("attempt records", code="FINAL_RESOLUTION_RECOVERY_REQUIRED") from e
    def was_unreceipted(self, identity):
        """BATCH 104b: True when some attempt for this identity began and never obtained a recorded governed reading, other than the attempt that wrote the winning receipt. Read from the store at decision time."""
        with self._lock:
            if identity in self._unconfirmed: return True      # an attempt whose trace could not be confirmed (in-process flag; lost with the process: the documented boundary)
            marks, done = self._attempts(identity); win = self._adm_attempt.get(identity)
            return any(a != win and a not in done for a in marks)
    def earliest_retired_reading(self, identity):
        """The earliest governed reading recorded by an attempt that did not win the receipt (None if none). Only the late path needs it."""
        with self._lock:
            _, done = self._attempts(identity); r = [v for v in done.values() if type(v) is int]
            return min(r) if r else None
    def complete_basis(self, identity, basis):
        """BATCH 104: durable, first-writer-wins completion of the ORIGINAL basis of an admission recorded without one (separate immutable record; the admission record is never rewritten). A competing writer or a restarted process adopts the winner's basis whole."""
        if type(identity) is not V.FinalResolutionIdentity: raise Refusal("admit input", code="FINAL_RESOLUTION_INPUT_NOT_EXACT")
        with self._lock:
            self._check_held(identity); self.check_basis(basis)
            if identity not in self._adm: raise Refusal("admission", code="ADMISSION_BASIS_WITHOUT_ADMISSION")
            if identity in self._adm_basis: return self._adm_basis[identity]
            winner = []
            def same(b):
                try:
                    d = json.loads(b)
                    if _dump(d["identity"]) != _dump(encode(identity)): return False
                    winner.append(self.check_basis(tuple(d["basis"]))); return True
                except Exception: return False
            try: self._put(_bas_key(identity), _dump({"identity": encode(identity), "basis": list(basis)}), same)
            except FinalResolutionWriteNotCommitted as e: raise (e.__cause__ or e)
            except Refusal:
                self._held.add(identity); raise
            self._adm_basis[identity] = winner[0] if winner else basis
            return self._adm_basis[identity]
    def resolve(self, request_id, identity, evaluate, replay_check=None, commit_gate=None):
        if type(request_id) is not str or type(identity) is not V.FinalResolutionIdentity: raise Refusal("resolve inputs", code="FINAL_RESOLUTION_INPUT_NOT_EXACT")          # Root273 sweep: before any held-set / expected-commit lookup
        with self._lock:
            self._check_held(identity)
            if self._expected is not None and identity not in self._by_identity:
                try: exp = self._expected(request_id, identity)
                except Exception: raise Refusal(request_id, code="FINAL_RESOLUTION_EXPECTED_COMMIT_HELD")
                if type(exp) is not bool: raise Refusal(request_id, code="FINAL_RESOLUTION_EXPECTED_COMMIT_HELD")
                if exp: raise Refusal(request_id, code="FINAL_RESOLUTION_COMMITTED_RECORD_MISSING")        # an issued package already depends on this final resolution: re-evaluating would silently re-decide
            had_id = identity in self._by_identity; had_rq = (identity.consumer_id, request_id) in self._req_ids
            out = super().resolve(request_id, identity, evaluate, replay_check)      # (the in-memory store is provisional here: the DURABLE identity put below is the commit, and the optional gate wraps it)
            def undo():
                if not had_id: self._by_identity.pop(identity, None)
                if not had_rq: self._req_ids.pop((identity.consumer_id, request_id), None)
            rec = _dump({"identity": encode(identity), "outcome": encode(out)}); k = _ident_key(identity)
            settled = had_id      # the store ALREADY holds (committed, confirmed or recovered) this identity: nothing about it may change any more
            winner = []
            def same_final(b, _id=identity, _out=out):
                """REPLAY, not byte equality of a re-encoding: the stored record is the original immutable outcome and is NEVER rewritten. A record committed under an earlier known layout decodes to the same outcome (new optional fields None) and is the SAME decision; a different outcome, a different identity or a corrupt record is not.
                Winner adoption applies ONLY to a genuinely unsettled attempt (the identity was not yet held here): a competing writer or an unconfirmed (lost-ack) write. The two decision-time facts of an ATTEMPT (the creation reading and the exact selected policy reference) are not part of WHAT was decided: when the stored record differs from this attempt only in them, the stored (winning) write is retained and its values replace this attempt's; this attempt's reading is discarded."""
                try:
                    d = json.loads(b)      # TYPE-PRESERVING: compare canonical JSON text (true != 1, 1 != 1.0) after expanding only documented historical-layout defaults; decoded Python equality would treat them as equal
                    if _dump(d["identity"]) != _dump(encode(_id)): return False
                    st, mine = _expand_historical(d["outcome"]), encode(_out)
                    if _dump(st) == _dump(mine): return True
                    if settled: return False      # a KNOWN committed outcome: a later change to its creation reading or policy (or anything else) is a conflict, never a winner to adopt
                    if _dump(_decision_only(st)) != _dump(_decision_only(mine)): return False
                    w = decode(st)
                    if type(w) is C.NonDeliveryResolution and w.created_ts is not None and (type(w.created_ts) is not int or not 0 <= w.created_ts <= 2**63 - 1): return False      # a stored reading that is not a valid time is never adopted
                    winner.append(w); return True
                except Exception: return False
            gated = commit_gate is not None and not had_id      # R86 CONDITIONAL EFFECT (opt-in): a NEW durable final is entered under the supplied coordinator; a replay of an already-held identity writes nothing new and needs none
            with contextlib.ExitStack() as _x:
                if gated:
                    try: _x.enter_context(commit_gate())      # the live fence is re-checked INSIDE the coordinator; a refusal here is a clean pre-commit refusal: nothing was written, the identity is NOT held
                    except BaseException: undo(); raise
                try: self._put(k, rec, same_final)
                except FinalResolutionWriteNotCommitted as e: undo(); raise (e.__cause__ or e)
                except Refusal: undo(); self._held.add(identity); raise
                except BaseException: undo(); raise
            if winner: out = winner[0]; self._by_identity[identity] = copy.deepcopy(out)      # the WINNING write is the one record: its creation reading and policy reference are the ones retained and returned
            rb = _dump({"consumer_id": identity.consumer_id, "request_id": request_id, "identity_key": k}); rk = _req_key(identity.consumer_id, request_id)
            try: self._put(rk, rb)
            except FinalResolutionWriteNotCommitted as e:
                raise (e.__cause__ or e)               # the identity IS committed: keep the identity, the outcome AND the in-memory request RESERVATION (a different-window rebind of this request id stays refused); the binding record is re-attempted on the same-identity retry
            except Refusal:
                raise          # binding write of unknown commit state and unreadable: the identity is ALREADY committed (no second decision is possible), the reservation is kept, and the same-identity retry re-attempts the binding (put_if_absent + byte compare)
            return out
    def recover(self):
        """Rebuild the in-memory maps from the object store (restart). Does not evaluate anything. TRANSACTIONAL: everything is read and validated into LOCAL maps first; only a fully validated recovery replaces the live maps and releases holds. A failed recovery changes nothing and keeps every hold.
        A committed identity whose outcome names the request that decided it (`request_id`, same consumer) re-derives that request's reservation even if its binding record was never written (request-binding phase fault); conflicting associations are an IntegrityFailure. Old outcomes are never rewritten."""
        with self._lock:
            by, ids, pins, facts, reqs, adms, bases, fences, attempts = {}, {}, {}, {}, {}, {}, {}, {}, {}
            for k in self._o.list_prefix("final-resolution/id/"):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed identity record unreadable")
                with _malformed("identity"): d = json.loads(got[0]); ident = decode(d["identity"])
                if _ident_key(ident) != k: raise IntegrityFailure("identity record key does not match its content")
                with _malformed("identity outcome"): by[ident] = decode(d["outcome"])
                ids[k] = ident
            for k in self._o.list_prefix("final-resolution/pin/"):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed pin record unreadable")
                with _malformed("pin"): d = json.loads(got[0]); ident = decode(d["identity"])
                if _pin_key(ident) != k: raise IntegrityFailure("pin record key does not match its content")
                with _malformed("pin"): pins[ident] = d["pin"]; facts[ident] = d.get("facts")
            for k in self._o.list_prefix("final-resolution/adm/"):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed admission record unreadable")
                with _malformed("admission"): d = json.loads(got[0]); ident = decode(d["identity"])
                if _adm_key(ident) != k or type(d.get("admitted_at")) is not int or not 0 <= d["admitted_at"] <= 2**63 - 1: raise IntegrityFailure("admission record key/content invalid")
                adms[ident] = d["admitted_at"]
                if type(d.get("attempt_id")) is str: attempts[ident] = d["attempt_id"]
                if d.get("fence") is not None:
                    try: fences[ident] = self._check_fence(d["fence"])
                    except Refusal: raise IntegrityFailure("admission record fence invalid")
                if d.get("basis") is not None:
                    try: bases[ident] = self.check_basis(tuple(d["basis"]))
                    except (Refusal, TypeError, ValueError): raise IntegrityFailure("admission record basis invalid")      # BATCH 104: a non-iterable/garbled stored basis is a controlled integrity failure, never a raw TypeError      # a stored basis that is not a basis is an integrity failure, never silently dropped
            for k in self._o.list_prefix("final-resolution/unk/"):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed attempt marker unreadable")
                with _malformed("attempt marker"): d = json.loads(got[0]); ident = decode(d["identity"])
                if type(d.get("attempt_id")) is not str or _unk_key(ident, d["attempt_id"]) != k: raise IntegrityFailure("attempt marker key does not match its content")
            for k in self._o.list_prefix("final-resolution/done/"):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed retired attempt unreadable")
                with _malformed("retired attempt"): d = json.loads(got[0]); ident = decode(d["identity"])
                if type(d.get("attempt_id")) is not str or _done_key(ident, d["attempt_id"]) != k or type(d.get("reading")) is not int or not 0 <= d["reading"] <= 2**63 - 1: raise IntegrityFailure("retired attempt record invalid")
            for k in self._o.list_prefix("final-resolution/admbasis/"):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed basis record unreadable")
                with _malformed("basis"): d = json.loads(got[0]); ident = decode(d["identity"])
                if _bas_key(ident) != k or ident not in adms: raise IntegrityFailure("basis record key/content invalid or without an admission")
                try: stored = self.check_basis(tuple(d["basis"]))
                except (Refusal, TypeError, ValueError, KeyError): raise IntegrityFailure("admission basis record invalid")
                if bases.setdefault(ident, stored) != stored: raise IntegrityFailure("admission has two different original bases")
            for k in self._o.list_prefix("final-resolution/req/"):
                got = self._o.get(k)
                if got is None: raise IntegrityFailure("listed request binding unreadable")
                with _malformed("request binding"): d = json.loads(got[0]); ident = ids.get(d["identity_key"]); okreq = _req_key(d["consumer_id"], d["request_id"]) == k and ident is not None and ident.consumer_id == d["consumer_id"]
                if not okreq: raise IntegrityFailure("request binding without a matching identity record")
                reqs[(d["consumer_id"], d["request_id"])] = ident
            for ident, out in by.items():
                rid = getattr(out, "request_id", None)
                if isinstance(rid, str) and rid:
                    key = (ident.consumer_id, rid)
                    if reqs.setdefault(key, ident) != ident: raise IntegrityFailure("request id associated with two identities")
            self._by_identity, self._pins, self._facts, self._req_ids, self._adm, self._adm_basis, self._adm_fence = by, pins, facts, reqs, adms, bases, fences; self._adm_attempt = attempts
            self._held.clear()
        return len(self._by_identity)
