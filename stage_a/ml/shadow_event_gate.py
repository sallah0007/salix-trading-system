"""R57: per-logical-event exclusive claim/decision gate (generic candidate) over the EXISTING ObjectStore CAS port (`put_if_absent`).
Source duty (ML V1.16 s18/s32.C, cited by role, not copied): ONE immutable terminal per logical event ACROSS dispositions. A publication store and a terminal store are each idempotent only for their OWN effect; neither alone excludes the opposite disposition. This gate is the single linearization point: the first `claim` by put_if_absent owns the event, only the owner may `decide`, and the decision is itself create-if-absent. A loser reads the winner and refuses; it never produces an effect.
Not claimed: a production store, key/ID encoding, lease/takeover (an owner that dies undecided blocks the event FAIL-CLOSED until a source-defined takeover exists), or provider qualification. Owner and event ids are OPAQUE supplied strings."""
import json
from ..errors import Refusal
DISPOSITIONS = ("PUBLISHED", "MODEL_ABSTAINED", "LIFECYCLE_FENCED")
class ObjectStoreEventGate:
    def __init__(self, store, prefix="shadow_gate"):
        if not (isinstance(prefix, str) and prefix): raise Refusal("prefix", code="SHADOW_GATE_CONFIG_INVALID")
        self._s, self._p = store, prefix
    def _k(self, kind, eid):
        if not (isinstance(eid, str) and eid): raise Refusal("event id", code="SHADOW_GATE_KEY_INVALID")
        return "%s/%s/%s" % (self._p, kind, json.dumps(eid))
    def _decision(self, eid):
        g = self._s.get(self._k("decision", eid)); return None if g is None else json.loads(g[0])["d"]
    def claim(self, eid, owner):
        """-> (owner_of_record, decision|None). Create-if-absent; an existing claim is returned unchanged."""
        if not (isinstance(owner, str) and owner): raise Refusal("owner", code="SHADOW_GATE_KEY_INVALID")
        self._s.put_if_absent(self._k("claim", eid), json.dumps({"o": owner}).encode())
        g = self._s.get(self._k("claim", eid))
        if g is None: raise Refusal(eid, code="SHADOW_GATE_CLAIM_NOT_READABLE")
        return json.loads(g[0])["o"], self._decision(eid)
    def decide(self, eid, owner, disposition):
        """-> the decision of record. Only the claim owner may decide; an existing decision is returned unchanged (never replaced)."""
        if disposition not in DISPOSITIONS: raise Refusal(disposition, code="SHADOW_GATE_DISPOSITION_INVALID")
        g = self._s.get(self._k("claim", eid))
        if g is None or json.loads(g[0])["o"] != owner: raise Refusal(eid, code="SHADOW_GATE_NOT_OWNER")
        self._s.put_if_absent(self._k("decision", eid), json.dumps({"o": owner, "d": disposition}).encode())
        return self._decision(eid)
