"""R122/R123 (L8; SIM ONLY; CODER_AUTHORED_EXECUTION; `qualified` False; Step 2 OPEN; no production approver appointed).

Connects `ConsumerLedger` (sim_daily_package) to the ACTUAL SIM consumer effects. The evidence the ledger credits is written by a SEPARATE, DURABLE recipient-side
SQLite store (`RecipientEvidence`; read back by `RecipientReader` over a READ-ONLY connection, also from a FRESH process) that observes the objects RETURNED by the owning
calls `Composition.deliver` (FW Binding) and `Composition.deliver_ml` (ML row) through the route's `deliver` port, and, for the solo ML path, the standalone consumer's
own durable record (`sim_ml_standalone`). Nothing is derived from the ledger's own export, counts or log, and the ledger never writes this store. R123: there is NO
module-level registry and no same-interpreter dependence: every verifier closes over plain data (store path and recipient id) and re-reads the store.
R123 (the 102 / 109 reproduction): the REQUEST is FROZEN before any delivery with the digest of the package it was formed from and the value of each requested id; an
observation is accepted only if (a) the request was frozen EARLIER, (b) the returned object IS the owning Gateway store's durable outcome and (c) the value the OWNING
RESULT carries (`published_projection_bits`, named projection) equals the frozen value bit for bit. The delivery verifier compares the challenged package (digest,
snapshot ids, per-id values) with that frozen record and refuses any other package, even one that is internally consistent. A variable whose value the owning result
does not carry is never credited (the mapping variable -> projection is part of the frozen request; absent mapping = no credit).

WHAT THIS DOES NOT HAVE (recorded, never inferred): an actual FW bind/USE record - the SIM path produces none, so `used` is never credited for FW and the exact missing
source is listed (`MISSING_FW_USE`); a PRODUCTION approver / recipient acknowledgement source (none appointed); one delivery proves ONE projection value (a request of
several ids is held until the owning result carries each)."""
import hashlib, json, sqlite3, struct
from ..errors import Refusal
from ..gateway import durable_final_store as DF
from . import sim_daily_package as D
from .sim_durable_store import DurableObjectStore

def _h(*a): return hashlib.sha256(json.dumps(a, sort_keys=True, default=repr).encode()).hexdigest()
def _hold(code, what=""): raise Refusal(what or code, code="SIM_CONSUMER_EVIDENCE_" + code)
MISSING_FW_USE = "FW_BIND_USE_RECORD_NOT_PRODUCED_BY_THE_SIM_PATH"
MISSING_ML_ROW = "ML_ROW_NOT_INCLUDED_OR_NOT_THE_STORED_OUTCOME"
MISSING_FROZEN = "REQUEST_NOT_FROZEN_BEFORE_THE_DELIVERY"
MISSING_VALUE = "PACKAGE_VALUE_NOT_CARRIED_BY_THE_OWNING_RESULT"
MISSING_STANDALONE = "STANDALONE_ML_RECORD_NOT_VERIFIED"
def _pkg_view(pkg, ids):
    """(package digest, ordered snapshot ids, {id: repr(value)}) of a package, computed by the SAME ledger code the delivery binding uses"""
    q = D.ConsumerLedger(pkg); rows = {x["variable_definition_id"]: x for x in pkg["features"]}
    if any(i not in rows for i in ids): _hold("FROZEN_REQUEST_VARIABLE_UNKNOWN_HELD", ",".join(map(str, ids)))
    return q.package_digest(), tuple(sorted((k, v["snapshot_id"]) for k, v in pkg["snapshots"].items())), {i: repr(rows[i].get("value")) for i in ids}
def _j(o): return json.dumps(o, sort_keys=True).encode()

