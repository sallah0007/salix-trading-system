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

def _h(x): return hashlib.sha256(x).hexdigest()
def _k(d): return "%s|%s|%d|%d" % (d.selected.instrument, d.selected.timeframe, d.query_asof, d.fence)
def _dump(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode("ascii")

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
    def authorize_new_view(self, key, new_binding_hash, audit_id, reason):
        """explicit, auditable, separate: records (does not apply) the authorization; the old pin and every earlier decision stay as evidence. An audit id may be used once (a repeat with the SAME content is idempotent; different content is refused)."""
        cur = self.get(key)
        if cur is None: raise Refusal(key, code="SIM_NO_DECIDED_VIEW_TO_REPLACE")
        if not (type(audit_id) is str and audit_id and type(reason) is str and reason): raise Refusal(key, code="SIM_VIEW_AUTHORIZATION_FIELDS_MALFORMED")
        rec = {"key": key, "from": cur["binding_hash"], "to": new_binding_hash, "reason": reason}
        ak = "sim-route/auth/%s/%s" % (_h(key.encode("utf-8")), _h(audit_id.encode("utf-8")))
        if self._s.put_if_absent(ak, _dump(rec)): return rec
        got = self._s.get(ak)
        if got is None or json.loads(got[0]) != rec: raise Refusal(audit_id, code="SIM_VIEW_AUTHORIZATION_AUDIT_ID_REUSED")
        return rec
    def authorized(self, key, old_hash, new_hash):
        pre = "sim-route/auth/%s/" % _h(key.encode("utf-8"))
        for k in self._s.list_prefix(pre):
            got = self._s.get(k)
            try: d = json.loads(got[0])
            except (ValueError, TypeError): raise Refusal(k, code="SIM_VIEW_AUTHORIZATION_MALFORMED_HELD")
            if type(d) is dict and d.get("from") == old_hash and d.get("to") == new_hash and d.get("key") == key: return True
        return False

class SimStrictRoute:
    def __init__(self, chain, ledger, ports):
        need = ("commit_row", "accept_row", "publish_row", "published", "deliver")
        if not all(callable(ports.get(n)) for n in need): raise Refusal("ports", code="SIM_ROUTE_PORTS_INCOMPLETE_HELD")
        if getattr(chain, "strict", False) is not True: raise Refusal("chain", code="SIM_ROUTE_CHAIN_NOT_STRICT_HELD")          # the route only runs on a chain that builds the coherent versioned use basis
        self.chain, self.ledger, self.ports = chain, ledger, dict(ports)
    # -- derivation: a decided view is re-derived from its PINNED members, never re-selected --
    def derive(self, fence, asof=None, tf="H1", instrument="XAUUSD", new_view_audit=None):
        d = self.chain.derive(fence, asof, tf, instrument, new_view=True)           # the chain's in-memory guard is not the authority here: the persisted ledger is
        key = _k(d); cur = self.ledger.get(key)
        if cur is None: return d
        if cur["binding_hash"] == d.binding_hash: return d
        if new_view_audit is not None and self.ledger.authorized(key, cur["binding_hash"], d.binding_hash): return d      # an explicitly authorized NEW view is a separate derivation; the old decision is untouched
        pin, i = V.parse_pin_id(cur["pin"].encode("utf-8")); old = V.rederive_pinned(self.chain.core, self.chain.adapter.core, pin, decoder=self.chain.decoder, rights_port=self.chain.rights, input_names=self.chain.names)
        if old.binding_hash != cur["binding_hash"]: raise Refusal(key, code="SIM_DECIDED_VIEW_CHANGED_HELD")
        return old                                                                   # late evidence never changes a decided view
    def evaluate(self, d):
        return self.chain.evaluate_strict(d)
    def record(self, step, d, value):
        self.chain.recheck(d)                                                         # rights/members re-asked immediately before the first durable write
        return self.ports["commit_row"](step, d, value)
    def use(self, d, value, step, row_hash, *, snapshot, kinds=("FW", "ML")):
        """every check BEFORE the first consumer call; -> {kind: outcome}"""
        if snapshot is None: raise Refusal("snapshot", code="SIM_STRICT_SNAPSHOT_REQUIRED_HELD")
        if not kinds or any(k not in ("FW", "ML") for k in kinds): raise Refusal("kinds", code="SIM_STRICT_CONSUMER_KIND_UNKNOWN_HELD")
        self.chain.recheck(d)                                                         # pinned members + rights, before any use
        key = _k(d); cur = self.ledger.get(key)
        if cur is not None and cur["binding_hash"] != d.binding_hash: raise Refusal(key, code="SIM_DECIDED_VIEW_CHANGED_HELD")
        self.chain.snapshot_guard(snapshot, d)
        pub, auth, row = self.ports["published"](row_hash)
        bad = V.published_row_problems(pub, auth, d, value, step_index=step, program_digest=self.chain.pd, row=row)
        if bad: raise Refusal(bad[0], code="SIM_STRICT_PUBLISHED_ROW_REFUSED:" + bad[0])
        self.ledger.pin(key, d.binding_hash, V.pin_id(d, 0).decode("utf-8"))      # first writer wins BEFORE the first decision
        out = {}
        for k in kinds: out[k] = self.ports["deliver"](k, d, value, snapshot)
        for k, o in out.items():
            for e in (getattr(o, "entry", None),) if k == "FW" else tuple(b.entry for b in getattr(o, "bindings", ())):
                if e is not None:
                    p = V.delivered_entry_problems(e, pub)
                    if p: raise Refusal(p[0], code="SIM_STRICT_DELIVERED_ENTRY_DIFFERS:" + p[0])          # detection after the fact (the durable decision exists): labelled, not enforcement
        self.ledger.decided(key); return out
