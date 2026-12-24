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
MISSING_ISSUED = "REQUEST_NOT_ISSUED_BEFORE_THE_DELIVERY"
MISSING_IDENTITY = "OWNING_RESULT_IDENTITY_NOT_THE_FROZEN_ONE"
MISSING_COMMIT = "LEG_NOT_COMMITTED_BY_THE_ROUTE"
ENTRY_IDENTITY_KEYS = ("feature_id", "feature_version", "instrument_id", "timeframe_id")
def entry_identity_of(entry):
    """the identity the OWNING result carries (hex of the byte ids), the same shape `freeze` records"""
    f = lambda v: v.hex() if isinstance(v, (bytes, bytearray)) else str(v)
    return {k: f(getattr(entry, k, None)) for k in ENTRY_IDENTITY_KEYS}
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
    _STAGES = ("dispatched", "acknowledged", "received", "used")
    def _stored(self, request_id, stage):
        r = [v for k, v in self._all("obs/" + request_id + "/" + stage) if k == self.rid + "/obs/" + request_id + "/" + stage]; return r[0] if r else None
    def chain_ok(self, request_id, stage):
        """R125: a stage is current evidence only when EVERY predecessor is still present and linked (`pred` chain from the ISSUED record, whose digest must still be the frozen request's), and a RAW observation with the same kind, outcome and basis is still present. A removed issued / raw / predecessor record makes the later stages history, never current credit."""
        if stage not in self._STAGES: return False
        req = self.request_of(request_id); iss = [v for k, v in self._all("issued/" + request_id) if k == self.rid + "/issued/" + request_id]
        if req is None or not iss or iss[0].get("request_digest") != _h(req): return False
        pred = _h(iss[0]); co = self.raw_coherent(request_id)
        if co is None: return False      # R126: contradictory raw observations (a second outcome or use under one kind and basis, or one filed for another request) make the WHOLE request's later stages history, never current credit
        for st in self._STAGES[:self._STAGES.index(stage) + 1]:
            rec = self._stored(request_id, st); g = None if rec is None else co.get((rec.get("kind"), rec.get("basis")))
            if rec is None or rec.get("pred") != pred or rec.get("request_id") != request_id or g is None or g[0] != rec.get("outcome"): return False
            if st == "used" and g[1] is not True: return False      # the raw observation itself must say the use was proven
            if rec.get("basis") == "STANDALONE_CONSUMER_RECORD":      # the standalone owner's own current claim must still exist and carry this outcome
                solo = [v for k, v in self._all("solo/" + request_id) if k == self.rid + "/solo/" + request_id]
                if not solo or solo[0].get("request_id") != request_id or solo[0].get("outcome") != rec.get("outcome"): return False
            pred = _h(rec)
        return True
    def raw_of(self, request_id): return [v for k, v in self._all("raw/" + request_id + "/")]
    def raw_coherent(self, request_id):
        """R126: {(kind, basis): (outcome, use)} when EVERY raw observation of the request names this request and each (kind, basis) group carries ONE (outcome, use); an identical retry is the same group member, a different Gateway vs standalone basis is a different group; anything else -> None"""
        g = {}
        for x in self.raw_of(request_id):
            if x.get("request_id") != request_id or type(x.get("outcome")) is not str or type(x.get("use")) is not bool: return None
            g.setdefault((x.get("kind"), x.get("basis")), set()).add((x["outcome"], x["use"]))
        return None if any(len(v) != 1 for v in g.values()) else {k: next(iter(v)) for k, v in g.items()}
    def read(self, request_id, stage):
        r = self._stored(request_id, stage); return r if r is not None and self.chain_ok(request_id, stage) else None
    def records(self): return tuple(v for k, v in self._all("obs/") if self.chain_ok(v["request_id"], v["stage"]))
    @property
    def missing(self): return [tuple(v) for k, v in self._all("missing/")]

