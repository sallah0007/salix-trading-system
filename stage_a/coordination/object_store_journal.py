"""Journal over an ObjectStore with conditional writes.

Layout: immutable records at journal/<ns>/<seq>/<hash>; one mutable HEAD doc head/<ns> = {seq,hash,epoch}.
A record is ACCEPTED only when the HEAD conditional replace succeeds. Objects not reachable from HEAD are
orphans and carry no authority. Epoch fencing: acquire_epoch bumps the epoch in HEAD, so a fenced-out writer's
conditional replace fails (etag changed) and its pre-written record stays an unreferenced orphan.

PROVIDER-GATED (R5): correctness here is relative to the ObjectStore contract (strong reads, linearizable
conditional writes). Nothing in this file qualifies any real provider."""
import json
from typing import List
from tracker_component.journal_port import (Head, JournalRecord, HeadMismatch, GENESIS_HEAD,
                                           GENESIS_HASH, record_hash)
from tracker_component.canonical import canonical_json
from ..errors import Refusal, StaleFence, IntegrityFailure, UnknownCommit
from ..storage.byte_primitives import canonical_bytes
from ..storage.keys import head_key, journal_key

class ObjectStoreJournal:
    def __init__(self, store, namespace: str, writer_id: str):
        head_key(namespace)  # validates namespace
        if not writer_id:
            raise Refusal("writer_id required", code="NO_WRITER_ID")
        self._s, self._ns, self._w = store, namespace, writer_id
        self._epoch = None

    @property
    def authority_class(self) -> str:
        from ..storage.authority_class import authority_class_of
        return authority_class_of(self)

    # -- HEAD doc -------------------------------------------------------------
    def _read_head_doc(self):
        got = self._s.get(head_key(self._ns))
        if got is None:
            return None, None
        data, etag = got
        try:
            doc = json.loads(data.decode("ascii"))
        except Exception:
            raise IntegrityFailure("malformed HEAD doc for %s" % self._ns)
        # explicit checks, not `assert` (stripped under python -O): exact types, no bool, bounded values, 64-hex hash
        if not (type(doc) is dict and set(doc) == {"seq", "hash", "epoch"} and type(doc["seq"]) is int and doc["seq"] >= 0
                and type(doc["epoch"]) is int and doc["epoch"] >= 1 and type(doc["hash"]) is str and len(doc["hash"]) == 64
                and all(c in "0123456789abcdef" for c in doc["hash"])):
            raise IntegrityFailure("malformed HEAD doc for %s" % self._ns)
        return doc, etag

    def acquire_epoch(self) -> int:
        for _ in range(8):
            doc, etag = self._read_head_doc()
            if doc is None:
                new = {"seq": 0, "hash": GENESIS_HASH, "epoch": 1}
                if self._s.put_if_absent(head_key(self._ns), canonical_bytes(new)):
                    self._epoch = 1
                    return 1
                continue
            new = dict(doc, epoch=doc["epoch"] + 1)
            if self._s.put_if_match(head_key(self._ns), canonical_bytes(new), etag):
                self._epoch = new["epoch"]
                return self._epoch
        raise Refusal("epoch acquisition contended", code="EPOCH_CONTENTION")

    def head(self) -> Head:
        doc, _ = self._read_head_doc()
        return GENESIS_HEAD if doc is None else Head(doc["seq"], doc["hash"])

    @property
    def epoch(self):
        """The fencing epoch THIS writer holds (None before acquire_epoch). Read-only; the HEAD doc remains the authority."""
        return self._epoch

    def epoch_is_current(self) -> bool:
        doc, _ = self._read_head_doc()
        return doc is not None and self._epoch is not None and doc["epoch"] == self._epoch

    # -- write ----------------------------------------------------------------
    def append(self, expected_head: Head, kind: str, body: dict) -> JournalRecord:
        return self.append_status(expected_head, kind, body)[0]
    def append_atomic(self, expected_head: Head, kind: str, body: dict, proof_key: str, proof_data: bytes):
        """R121 (item 3, Manager decision): ONE transactional commit of (a) the journal-head compare (head etag, which carries the fencing epoch), (b) the append of the record and the new head, and (c) the authoritative time-proof state at `proof_key` (compared with the etag read now, replaced by `proof_data`). A store without `txn` cannot give this guarantee: the write is HELD before any effect (NO_TRANSACTION_HELD); a second check after publication is NOT a substitute. A lost acknowledgement is resolved by reading back: only our own head AND our own proof landing together is WON. Returns (record, 'WON'|'OBSERVED')."""
        if self._epoch is None: raise Refusal("acquire_epoch first", code="NO_EPOCH")
        if not callable(getattr(self._s, "txn", None)): raise Refusal("store", code="STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD")
        doc, etag = self._read_head_doc()
        if doc is None or doc["epoch"] != self._epoch: raise StaleFence("writer %s epoch %s" % (self._w, self._epoch))
        if Head(doc["seq"], doc["hash"]) != expected_head: raise HeadMismatch(expected_head, Head(doc["seq"], doc["hash"]))
        pcur = self._s.get(proof_key)
        if pcur is None: raise Refusal(proof_key, code="TIME_PROOF_STATE_ABSENT_HELD")      # marker deletion: nothing is written
        body_json = canonical_json(body); seq = doc["seq"] + 1; rh = record_hash(seq, doc["hash"], kind, body_json)
        rec = JournalRecord(seq, doc["hash"], kind, body_json, rh)
        blob = canonical_bytes({"seq": seq, "prev_hash": doc["hash"], "kind": kind, "body_json": body_json, "record_hash": rh, "epoch": self._epoch, "writer": self._w})
        new_head = canonical_bytes({"seq": seq, "hash": rh, "epoch": self._epoch}); jk = journal_key(self._ns, seq, rh)
        checks = [(head_key(self._ns), etag), (proof_key, pcur[1]), (jk, None)]; writes = [(jk, blob), (proof_key, bytes(proof_data)), (head_key(self._ns), new_head)]
        try: ok = self._s.txn(checks, writes)
        except UnknownCommit:
            h, _ = self._read_head_doc(); pr = self._s.get(proof_key)
            if h is not None and h["seq"] == seq and h["hash"] == rh and h["epoch"] == self._epoch and pr is not None and pr[0] == bytes(proof_data): return rec, "OBSERVED"
            raise
        if ok: return rec, "WON"
        cur, _ = self._read_head_doc()
        if cur is None or cur["epoch"] != self._epoch: raise StaleFence("fenced out during the atomic append")
        raise HeadMismatch(expected_head, Head(cur["seq"], cur["hash"]))
    def append_status(self, expected_head: Head, kind: str, body: dict):
        """R107 03: (record, 'WON'|'OBSERVED'), bound to THIS call (no thread-local, no shared mutable). OBSERVED = the identical content landed but this call's conditional write did not win (an observer or our own lost-acknowledgement attempt): authorship is NOT claimed."""
        if self._epoch is None:
            raise Refusal("acquire_epoch first", code="NO_EPOCH")
        doc, etag = self._read_head_doc()
        if doc is None or doc["epoch"] != self._epoch:
            raise StaleFence("writer %s epoch %s" % (self._w, self._epoch))
        if Head(doc["seq"], doc["hash"]) != expected_head:
            raise HeadMismatch(expected_head, Head(doc["seq"], doc["hash"]))
        body_json = canonical_json(body)
        seq = doc["seq"] + 1
        rh = record_hash(seq, doc["hash"], kind, body_json)
        rec = JournalRecord(seq, doc["hash"], kind, body_json, rh)
        blob = canonical_bytes({"seq": seq, "prev_hash": doc["hash"], "kind": kind, "body_json": body_json,
                                "record_hash": rh, "epoch": self._epoch, "writer": self._w})
        self._s.put_if_absent(journal_key(self._ns, seq, rh), blob)   # False = identical content already there
        new_head = canonical_bytes({"seq": seq, "hash": rh, "epoch": self._epoch})
        if self._s.put_if_match(head_key(self._ns), new_head, etag):
            return rec, "WON"
        cur, _ = self._read_head_doc()
        if cur is not None and cur["seq"] == seq and cur["hash"] == rh and cur["epoch"] == self._epoch:
            return rec, "OBSERVED"                # R107: IDENTICAL content landed but THIS call's conditional write did not win: an observer or an earlier lost-ack attempt of ours; authorship is INDETERMINATE (`last_append_won()` is False), never reported as this call's effect
        if cur is None or cur["epoch"] != self._epoch:
            raise StaleFence("fenced out during append")
        raise HeadMismatch(expected_head, Head(cur["seq"], cur["hash"]))

    # -- read -----------------------------------------------------------------
    def read_from(self, seq: int) -> List[JournalRecord]:
        doc, _ = self._read_head_doc()
        if doc is None:
            return []
        out, h, s, last_epoch = [], doc["hash"], doc["seq"], doc["epoch"]
        while s >= 1:
            got = self._s.get(journal_key(self._ns, s, h))
            if got is None:
                raise IntegrityFailure("HEAD references missing record %s/%s" % (self._ns, s))
            try:
                r = json.loads(got[0].decode("ascii"))
                if type(r) is not dict: raise TypeError("record is not an object")
                f = (r["seq"], r["prev_hash"], r["kind"], r["body_json"], r["record_hash"], r["epoch"])          # R82/R83: the shape the verification below reads
                if not (type(f[0]) is int and type(f[5]) is int and all(type(x) is str for x in f[1:5])): raise TypeError("record field types")          # R83: exact types (a bool or null epoch is malformed, not a raw TypeError later)
            except (ValueError, UnicodeDecodeError, KeyError, TypeError) as e:                            # a malformed PERSISTED record is an integrity failure with the cause kept; valid bytes and every other path are unchanged
                raise IntegrityFailure("malformed persisted record at %s/%s" % (self._ns, s)) from e
            if r["seq"] != s or r["record_hash"] != h or \
               record_hash(r["seq"], r["prev_hash"], r["kind"], r["body_json"]) != h:
                raise IntegrityFailure("record hash mismatch at %s/%s" % (self._ns, s))
            if r["epoch"] > last_epoch:
                raise IntegrityFailure("epoch regression at %s/%s" % (self._ns, s))
            last_epoch = r["epoch"]
            out.append(JournalRecord(r["seq"], r["prev_hash"], r["kind"], r["body_json"], r["record_hash"]))
            h, s = r["prev_hash"], s - 1
        if h != GENESIS_HASH:
            raise IntegrityFailure("chain does not reach genesis in %s" % self._ns)
        out.reverse()
        return [r for r in out if r.seq >= seq]