class RecipientReader:
    """READ-ONLY view of the recipient's durable store (a separate SQLite file opened `mode=ro`); usable from any process."""
    def __init__(self, path, rid):
        if type(path) is not str or not path or type(rid) is not str or not rid: _hold("RECIPIENT_STORE_MALFORMED_HELD", str(rid))
        self.path, self.rid = path, rid
    def _c(self): return sqlite3.connect("file:" + self.path + "?mode=ro", uri=True, timeout=30)
    def _all(self, prefix):
        try: c = self._c()
        except sqlite3.Error: return []
        try: return [(k, json.loads(d)) for k, d in c.execute("SELECT key, data FROM kv WHERE key LIKE ? ORDER BY key", (self.rid + "/" + prefix + "%",))]
        except sqlite3.Error: return []
        finally: c.close()
    def request_of(self, request_id):
        r = self._all("req/" + request_id); r = [v for k, v in r if k == self.rid + "/req/" + request_id]; return r[0] if r else None
    def read(self, request_id, stage):
        r = [v for k, v in self._all("obs/" + request_id + "/" + stage) if k == self.rid + "/obs/" + request_id + "/" + stage]; return r[0] if r else None
    def records(self): return tuple(v for k, v in self._all("obs/"))
    @property
    def missing(self): return [tuple(v) for k, v in self._all("missing/")]

class RecipientEvidence(RecipientReader):
    """Separately held recipient-side records. Writable ONLY through `freeze` (before delivery) and `observe` / `observe_standalone` (with the object the owning call returned and the owning store's own stored outcome); everything else is read-only (RecipientReader)."""
    def __init__(self, path, rid):
        super().__init__(path, rid); self._st = DurableObjectStore(path)
    @property
    def ref(self): return (self.path, self.rid)
    def _seq(self): return len(self._all(""))
    def _put(self, key, obj):
        if not self._st.put_if_absent(self.rid + "/" + key, _j(obj)): return False
        return True
    def _miss(self, kind, request_id, why): self._put("missing/%06d" % self._seq(), [kind, request_id, why])
    def freeze(self, request_id, side, ids, effective_version, schedule, dispatch_id, pkg, projection, extra=None):
        """The recipient FREEZES the request it will be served, BEFORE any delivery: side, ordered ids, version, schedule, dispatch id, extra grants, the package digest and snapshot ids, the value of each requested id and the owning-result projection name that carries it."""
        if side not in ("FW", "ML") or type(request_id) is not str or not request_id or type(ids) is not tuple or not ids or type(projection) is not dict or set(projection) != set(ids): _hold("FROZEN_REQUEST_MALFORMED_HELD", str(request_id))
        dig, snaps, vals = _pkg_view(pkg, ids)
        ok = self._put("req/" + request_id, {"side": side, "ids": list(ids), "effective_version": effective_version, "schedule": schedule, "dispatch_id": dispatch_id, "extra": dict(extra or {}), "package_digest": dig, "snapshots": [list(x) for x in snaps], "values": vals, "projection": projection, "seq": self._seq()})
        if not ok: _hold("FROZEN_REQUEST_ALREADY_EXISTS_HELD", request_id)
    def _proven(self, req, ent):
        """the value the OWNING RESULT carries for each requested id vs the frozen value; -> problems"""
        if len(req["ids"]) != 1: return ["ONE_ENTRY_CARRIES_ONE_PROJECTION"]
        i = req["ids"][0]; bits = getattr(ent, "published_projection_bits", None)
        if getattr(ent, "published_projection_name", None) != req["projection"][i] or type(bits) is not bytes or len(bits) != 8: return [MISSING_VALUE + ":" + i]
        if repr(struct.unpack(">d", bits)[0]) != req["values"][i]: return [MISSING_VALUE + ":" + i + ":VALUE_DIFFERS"]
        return []
    def observe(self, kind, request_id, obj, stored):
        """kind FW|ML; obj = what deliver/deliver_ml returned; stored = the owning Gateway final store's durable outcome for the SAME window (read-only lookup). Records nothing unless the request was frozen first, the object IS the stored outcome and the owning result carries the frozen value."""
        if kind not in ("FW", "ML") or type(request_id) is not str or not request_id: _hold("OBSERVATION_MALFORMED_HELD", str(request_id))
        req = self.request_of(request_id)
        if req is None or req["side"] != kind: self._miss(kind, request_id, MISSING_FROZEN); return ()
        ent = None
        if kind == "FW" and type(obj).__name__ == "Binding": ent = obj
        elif kind == "ML" and getattr(obj, "included", False) and len(getattr(obj, "bindings", ())) == 1: ent = obj.bindings[0]
        if ent is None or stored is None or DF.encode(stored) != DF.encode(ent):      # the returned object must BE the owning store's durable final
            self._miss(kind, request_id, MISSING_ML_ROW if kind == "ML" else "FW_BINDING_NOT_THE_STORED_OUTCOME"); return ()
        pr = self._proven(req, ent.entry)
        if pr: self._miss(kind, request_id, pr[0]); return ()
        return self._write(kind, request_id, req, _h(DF.encode(ent)), "OWNING_GATEWAY_FINAL", kind == "ML")
    def observe_standalone(self, request_id, standalone):
        """SOLO ML (`sim_ml_feed` -> `sim_ml_standalone.consume`): the standalone consumer's OWN durable record, read back through its read-only `read()`; credited only when it is VERIFIED and the request was frozen first. The row digest of that record is the outcome binding."""
        req = self.request_of(request_id)
        if req is None or req["side"] != "ML": self._miss("ML", request_id, MISSING_FROZEN); return ()
        rd = standalone.read()
        if rd.get("status") != "VERIFIED" or rd.get("effects") != 1: self._miss("ML", request_id, MISSING_STANDALONE); return ()
        pr = self._proven(req, standalone.entry)      # the value the standalone consumer's OWN entry carries
        if pr: self._miss("ML", request_id, pr[0]); return ()
        dig = _h(standalone._row_digest()); self._put("solo/" + request_id, {"request_id": request_id, "kind": "ML", "basis": "STANDALONE_CONSUMER_RECORD", "outcome": dig, "values": req["values"], "package_digest": req["package_digest"]})
        return self._write("ML", request_id, req, dig, "STANDALONE_CONSUMER_RECORD", True)
    def _write(self, kind, request_id, req, dig, basis, use):
        stages = ["dispatched", "acknowledged", "received"] + (["used"] if use else [])
        if not use: self._miss(kind, request_id, MISSING_FW_USE)      # no FW bind/use evidence exists on this path: `used` is withheld, never inferred from the receive
        for st in stages: self._put("obs/%s/%s" % (request_id, st), {"request_id": request_id, "kind": kind, "stage": st, "ids": list(req["ids"]), "outcome": dig, "basis": basis, "values": req["values"], "package_digest": req["package_digest"], "ref": "RCPT-" + _h(self.rid, request_id, st, dig)[:24]})
        return tuple(stages)
    def wrap_deliver(self, deliver, lookup, request_of):
        """The route `deliver` port wrapped: the ACTUAL owning call runs first; the recipient observes its result. `lookup(kind)` -> the Gateway final store's stored outcome (read-only), `request_of(kind)` -> the request id."""
        def port(kind, d, v, snapshot, intent=None):
            o = deliver(kind, d, v, snapshot, intent); self.observe(kind, request_of(kind), o, lookup(kind)); return o
        return port
