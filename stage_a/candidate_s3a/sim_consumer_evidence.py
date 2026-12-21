"""R122 (L8; SIM ONLY; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN; no production approver appointed).

Connects `ConsumerLedger` (sim_daily_package) to the ACTUAL SIM consumer effects. The evidence the ledger credits is written by a SEPARATE recipient-side
store (`RecipientEvidence`) that observes the objects RETURNED by the owning calls `Composition.deliver` (FW Binding) and `Composition.deliver_ml` (ML row)
through the route's `deliver` port; nothing is derived from the ledger's own export, counts or log, and the ledger never writes this store.
The independent approval (`recipient_authority`) reads ONLY this store (read-only) and the request identity; it binds each recipient record to the ORIGINAL
delivery (ref, stage, request, ordered stage ids, value revisions, outcome) by the ledger's own `approved_entry`, under the delivery verifier's named version.

WHAT THIS DOES NOT HAVE (recorded, never inferred): an actual FW bind/USE record - the SIM path produces none, so `used` is never credited for FW and the
exact missing source is listed by `RecipientEvidence.missing`; a PRODUCTION approver / recipient acknowledgement source (none appointed); the mapping from the
daily-package variable ids to the world's entries is SUPPLIED by the caller (`ids`), not derived."""
import hashlib, json
from ..errors import Refusal
from ..gateway import durable_final_store as DF
from . import sim_daily_package as D

_REG = {}      # recipient id -> RecipientEvidence (module state: the verifiers must close over plain data only)
def _h(*a): return hashlib.sha256(json.dumps(a, sort_keys=True, default=repr).encode()).hexdigest()
def _hold(code, what=""): raise Refusal(what or code, code="SIM_CONSUMER_EVIDENCE_" + code)
MISSING_FW_USE = "FW_BIND_USE_RECORD_NOT_PRODUCED_BY_THE_SIM_PATH"
MISSING_ML_ROW = "ML_ROW_NOT_INCLUDED_OR_NOT_THE_STORED_OUTCOME"

class RecipientEvidence:
    """Separately held recipient-side records. Writable ONLY through `observe` (called with the object the owning call returned and the owning store's own stored outcome); read-only views otherwise."""
    def __init__(self, rid):
        if type(rid) is not str or not rid or rid in _REG: _hold("RECIPIENT_ID_MALFORMED_OR_TAKEN_HELD", str(rid))
        self.rid = rid; self._rec = {}; self._reqs = {}; self.missing = []; _REG[rid] = self
    def served(self, request_id, side, ids, effective_version, schedule, dispatch_id, extra=None):
        """The recipient notes the request it was actually served (side, ordered ids, version, schedule, dispatch id, extra grants), separately from any ledger."""
        self._reqs[request_id] = {"side": side, "ids": tuple(ids), "effective_version": effective_version, "schedule": schedule, "dispatch_id": dispatch_id, "extra": dict(extra or {})}
    def request_of(self, request_id): return self._reqs.get(request_id)
    def observe(self, kind, request_id, obj, stored, ids):
        """kind FW|ML; obj = what deliver/deliver_ml returned; stored = the owning Gateway final store's durable outcome for the SAME window (read-only lookup)."""
        if kind not in ("FW", "ML") or type(request_id) is not str or not request_id or type(ids) is not tuple or not ids: _hold("OBSERVATION_MALFORMED_HELD", str(request_id))
        ent = None
        if kind == "FW" and type(obj).__name__ == "Binding": ent = obj
        elif kind == "ML" and getattr(obj, "included", False) and len(getattr(obj, "bindings", ())) == 1: ent = obj.bindings[0]
        if ent is None or stored is None or DF.encode(stored) != DF.encode(ent):      # the returned object must BE the owning store's durable final
            self.missing.append((kind, request_id, MISSING_ML_ROW if kind == "ML" else "FW_BINDING_NOT_THE_STORED_OUTCOME")); return ()
        dig = _h(DF.encode(ent), list(ids)); stages = ["dispatched", "acknowledged", "received"]
        if kind == "ML": stages.append("used")      # the ML row is built from the stored binding: that IS the consumer use
        else: self.missing.append((kind, request_id, MISSING_FW_USE))      # no FW bind/use evidence exists on this path: `used` is withheld, never inferred from the receive
        for s in stages: self._rec.setdefault((request_id, s), {"request_id": request_id, "kind": kind, "stage": s, "ids": tuple(ids), "outcome": dig, "ref": "RCPT-" + _h(self.rid, request_id, s, dig)[:24]})
        return tuple(stages)
    def read(self, request_id, stage):
        r = self._rec.get((request_id, stage)); return None if r is None else dict(r)      # a copy: read-only
    def records(self): return tuple(dict(v) for k, v in sorted(self._rec.items()))
    def wrap_deliver(self, deliver, lookup, ids_of, request_of):
        """The route `deliver` port wrapped: the ACTUAL owning call runs first; the recipient observes its result. `lookup(kind)` -> the Gateway final store's stored outcome (read-only), `ids_of(kind)` -> the ORDERED package stage ids the caller declared, `request_of(kind)` -> the request id (the route's own `intent_fields` selector). No alternate route to a consumer exists here."""
        def port(kind, d, v, snapshot, intent=None):
            o = deliver(kind, d, v, snapshot, intent); self.observe(kind, request_of(kind), o, lookup(kind), tuple(ids_of(kind))); return o
        return port
