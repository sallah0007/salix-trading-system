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
    """Event log + a coherent owning HEAD record (`<prefix>/HEAD` = {n, last}: committed event count and the self-check of the last event), maintained with the object store's own compare-and-swap (`put_if_absent` first, then `put_if_match` on the HEAD etag).
    Recovery trusts only a log whose events are exactly 0..n-1 AND whose HEAD says n with the same last event check, read before and after the events (a moving or unreadable basis refuses). A missing tail, a missing HEAD, a whole log omitted,
    or an event written but never committed to HEAD (Unknown: the caller was never acknowledged) is NEVER certified as the current complete state; an empty log is accepted only when the caller says `allow_empty=True` (a genuinely fresh store)."""
    def __init__(self, store, prefix, hasher):
        if not (hasattr(store, "get") and hasattr(store, "put_if_absent") and hasattr(store, "put_if_match") and hasattr(store, "list_prefix") and callable(hasher)) or not prefix: raise Refusal("log", code="DURABLE_ML_PORTS_NOT_SUPPLIED_HELD")
        self._s, self._p, self._h, self._n, self._he, self._last = store, prefix, hasher, None, None, None
    def _key(self, i): return "%s/%010d" % (self._p, i)
    def _hkey(self): return self._p + "/HEAD"
    def _head(self):
        try: got = self._s.get(self._hkey())
        except Exception: raise Refusal(self._p, code="DURABLE_ML_LOG_BASIS_UNREADABLE")
        if got is None: return None
        try: h = json.loads(got[0].decode("utf-8")); c = h.pop("check")
        except Exception: raise Refusal(self._p, code="DURABLE_ML_LOG_HEAD_CORRUPT")
        if not (isinstance(h, dict) and type(h.get("n")) is int and h["n"] >= 0 and c == self._h(h)): raise Refusal(self._p, code="DURABLE_ML_LOG_HEAD_CORRUPT")
        return h, got[1]
    def events(self, allow_empty=False):
        try: keys = sorted(k for k in self._s.list_prefix(self._p + "/") if not k.endswith("/HEAD"))
        except Exception: raise Refusal(self._p, code="DURABLE_ML_LOG_BASIS_UNREADABLE")
        h1 = self._head(); out = []
        for i, k in enumerate(keys):
            if k != self._key(i): raise Refusal(k, code="DURABLE_ML_LOG_SEQUENCE_GAP")
            got = self._s.get(k)
            if got is None: raise Refusal(k, code="DURABLE_ML_LOG_SEQUENCE_GAP")
            try: e = json.loads(got[0].decode("utf-8"))
            except Exception: raise Refusal(k, code="DURABLE_ML_LOG_EVENT_CORRUPT")
            if not isinstance(e, dict) or "check" not in e or "seq" not in e: raise Refusal(k, code="DURABLE_ML_LOG_EVENT_CORRUPT")
            c = e.pop("check")
            if c != self._h(e) or e["seq"] != i: raise Refusal(k, code="DURABLE_ML_LOG_EVENT_CORRUPT")
            e["_check"] = c; out.append(e)
        h2 = self._head()
        if (h1 is None) != (h2 is None) or (h1 is not None and h1[0] != h2[0]): raise Refusal(self._p, code="DURABLE_ML_LOG_BASIS_MOVED")
        if h1 is None:
            if keys or not allow_empty: raise Refusal(self._p, code="DURABLE_ML_LOG_HEAD_MISSING")      # events without a HEAD, or a whole log (HEAD included) omitted
        else:
            n = h1[0]["n"]
            if len(out) < n: raise Refusal(self._p, code="DURABLE_ML_LOG_TAIL_MISSING")
            if len(out) > n: raise Refusal(self._p, code="DURABLE_ML_LOG_HEAD_BEHIND_UNKNOWN")      # an event exists that HEAD never committed: Unknown, never adopted
            if n and out[-1]["_check"] != h1[0].get("last"): raise Refusal(self._p, code="DURABLE_ML_LOG_HEAD_MISMATCH")
        self._n, self._he, self._last = len(out), (None if h1 is None else h1[1]), (None if h1 is None else h1[0].get("last"))
        for e in out: e.pop("_check")
        return out
    def current(self):
        """READ-side binding to the owning committed basis: the HEAD the store holds NOW (read twice) must be exactly the (n, last) THIS instance applied. A HEAD that advanced (another genuine writer), is unreadable/corrupt/moving, or disagrees on the last event refuses with a named STALE/UNKNOWN code; nothing is silently served from the cached in-memory state."""
        h1 = self._head(); h2 = self._head()
        if (h1 is None) != (h2 is None) or (h1 is not None and h1[0] != h2[0]): raise Refusal(self._p, code="DURABLE_ML_LOG_BASIS_MOVED")
        n = 0 if h1 is None else h1[0]["n"]; mine = 0 if self._n is None else self._n
        if n != mine: raise Refusal(self._p, code="DURABLE_ML_INSTANCE_STALE_LOG_ADVANCED" if n > mine else "DURABLE_ML_LOG_TAIL_MISSING")
        if n and h1[0].get("last") != self._last: raise Refusal(self._p, code="DURABLE_ML_LOG_HEAD_MISMATCH")
    def append(self, event):
        if self._n is None: self.events(allow_empty=True)
        # the hasher below gets its OWN copy: a callback cannot alter the body that is persisted
        event = json.loads(_enc(event))      # detached from every caller/live object BEFORE any callback or effect
        e = dict(event); e["seq"] = self._n; e["check"] = self._h(json.loads(_enc({k: v for k, v in e.items() if k != "check"}))); data = _enc(e); k = self._key(self._n)
        self._s.put_if_absent(k, data); got = self._s.get(k)
        if got is None or got[0] != data: raise Refusal(k, code="DURABLE_ML_LOG_APPEND_NOT_ACKNOWLEDGED_OR_OTHER_WINNER")
        h = {"n": self._n + 1, "last": e["check"]}; h["check"] = self._h({"n": h["n"], "last": h["last"]}); hd = _enc(h)
        ok = self._s.put_if_absent(self._hkey(), hd) if self._he is None else self._s.put_if_match(self._hkey(), hd, self._he)
        g = self._s.get(self._hkey())
        if not ok or g is None or g[0] != hd: raise Refusal(k, code="DURABLE_ML_LOG_HEAD_NOT_COMMITTED")
        self._he = g[1]; self._n += 1; self._last = e["check"]
