"""R83 candidate reusable OPT-IN strict SIM route (isolated, NON-AUTHORITATIVE, SIMULATION; CAND_*/SIM_* codes are not governed). Default-isolated: no default Tracker module imports this package and this module imports NO test file.

ENTRY POINT. `SimStrictRoute(chain, ledger, ports)` where `chain` is a `sim_chain.SimValueChain` (supplied raw observations already admitted through the Core's sole writer `admit_observation`), `ledger` a `PinLedger` over a supplied simulation object store, and `ports` the SUPPLIED owning-path callables (allowed fixtures; every one is a public owning call, none invents production wiring):
  commit_row(step, derived, value) -> row_hash      builds+commits the row through the owning row chain, input ref = `chain.row_ref(...)`
  accept_row(row_hash)                              owning RowAcceptor.accept
  publish_row(row_hash)                             owning RowPublication.publish
  published(row_hash) -> (published_row, authoritative_inputs, stored_row)    read-only: `SimulationPublicationPath.published_row_for`, `RowPublication.authoritative_inputs`, the row store
  deliver(kind, derived, value, snapshot) -> entry-bearing outcome      kind in ("FW", "ML"): the actual Composition.deliver / deliver_ml (or an MLConsumerPath leg)
INVOCATION: `r = route.step(fence, step, ...)` derives (pinned view if one is decided), evaluates (coherent use basis) and records; `route.use(r, snapshot=..., kinds=("FW","ML"))` runs every pre-effect check and only then the consumers. VALIDATION BEFORE EFFECT (nothing durable is written, nothing delivered, when any check refuses): snapshot required and proved to contain the derivation's sealed member; decided-view pin (persisted, first-writer-wins); recheck of the pinned members and rights; the ACTUAL published row compared with the publication path's own re-derivation from the accepted record and with this chain's value/binding; only then the consumer calls. After the calls the delivered entries are compared with the published row (detection, NOT the enforcement point).
UNGUARDED (listed, not hidden): the Composition/Gateway consumer methods themselves still accept a missing snapshot and carry no derivation (`deliver_ml` has no snapshot parameter); anything calling them directly bypasses this route. Legacy consumers are unchanged.
LIMITS: ports are supplied; the route proves consistency of the SIM records it is given and is not production intake or qualification."""
import hashlib, json
from ..errors import Refusal
from ..tracker import sim_value_chain as V
from . import sim_intent as SI
from ..gateway import durable_final_store as DF
from ..gateway import contracts as G

def _h(x): return hashlib.sha256(x).hexdigest()
def _k(d): return "%s|%s|%d|%d" % (d.selected.instrument, d.selected.timeframe, d.query_asof, d.fence)
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode("ascii")

def _typed_same(a, b):
    """R116 (item 10): TYPED recursive equality for an independent delivery expectation (`step_index=True` for 1 or `available_asof=22.0` for 22 used to pass because Python compares them equal)."""
    if type(a) is not type(b): return False
    if type(a) is dict: return set(a) == set(b) and all(_typed_same(a[k], b[k]) for k in a)
    if type(a) in (list, tuple): return len(a) == len(b) and all(_typed_same(x, y) for x, y in zip(a, b))
    if type(a) in (set, frozenset): return a == b and all(type(x) in (str, int) for x in a) and sorted(map(repr, a)) == sorted(map(repr, b))
    return a == b