def make_receipt_verifier(recipient_id):
    """V1 port (plain closure data only): the receipt ref must be the recipient's own record for this request and stage."""
    def rv(request_id, kind, ref, want, ids):
        e = _REG.get(recipient_id); r = None if e is None else e.read(request_id, kind)
        return r is not None and r["ref"] == ref and tuple(ids) == r["ids"]
    return rv
def make_delivery_verifier(recipient_id):
    """Delivery port: sees the WHOLE delivery (D.ConsumerLedger._dbind) and compares it with the recipient record: request, side, ordered stage ids, outcome. Never reads the ledger."""
    def dv(request_id, kind, ref, dbind, ids):
        e = _REG.get(recipient_id); r = None if e is None else e.read(request_id, kind)
        return r is not None and r["ref"] == ref and r["kind"] == dbind["side"] and tuple(dbind["stage_ids"]) == r["ids"] == tuple(ids) and tuple(dbind["requested"]) == r["ids"]
    dv.settings = lambda: {"policy": "SIM-RECIPIENT-EVIDENCE-V1", "recipient": recipient_id}
    return dv
def _probe(pkg, recipient_id, version, dv, request_id, rq):
    """A private strict ledger carrying ONLY the recipient's served request, used to form approved entries; it has no evidence and its approval is empty (no recursion)."""
    none = lambda vid: {"status": "APPROVED", "verifier": vid, "version": version, "fp": D._dv_identity(dv), "approved_receipts": ()}
    q = D.ConsumerLedger(pkg, strict=True, receipt_verify=make_receipt_verifier(recipient_id), verifier_id="V1-RECIPIENT", delivery_verify=dv, delivery_verifier_id="DV-RECIPIENT", delivery_verifier_version=version, delivery_verifier_authority=none)
    q.request(rq["side"], request_id, list(rq["ids"]), effective_version=rq["effective_version"], schedule=rq["schedule"], dispatch_id=rq["dispatch_id"], authorised_extra=rq["extra"] or None); return q
def recipient_authority(recipient_id, pkg, version="dv-1", dv=None):
    """INDEPENDENT read-only approval: the approved entries are computed from the RECIPIENT's records and the request the recipient was served ONLY (never a ledger's export / counts / log), each bound to the ORIGINAL delivery by `approved_entry` under the named delivery-verifier version."""
    def f(vid):
        e = _REG.get(recipient_id); out = []
        for r in (() if e is None else e.records()):
            rq = e.request_of(r["request_id"])
            if r["stage"] == "dispatched" or rq is None: continue
            q = _probe(pkg, recipient_id, version, dv, r["request_id"], rq); want = {"dispatch_id": rq["dispatch_id"], "effective_version": rq["effective_version"], "side": rq["side"], "cutoff": q.pkg["cutoff"]}
            out.append(q.approved_entry(r["request_id"], r["stage"], r["ref"], want, list(r["ids"])))
        return {"status": "APPROVED", "verifier": vid, "version": version, "fp": D._dv_identity(dv), "approved_receipts": tuple(out)}
    return f
def new_ledger(pkg, recipient_id, version="dv-1"):
    """A strict ledger whose receipt/delivery verifiers and independent approval are the recipient's."""
    dv = make_delivery_verifier(recipient_id)
    return D.ConsumerLedger(pkg, strict=True, receipt_verify=make_receipt_verifier(recipient_id), verifier_id="V1-RECIPIENT", delivery_verify=dv, delivery_verifier_id="DV-RECIPIENT", delivery_verifier_version=version, delivery_verifier_authority=recipient_authority(recipient_id, pkg, version, dv))
def cold_replay(pkg, bound, recipient_id, version="dv-1"):
    dv = make_delivery_verifier(recipient_id)
    return D.ConsumerLedger.replay(pkg, bound, strict=True, receipt_verify=make_receipt_verifier(recipient_id), verifier_id="V1-RECIPIENT", delivery_verify=dv, delivery_verifier_id="DV-RECIPIENT", delivery_verifier_version=version, delivery_verifier_authority=recipient_authority(recipient_id, pkg, version, dv), verifier_authority=lambda v: {"status": "APPROVED", "verifier": v, "fp": bound["verifier_fp"]})
def sync(ledger, recipient, request_id, ids):
    """Carry the recipient's records for ONE request into the ledger in order, through the ledger's own strict `evidence` (verifiers + approval run there). Returns the stages carried; a stage the recipient never recorded is never carried (and never inferred)."""
    r = ledger._req[request_id]; want = {"dispatch_id": r["dispatch_id"], "effective_version": r["effective_version"], "side": r["side"], "cutoff": ledger.pkg["cutoff"]}; done = []
    for k in ledger.ORDER:
        rec = recipient.read(request_id, k)
        if rec is None: break
        ledger.evidence(request_id, k, list(ids), binding=dict(want), receipt_ref=None if k == "dispatched" else rec["ref"]); done.append(k)
    return tuple(done)