class RecipientEvidence(RecipientReader):
    """Separately held recipient-side records. Writable ONLY through `freeze` (before delivery) and `observe` / `observe_standalone` (with the object the owning call returned and the owning store's own stored outcome); everything else is read-only (RecipientReader)."""
    def __init__(self, path, rid, wires=None):
        super().__init__(path, rid); self._st = DurableObjectStore(path)
        if wires is not None and not callable(wires): _hold("VARIABLE_WIRE_MAPPING_MALFORMED_HELD", str(rid))
        self.standalone_must_prove_use = False; self._wires = wires      # R125: the INDEPENDENT approved variable -> owning-result-identity mapping (a callable from the approved registry); the recipient never names the identity itself
    @property
    def ref(self): return (self.path, self.rid)
    def _seq(self): return len(self._all(""))
    def _put(self, key, obj):
        if not self._st.put_if_absent(self.rid + "/" + key, _j(obj)): return False
        return True
    def _miss(self, kind, request_id, why): self._put("missing/%06d" % self._seq(), [kind, request_id, why])
    def freeze(self, request_id, side, ids, effective_version, schedule, dispatch_id, pkg, projection, extra=None, entry_identity=None):
        """The recipient FREEZES the request it will be served, BEFORE any delivery: side, ordered ids, version, schedule, dispatch id, extra grants, the package digest and snapshot ids, the value of each requested id and the owning-result projection name that carries it."""
        if side not in ("FW", "ML") or type(request_id) is not str or not request_id or type(ids) is not tuple or not ids or type(projection) is not dict or set(projection) != set(ids): _hold("FROZEN_REQUEST_MALFORMED_HELD", str(request_id))
        if type(entry_identity) is not dict or set(entry_identity) != set(ENTRY_IDENTITY_KEYS) or any(type(entry_identity[k]) is not str or not entry_identity[k] for k in ENTRY_IDENTITY_KEYS): _hold("FROZEN_REQUEST_ENTRY_IDENTITY_MISSING_HELD", str(request_id))      # R124: the recipient states WHICH owning result it expects (feature, version, instrument, timeframe), independently of the price
        if self._wires is None: _hold("VARIABLE_WIRE_MAPPING_NOT_SUPPLIED_HELD", str(request_id))
        if len(ids) == 1 and self._wires(ids[0]) != entry_identity: _hold("ENTRY_IDENTITY_NOT_THE_APPROVED_WIRE_HELD", str(request_id) + ":" + str(ids[0]))      # R125: a variable resolves to ONE approved owning result; MN1_LAST frozen with the H1 identity is refused at the freeze
        if type(pkg) is not dict or type(pkg.get("manifest_digest")) is not str or type(pkg.get("obligations")) is not dict or side not in pkg["obligations"]: _hold("PACKAGE_NOT_BUILT_FROM_THE_EFFECTIVE_MANIFEST_HELD", str(request_id))      # R125: the strict caller serves only a package whose obligations came from the INDEPENDENT effective manifest (a no-manifest build silently admitted nine of ten)
        if any(i not in pkg.get("eligible_for_request", {}).get(side, ()) and i not in pkg["obligations"][side] for i in ids): _hold("REQUESTED_ID_OUTSIDE_THE_EFFECTIVE_MANIFEST_HELD", str(request_id))
        dig, snaps, vals = _pkg_view(pkg, ids)
        ok = self._put("req/" + request_id, {"entry_identity": dict(entry_identity), "side": side, "ids": list(ids), "effective_version": effective_version, "schedule": schedule, "dispatch_id": dispatch_id, "extra": dict(extra or {}), "package_digest": dig, "snapshots": [list(x) for x in snaps], "values": vals, "projection": projection, "seq": self._seq()})
        if not ok: _hold("FROZEN_REQUEST_ALREADY_EXISTS_HELD", request_id)
    def _proven(self, req, ent):
        """the value the OWNING RESULT carries for each requested id vs the frozen value; -> problems"""
        if len(req["ids"]) != 1: return ["ONE_ENTRY_CARRIES_ONE_PROJECTION"]
        if entry_identity_of(ent) != req.get("entry_identity"): return [MISSING_IDENTITY + ":" + req["ids"][0]]      # R124: mapping plus an equal price is NOT enough, the owning result must be the feature/instrument/timeframe the recipient asked for
        i = req["ids"][0]; bits = getattr(ent, "published_projection_bits", None)
        if getattr(ent, "published_projection_name", None) != req["projection"][i] or type(bits) is not bytes or len(bits) != 8: return [MISSING_VALUE + ":" + i]
        if repr(struct.unpack(">d", bits)[0]) != req["values"][i]: return [MISSING_VALUE + ":" + i + ":VALUE_DIFFERS"]
        return []
    def issue(self, kind, request_id):
        """R124: written BEFORE the owning call runs, and only for a request frozen EARLIER for this side: the ONLY request ids a delivery can ever be credited to are the ones actually dispatched. -> True when issued."""
        if kind not in ("FW", "ML") or type(request_id) is not str or not request_id: _hold("OBSERVATION_MALFORMED_HELD", str(request_id))
        req = self.request_of(request_id)
        if req is None or req["side"] != kind: self._miss(kind, request_id, MISSING_FROZEN); return False
        self._put("issued/" + request_id, {"request_id": request_id, "kind": kind, "request_digest": _h(req)}); return True
    def issued(self, request_id):
        r = [v for k, v in self._all("issued/" + request_id) if k == self.rid + "/issued/" + request_id]; return r[0] if r else None
    def observe(self, kind, request_id, obj, stored):
        """RAW, PROVISIONAL observation (R124): preserved, never a stage. kind FW|ML; obj = what deliver/deliver_ml returned; stored = the owning Gateway final store's durable outcome for the SAME window. Recorded only for an ISSUED request whose frozen request names this very owning result (identity) and value; the stages are derived later by `commit`, from the route's own committed leg."""
        if kind not in ("FW", "ML") or type(request_id) is not str or not request_id: _hold("OBSERVATION_MALFORMED_HELD", str(request_id))
        req = self.request_of(request_id)
        if req is None or req["side"] != kind: self._miss(kind, request_id, MISSING_FROZEN); return ()
        if self.issued(request_id) is None: self._miss(kind, request_id, MISSING_ISSUED); return ()
        ent = None
        if kind == "FW" and type(obj).__name__ == "Binding": ent = obj
        elif kind == "ML" and getattr(obj, "included", False) and len(getattr(obj, "bindings", ())) == 1: ent = obj.bindings[0]
        if ent is None or stored is None or DF.encode(stored) != DF.encode(ent):      # the returned object must BE the owning store's durable final
            self._miss(kind, request_id, MISSING_ML_ROW if kind == "ML" else "FW_BINDING_NOT_THE_STORED_OUTCOME"); return ()
        pr = self._proven(req, ent.entry)
        if pr: self._miss(kind, request_id, pr[0]); return ()
        if not self._raw_put(request_id, {"request_id": request_id, "kind": kind, "outcome": _h(DF.encode(ent)), "basis": "OWNING_GATEWAY_FINAL", "use": kind == "ML"}): return ()
        return ("raw",)
    def _raw_put(self, request_id, rec):
        """R126: a raw observation is written only when it does not CONTRADICT the stored ones of its kind and basis; an identical retry adds nothing, a contradiction is a typed miss and writes nothing"""
        for x in self.raw_of(request_id):
            if x.get("kind") == rec["kind"] and x.get("basis") == rec["basis"]:
                if (x.get("outcome"), x.get("use"), x.get("request_id")) == (rec["outcome"], rec["use"], rec["request_id"]): return True
                self._miss(rec["kind"], request_id, "CONFLICTING_RAW_OBSERVATION:" + rec["basis"]); return False
        return self._put("raw/%s/%06d" % (request_id, self._seq()), rec)
    def commit(self, kind, request_id, stored=None):
        """R124: called by the ROUTE only after it committed the leg (strict decision, durable receipt). Each stage is derived from its own committed evidence and the stage before it: dispatched <- the issue record, acknowledged <- the raw observation of the actual call, received <- the route's committed leg for the SAME stored outcome, used (ML) <- the same plus the proven projection. No raw observation or no commit = no stage; an earlier committed sibling is never undone."""
        req = self.request_of(request_id); iss = self.issued(request_id)
        if req is None or iss is None or req["side"] != kind: self._miss(kind, request_id, MISSING_ISSUED); return ()
        raws = [x for x in self.raw_of(request_id) if x["kind"] == kind]
        if not raws: self._miss(kind, request_id, MISSING_COMMIT); return ()
        if stored is None: self._miss(kind, request_id, MISSING_COMMIT + ":NO_STORED_OUTCOME"); return ()      # R125: a commit names the owning store's outcome; None selects nothing
        if len({x["outcome"] for x in raws}) != 1 or self.raw_coherent(request_id) is None: self._miss(kind, request_id, MISSING_COMMIT + ":MULTIPLE_OUTCOMES"); return ()      # R125: the first raw observation is never silently selected
        if _h(DF.encode(stored)) != raws[0]["outcome"]: self._miss(kind, request_id, MISSING_COMMIT + ":OUTCOME_DIFFERS"); return ()
        use = raws[0]["use"] and not (kind == "ML" and self.standalone_must_prove_use)      # R125: the Gateway leg alone never proves `used` in the solo ML feed
        if not use and kind == "ML" and raws[0]["use"]: self._miss(kind, request_id, MISSING_STANDALONE + ":USE_NEEDS_THE_STANDALONE_RECORD")
        return self._write(kind, request_id, req, raws[0]["outcome"], raws[0]["basis"], use, iss)
    def observe_standalone(self, request_id, standalone):
        """SOLO ML (`sim_ml_feed` -> `sim_ml_standalone.consume`): the standalone consumer's OWN durable record, read back through its read-only `read()`; credited only when it is VERIFIED and the request was frozen first. The row digest of that record is the outcome binding."""
        req = self.request_of(request_id)
        if req is None or req["side"] != "ML": self._miss("ML", request_id, MISSING_FROZEN); return ()
        rd = standalone.read()
        if rd.get("status") != "VERIFIED" or rd.get("effects") != 1: self._miss("ML", request_id, MISSING_STANDALONE); return ()
        pr = self._proven(req, standalone.entry)      # the value the standalone consumer's OWN entry carries
        if pr: self._miss("ML", request_id, pr[0]); return ()
        if type(rd.get("request_sha")) is not str or not rd["request_sha"]: self._miss("ML", request_id, MISSING_STANDALONE + ":REQUEST_DIGEST_MISSING"); return ()
        dig = _h(standalone._row_digest(), rd["request_sha"], rd.get("key"), rd.get("authority")); prev = [v for k, v in self._all("solo/" + request_id) if k == self.rid + "/solo/" + request_id]
        if prev and prev[0].get("outcome") != dig: self._miss("ML", request_id, "CONFLICTING_SOLO_RECORD"); return ()      # R126: the owner's claim for this request is write-once; a different one is a conflict
        self._put("solo/" + request_id, {"request_id": request_id, "kind": "ML", "basis": "STANDALONE_CONSUMER_RECORD", "outcome": dig, "values": req["values"], "package_digest": req["package_digest"]})
        if self.issued(request_id) is None: self._miss("ML", request_id, MISSING_ISSUED); return ()
        if not self._raw_put(request_id, {"request_id": request_id, "kind": "ML", "outcome": dig, "basis": "STANDALONE_CONSUMER_RECORD", "use": True}): return ()      # the standalone consumer's own durable VERIFIED record is itself its commit
        rcv = self._stored(request_id, "received")
        if rcv is not None and self._stored(request_id, "used") is None:      # the Gateway leg already committed dispatched / acknowledged / received: the standalone record ADDS `used` to that chain
            if not self.chain_ok(request_id, "received"): self._miss("ML", request_id, MISSING_COMMIT + ":CHAIN_BROKEN"); return ()
            rec = {"request_id": request_id, "kind": "ML", "stage": "used", "ids": list(req["ids"]), "outcome": dig, "basis": "STANDALONE_CONSUMER_RECORD", "values": req["values"], "package_digest": req["package_digest"], "pred": _h(rcv), "ref": "RCPT-" + _h(self.rid, request_id, "used", dig, _h(req))[:24]}
            self._put("obs/%s/used" % request_id, rec); return ("used",)
        return self._write("ML", request_id, req, dig, "STANDALONE_CONSUMER_RECORD", True, self.issued(request_id))
    def _write(self, kind, request_id, req, dig, basis, use, iss=None):
        stages = ["dispatched", "acknowledged", "received"] + (["used"] if use else [])
        if not use: self._miss(kind, request_id, MISSING_FW_USE)      # no FW bind/use evidence exists on this path: `used` is withheld, never inferred from the receive
        pred = _h(iss)
        for st in stages:
            rec = {"request_id": request_id, "kind": kind, "stage": st, "ids": list(req["ids"]), "outcome": dig, "basis": basis, "values": req["values"], "package_digest": req["package_digest"], "pred": pred, "ref": "RCPT-" + _h(self.rid, request_id, st, dig, _h(req))[:24]}
            if not self._put("obs/%s/%s" % (request_id, st), rec):      # R125: a put_if_absent that loses is an identical retry or a CONFLICT; never silently ignored
                have = self._stored(request_id, st)
                if have != rec: self._miss(kind, request_id, "CONFLICTING_STAGE_RECORD:" + st); return ()
            pred = _h(rec)
        return tuple(stages)
    def wrap_deliver(self, deliver, lookup, request_of):
        """The route `deliver` port wrapped: the request is ISSUED first (only a frozen request can be), the ACTUAL owning call runs, and the recipient records its RAW observation of the result. The stages are written only by `commit` (see `leg_committed_port`)."""
        def port(kind, d, v, snapshot, intent=None):
            rid = request_of(kind); self.issue(kind, rid); o = deliver(kind, d, v, snapshot, intent); self.observe(kind, rid, o, lookup(kind)); return o
        return port
    def leg_committed_port(self, lookup, request_of):
        """the route's optional `leg_committed` port: called with (kind, receipt, object) right after the route durably committed the leg"""
        def port(kind, receipt, o): return self.commit(kind, request_of(kind), lookup(kind))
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
        if any(dbind.get(k) != q.get(k) for k in ("dispatch_id", "effective_version", "schedule")) or tuple(sorted((dbind.get("authorised_extra") or ()))) != tuple(sorted((q.get("extra") or {}).items())): return False      # R125: the actual dispatch, version, schedule and extra grants the recipient froze are part of the delivery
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