class PinLedger:
    """persisted DECIDED-VIEW pins in a supplied simulation object store (put_if_absent / put_if_match / get / list_prefix): `pin/<sha(key)>` first-writer-wins {key, binding_hash, pin(text id of the sealed members), state PENDING|DECIDED}; `auth/<sha(key)>/<audit_id>` explicit, separate, auditable authorization of a NEW view {key, from, to, reason}. A pin survives a fresh service and a restore (it is a store record; include the store in the witnessed cut)."""
    def __init__(self, store): self._s = store
    @staticmethod
    def _pk(key): return "sim-route/pin/" + _h(key.encode("utf-8"))
    def get(self, key):
        got = self._s.get(self._pk(key))
        if got is None: return None
        try: d = json.loads(got[0])
        except ValueError as e: raise Refusal(key, code="SIM_PIN_RECORD_MALFORMED_HELD") from e
        if type(d) is not dict or d.get("key") != key or type(d.get("binding_hash")) is not str or type(d.get("pin")) is not str or d.get("state") not in ("PENDING", "DECIDED"): raise Refusal(key, code="SIM_PIN_RECORD_MALFORMED_HELD")
        return d
    def pin(self, key, binding_hash, pin_text):
        """first writer wins; the same view again is idempotent; a DIFFERENT view is held (never overwritten)"""
        rec = {"key": key, "binding_hash": binding_hash, "pin": pin_text, "state": "PENDING"}
        if self._s.put_if_absent(self._pk(key), _dump(rec)): return rec
        cur = self.get(key)
        if cur is None or cur["binding_hash"] != binding_hash: raise Refusal(key, code="SIM_DECIDED_VIEW_CHANGED_HELD")
        return cur
    def decided(self, key):
        cur = self.get(key); got = self._s.get(self._pk(key))
        if cur is None: raise Refusal(key, code="SIM_PIN_RECORD_MISSING_HELD")
        if cur["state"] == "DECIDED": return cur
        new = dict(cur, state="DECIDED")
        if not self._s.put_if_match(self._pk(key), _dump(new), got[1]):
            cur = self.get(key)
            if cur is None or cur["state"] != "DECIDED": raise Refusal(key, code="SIM_PIN_STATE_RACE_HELD")
            return cur
        return new
    def authorize_new_view(self, key, new_binding_hash, audit_id, reason, *, purpose="", scope="", operation=""):
        """explicit, auditable, separate: records (does not apply) the authorization of ONE new view for ONE operation; the old pin and every earlier decision stay as evidence. The record binds subject (key), old and new binding, audit id, purpose, scope and operation; an audit id may be used once (same content = idempotent; any different content = `SIM_VIEW_AUTHORIZATION_AUDIT_ID_REUSED`)."""
        cur = self.get(key)
        if cur is None: raise Refusal(key, code="SIM_NO_DECIDED_VIEW_TO_REPLACE")
        if not all(type(x) is str for x in (audit_id, reason, purpose, scope, operation)) or not audit_id or not reason or not purpose or not scope or not operation: raise Refusal(key, code="SIM_VIEW_AUTHORIZATION_FIELDS_MALFORMED")
        rec = {"key": key, "from": cur["binding_hash"], "to": new_binding_hash, "reason": reason, "audit_id": audit_id, "purpose": purpose, "scope": scope, "operation": operation}
        ak = "sim-route/auth/%s/%s" % (_h(key.encode("utf-8")), _h(audit_id.encode("utf-8")))
        if self._s.put_if_absent(ak, _dump(rec)): return rec
        got = self._s.get(ak)
        if got is None or json.loads(got[0]) != rec: raise Refusal(audit_id, code="SIM_VIEW_AUTHORIZATION_AUDIT_ID_REUSED")
        return rec
    def authorization(self, key, old_hash, new_hash, audit):
        """the ONE record the caller names (exact audit id + purpose + scope + operation) or a typed refusal: another id, another operation, another binding or a malformed record never selects a new view"""
        if type(audit) is not dict or set(audit) != {"audit_id", "purpose", "scope", "operation"} or not all(type(v) is str and v for v in audit.values()): raise Refusal("audit", code="SIM_VIEW_AUTHORIZATION_NOT_MATCHED_HELD")
        got = self._s.get("sim-route/auth/%s/%s" % (_h(key.encode("utf-8")), _h(audit["audit_id"].encode("utf-8"))))
        if got is None: raise Refusal(audit["audit_id"], code="SIM_VIEW_AUTHORIZATION_NOT_MATCHED_HELD")
        try: d = json.loads(got[0])
        except (ValueError, TypeError) as e: raise Refusal(key, code="SIM_VIEW_AUTHORIZATION_MALFORMED_HELD") from e
        want = {"key": key, "from": old_hash, "to": new_hash, "audit_id": audit["audit_id"], "purpose": audit["purpose"], "scope": audit["scope"], "operation": audit["operation"]}
        if type(d) is not dict or any(d.get(k) != v for k, v in want.items()): raise Refusal(audit["audit_id"], code="SIM_VIEW_AUTHORIZATION_NOT_MATCHED_HELD")
        return d
    # ---- per-operation completion (separate from the view pin) ----
    @staticmethod
    def _ok(opid): return "sim-route/op/" + _h(opid.encode("utf-8"))
    def op_get(self, opid):
        got = self._s.get(self._ok(opid))
        if got is None: return None
        try: d = json.loads(got[0])
        except ValueError as e: raise Refusal(opid, code="SIM_OPERATION_RECORD_MALFORMED_HELD") from e
        if type(d) is not dict or d.get("op") != opid or op_record_problem(d): raise Refusal(opid, code="SIM_OPERATION_RECORD_MALFORMED_HELD")
        return d
    def op_begin(self, opid, key, binding_hash, row_hash, kinds, basis):
        rec = {"op": opid, "key": key, "binding_hash": binding_hash, "row": row_hash, "kinds": list(kinds), "basis": basis, "legs": {k: {"state": "PENDING", "receipt": ""} for k in kinds}, "complete": False}
        if self._s.put_if_absent(self._ok(opid), _dump(rec)): return rec
        cur = self.op_get(opid)
        if cur is None or (cur["key"], cur["binding_hash"], cur["row"], cur["kinds"]) != (key, binding_hash, row_hash, list(kinds)): raise Refusal(opid, code="SIM_OPERATION_ID_REUSED_FOR_ANOTHER_REQUEST_HELD")
        return cur
    def op_leg(self, opid, kind, state, receipt="", detail=None):
        for _ in range(8):
            got = self._s.get(self._ok(opid)); cur = self.op_get(opid); leg = cur["legs"][kind]
            if leg["state"] in ("DONE", "NON_DELIVERY") and (state, receipt, detail) != (leg["state"], leg["receipt"], leg.get("detail")): raise Refusal(opid, code="SIM_OPERATION_LEG_IMMUTABLE_HELD")      # a saved final is never rewritten
            if (leg["state"], leg["receipt"], leg.get("detail")) == (state, receipt, detail): return cur
            cur["legs"][kind] = dict({"state": state, "receipt": receipt}, **({"detail": detail} if detail is not None else {})); cur["complete"] = all(v["state"] in ("DONE", "NON_DELIVERY") for v in cur["legs"].values())
            if self._s.put_if_match(self._ok(opid), _dump(cur), got[1]): return cur
        raise Refusal(opid, code="SIM_OPERATION_STATE_RACE_HELD")