def make_receipt_verifier(path, rid):
    """V1 port (plain closure data only): the receipt ref must be the recipient's own record for this request and stage."""
    def rv(request_id, kind, ref, want, ids):
        r = RecipientReader(path, rid).read(request_id, kind)
        return r is not None and r["ref"] == ref and tuple(ids) == tuple(r["ids"])
    return rv
def make_delivery_verifier(path, rid):
    """Delivery port: sees the WHOLE delivery (D.ConsumerLedger._dbind) and compares it with the recipient's FROZEN request and observation: request, side, ordered stage ids, outcome, package digest, snapshot ids and the per-id values. Never reads the ledger."""
    def dv(request_id, kind, ref, dbind, ids):
        rd = RecipientReader(path, rid); r = rd.read(request_id, kind); q = rd.request_of(request_id)
        if r is None or q is None or r["ref"] != ref or r["kind"] != dbind["side"] or tuple(dbind["stage_ids"]) != tuple(r["ids"]) or tuple(r["ids"]) != tuple(ids) or tuple(dbind["requested"]) != tuple(r["ids"]): return False
        if dbind["package_digest"] != q["package_digest"] or r["package_digest"] != q["package_digest"] or [list(x) for x in dbind["snapshots"]] != q["snapshots"]: return False      # an altered package is another package, even if internally consistent
        return {v[0]: v[9] for v in dbind["values"]} == q["values"] == r["values"]
    dv.settings = lambda: {"policy": "SIM-RECIPIENT-EVIDENCE-V2", "recipient": rid}
    return dv
