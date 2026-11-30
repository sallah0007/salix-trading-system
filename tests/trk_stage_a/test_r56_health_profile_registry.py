"""R56 D17: generic Health PROFILE record admission/readback (envelope's own HEALTH_PROFILE_ID/VERSION; opaque body; NO threshold/critical-set/default). Real profile instances, thresholds and the authority are HELD source-owner items; the authority here is a TEST lookup. Clears no gate."""
import pytest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.health.profile_registry import HealthProfileRegistry as R, ID, VER
def rec(**kw): d = {ID: "P", VER: "1", "body": {"x": ["a", 1, True]}}; d.update(kw); return d
def code(f, *a):
    with pytest.raises(Refusal) as e: f(*a)
    return e.value.code
def mk(auth_rec=None, store=None):
    st = store or InMemoryObjectStore(); return R(st, lambda i, v: auth_rec if auth_rec is not None else rec(), "TEST-AUTH"), st
def test_admission_is_exact_persisted_read_back_and_never_default_or_overwritten():
    r, st = mk(); d = r.admit(rec()); assert d.status == "ADMITTED_AGAINST_SUPPLIED_AUTHORITY" and d.qualified is False and len(d.record_hash) == 64
    assert r.resolve("P", "1", d.record_hash)[0] == rec() and r.admit(rec()).record_hash == d.record_hash                                   # idempotent re-admit
    assert code(r.resolve, "P", "2") == "HEALTH_PROFILE_PIN_REQUIRED_HELD" and code(r.resolve, "P", "2", "0" * 64) == "HEALTH_PROFILE_NOT_ADMITTED_HELD" and code(r.resolve, "P", "1", "0" * 64) == "HEALTH_PROFILE_HASH_MISMATCH"
    assert code(r.resolve_for_envelope, {ID: "Q", VER: "1"}) == "HEALTH_PROFILE_PIN_REQUIRED_HELD" and code(r.resolve_for_envelope, {}) == "HEALTH_PROFILE_KEY_MALFORMED"
    r2 = R(st, lambda i, v: rec(body={"y": 2}), "TEST-AUTH"); assert r2.admit(rec(body={"y": 2})).reason == "DIFFERENT_RECORD_ALREADY_UNDER_THIS_ID_VERSION"        # no overwrite
def test_unadmitted_mismatched_malformed_or_type_conflated_records_admit_nothing():
    for auth, presented, why in ((rec(body={"z": 0}), rec(), "RECORD_DIFFERS_FROM_AUTHORITY"), (rec(body={"x": ["a", 1, False]}), rec(), "RECORD_DIFFERS_FROM_AUTHORITY"), (rec(body={"x": ["a", True, True]}), rec(), "RECORD_DIFFERS_FROM_AUTHORITY"),
                                 (rec(), rec(body={"x": 1.5}), "HEALTH_PROFILE_RECORD_NOT_CANONICAL_JSON"), (rec(), {VER: "1"}, "HEALTH_PROFILE_RECORD_SHAPE"), (rec(), rec(**{ID: " "}), "HEALTH_PROFILE_RECORD_SHAPE")):
        r, st = mk(auth); d = r.admit(presented); assert d.status == "UNSATISFIED" and (why is None or d.reason == why), (why, d)
        assert code(r.resolve, "P", "1") == "HEALTH_PROFILE_PIN_REQUIRED_HELD" and code(r.resolve, "P", "1", "a" * 64) == "HEALTH_PROFILE_NOT_ADMITTED_HELD"
    assert R(InMemoryObjectStore(), lambda i, v: None, "T").admit(rec()).reason == "NO_AUTHORITY_RECORD"
    r = R(InMemoryObjectStore(), lambda i, v: (_ for _ in ()).throw(RuntimeError()), "T"); assert r.admit(rec()).reason == "AUTHORITY_LOOKUP_RAISED"
    assert code(R, None, lambda i, v: None, "x") == "HEALTH_PROFILE_REGISTRY_PORT_MISSING" and code(R, InMemoryObjectStore(), None, "x") == "HEALTH_PROFILE_REGISTRY_PORT_MISSING"