def op_record_problem(d):
    """None when `d` is a well-formed operation record, else a short reason. Shared by the ledger reader and the restore transition rule (one definition)."""
    if type(d) is not dict: return "not a dict"
    ok = type(d.get("op")) is str and type(d.get("legs")) is dict and type(d.get("basis")) is str and type(d.get("kinds")) is list and sorted(d["kinds"]) == sorted(d["legs"]) and type(d.get("complete")) is bool
    if ok:
        for v in d["legs"].values():
            if type(v) is not dict or v.get("state") not in ("PENDING", "DONE", "NON_DELIVERY", "ENTRY_DIFFERS") or type(v.get("receipt")) is not str: ok = False; break
            if v["state"] in ("DONE", "NON_DELIVERY") and (len(v["receipt"]) != 64 or any(c not in "0123456789abcdef" for c in v["receipt"])): ok = False; break      # a terminal leg always names its complete 64-hex receipt identity
            if v["state"] == "NON_DELIVERY" and (type(v.get("detail")) is not dict or not v["detail"].get("code") or not v["detail"].get("reason")): ok = False; break   # a terminal denial names its type and reason
    if ok and d["complete"] != all(v["state"] in ("DONE", "NON_DELIVERY") for v in d["legs"].values()): ok = False                     # no phantom completion
    return None if ok else "malformed"

def _exact_kinds(kinds):
    """ONE nonempty exact selection, snapshotted once: a tuple/list of unique exact `str` from FW/ML; an iterator, set, str, empty or duplicate selection is a typed refusal BEFORE any effect"""
    if type(kinds) not in (tuple, list): raise Refusal("kinds", code="SIM_STRICT_KINDS_NOT_EXACT_SELECTION_HELD")
    k = tuple(kinds)
    if not k or any(type(x) is not str or x not in ("FW", "ML") for x in k) or len(set(k)) != len(k): raise Refusal("kinds", code="SIM_STRICT_KINDS_NOT_EXACT_SELECTION_HELD")
    return k
