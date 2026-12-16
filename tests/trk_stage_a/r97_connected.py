"""R97 item 11 (a TEST-SUPPORT harness, not production: SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; UNQUALIFIED; no production adoption API, no Gateway change). ONE explicitly labelled CONNECTED SYNTHETIC path: raw synthetic input -> the live `sim_feed.Feed.run` chain (Core observation -> Tracker stamping -> FW final through the Gateway)
-> the live augmented consume (`SimFwMlConsume.consume` -> the real `MLConsumerPath.consume` over the Feed's own Gateway final store) under a STRICT provider and BOUND ancestry. The COMPOSITE readback binds the exact receipts, consumer identities and the history digest; it NEVER reports a complete path for a missing consumer. A SEPARATE standalone path
(`MlFeed`) is kept apart and is never counted as the augmented one. A local receipt is not joint completion; an unqualified simulation is not approval or deployment."""
import copy, hashlib, json
from stage_a.candidate_s3a import sim_feed as F, sim_ml_composition as M, sim_ancestry as AN
from .r91_world import world, go, cold
from .test_r92_provider import ledger_for, prov
from .test_r92_ancestry import base as base92, CASES, bind as bind92
LABEL = "CONNECTED_SYNTHETIC_UNQUALIFIED"
def _d(o): return hashlib.sha256(json.dumps(o, sort_keys=True, separators=(",", ":"), default=repr).encode("utf-8")).hexdigest()
BOUND_ROLES = ("issuer", "audit", "derived", "ledger", "outcomes", "authority")      # `rows` and `core` are NOT bound: a cold reopen LEGITIMATELY advances their head epoch / journal (Core epoch re-resolution), so their raw bytes are not a stable binding; their FW content is bound through the Feed `finals`
def role_digests(images): return {r: _d({k: (v.hex() if isinstance(v, bytes) else repr(v)) for k, v in sorted(images[r].items())}) for r in sorted(images) if r in BOUND_ROLES}
class Connected:
    def __init__(self, f=None, c=None, L=None, ver=None):
        if f is None: f, c = world(True)
        self.f, self.c = f, c; self.L, self.ver = (L, ver) if L is not None else ledger_for(c, available_at=9); self.record = None
    def graph(self):
        g = base92(declared="ML_FW_AUGMENTED", **copy.deepcopy(CASES["direct_fw"][0])); g = bind92(self.c, g); return g, AN.Pin.of(g)
    def run(self, provider=True, ancestry=True, **k):
        """the augmented leg over the already-run Feed (Feed.run is the FW leg): a STRICT provider and bound ancestry unless a leg is removed on purpose"""
        self.c.require_ancestry_when_strict = True
        anc = ancestry if (type(ancestry) is tuple or callable(ancestry)) else (self.graph() if ancestry else None)      # R98 (2026-12-16, edited openly): a caller-supplied (graph, pin) is HONOURED (R100: and so is a callable source, e.g. a fenced `AuthoritativeSource.get`) (R97 treated any truthy value as a flag and silently substituted its own graph)
        kw = dict(readback=prov(self.L, self.ver) if provider else None, ancestry=anc); kw.update(k)
        if kw["readback"] is None: del kw["readback"]
        z = go(self.c, **kw); self.record = self.bind(); return z
    def bind(self):
        """the composite binding: exact FW finals, the augmented identity + effect keys and the request's strict/ancestry facts, and the role digests, hashed together"""
        from stage_a.errors import Refusal
        try: ident = self.c.identity(self.c._issued()); com = self.c._load(self.c._k(ident[0], "commit")); pre = self.c._load(self.c._k(ident[0], "prepared"))
        except Refusal: ident, com, pre = (None,), None, None      # no issuance in this image: nothing to bind (and the composite cannot be complete)
        req = (pre or {}).get("request", {}); body = {"fw_finals": self.f.read()["fields"].get("finals"), "augmented_identity": ident[0], "commit": None if com is None else _d(com), "prepared": None if pre is None else _d(pre),
            "strict": req.get("provider_strict") is True, "ancestry": req.get("ancestry"), "history": role_digests(self.f.images())}
        return dict(body, binding=_d(body))
    def read(self, record=None):
        """-> {status, missing, problems, label, binding}. COMPLETE_VERIFIED needs EVERY leg: the FW/ML Feed history, the augmented receipt (effects (1,1), VERIFIED), a STRICT request with bound ancestry, and the stored binding equal to the recomputed one"""
        miss, prob = [], []; fr = self.f.read(); ar = self.c.read(); rec = record if record is not None else self.record
        if fr["status"] != "COMPLETE_VERIFIED": miss.append("feed_history:" + fr["status"])
        if ar["status"] != "VERIFIED" or ar["effects"] != (1, 1): miss.append("augmented_ml_consumer:" + ar["status"])
        now = self.bind()
        if now["commit"] is not None and not now["strict"]: prob.append("request_not_strict")
        if now["commit"] is not None and now["ancestry"] is None: prob.append("request_without_ancestry")
        if rec is None: miss.append("composite_record")
        elif rec != now or rec.get("binding") != _d({k: v for k, v in rec.items() if k != "binding"}): prob.append("binding_differs_from_the_stored_one")      # the WHOLE stored record equals the recomputed one AND its own digest holds (a field edited without re-hashing, or re-hashed to another run, both differ)
        st = "COMPLETE_VERIFIED" if not miss and not prob else ("INCONSISTENT" if prob else "INCOMPLETE")
        return {"status": st, "missing": miss, "problems": prob, "label": LABEL, "binding": now["binding"], "current_use": self.current_use()}
    def current_use(self):
        """CURRENT permission is reported SEPARATELY from the history (a revoked provider never turns a complete history corrupt)"""
        try: return {"provider_head": self.L.head()[0], "authority": list(self.f.w.auth.effect_state()[1])}
        except Exception as e: return {"error": type(e).__name__}
    def reopen(self):
        g, c2 = cold(self.f); h = Connected(g, c2, self.L, self.ver); h.record = copy.deepcopy(self.record); return h
