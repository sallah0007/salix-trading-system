"""R57: per-logical-event exclusive claim/decision gate (generic candidate) over the EXISTING ObjectStore CAS port (`put_if_absent`).
Source duty (ML V1.16 s18/s32.C, cited by role, not copied): ONE immutable terminal per logical event ACROSS dispositions. A publication store and a terminal store are each idempotent only for their OWN effect; neither alone excludes the opposite disposition. This gate is the single linearization point: the first `claim` by put_if_absent owns the event, only the owner may `decide`, and the decision is itself create-if-absent. A loser reads the winner and refuses; it never produces an effect.
Not claimed: a production store, key/ID encoding, lease/takeover (an owner that dies undecided blocks the event FAIL-CLOSED until a source-defined takeover exists), or provider qualification. Owner and event ids are OPAQUE supplied strings."""
import json
from ..errors import Refusal
DISPOSITIONS = ("PUBLISHED", "MODEL_ABSTAINED", "LIFECYCLE_FENCED")
class ObjectStoreEventGate:
    """claim/decide/release/bind_generation are OWNER-ONLY; owners are unique capabilities minted by the publisher per invocation. `claim` returns an ACQUISITION RECEIPT (owner_of_record, decision, acquired): `acquired` is True only for the call that itself created the claim or won the CAS takeover of a RELEASED claim - replaying an ACTIVE owner token is NOT an acquisition. `adopt` records the disposition of an effect that ALREADY landed (evidence) and never authorizes a new one. The claim persists the ORIGINAL opaque effect key (and, once eligibility is known, the opaque event-time generation reference) BEFORE any effect, so recovery can read the original evidence even when a later supplied record id differs. Existing decisions are never overwritten. A released, undecided claim can be re-claimed by one CAS winner; an ACTIVE claim of any other token, or an unknown/abandoned one, stays HELD - no lease/takeover is defined here. Opaque test fields only: no production layout is claimed."""
    def __init__(self, store, prefix="shadow_gate"):
        if not (isinstance(prefix, str) and prefix): raise Refusal("prefix", code="SHADOW_GATE_CONFIG_INVALID")
        self._s, self._p = store, prefix
    def _k(self, kind, eid):
        if not (isinstance(eid, str) and eid): raise Refusal("event id", code="SHADOW_GATE_KEY_INVALID")
        return "%s/%s/%s" % (self._p, kind, json.dumps(eid))
    @staticmethod
    def _enc(owner, state, key, gen=None): return json.dumps({"o": owner, "s": state, "k": key, "g": gen}).encode()
    def _decision_rec(self, eid):
        g = self._s.get(self._k("decision", eid)); return None if g is None else json.loads(g[0])
    def _decision(self, eid):
        r = self._decision_rec(eid); return None if r is None else r["d"]
    def claim(self, eid, owner, effect_key):
        """-> (owner_of_record, decision|None, acquired). Create-if-absent; a RELEASED undecided claim is taken over by exactly one CAS winner; otherwise the existing claim is returned unchanged with acquired False."""
        if not (isinstance(owner, str) and owner and isinstance(effect_key, str) and effect_key): raise Refusal("owner", code="SHADOW_GATE_KEY_INVALID")
        k = self._k("claim", eid); acquired = False
        for _ in range(4):
            g = self._s.get(k)
            if g is None:
                if self._s.put_if_absent(k, self._enc(owner, "ACTIVE", effect_key)): acquired = True; break
                continue
            rec = json.loads(g[0])
            if rec["s"] == "RELEASED" and self._decision(eid) is None:
                if self._s.put_if_match(k, self._enc(owner, "ACTIVE", effect_key), g[1]): acquired = True; break
                continue
            break
        g = self._s.get(k)
        if g is None: raise Refusal(eid, code="SHADOW_GATE_CLAIM_NOT_READABLE")
        return json.loads(g[0])["o"], self._decision(eid), acquired
    def qualify_isolated(self, namespace_ref):
        """The BINDING OWNER's explicit, create-only attestation that this gate's record-id binding space is the ONLY authority for a write namespace (sink + terminal store) provisioned for it, so an empty read there is meaningful. Refused (fail closed) if ANY gate record already exists under this prefix: pre-existing, unbound history cannot be proven migrated, and no migration is invented here. The ref is OPAQUE and supplied; this method cannot verify the physical isolation of the stores (that is the owner's attestation). A second call returns the first ref; a different ref is refused."""
        if not (isinstance(namespace_ref, str) and namespace_ref): raise Refusal("namespace", code="SHADOW_GATE_KEY_INVALID")
        k = "%s/namespace" % self._p; g = self._s.get(k)
        if g is None:
            if [x for x in self._s.list_prefix(self._p + "/") if x != k]: raise Refusal(self._p, code="SHADOW_GATE_NAMESPACE_NOT_EMPTY")
            self._s.put_if_absent(k, json.dumps({"ref": namespace_ref}).encode()); g = self._s.get(k)
        got = None if g is None else json.loads(g[0]).get("ref")
        if got != namespace_ref: raise Refusal(self._p, code="SHADOW_GATE_NAMESPACE_MISMATCH")
        return got
    def namespace_ref(self):
        """-> the attested namespace ref, or None when the gate was never qualified (legacy/unqualified: the publisher holds every fresh effect path)."""
        g = self._s.get("%s/namespace" % self._p)
        if g is None: return None
        v = json.loads(g[0]).get("ref")
        if not (isinstance(v, str) and v): raise Refusal(self._p, code="SHADOW_GATE_NAMESPACE_MALFORMED")
        return v
    def bind_record(self, rid, slot):
        """-> the logical slot the opaque prediction-record id `rid` is bound to. Create-if-absent (existing CAS); an existing binding is returned unchanged and NEVER replaced or released (no takeover exists). This is the shared authority for the one-record-id-to-one-slot duty (ML V1.16 s28.D / s18): it spans workers and fresh ledgers, unlike a process-local dictionary."""
        if not (isinstance(slot, str) and slot): raise Refusal("slot", code="SHADOW_GATE_KEY_INVALID")
        if self.namespace_ref() is None: raise Refusal(rid, code="SHADOW_GATE_NAMESPACE_UNQUALIFIED")
        k = self._k("record", rid); self._s.put_if_absent(k, json.dumps({"s": slot}).encode()); return self.record_slot(rid)
    def record_slot(self, rid):
        """-> the bound logical slot, or None when no binding exists (a legacy or never-bound id: the caller holds, it never guesses)."""
        g = self._s.get(self._k("record", rid))
        if g is None: return None
        v = json.loads(g[0]).get("s")
        if not (isinstance(v, str) and v): raise Refusal(rid, code="SHADOW_GATE_RECORD_BINDING_MALFORMED")
        return v
    def read(self, eid):
        """-> None | {"owner","state","claim_key","decision_key","key","gen","decision"}. A missing/legacy key is reported as None, NEVER filled in; `key` is the decision key if decided else the claim key (convenience only)."""
        g = self._s.get(self._k("claim", eid)); d = self._decision_rec(eid)
        if g is None and d is None: return None
        c = json.loads(g[0]) if g is not None else None
        ck = None if c is None else c.get("k"); dk = None if d is None else d.get("k")
        return {"owner": None if c is None else c.get("o"), "state": None if c is None else c.get("s"), "claim_key": ck, "decision_key": dk, "key": dk if dk else ck, "gen": None if c is None else c.get("g"), "decision": None if d is None else d["d"]}
    def _own(self, eid, owner):
        g = self._s.get(self._k("claim", eid))
        if g is None: raise Refusal(eid, code="SHADOW_GATE_NOT_OWNER")
        rec = json.loads(g[0])
        if rec["o"] != owner or rec["s"] != "ACTIVE": raise Refusal(eid, code="SHADOW_GATE_NOT_OWNER")
        return g, rec
    def bind_generation(self, eid, owner, gen):
        """Owner-only: persist the opaque event-time generation reference ONCE (CAS replace of the owner's own ACTIVE claim); a different value is refused."""
        if not (isinstance(gen, str) and gen): raise Refusal("generation", code="SHADOW_GATE_KEY_INVALID")
        g, rec = self._own(eid, owner)
        if rec.get("g") == gen: return
        if rec.get("g") is not None: raise Refusal(eid, code="SHADOW_GATE_GENERATION_MISMATCH")
        if not self._s.put_if_match(self._k("claim", eid), self._enc(owner, "ACTIVE", rec.get("k"), gen), g[1]): raise Refusal(eid, code="SHADOW_GATE_BIND_LOST")
    def decide(self, eid, owner, disposition):
        """-> the decision of record. Only the ACTIVE claim owner may decide; an existing decision is returned unchanged (never replaced); the decision carries the claim's original effect key."""
        if disposition not in DISPOSITIONS: raise Refusal(disposition, code="SHADOW_GATE_DISPOSITION_INVALID")
        _, rec = self._own(eid, owner)
        self._s.put_if_absent(self._k("decision", eid), json.dumps({"o": owner, "d": disposition, "k": rec.get("k"), "g": rec.get("g")}).encode())
        return self._decision(eid)
    def release(self, eid, owner):
        """Owner-only, undecided-only CAS release after a confirmed-clean PRE-EFFECT exit."""
        g, rec = self._own(eid, owner)
        if self._decision(eid) is not None: raise Refusal(eid, code="SHADOW_GATE_ALREADY_DECIDED")
        if not self._s.put_if_match(self._k("claim", eid), self._enc(owner, "RELEASED", rec.get("k"), rec.get("g")), g[1]): raise Refusal(eid, code="SHADOW_GATE_RELEASE_LOST")
    def adopt(self, eid, disposition, effect_key):
        """Record the disposition of an effect that already exists. Create-if-absent; an existing decision (legacy or otherwise) is returned unchanged and never rewritten."""
        if disposition not in DISPOSITIONS or not (isinstance(effect_key, str) and effect_key): raise Refusal(disposition, code="SHADOW_GATE_DISPOSITION_INVALID")
        self._s.put_if_absent(self._k("decision", eid), json.dumps({"o": "ADOPTED", "d": disposition, "k": effect_key, "g": None}).encode())
        return self._decision(eid)
