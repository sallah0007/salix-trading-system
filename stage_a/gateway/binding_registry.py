"""R55 E09-M1 (Build Plan p1063-1072): ONE final immutable H1 CONSUMER_BINDING object per CONSUMER_BINDING_ID, at `stage-a/v1/bindings/{cbid}.bin` (candidate key builder `ops.keys_v1.binding_key`), write-if-absent;
a second payload for the same CBID is REJECTED unless byte-identical; the FINAL_PACKAGE_HASH lives INSIDE the object (it is an H1 field). Independent of any window identity: the same CBID cannot be re-presented under another identity, desk or process.
CANDIDATE bytes only: the object is the sorted-key JSON of the supplied typed H1 content; the governed H1 byte codec / hash / derived-ID scheme is HELD and nothing here claims it. Exact read-back (UnknownCommit landed/dropped handled) before success; never overwrites.
No gateway/tracker semantics beyond comparing bytes (D14: this module names no context/news-hub and no decision cutoff)."""
import json
from ..errors import Refusal, UnknownCommit
from ..ops.keys_v1 import binding_key
class FinalBindingRegistry:
    def __init__(self, obj_store):
        if obj_store is None: raise Refusal("store", code="BINDING_REGISTRY_STORE_MISSING")
        self._s = obj_store
    @staticmethod
    def payload(h1):
        d = h1.thaw() if hasattr(h1, "thaw") else h1
        if not isinstance(d, dict) or not isinstance(d.get("CONSUMER_BINDING_ID"), str) or not d["CONSUMER_BINDING_ID"]: raise Refusal("h1", code="BINDING_REGISTRY_H1_INVALID")
        try: return d["CONSUMER_BINDING_ID"], json.dumps(d, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
        except (TypeError, ValueError): raise Refusal(d["CONSUMER_BINDING_ID"], code="BINDING_REGISTRY_H1_NOT_SERIALISABLE")
    @staticmethod
    def _canon(raw):
        """the canonical payload identity: the stored/offered object WITHOUT the consumer-local REQUEST_ID alias (a new REQUEST_ID for the same final identity is an alias, not a second payload)"""
        d = json.loads(raw.decode("ascii")); d.pop("REQUEST_ID", None); return d
    def register(self, h1, attempts=3):
        """Land this H1 as the final object for its CBID, or return when the byte-identical object is already there; a different payload is refused and the stored one is untouched."""
        cbid, raw = self.payload(h1); k = binding_key(cbid)
        for _ in range(attempts):
            try: self._s.put_if_absent(k, raw)
            except UnknownCommit: pass
            got = self._s.get(k)
            if got is not None:
                if got[0] != raw and self._canon(got[0]) != self._canon(raw): raise Refusal(cbid, code="CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL")      # byte-identical, or identical but for the request alias (the original object is NEVER rewritten)
                return cbid
        raise Refusal(cbid, code="CONSUMER_BINDING_WRITE_NOT_LANDED")
    def check(self, h1):
        """READ-ONLY: refuse (CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL) when a DIFFERENT final object already holds this CBID; absent or byte-identical returns the CBID. Writes nothing."""
        cbid, raw = self.payload(h1); got = self._s.get(binding_key(cbid))
        if got is not None and got[0] != raw and self._canon(got[0]) != self._canon(raw): raise Refusal(cbid, code="CONSUMER_BINDING_PAYLOAD_DIFFERS_FROM_FINAL")
        return cbid
    def final_payload(self, cbid):
        got = self._s.get(binding_key(cbid)); return None if got is None else json.loads(got[0].decode("ascii"))
