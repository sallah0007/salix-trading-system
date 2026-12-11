"""R57: per-logical-event exclusive claim/decision gate (generic candidate) over the EXISTING ObjectStore CAS port (`put_if_absent`).
Source duty (ML V1.16 s18/s32.C, cited by role, not copied): ONE immutable terminal per logical event ACROSS dispositions. A publication store and a terminal store are each idempotent only for their OWN effect; neither alone excludes the opposite disposition. This gate is the single linearization point: the first `claim` by put_if_absent owns the event, only the owner may `decide`, and the decision is itself create-if-absent. A loser reads the winner and refuses; it never produces an effect.
Not claimed: a production store, key/ID encoding, lease/takeover (an owner that dies undecided blocks the event FAIL-CLOSED until a source-defined takeover exists), or provider qualification. Owner and event ids are OPAQUE supplied strings."""
import json
from ..errors import Refusal
DISPOSITIONS = ("PUBLISHED", "MODEL_ABSTAINED", "LIFECYCLE_FENCED")
class ObjectStoreEventGate:
    """claim/decide/release are OWNER-ONLY and owners are unique ATTEMPT tokens (supplied by the publisher per invocation). `adopt` records the disposition of an effect that ALREADY landed (evidence), never authorizes a new one. A released, undecided claim can be re-claimed by one CAS winner (put_if_match); an ACTIVE claim of any other token, or an unknown/abandoned one, stays HELD - no lease/takeover is defined here."""
    def __init__(self, store, prefix="shadow_gate"):
        if not (isinstance(prefix, str) and prefix): raise Refusal("prefix", code="SHADOW_GATE_CONFIG_INVALID")
        self._s, self._p = store, prefix
    def _k(self, kind, eid):
        if not (isinstance(eid, str) and eid): raise Refusal("event id", code="SHADOW_GATE_KEY_INVALID")
        return "%s/%s/%s" % (self._p, kind, json.dumps(eid))
    @staticmethod
    def _enc(owner, state): return json.dumps({"o": owner, "s": state}).encode()
    def _decision(self, eid):
        g = self._s.get(self._k("decision", eid)); return None if g is None else json.loads(g[0])["d"]
    def claim(self, eid, owner):
        """-> (owner_of_record, decision|None). Create-if-absent; a RELEASED undecided claim is taken over by exactly one CAS winner; otherwise the existing claim is returned unchanged."""
        if not (isinstance(owner, str) and owner): raise Refusal("owner", code="SHADOW_GATE_KEY_INVALID")
        k = self._k("claim", eid)
        for _ in range(4):
            g = self._s.get(k)
            if g is None:
                if self._s.put_if_absent(k, self._enc(owner, "ACTIVE")): break
                continue
            rec = json.loads(g[0])
            if rec["s"] == "RELEASED" and self._decision(eid) is None and self._s.put_if_match(k, self._enc(owner, "ACTIVE"), g[1]): break
            if rec["s"] != "RELEASED" or self._decision(eid) is not None: break
        g = self._s.get(k)
        if g is None: raise Refusal(eid, code="SHADOW_GATE_CLAIM_NOT_READABLE")
        return json.loads(g[0])["o"], self._decision(eid)
    def _own(self, eid, owner):
        g = self._s.get(self._k("claim", eid))
        if g is None: raise Refusal(eid, code="SHADOW_GATE_NOT_OWNER")
        rec = json.loads(g[0])
        if rec["o"] != owner or rec["s"] != "ACTIVE": raise Refusal(eid, code="SHADOW_GATE_NOT_OWNER")
        return g
    def decide(self, eid, owner, disposition):
        """-> the decision of record. Only the ACTIVE claim owner may decide; an existing decision is returned unchanged (never replaced)."""
        if disposition not in DISPOSITIONS: raise Refusal(disposition, code="SHADOW_GATE_DISPOSITION_INVALID")
        self._own(eid, owner)
        self._s.put_if_absent(self._k("decision", eid), json.dumps({"o": owner, "d": disposition}).encode())
        return self._decision(eid)
    def release(self, eid, owner):
        """Owner-only, undecided-only CAS release after a confirmed-clean exit."""
        g = self._own(eid, owner)
        if self._decision(eid) is not None: raise Refusal(eid, code="SHADOW_GATE_ALREADY_DECIDED")
        if not self._s.put_if_match(self._k("claim", eid), self._enc(owner, "RELEASED"), g[1]): raise Refusal(eid, code="SHADOW_GATE_RELEASE_LOST")
    def adopt(self, eid, disposition):
        """Record the disposition of an effect that already exists. Create-if-absent; an existing decision is returned unchanged (a different one is the caller's conflict)."""
        if disposition not in DISPOSITIONS: raise Refusal(disposition, code="SHADOW_GATE_DISPOSITION_INVALID")
        self._s.put_if_absent(self._k("decision", eid), json.dumps({"o": "ADOPTED", "d": disposition}).encode())
        return self._decision(eid)