def test_a_corrupted_stored_record_is_refused_on_readback():
    r, st = mk(); d = r.admit(rec()); k = [k for k in st._d if k.startswith("health-profile/")][0]; raw, et = st.get(k); assert st.put_if_match(k, raw.replace(b'"P"', b'"Q"'), et)
    assert code(r.resolve, "P", "1") == "HEALTH_PROFILE_HASH_MISMATCH" and code(r.resolve, "P", "1", d.record_hash) == "HEALTH_PROFILE_HASH_MISMATCH"       # the pin catches it first
    from stage_a.health import profile_registry as PR; forged = raw.replace(b'"P"', b'"Q"'); assert PR.domain_hash(PR.DOMAIN, forged) != d.record_hash
    assert code(r.resolve, "P", "1", PR.domain_hash(PR.DOMAIN, forged)) == "HEALTH_PROFILE_HASH_MISMATCH"                                                            # a pin that differs from this instance's own admitted hash is refused
    r3 = R(st, lambda i, v: rec(), "T"); assert code(r3.resolve, "P", "1", PR.domain_hash(PR.DOMAIN, forged)) == "HEALTH_PROFILE_STORED_RECORD_CORRUPT"                 # fresh instance + a pin to the corrupt bytes: stored identity disagrees with the key

class Fwd:
    """Forwarding public store port whose get() can be switched to another genuine store (Root's get-port-only control)."""
    def __init__(self, a, b): self.a, self.b, self.use_b = a, b, False
    def get(self, k): return (self.b if self.use_b else self.a).get(k)
    def put_if_absent(self, k, d): return self.a.put_if_absent(k, d)
    def put_if_match(self, k, d, e): return self.a.put_if_match(k, d, e)
def test_body_drift_under_the_same_id_version_is_pinned_and_a_genuine_foreign_record_cannot_substitute():
    ra, sta = mk(); d = ra.admit(rec()); k = [k for k in sta._d if k.startswith("health-profile/")][0]; raw, et = sta.get(k)
    import json; from stage_a.storage.byte_primitives import canonical_bytes
    dec = json.loads(raw); drift = json.loads(raw); drift["body"]["x"][1] = 2
    assert drift[ID] == dec[ID] and drift[VER] == dec[VER] and drift["body"] != dec["body"] and drift["body"]["x"][0] == dec["body"]["x"][0]       # ONLY decoded body["x"][1] changes; id/version unchanged, asserted BEFORE the CAS
    assert sta.put_if_match(k, canonical_bytes(drift), et)                                                                                  # re-canonicalised with the candidate writer
    assert code(ra.resolve_for_envelope, {ID: "P", VER: "1"}) == "HEALTH_PROFILE_HASH_MISMATCH"                                           # the admitting instance's own pin
    fresh = R(sta, lambda i, v: rec(), "T"); assert code(fresh.resolve_for_envelope, {ID: "P", VER: "1"}) == "HEALTH_PROFILE_PIN_REQUIRED_HELD"      # fresh instance without a pin is HELD, not trusted
    assert code(fresh.resolve, "P", "1", d.record_hash) == "HEALTH_PROFILE_HASH_MISMATCH" and fresh.admit(rec()).reason == "DIFFERENT_RECORD_ALREADY_UNDER_THIS_ID_VERSION"
    st2 = sta.get(k); assert sta.put_if_match(k, raw, st2[1])                                                                              # restoration of the exact original bytes
    assert ra.resolve_for_envelope({ID: "P", VER: "1"})[1] == d.record_hash and fresh.resolve("P", "1", d.record_hash)[1] == d.record_hash
    assert R(sta, lambda i, v: rec(), "T").admit(rec()).record_hash == d.record_hash                                                       # a fresh instance re-pins by exact authority comparison
    rb, stb = mk(auth_rec=rec(body={"x": ["a", 2, True]})); db = rb.admit(rec(body={"x": ["a", 2, True]})); assert db.record_hash != d.record_hash
    sta2 = __import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore(); fw = Fwd(sta2, stb); rA = R(fw, lambda i, v: rec(), "T"); dA = rA.admit(rec()); assert dA.record_hash == d.record_hash
    fw.use_b = True                                                                                                                        # ONLY get() now returns the genuine foreign record B for P/1; all of A's stored bytes/etags are unchanged
    assert code(rA.resolve_for_envelope, {ID: "P", VER: "1"}) == "HEALTH_PROFILE_HASH_MISMATCH" and code(R(fw, lambda i, v: rec(), "T").resolve, "P", "1", dA.record_hash) == "HEALTH_PROFILE_HASH_MISMATCH"
    assert R(fw, lambda i, v: rec(), "T").resolve("P", "1", db.record_hash)[1] == db.record_hash                                           # B is only readable by a caller that PINS B (its own genuine admission), never as A
    fw.use_b = False; assert rA.resolve_for_envelope({ID: "P", VER: "1"})[1] == dA.record_hash                                             # restoration