def _read_expected(expected_head):
    """R56: shared OPTIONAL SUPPLIED expected-history readback `() -> {"n": int>=0, "last": str|None}` held OUTSIDE the log's own store (a log cannot vouch for its own completeness: deleting the WHOLE log, HEAD included, is otherwise indistinguishable from an empty one). None = legacy (no check). Read ONCE; no verdict/raising/malformed -> DURABLE_ML_EXPECTED_HEAD_HELD (never read as absence). The anchor's custody/durability is NOT established here (no production supplier exists; none is invented)."""
    if expected_head is None: return None
    try: exp = expected_head()
    except Exception: raise Refusal("log", code="DURABLE_ML_EXPECTED_HEAD_HELD")
    if not (type(exp) is dict and set(exp) == {"n", "last"} and type(exp["n"]) is int and exp["n"] >= 0 and (exp["last"] is None or (isinstance(exp["last"], str) and exp["last"])) and ((exp["n"] == 0) == (exp["last"] is None))): raise Refusal("log", code="DURABLE_ML_EXPECTED_HEAD_HELD")
    return dict(exp)


def _check_expected(exp, log):
    if exp is None: return
    n, last = (log._n or 0), log._last
    if n < exp["n"]: raise Refusal("log", code="DURABLE_ML_LOG_EXPECTED_HISTORY_MISSING")
    if n > exp["n"]: raise Refusal("log", code="DURABLE_ML_LOG_EXPECTED_HEAD_STALE_OR_ADVANCED")
    if last != exp["last"]: raise Refusal("log", code="DURABLE_ML_LOG_EXPECTED_HEAD_MISMATCH")


