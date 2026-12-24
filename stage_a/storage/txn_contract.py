"""R122 (S1; SIM; CODER_AUTHORED; `qualified` False; no provider or durability qualification). The versioned multi-key conditional-write contract `SIM_TXN_V1` shared by every transactional SIM adapter (the in-memory unit aid, the SQLite `DurableObjectStore`, and the physical-prefix `SimulationStore`).
`checks` = [(key, etag | None)]: None = the key must be ABSENT, an int = it must hold exactly that etag. `writes` = [(key, bytes)]: create or replace. True = every write landed together; False = a check failed and NOTHING was written. An UnknownCommit means the outcome is unknown (never a blind retry: read the chain back).
`prepare` validates and FREEZES both lists BEFORE any store is touched: exact types (no bool etag, no None / str / int write value), unique keys inside each list, every write value copied to immutable bytes, so a malformed second write can never leave the first one applied and a caller cannot mutate a prepared write after validation."""
from ..errors import Refusal
TXN_ADAPTER_VERSION = "SIM_TXN_V1"
def prepare(checks, writes):
    try: checks, writes = tuple(checks), tuple(writes)
    except TypeError: raise Refusal("txn", code="TXN_ARGUMENTS_NOT_SEQUENCES_HELD")
    if not writes: raise Refusal("txn", code="TXN_NO_WRITES_HELD")
    seen = set(); out_c = []
    for c in checks:
        if type(c) is not tuple or len(c) != 2: raise Refusal("check", code="TXN_CHECK_MALFORMED_HELD")
        k, e = c
        if type(k) is not str or not k or (e is not None and (type(e) is not int or e < 1)): raise Refusal("check", code="TXN_CHECK_MALFORMED_HELD")
        if k in seen: raise Refusal(k, code="TXN_DUPLICATE_CHECK_KEY_HELD")
        seen.add(k); out_c.append((k, e))
    seen = set(); out_w = []
    for w in writes:
        if type(w) is not tuple or len(w) != 2: raise Refusal("write", code="TXN_WRITE_MALFORMED_HELD")
        k, d = w
        if type(k) is not str or not k or type(d) not in (bytes, bytearray): raise Refusal(repr(k), code="TXN_WRITE_VALUE_NOT_BYTES_HELD")
        if k in seen: raise Refusal(k, code="TXN_DUPLICATE_WRITE_KEY_HELD")
        seen.add(k); out_w.append((k, bytes(d)))
    return tuple(out_c), tuple(out_w)

class TxnProof:
    """R122: the authoritative time-proof generation that rides in the SAME commit as a journal append. `key`/`prior`: the state key and the EXACT bytes of the generation the attempt was derived from (re-read and compared at entry, then its etag is compared inside the transaction, so a stale or replaced generation can never win). `build(ctx)` -> the NEW generation bytes, computed only once the record hash, journal key, epoch and expected head exist (ctx), so the new state names the exact authorised commit. `expect` = {key: exact bytes} that must still hold (the creation marker / source identity; its etag is compared inside the commit). `creates` = [(key, bytes)] written together and required ABSENT (the per-value continuity witness)."""
    def __init__(self, key, prior, build, expect=None, creates=()):
        if type(key) is not str or not key or type(prior) is not bytes: raise Refusal("proof", code="TXN_PROOF_MALFORMED_HELD")
        if not (type(build) is bytes or callable(build)): raise Refusal("proof", code="TXN_PROOF_MALFORMED_HELD")
        ex = {} if expect is None else dict(expect)
        for k, v in ex.items():
            if type(k) is not str or not k or type(v) is not bytes: raise Refusal("proof", code="TXN_PROOF_MALFORMED_HELD")
        cr = []
        for c in tuple(creates):
            if type(c) is not tuple or len(c) != 2 or type(c[0]) is not str or not c[0] or type(c[1]) is not bytes: raise Refusal("proof", code="TXN_PROOF_MALFORMED_HELD")
            cr.append(c)
        keys = [key] + list(ex) + [k for k, _ in cr]
        if len(set(keys)) != len(keys): raise Refusal("proof", code="TXN_PROOF_KEYS_NOT_DISTINCT_HELD")
        self.key, self.prior, self._build, self.expect, self.creates = key, prior, build, ex, tuple(cr)
    def new_generation(self, ctx):
        b = self._build(ctx) if callable(self._build) else self._build
        if type(b) is not bytes or b == self.prior: raise Refusal(self.key, code="TXN_PROOF_NEW_GENERATION_NOT_DISTINCT_BYTES_HELD")
        return b
    def all_keys(self): return [self.key] + list(self.expect) + [k for k, _ in self.creates]
