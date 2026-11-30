"""R56: append-only DURABLE event log + replay-recovery for the ML dataset and generation registries (generic engineering over a SUPPLIED object store with get/put_if_absent/list_prefix, e.g. FileObjectStore).
Discipline: a mutation is VALIDATED and applied by the real in-memory registry method first, then appended as ONE event (put-if-absent at the next sequence, read back and compared; an unacknowledged write or a different winner refuses and POISONS this instance so it can never run ahead of the durable log).
Recovery builds a NEW registry and replays the log through the SAME public methods (all validations re-run); sequence gaps, corrupt/non-JSON events, a failed self-check (SUPPLIED hasher; no layout claim) or any replay refusal refuse the whole recovery and return nothing.
SCOPE: dataset manifests / revocations / binding links and generation manifests / lifecycle ledger. NOT covered: generation publish/issue/event state (`_published/_events/_issued`), writer/finalizer principal sets and dataset grants (supplied configuration, re-supplied at recovery), the six-join/union/request/view/context evidence. Not durable-store qualification; not a gate clearance."""
import json
from ..errors import Refusal
from . import dataset_manifest as DM, generation_lifecycle as GL
def _t(x): return tuple(_t(i) for i in x) if isinstance(x, (list, tuple)) else x
def _enc(o): return json.dumps(o, sort_keys=True, separators=(",", ":")).encode("utf-8")
class EventLog:
    def __init__(self, store, prefix, hasher):
        if not (hasattr(store, "get") and hasattr(store, "put_if_absent") and hasattr(store, "list_prefix") and callable(hasher)) or not prefix: raise Refusal("log", code="DURABLE_ML_PORTS_NOT_SUPPLIED_HELD")
        self._s, self._p, self._h, self._n = store, prefix, hasher, None
    def _key(self, i): return "%s/%010d" % (self._p, i)
    def events(self):
        keys = sorted(self._s.list_prefix(self._p + "/")); out = []
        for i, k in enumerate(keys):
            if k != self._key(i): raise Refusal(k, code="DURABLE_ML_LOG_SEQUENCE_GAP")
            got = self._s.get(k)
            if got is None: raise Refusal(k, code="DURABLE_ML_LOG_SEQUENCE_GAP")
            try: e = json.loads(got[0].decode("utf-8"))
            except Exception: raise Refusal(k, code="DURABLE_ML_LOG_EVENT_CORRUPT")
            if not isinstance(e, dict) or "check" not in e or "seq" not in e: raise Refusal(k, code="DURABLE_ML_LOG_EVENT_CORRUPT")
            c = e.pop("check")
            if c != self._h(e) or e["seq"] != i: raise Refusal(k, code="DURABLE_ML_LOG_EVENT_CORRUPT")
            out.append(e)
        self._n = len(out); return out
    def append(self, event):
        if self._n is None: self.events()
        e = dict(event); e["seq"] = self._n; e["check"] = self._h({k: v for k, v in e.items() if k != "check"}); data = _enc(e); k = self._key(self._n)
        self._s.put_if_absent(k, data); got = self._s.get(k)
        if got is None or got[0] != data: raise Refusal(k, code="DURABLE_ML_LOG_APPEND_NOT_ACKNOWLEDGED_OR_OTHER_WINNER")
        self._n += 1
class _Poison:
    def _durable(self, ev):
        if getattr(self, "_poisoned", False): raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        try: self._log.append(ev)
        except Exception: self._poisoned = True; raise