class _Poison:
    def _cur(self):
        if getattr(self, "_replaying", False): return
        if getattr(self, "_poisoned", False): raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        self._log.current()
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
    def recover(cls, log, grants, grant_source_ref, allow_empty=False, expected_head=None):
        exp = _read_expected(expected_head)
        r = cls(grants, grant_source_ref, log); r._replaying = True
        for e in log.events(allow_empty):
            try:
                if e["op"] == "register": r.register(e["caller"], DM.DatasetProvenanceManifest(**{k: _t(v) for k, v in e["m"].items()}))
                elif e["op"] == "revoke": r.revoke(e["caller"], e["mid"], e["ts"], e["reason"], e["authority"])
                elif e["op"] == "link": r.link_binding(e["caller"], e["bid"], e["mid"])
                else: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
            except Refusal as x: raise Refusal(x.code, code="DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        _check_expected(exp, log)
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
    def snapshot(self, request_id, event, manifest_id, request_start_ts=None):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        had = self._issued.get(request_id) if isinstance(request_id, str) else None; snap = super().snapshot(request_id, event, manifest_id, request_start_ts)
        if not self._replaying and had is None: self._durable({"op": "snapshot", "rid": request_id, "ev": dict(event.__dict__), "mid": manifest_id, "start": request_start_ts})      # the ISSUE of a request snapshot survives a cold start
        return snap
    def compare_and_publish(self, snap, result):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        GL._freeze(result)      # the parent's own supported-type boundary FIRST, on the ORIGINAL shape (unsupported keys/types refuse with its code before any normalisation, detachment or effect)
        try: body = json.loads(_enc(result))      # the supported serialisable body is pinned/detached ONCE, before any callback or effect; the owning publication and the log use exactly this body
        except Exception: raise Refusal("result", code="DURABLE_ML_PUBLISH_RESULT_NOT_SERIALISABLE")      # refused BEFORE any effect: no canonical bytes are invented for a non-JSON payload
        ev = getattr(snap, "event", None); before = (ev in self._published, self._events.get(ev)); out = super().compare_and_publish(snap, json.loads(_enc(body)))
        if not self._replaying and (ev in self._published, self._events.get(ev)) != before: self._durable({"op": "publish", "rid": snap.request_id, "result": body})
        return out
    @classmethod
    def recover(cls, log, allow_empty=False, expected_head=None):
        exp = _read_expected(expected_head)
        r = cls(log); r._replaying = True
        for e in log.events(allow_empty):
            try:
                if e["op"] == "manifest": r.register_manifest(GL.CertifiedGenerationManifest(**{k: _t(v) for k, v in e["m"].items()}))
                elif e["op"] == "lifecycle": r.append_lifecycle(e["mid"], e["state"], e["ts"], e["reason"], e["authority"])
                elif e["op"] == "snapshot": r.snapshot(e["rid"], GL.EventIdentity(**e["ev"]), e["mid"], e["start"])
                elif e["op"] == "publish":
                    sn = r.issued_snapshot(e["rid"])
                    if sn is None: raise Refusal(e["rid"], code="DURABLE_ML_REPLAY_REFUSED:PUBLISH_WITHOUT_ISSUED_SNAPSHOT")
                    r.compare_and_publish(sn, e["result"])
                else: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
            except Refusal as x: raise Refusal(x.code, code="DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        _check_expected(exp, log)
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
    def recover(cls, registry, grants, grant_source_ref, log, allow_empty=False, expected_head=None):
        exp = _read_expected(expected_head)
        r = cls(registry, grants, grant_source_ref, log); r._replaying = True
        for e in log.events(allow_empty):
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
        _check_expected(exp, log)
        r._replaying = False; return r
class DurableDatasetAuthority(_Poison, DA.DatasetAuthority):
    """Union declarations survive a cold start. The ConsumptionClaim ledger is persisted separately (DurableClaimLedger, passed as `claims`)."""
    def __init__(self, datasets, generations, log, claims=None): super().__init__(datasets, generations, claims); self._log = log; self._poisoned = False; self._replaying = False
    def declare_union(self, caller, dataset_id, members=(), generation_ids=()):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        had = dataset_id in self._union; r = super().declare_union(caller, dataset_id, members, generation_ids)
        if not self._replaying and not had: self._durable({"op": "union", "caller": caller, "ds": dataset_id, "members": list(members), "gens": list(generation_ids)})
        return r
    @classmethod
    def recover(cls, datasets, generations, log, allow_empty=False, claims=None, expected_head=None):
        exp = _read_expected(expected_head)
        r = cls(datasets, generations, log, claims); r._replaying = True
        for e in log.events(allow_empty):
            try:
                if e["op"] != "union": raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
                r.declare_union(e["caller"], e["ds"], tuple(e["members"]), tuple(e["gens"]))
            except Refusal as x: raise Refusal(x.code, code=x.code if x.code.startswith("DURABLE_ML_") else "DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        _check_expected(exp, log)
        r._replaying = False; return r

from . import consumption_claim as CC
class DurableClaimLedger(_Poison, CC.ClaimLedger):
    """Consumption claims (immutable, family-ledger-bound) survive a cold start; replay goes through `record`, so every claim is re-validated (era, ledger availability, immutability)."""
    def __init__(self, log): super().__init__(); self._log = log; self._poisoned = False; self._replaying = False
    def record(self, claim, *, manifest_feed_era_id=None, family_ledger_readback=None, holdout_relation=None):
        if self._poisoned: raise Refusal("poisoned", code="DURABLE_ML_INSTANCE_POISONED")
        n = len(self._c); r = super().record(claim, manifest_feed_era_id=manifest_feed_era_id, family_ledger_readback=family_ledger_readback, holdout_relation=holdout_relation)      # opt-in consultation happens inside the base record, BEFORE any durable write; replay passes no port (a recovered claim is not re-consulted against a later ledger state)
        if not self._replaying and len(self._c) > n:
            fl = None if claim.family_ledger is None else dict(claim.family_ledger.__dict__)
            self._durable({"op": "claim", "id": claim.claim_id, "cb": claim.consumer_binding_id, "mid": claim.manifest_id, "ts": claim.claim_ts, "ab": claim.authority_bearing, "era": claim.feed_era_id, "fl": fl, "mera": manifest_feed_era_id})
        return r
    @classmethod
    def recover(cls, log, allow_empty=False, expected_head=None):
        """R56: `expected_head` is an OPTIONAL SUPPLIED expected-history readback `() -> {"n": int>=0, "last": str|None}` that does NOT live in the log's own store (the log cannot vouch for its own completeness: deleting the WHOLE log, HEAD included, is otherwise indistinguishable from an empty one).
        Read ONCE before recovery. The recovered (n, last) must equal it: fewer events -> DURABLE_ML_LOG_EXPECTED_HISTORY_MISSING; more -> DURABLE_ML_LOG_EXPECTED_HEAD_STALE_OR_ADVANCED; same count, other last -> DURABLE_ML_LOG_EXPECTED_HEAD_MISMATCH; no verdict/raising/malformed -> DURABLE_ML_EXPECTED_HEAD_HELD (never read as absence).
        The supplied anchor's own custody/durability is NOT established here (no production supplier exists; none is invented); None keeps the legacy behaviour."""
        exp = _read_expected(expected_head)
        r = cls(log); r._replaying = True
        for e in log.events(allow_empty):
            try:
                if e["op"] != "claim": raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
                fl = None if e["fl"] is None else CC.FamilyLedgerRef(**e["fl"])
                r.record(CC.ConsumptionClaim(e["id"], e["cb"], e["mid"], e["ts"], e["ab"], e["era"], fl), manifest_feed_era_id=e["mera"])
            except Refusal as x: raise Refusal(x.code, code=x.code if x.code.startswith("DURABLE_ML_") else "DURABLE_ML_REPLAY_REFUSED:" + str(x.code))
            except Exception: raise Refusal(str(e.get("op")), code="DURABLE_ML_LOG_EVENT_CORRUPT")
        _check_expected(exp, log)
        r._replaying = False; return r

def _bound(cls, names):
    import functools
    for n in names:
        f = getattr(cls, n)
        def mk(f):
            @functools.wraps(f)
            def w(self, *a, **k): self._cur(); return f(self, *a, **k)
            return w
        setattr(cls, n, mk(f))
_bound(DurableDatasetRegistry, ("register", "revoke", "link_binding", "manifest", "writer_of", "ledger", "is_revoked", "binding_index", "manifest_index"))
_bound(DurableGenerationRegistry, ("register_manifest", "append_lifecycle", "eligible", "manifest_of", "read_class", "ledger", "snapshot", "issued_snapshot", "compare_and_publish", "retry_publish", "published", "reconstruct_for_event", "annotated"))
_bound(DurableGenerationAuthority, ("write_manifest", "finalize", "correlate"))
_bound(DurableDatasetAuthority, ("declare_union", "union_of", "gate", "request_binding", "derived_from"))
_bound(DurableClaimLedger, ("record", "bound_ledger", "claims"))
DurableGenerationRegistry.epoch = property(lambda self: (self._cur(), len(self._ledger))[1])
