"""R99 item 13 (SIM ONLY; CODER_AUTHORED; NOT production; every value SYNTHETIC; no durability or exactly-once claim).
WHY. R98's composite `_check` only COUNTED journal keys: a forged head (`seq+1`, hash `'1'*64`) with a junk journal key at the forged tail read COMPLETE_VERIFIED warm and cold (R99 reproduction). This module VERIFIES a journal namespace of an image set from the bytes alone, with the SAME rules the real `ObjectStoreJournal.read_from` applies (so it is not a second, weaker definition): the head document is exact (type, bounds, 64-hex hash), the chain is walked head -> genesis, every record is an exact-typed object whose `seq` equals its position, whose key hash equals its `record_hash`, whose `record_hash` is RECOMPUTED with the canonical `record_hash(seq, prev_hash, kind, body_json)`, whose `prev_hash` is the next record's hash, with non-increasing epochs towards genesis and a chain that reaches `GENESIS_HASH`. In addition it names what the real reader cannot see: a journal key at a sequence ABOVE the head, a second record at one sequence (a BRANCH), a duplicate hash, and a journal namespace with no head (FOREIGN history).
`successor(old, new)` is the SEMANTIC transition rule: the new chain must contain the old one verbatim as a prefix (same `(seq, hash)` for every old record) and its head epoch must not be lower; each added record must be a valid link and its epoch must not be lower than its predecessor's. Nothing here decides whether an appended record's KIND is legitimate for the world (the composite checks the exact count of legitimate cold-reopen records separately)."""
import json
from tracker_component.journal_port import GENESIS_HASH, record_hash
from tracker_component.canonical import canonical_json
from ..storage.byte_primitives import canonical_bytes
HEAD, JOURNAL = "SIMULATION/head/", "SIMULATION/journal/"
def _hex64(h): return type(h) is str and len(h) == 64 and all(c in "0123456789abcdef" for c in h)
def namespaces(image):
    """-> (head namespaces, journal namespaces) named in the image"""
    heads = {k[len(HEAD):] for k in image if k.startswith(HEAD)}
    js = set()
    for k in image:
        if k.startswith(JOURNAL):
            parts = k[len(JOURNAL):].rsplit("/", 2)
            if len(parts) == 3: js.add(parts[0])
            else: js.add(k[len(JOURNAL):])
    return heads, js
def verify(image, ns):
    """-> (chain, problems). chain = [(seq, hash, epoch)] genesis -> head (the verified prefix is returned even on a problem, for diagnosis); NEVER raises."""
    P = []; chain = []
    try:
        hb = image.get(HEAD + ns)
        if hb is None: return [], ["head_absent:" + ns]
        try: doc = json.loads(hb.decode("ascii"))
        except Exception: return [], ["head_malformed:" + ns]
        if not (type(doc) is dict and set(doc) == {"seq", "hash", "epoch"} and type(doc["seq"]) is int and doc["seq"] >= 0 and type(doc["epoch"]) is int and doc["epoch"] >= 1 and _hex64(doc["hash"])): return [], ["head_malformed:" + ns]
        if hb != canonical_bytes(doc): P.append("head_bytes_not_canonical:" + ns)      # R100 item 15: the CANONICAL byte form the writer produces (a re-spaced, re-ordered or padded head with the same values is changed evidence)
        pre = JOURNAL + ns + "/"; seqs = {}
        for k in image:
            if k.startswith(pre):
                tail = k[len(pre):].split("/")
                if len(tail) != 2 or not tail[0].isdigit() or len(tail[0]) != 20 or not _hex64(tail[1]): P.append("journal_key_malformed:" + ns + ":" + k[-30:]); continue
                seqs.setdefault(int(tail[0]), []).append(tail[1])
        for s, hs in sorted(seqs.items()):
            if s > doc["seq"]: P.append("journal_beyond_head:%s:%d" % (ns, s))
            if len(hs) != 1: P.append("journal_branch:%s:%d" % (ns, s))
        h, s, last_epoch, rev = doc["hash"], doc["seq"], doc["epoch"], []
        if doc["seq"] == 0 and doc["hash"] != GENESIS_HASH: P.append("head_genesis_hash_wrong:" + ns)
        while s >= 1:
            got = image.get(pre + "%020d/%s" % (s, h))
            if got is None: P.append("record_missing:%s:%d" % (ns, s)); break
            try:
                r = json.loads(got.decode("ascii")); assert type(r) is dict
                f = (r["seq"], r["prev_hash"], r["kind"], r["body_json"], r["record_hash"], r["epoch"])
                assert type(f[0]) is int and type(f[5]) is int and all(type(x) is str for x in f[1:5])
            except Exception: P.append("record_malformed:%s:%d" % (ns, s)); break
            if set(r) != {"seq", "prev_hash", "kind", "body_json", "record_hash", "epoch", "writer"} or type(r["writer"]) is not str or got != canonical_bytes(r): P.append("record_bytes_not_canonical:%s:%d" % (ns, s)); break      # R100 item 15: exact field set and the writer's canonical bytes
            try: bj_ok = canonical_json(json.loads(r["body_json"])) == r["body_json"]
            except Exception: bj_ok = False
            if not bj_ok: P.append("body_json_not_canonical:%s:%d" % (ns, s)); break
            if r["seq"] != s or r["record_hash"] != h or not _hex64(r["prev_hash"]) or record_hash(r["seq"], r["prev_hash"], r["kind"], r["body_json"]) != h: P.append("record_hash_mismatch:%s:%d" % (ns, s)); break
            if r["epoch"] > last_epoch or r["epoch"] < 1: P.append("epoch_regression:%s:%d" % (ns, s)); break
            last_epoch = r["epoch"]; rev.append((s, h, r["epoch"])); h, s = r["prev_hash"], s - 1
        else:
            if h != GENESIS_HASH: P.append("chain_does_not_reach_genesis:" + ns)
        chain = list(reversed(rev))
        if s == 0 and len(chain) != doc["seq"]: P.append("chain_length_differs_from_head:" + ns)
        chain = [(a, b, c) for a, b, c in chain]; chain_head_epoch = doc["epoch"]
    except Exception as e: P.append("verify_raised:%s:%s" % (ns, type(e).__name__)); return chain, P
    return chain, sorted(set(P)) if P else []
def head_epoch(image, ns):
    try: return json.loads(image[HEAD + ns].decode("ascii"))["epoch"]
    except Exception: return None
def verify_image(image):
    """-> ({ns: chain}, problems): every head namespace verified; a journal namespace with no head is FOREIGN history. Pure."""
    heads, js = namespaces(image); out = {}; P = []
    for ns in sorted(heads): out[ns], p = verify(image, ns); P += p
    for ns in sorted(js - heads): P.append("foreign_journal_without_head:" + ns)
    return out, sorted(set(P))
def successor(old_chain, old_epoch, new_chain, new_epoch):
    """-> problems of the transition old -> new (empty = a legitimate successor): the old chain is a verbatim prefix, the head epoch did not fall, added records have non-decreasing epochs"""
    P = []
    if old_epoch is None or new_epoch is None or new_epoch < old_epoch: P.append("head_epoch_rolled_back")
    if len(new_chain) < len(old_chain): P.append("chain_shorter_than_recorded"); return P
    if [(s, h) for s, h, _ in new_chain[:len(old_chain)]] != [(s, h) for s, h, _ in old_chain]: P.append("recorded_history_not_a_prefix")
    prev = old_chain[-1][2] if old_chain else 0
    for s, h, e in new_chain[len(old_chain):]:
        if e < prev: P.append("added_record_epoch_regression:%d" % s)
        prev = e
    return P