def _jx(x):
    if isinstance(x, bytes): return {"hex": x.hex()}
    if isinstance(x, dict): return {k: _jx(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [_jx(v) for v in x]
    return x
def _receipt_id(kind, sel, stored, denial=None):
    """the COMPLETE immutable receipt identity of one leg: the consumer, the request/window selectors, and the owning store's own canonical encoding of the STORED final outcome (every field incl. the entry's step, bits and transition ref), plus the exact denial type and reason for a terminal denial. Never a repr, never partial bits."""
    return _h(_dump({"kind": kind, "sel": _jx(sel), "outcome": _jx(DF.encode(stored)), "denial": denial}))

_MISSING = object()
class SimStrictRoute:
    """VALIDITY INSTANT (synthetic, defined here): a fresh effect is valid at instant I iff, at I, (a) the pinned members + rights recheck passes, (b) `chain.evaluate_strict` re-evaluates the ACTUAL program bytes to the SAME float bits (a revoked/changed program, ceiling, joint generation/sequence, rights version, decoder or pin refuses), (c) the coherent basis token equals the one registered when the value was evaluated, (d) the snapshot relation and the authoritative published-row comparison hold. I is taken at: evaluation (`evaluate`), row commit (`record`), accept, publish, and IMMEDIATELY BEFORE EACH fresh FW/ML leg in `use`. Between a check and the owning module's own durable write no cross-authority transaction exists: the route can only fence (check immediately before, compare the concrete entry after, hold the operation instead of completing it); a final already written is immutable and is never undone."""
    def __init__(self, chain, ledger, ports):
        need = ("commit_row", "accept_row", "publish_row", "published", "deliver", "intent_fields", "stored_outcome")
        if not all(callable(ports.get(n)) for n in need): raise Refusal("ports", code="SIM_ROUTE_PORTS_INCOMPLETE_HELD")
        if getattr(chain, "strict", False) is not True: raise Refusal("chain", code="SIM_ROUTE_CHAIN_NOT_STRICT_HELD")          # the route only runs on a chain that builds the coherent versioned use basis
        self.chain, self.ledger, self.ports = chain, ledger, dict(ports); self._basis = {}; self.status = {}; self._proj = {}; self._rowreg = {}
    # -- derivation: a decided view is re-derived from its PINNED members, never re-selected --
    def derive(self, fence, asof=None, tf="H1", instrument="XAUUSD", new_view_audit=None):
        d = self.chain.derive(fence, asof, tf, instrument, new_view=True)           # the chain's in-memory guard is not the authority here: the persisted ledger is
        key = _k(d); cur = self.ledger.get(key)
        if cur is None or cur["binding_hash"] == d.binding_hash: return d
        if new_view_audit is not None:
            self.ledger.authorization(key, cur["binding_hash"], d.binding_hash, new_view_audit); return d      # an explicitly authorized NEW view (exact id, purpose, scope, operation, bindings) is a separate derivation; the old decision is untouched
        pin, i = V.parse_pin_id(cur["pin"].encode("utf-8")); old = V.rederive_pinned(self.chain.core, self.chain.adapter.core, pin, decoder=self.chain.decoder, rights_port=self.chain.rights, input_names=self.chain.names)
        if old.binding_hash != cur["binding_hash"]: raise Refusal(key, code="SIM_DECIDED_VIEW_CHANGED_HELD")
        return old                                                                   # late evidence never changes a decided view
    @staticmethod
    def _vbits(value):
        import struct
        if type(value) is not float: raise Refusal("value", code="SIM_VALUE_NOT_FLOAT")
        return struct.pack(">d", value).hex()
    def eff_hold(self):
        """R130: the coordinator, and (when a tick journal is bound) the cross-process fence of its depended-on instruments, for the instant {live check, durable write}"""
        f = self.ports.get("tick_fence")
        if f is None: return self.chain.hold()
        import contextlib
        st = contextlib.ExitStack(); st.enter_context(self.chain.hold()); st.enter_context(f()); return st
    def live_ticks(self, fn):
        tc = self.ports.get("tick_check")
        return fn if tc is None else (lambda: (fn(), tc())[0])
    def hold(self):
        """R86: the SIM serialization coordinator (see `SimJointAuthority.hold`): effects that must be ordered against a revocation run under it"""
        return self.chain.hold()
    def evaluate(self, d):
        v, rep = self.chain.evaluate_strict(d); _, b = self.chain._capture(d)
        self._basis[d.binding_hash] = (repr(b), self._vbits(v)); return v, rep           # the instant of evaluation: basis token and value bits are registered together
    def _proof(self, d, value):
        """(a)-(c) above; -> the basis token. Raises the owning refusal (e.g. CAND_BOUND_ARTIFACT_REVOKED) or SIM_USE_BASIS_*"""
        reg = self._basis.get(d.binding_hash)
        if reg is None: raise Refusal("basis", code="SIM_USE_BASIS_NOT_REGISTERED_HELD")
        self.chain.recheck(d); v2, _ = self.chain.evaluate_strict(d); _, b = self.chain._capture(d)
        if self._vbits(v2) != reg[1] or self._vbits(value) != reg[1]: raise Refusal("value", code="SIM_USE_VALUE_BITS_DIFFER_HELD")
        if repr(b) != reg[0]: raise Refusal("basis", code="SIM_USE_BASIS_MOVED_HELD")
        return reg[0]
    def record(self, step, d, value):
        with self.chain.hold():      # R87: the row effect is ONE critical section with its proof (a same-thread authority mutation inside it is rejected; another thread waits)
            self._proof(d, value); h = self.ports["commit_row"](step, d, value)          # instant: row commit
        self._rowreg[h] = (d.binding_hash, step)                                       # R85: THIS row hash was committed for THIS derivation at THIS step; accept/publish/use of the row for another derivation is held
        rp = self.ports.get("row_projection")
        if callable(rp):
            bits = rp(h)                                                                  # R85: the ACTUAL committed row's projection (a cumulative state projection may differ from the raw formula value); registered as its own quantity, never forced equal to the value
            if type(bits) is not bytes: raise Refusal("projection", code="SIM_ROW_PROJECTION_NOT_BYTES_HELD")
            self._proj[h] = (step, bits)
        return h
    def reattach_row(self, d, step, value):
        """R87 RESTART BEFORE THE FIRST CONSUMER EFFECT: find the durable pending row committed for THIS derivation at THIS step (its input ref/hash equals the route's recomputation for (d, step, value), and its event time/predecessor chain are the next link), re-register it with the route (row registration + projection) and adopt it as the chain head. Returns the row hash, or None when no such row exists (then `record` is the correct, first commit). Two rows for one derivation/step, or a row at another step, are held; nothing is written."""
        ref, hh = self.chain.row_ref(d, step, value); hits = [h for h, row in self.ports["pending_rows"]() if tuple(row.input_refs_and_hashes) == ((ref, hh),)]
        if len(hits) > 1: raise Refusal(str(step), code="SIM_REATTACH_ROW_FORKED_HELD")
        if not hits: return None
        h = hits[0]; self.ports["adopt_row"](h); self._rowreg[h] = (d.binding_hash, step); rp = self.ports.get("row_projection")
        if callable(rp):
            bits = rp(h)
            if type(bits) is not bytes: raise Refusal("projection", code="SIM_ROW_PROJECTION_NOT_BYTES_HELD")
            self._proj[h] = (step, bits)
        return h
    def adopt_published_prefix(self, step, row_hash):
        """R87 RESTART: a step whose row is already ACCEPTED AND PUBLISHED durably needs no derivation (re-deriving after a LATER observation was admitted would see more data than the original did); only the chain head is adopted, and only if the pending rows form the exact predecessor chain up to this step. Returns True when the step is fully done."""
        rows = sorted(self.ports["pending_rows"](), key=lambda p: p[1].event_time)
        if step >= len(rows) or rows[step][0] != row_hash or (step > 0 and rows[step][1].predecessor_row_hash != rows[step - 1][0]): return False
        try: pub = self.ports["published"](row_hash)[0]
        except Exception: return False
        if getattr(pub, "step_index", None) != step: return False
        self.ports["adopt_row"](row_hash); return True
    def pinned_view(self, key):
        """R86 READ-ONLY re-derivation of a DECIDED view from its persisted pin: no snapshot is sealed and no Core record is written (`derive` re-seals). Held unless the re-derived binding equals the saved one."""
        cur = self.ledger.get(key)
        if cur is None: raise Refusal(key, code="SIM_PINNED_VIEW_NOT_DECIDED_HELD")
        pin, i = V.parse_pin_id(cur["pin"].encode("utf-8")); old = V.rederive_pinned(self.chain.core, self.chain.adapter.core, pin, decoder=self.chain.decoder, rights_port=self.chain.rights, input_names=self.chain.names)
        if old.binding_hash != cur["binding_hash"]: raise Refusal(key, code="SIM_DECIDED_VIEW_CHANGED_HELD")
        return old
    def rehydrate(self, d, row_hash, step, operation):
        """R86 RESTART: the route keeps its row registration, its row projection and its use basis only in process memory, so a route rebuilt over restored stores could never pass the strict fresh checks (REPLAY_STALE for a reason that is not a changed authority). Re-register them from DURABLE facts only: the saved operation record must name exactly this derivation and row; the published row must carry this step; the projection is read from the committed row through the owning port; the use basis is re-captured by evaluating the pinned derivation. Nothing is written."""
        op = self.ledger.op_get(operation)
        if op is None or op.get("key") != _k(d) or op.get("binding_hash") != d.binding_hash or op.get("row") != row_hash: raise Refusal(operation, code="SIM_REHYDRATE_OPERATION_DIFFERS_HELD")
        pub = self.ports["published"](row_hash)[0]
        if getattr(pub, "step_index", None) != step: raise Refusal(str(step), code="SIM_REHYDRATE_STEP_DIFFERS_HELD")
        v, _ = self.evaluate(d); self._rowreg[row_hash] = (d.binding_hash, step)
        rp = self.ports.get("row_projection")
        if callable(rp):
            bits = rp(row_hash)
            if type(bits) is not bytes: raise Refusal("projection", code="SIM_ROW_PROJECTION_NOT_BYTES_HELD")
            self._proj[row_hash] = (step, bits)
        return v
    def _row_is_for(self, d, row_hash, step=None):
        reg = self._rowreg.get(row_hash)
        if reg is None or reg[0] != d.binding_hash or (step is not None and reg[1] != step): raise Refusal("row", code="SIM_ROW_NOT_RECORDED_FOR_THIS_DERIVATION_HELD")
    def accept(self, d, value, row_hash):
        with self.chain.hold(): self._proof(d, value); self._row_is_for(d, row_hash); return self.ports["accept_row"](row_hash)                 # instant: accept (R87: one critical section)
    def publish(self, d, value, row_hash):
        with self.chain.hold(): self._proof(d, value); self._row_is_for(d, row_hash); return self.ports["publish_row"](row_hash)                # instant: publish (R87: one critical section)
    def _leg_checks(self, d, value, step, row_hash, snapshot):
        basis = self._proof(d, value); self.chain.snapshot_guard(snapshot, d)
        pub, auth, row = self.ports["published"](row_hash)
        reg = self._proj.get(row_hash)
        bad = V.published_row_problems(pub, auth, d, value, step_index=step, program_digest=self.chain.pd, row=row, projection_bits=None if reg is None else reg[1])
        if bad: raise Refusal(bad[0], code="SIM_STRICT_PUBLISHED_ROW_REFUSED:" + bad[0])
        return basis, pub
    def _port(self, name):
        f = self.ports.get(name)
        if not callable(f): raise Refusal(name, code="SIM_ROUTE_PORT_MISSING_HELD")
        return f
    def _stored(self, k):
        try: return self._port("stored_outcome")(k)
        except Refusal: raise
        except Exception as e: raise Refusal(k, code="SIM_STORED_OUTCOME_READ_FAILED_HELD") from e
    def _delivery_problems(self, k, o, bs, d, step):
        """R106: ports['expected_delivery'](kind, d, step) -> {attribute: expected value, 'bindings_encoded': (DF.encode(binding), ...)} supplied by something OTHER than the producer (a SIM fixture in tests; no appointed oracle). `ports['require_expected_delivery'] is True` HOLDS when none is supplied. Absent both = the legacy path (named, not a pass)."""
        ex = self.ports.get("expected_delivery")
        if ex is None: return "EXPECTATION_NOT_SUPPLIED" if self.ports.get("require_expected_delivery") is True else None
        if not callable(ex): return "EXPECTATION_PORT_NOT_CALLABLE"
        want = ex(k, d, step)
        if type(want) is not dict or not want: return "EXPECTATION_MISSING"
        if self.ports.get("require_expected_delivery") is True:      # R114 (11): the STRICT edge needs a COMPLETE typed expectation; a partial one (only request_id / row_id keys) used to consume COMPLETE_VERIFIED while every other field was unchecked
            need = {"bindings_encoded"} if k == "FW" else {"bindings_encoded", "row_id", "generation_binding_ref", "row_eligibility_reason", "row_exclusion_reason", "absence_applied"}
            if set(want) - need: return "EXPECTATION_UNKNOWN_KEY:" + ",".join(sorted(map(str, set(want) - need)))
            if need - set(want): return "EXPECTATION_INCOMPLETE:" + ",".join(sorted(need - set(want)))
            if type(want["bindings_encoded"]) is not tuple or not want["bindings_encoded"]: return "EXPECTATION_BINDINGS_MALFORMED"
        for f, v in want.items():
            if f == "bindings_encoded":
                if not _typed_same(tuple([DF.encode(b) for b in bs]), tuple(v)): return "bindings"      # R116 (item 10): typed, recursive: 1 is not True, 22 is not 22.0, a list is not a tuple, on BOTH sides
            elif not _typed_same(getattr(o, f, _MISSING), v): return f
        return None
    @staticmethod
    def _bindings(k, o):
        if k == "FW":
            if type(o) is not G.Binding: raise Refusal(k, code="SIM_LEG_RECEIPT_MISSING_HELD")
            return (o,)
        bs = getattr(o, "bindings", None)
        if getattr(o, "included", None) is not True or type(bs) not in (tuple, list) or len(bs) != 1 or type(bs[0]) is not G.Binding: raise Refusal(k, code="SIM_LEG_RECEIPT_MISSING_HELD")
        return tuple(bs)
    @staticmethod
    def _denial_problems(k, stored, reason, sel, step, snapshot):
        if type(stored) is G.NonDeliveryResolution:
            if stored.reason != reason: return "reason"
            for f, g in (("consumer_id", "consumer_id"), ("scope", "scope"), ("manifest_or_dataset_binding_id", "binding_id"), ("window_fence_id", "window_fence_id")):
                if getattr(stored, f, None) is not None and getattr(stored, f) != sel[g]: return f
            if stored.step_index is not None and stored.step_index != step: return "step_index"
        elif type(stored) is G.Binding and k == "FW":                                       # a Binding the Gateway issued but the FW receiver refused: the ONLY receive-side denial of the owning path is the row-snapshot blockers, RECOMPUTED here from the owning function and required equal to the stated reason
            from ..tracker.row_snapshot import row_snapshot_blockers
            bl = row_snapshot_blockers(snapshot, stored.entry)
            if not bl or ",".join(bl) != reason: return "reason"
        else: return "type"
        return ""
    def use(self, d, value, step, row_hash, *, snapshot, kinds=("FW", "ML"), operation=None):
        """every check BEFORE the first consumer call and again before EACH fresh leg; -> {kind: outcome}; `self.status[kind]` in FRESH / REPLAY_CURRENT / REPLAY_STALE / NON_DELIVERY. Completion (the view pin DECIDED) is marked only when EVERY requested leg has an exact durable receipt (port `receipt`) or an exact terminal NON_DELIVERY."""
        self.status = {}                                                                    # status is PER INVOCATION: a refused call never leaves the previous call's labels behind
        kinds = _exact_kinds(kinds)
        if snapshot is None: raise Refusal("snapshot", code="SIM_STRICT_SNAPSHOT_REQUIRED_HELD")
        if operation is not None and (type(operation) is not str or not operation): raise Refusal("operation", code="SIM_STRICT_OPERATION_ID_MALFORMED_HELD")
        key = _k(d); cur = self.ledger.get(key)
        if cur is not None and cur["binding_hash"] != d.binding_hash: raise Refusal(key, code="SIM_DECIDED_VIEW_CHANGED_HELD")
        opid = operation or "op|%s|%s|%s" % (key, row_hash, "+".join(kinds)); old = self.ledger.op_get(opid); fresh_err = None; basis = None
        try: basis, pub = self._leg_checks(d, value, step, row_hash, snapshot)
        except Refusal as e: fresh_err = e
        need_fresh = old is None or any(old["legs"].get(k, {"state": "PENDING"})["state"] not in ("DONE", "NON_DELIVERY") for k in kinds)
        if need_fresh and fresh_err is not None: raise Refusal(fresh_err.args[0] if fresh_err.args else key, code="SIM_STRICT_FRESH_EFFECT_HELD:" + fresh_err.code) from fresh_err      # NO new effect on an invalid basis; saved finals stay as they are
        if old is None:
            self.ledger.pin(key, d.binding_hash, V.pin_id(d, 0).decode("utf-8")); old = self.ledger.op_begin(opid, key, d.binding_hash, row_hash, kinds, basis)       # first writer wins BEFORE the first decision
        elif (old["key"], old["binding_hash"], old["row"], old["kinds"]) != (key, d.binding_hash, row_hash, list(kinds)): raise Refusal(opid, code="SIM_OPERATION_ID_REUSED_FOR_ANOTHER_REQUEST_HELD")
        elif basis is not None and old["basis"] != basis and need_fresh: raise Refusal(opid, code="SIM_STRICT_FRESH_EFFECT_HELD:SIM_USE_BASIS_MOVED_SINCE_OPERATION_START")
        out = {}; self.status = {}; pe = self.ports.get("pre_effect")      # R110: optional strict-profile port, called before EVERY fresh leg effect and before its receipt (None = historical behaviour)
        for k in kinds:
            leg = old["legs"][k]; sel = self._port("intent_fields")(k)
            if leg["state"] in ("DONE", "NON_DELIVERY"):                                  # immutable saved final: re-read from the OWNING store (read-only, never evaluated) and compared with the COMPLETE saved receipt identity
                stored = self._stored(k)
                if stored is None or _receipt_id(k, sel, stored, leg.get("detail")) != leg["receipt"]: raise Refusal(k, code="SIM_REPLAY_RECEIPT_MISSING_OR_DIFFERENT_HELD")      # nothing is exposed
                self.status[k] = "NON_DELIVERY" if leg["state"] == "NON_DELIVERY" else ("REPLAY_CURRENT" if fresh_err is None else "REPLAY_STALE")
                if leg["state"] == "DONE":
                    out[k] = stored; lc = self.ports.get("leg_committed")
                    if callable(lc): lc(k, leg["receipt"], stored)      # R124: idempotent; covers a crash between the committed leg and the recipient's commit
                continue
            try: pub_now = self._leg_checks(d, value, step, row_hash, snapshot)[1]          # instant: immediately before THIS leg
            except Refusal as e: raise Refusal(e.args[0] if e.args else key, code="SIM_STRICT_FRESH_EFFECT_HELD:" + e.code) from e
            if pe is not None: pe(k, "LEG")
            pre = self._stored(k); pre_digest = None if pre is None else _h(_dump(_jx(DF.encode(pre))))
            intent = SI.SimIntent(k, step, pub_now, sel, self.live_ticks(lambda: self._leg_checks(d, value, step, row_hash, snapshot)), hold=self.eff_hold)      # frozen ONCE for this leg and enforced INSIDE the Gateway writer
            try: o = self.ports["deliver"](k, d, value, snapshot, intent)
            except Refusal as e:
                if e.code != "NON_DELIVERY": raise                                         # anything else: the leg stays PENDING, a retry may complete it
                stored = self._stored(k); reason = e.detail if type(getattr(e, "detail", None)) is str else ""
                if stored is None or not reason: raise Refusal(k, code="SIM_NON_DELIVERY_WITHOUT_STORED_RESOLUTION_HELD") from e      # a bare refusal is not a terminal denial: the owning store must durably hold the resolution
                bad = self._denial_problems(k, stored, reason, sel, step, snapshot)
                if bad: raise Refusal(k, code="SIM_NON_DELIVERY_RESOLUTION_DIFFERS_HELD:" + bad) from e
                denial = {"code": "NON_DELIVERY", "reason": reason, "stored_type": type(stored).__name__}
                old = self.ledger.op_leg(opid, k, "NON_DELIVERY", _receipt_id(k, sel, stored, denial), denial); self.status[k] = "NON_DELIVERY"; continue
            bs = self._bindings(k, o)                                                      # EXACT multiplicity: FW one Binding; ML an included row with exactly one Binding
            bad = self._delivery_problems(k, o, bs, d, step)      # R106 OPT-IN: the ACTUAL returned object is compared with an INDEPENDENT expectation before any entry check, DONE or dependent issue (a substituted row/binding is no success even if it validated)
            if bad: raise Refusal(k, code="SIM_DELIVERED_OBJECT_DIFFERS_FROM_EXPECTED_HELD:" + bad)
            for b in bs:
                p = V.delivered_entry_problems(getattr(b, "entry", None), pub_now)
                if p: self.ledger.op_leg(opid, k, "ENTRY_DIFFERS", ""); raise Refusal(p[0], code="SIM_STRICT_DELIVERED_ENTRY_DIFFERS:" + p[0])      # DETECTION only (the enforcement point is the intent inside the Gateway writer): the op is NOT completed
            stored = self._stored(k)
            if stored is None or DF.encode(stored) != DF.encode(bs[0]): raise Refusal(k, code="SIM_LEG_STORED_OUTCOME_DIFFERS_HELD")      # the returned object IS the owning store's durable final
            if pre is not None and pre_digest != _h(_dump(_jx(DF.encode(stored)))): raise Refusal(k, code="SIM_LEG_SAVED_FINAL_REWRITTEN_HELD")
            if pe is not None: pe(k, "RECEIPT")
            rp = self.ports.get("receipt")
            if not callable(rp) or rp(k, d, o) is not True: raise Refusal(k, code="SIM_LEG_DURABLE_RECEIPT_MISSING_HELD")                                  # additional owning receipt port (must be exactly True); never sufficient alone
            old = self.ledger.op_leg(opid, k, "DONE", _receipt_id(k, sel, stored)); out[k] = o; lc = self.ports.get("leg_committed")
            if callable(lc): lc(k, old["legs"][k]["receipt"], stored)      # R124 (optional port): the recipient derives its stages only AFTER the route committed this leg
            self.status[k] = "FRESH" if pre is None else ("REPLAY_CURRENT")      # a final that already existed is a replay of the saved decision, not a fresh one
        if old["complete"]: self.ledger.decided(key)
        return out