class DurableDatasetRegistry(_Poison, DM.DatasetRegistry):
    def __init__(self, grants, grant_source_ref, log): super().__init__(grants, grant_source_ref); self._log = log; self._poisoned = False; self._replaying = False
    def _guard(self):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
    def register(self, caller, m):
        self._guard(); n = len(self._m); r = super().register(caller, m)
        if not self._replaying and len(self._m) > n: self._durable({"op": "register", "caller": caller, "m": m.__dict__ if hasattr(m, "__dict__") else dict(m)})
        return r
    def revoke(self, caller, mid, ts, reason, authority):
        self._guard(); n = len(self._ledger); super().revoke(caller, mid, ts, reason, authority)
        if not self._replaying and len(self._ledger) > n: self._durable({"op": "revoke", "caller": caller, "mid": mid, "ts": ts, "reason": reason, "authority": authority})
    def link_binding(self, caller, bid, mid):
        self._guard(); old = dict(self._links); super().link_binding(caller, bid, mid)
        if not self._replaying and self._links != old: self._durable({"op": "link", "caller": caller, "bid": bid, "mid": mid})
    @classmethod
    def recover(cls, log, grants, grant_source_ref):
        r = cls(grants, grant_source_ref, log); r._replaying = True
        for e in log.events():
            try:
                if e["op"] == "register": r.register(e["caller"], DM.DatasetProvenanceManifest(**{k: _t(v) for k, v in e["m"].items()}))
                elif e["op"] == "revoke": r.revoke(e["caller"], e["mid"], e["ts"], e["reason"], e["authority"])
                elif e["op"] == "link": r.link_binding(e["caller"], e["bid"], e["mid"])
                else: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
            except Refusal as x: raise Refusal(x.code, code="DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        r._replaying = False; return r
class DurableGenerationRegistry(_Poison, GL.GenerationRegistry):
    def __init__(self, log): super().__init__(); self._log = log; self._poisoned = False; self._replaying = False
    def register_manifest(self, m):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        n = len(self._manifests); super().register_manifest(m)
        if not self._replaying and len(self._manifests) > n: self._durable({"op": "manifest", "m": m.__dict__})
    def append_lifecycle(self, manifest_id, state, ts, reason, authority):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        e = super().append_lifecycle(manifest_id, state, ts, reason, authority)
        if not self._replaying: self._durable({"op": "lifecycle", "mid": manifest_id, "state": state, "ts": ts, "reason": reason, "authority": authority})
        return e
    @classmethod
    def recover(cls, log):
        r = cls(log); r._replaying = True
        for e in log.events():
            try:
                if e["op"] == "manifest": r.register_manifest(GL.CertifiedGenerationManifest(**{k: _t(v) for k, v in e["m"].items()}))
                elif e["op"] == "lifecycle": r.append_lifecycle(e["mid"], e["state"], e["ts"], e["reason"], e["authority"])
                else: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
            except Refusal as x: raise Refusal(x.code, code="DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        r._replaying = False; return r
from . import writer_finalizer as WF, dataset_authority as DA
class DurableGenerationAuthority(_Poison, WF.GenerationAuthority):
    """Writer/finalizer facade whose WRITE / FINALIZE audit survives a cold start (the registry itself is recovered separately; this log holds only the facade's own audit)."""
    def __init__(self, registry, grants, grant_source_ref, log): super().__init__(registry, grants, grant_source_ref); self._log = log; self._poisoned = False; self._replaying = False
    def write_manifest(self, caller, manifest):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        n = len(self._audit); super().write_manifest(caller, manifest)
        if not self._replaying and len(self._audit) > n: self._durable({"op": "WRITE", "caller": caller, "mid": manifest.manifest_id, "hash": manifest.manifest_hash})
    def finalize(self, caller, manifest_id, ts, reason):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        n = len(self._audit); super().finalize(caller, manifest_id, ts, reason)
        if not self._replaying and len(self._audit) > n: self._durable({"op": "FINALIZE", "caller": caller, "mid": manifest_id, "ts": ts, "reason": reason})
    @classmethod
    def recover(cls, registry, grants, grant_source_ref, log):
        r = cls(registry, grants, grant_source_ref, log); r._replaying = True
        for e in log.events():
            try:
                if e["op"] == "WRITE":
                    m = registry.manifest_of(e["mid"])
                    if m is None or m.manifest_hash != e["hash"]: raise Refusal(e["mid"], code="DURABLE_ML_REPLAY_REFUSED:WRITE_NOT_THE_RECOVERED_MANIFEST")
                    r._need(e["caller"], "MANIFEST_WRITER"); r._audit.append(("WRITE", e["caller"], e["mid"], e["hash"]))
                elif e["op"] == "FINALIZE":
                    m = registry.manifest_of(e["mid"]); r._need(e["caller"], "FINALIZER")
                    led = [x for x in registry.ledger() if x.manifest_id == e["mid"] and x.state == WF.CERTIFIED and x.ts == e["ts"] and x.reason == e["reason"] and x.authority == e["caller"]]
                    if m is None or len(led) != 1 or not any(a[0] == "WRITE" and a[2] == e["mid"] for a in r._audit): raise Refusal(e["mid"], code="DURABLE_ML_REPLAY_REFUSED:FINALIZE_NOT_IN_THE_RECOVERED_LEDGER")
                    r._audit.append(("FINALIZE", e["caller"], e["mid"], m.manifest_hash, led[0]))
                else: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
            except Refusal as x: raise Refusal(x.code, code=x.code if x.code.startswith("DURABLE_ML_") else "DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        r._replaying = False; return r
class DurableDatasetAuthority(_Poison, DA.DatasetAuthority):
    """Union declarations survive a cold start. NOT persisted: the ConsumptionClaim ledger (`record_claim`)."""
    def __init__(self, datasets, generations, log): super().__init__(datasets, generations); self._log = log; self._poisoned = False; self._replaying = False
    def declare_union(self, caller, dataset_id, members=(), generation_ids=()):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        had = dataset_id in self._union; r = super().declare_union(caller, dataset_id, members, generation_ids)
        if not self._replaying and not had: self._durable({"op": "union", "caller": caller, "ds": dataset_id, "members": list(members), "gens": list(generation_ids)})
        return r
    @classmethod
    def recover(cls, datasets, generations, log):
        r = cls(datasets, generations, log); r._replaying = True
        for e in log.events():
            try:
                if e["op"] != "union": raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
                r.declare_union(e["caller"], e["ds"], tuple(e["members"]), tuple(e["gens"]))
            except Refusal as x: raise Refusal(x.code, code=x.code if x.code.startswith("DURABLE_ML_") else "DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        r._replaying = False; return r