def _probe(pkg, path, rid, version, dv, request_id, rq):
    """A private strict ledger carrying ONLY the recipient's frozen request, used to form approved entries; it has no evidence and its approval is empty (no recursion)."""
    none = lambda vid: {"status": "APPROVED", "verifier": vid, "version": version, "fp": D._dv_identity(dv), "approved_receipts": ()}
    q = D.ConsumerLedger(pkg, strict=True, receipt_verify=make_receipt_verifier(path, rid), verifier_id="V1-RECIPIENT", delivery_verify=dv, delivery_verifier_id="DV-RECIPIENT", delivery_verifier_version=version, delivery_verifier_authority=none)
    q.request(rq["side"], request_id, list(rq["ids"]), effective_version=rq["effective_version"], schedule=rq["schedule"], dispatch_id=rq["dispatch_id"], authorised_extra=rq["extra"] or None); return q
def recipient_authority(path, rid, pkg, version="dv-1", dv=None):
    """INDEPENDENT read-only approval: the approved entries are computed from the RECIPIENT's frozen request and observations ONLY (never a ledger's export / counts / log), each bound to the ORIGINAL delivery by `approved_entry`. R123: a record is approved ONLY for the package it was frozen against (its digest, snapshots and values); the challenged package is never used to REGENERATE what is expected."""
    def f(vid):
        rd = RecipientReader(path, rid); out = []
        for r in rd.records():
            rq = rd.request_of(r["request_id"])
            if r["stage"] == "dispatched" or rq is None: continue
            try: dig, snaps, vals = _pkg_view(pkg, tuple(r["ids"]))
            except Refusal: continue
            if dig != rq["package_digest"] or [list(x) for x in snaps] != rq["snapshots"] or vals != rq["values"]: continue
            q = _probe(pkg, path, rid, version, dv, r["request_id"], rq); want = {"dispatch_id": rq["dispatch_id"], "effective_version": rq["effective_version"], "side": rq["side"], "cutoff": q.pkg["cutoff"]}
            out.append(q.approved_entry(r["request_id"], r["stage"], r["ref"], want, list(r["ids"])))
        return {"status": "APPROVED", "verifier": vid, "version": version, "fp": D._dv_identity(dv), "approved_receipts": tuple(out)}
    return f
def new_ledger(pkg, path, rid, version="dv-1"):
    """A strict ledger whose receipt/delivery verifiers and independent approval are the recipient's."""
    dv = make_delivery_verifier(path, rid)
    return D.ConsumerLedger(pkg, strict=True, receipt_verify=make_receipt_verifier(path, rid), verifier_id="V1-RECIPIENT", delivery_verify=dv, delivery_verifier_id="DV-RECIPIENT", delivery_verifier_version=version, delivery_verifier_authority=recipient_authority(path, rid, pkg, version, dv))
def cold_replay(pkg, bound, path, rid, version="dv-1"):
    dv = make_delivery_verifier(path, rid)
    return D.ConsumerLedger.replay(pkg, bound, strict=True, receipt_verify=make_receipt_verifier(path, rid), verifier_id="V1-RECIPIENT", delivery_verify=dv, delivery_verifier_id="DV-RECIPIENT", delivery_verifier_version=version, delivery_verifier_authority=recipient_authority(path, rid, pkg, version, dv), verifier_authority=lambda v: {"status": "APPROVED", "verifier": v, "fp": bound["verifier_fp"]})
def sync(ledger, recipient, request_id, ids):
    """Carry the recipient's records for ONE request into the ledger in order, through the ledger's own strict `evidence` (verifiers + approval run there). Returns the stages carried; a stage the recipient never recorded is never carried (and never inferred)."""
    r = ledger._req[request_id]; want = {"dispatch_id": r["dispatch_id"], "effective_version": r["effective_version"], "side": r["side"], "cutoff": ledger.pkg["cutoff"]}; done = []
    for k in ledger.ORDER:
        rec = recipient.read(request_id, k)
        if rec is None: break
        ledger.evidence(request_id, k, list(ids), binding=dict(want), receipt_ref=None if k == "dispatched" else rec["ref"]); done.append(k)
    return tuple(done)
