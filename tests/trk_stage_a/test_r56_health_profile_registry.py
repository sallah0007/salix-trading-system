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
    assert code(r.resolve, "P", "2") == "HEALTH_PROFILE_NOT_ADMITTED_HELD" and code(r.resolve, "P", "1", "0" * 64) == "HEALTH_PROFILE_HASH_MISMATCH"
    assert code(r.resolve_for_envelope, {ID: "Q", VER: "1"}) == "HEALTH_PROFILE_NOT_ADMITTED_HELD" and code(r.resolve_for_envelope, {}) == "HEALTH_PROFILE_KEY_MALFORMED"
    r2 = R(st, lambda i, v: rec(body={"y": 2}), "TEST-AUTH"); assert r2.admit(rec(body={"y": 2})).reason == "DIFFERENT_RECORD_ALREADY_UNDER_THIS_ID_VERSION"        # no overwrite
def test_unadmitted_mismatched_malformed_or_type_conflated_records_admit_nothing():
    for auth, presented, why in ((rec(body={"z": 0}), rec(), "RECORD_DIFFERS_FROM_AUTHORITY"), (rec(body={"x": ["a", 1, False]}), rec(), "RECORD_DIFFERS_FROM_AUTHORITY"), (rec(body={"x": ["a", True, True]}), rec(), "RECORD_DIFFERS_FROM_AUTHORITY"),
                                 (rec(), rec(body={"x": 1.5}), "HEALTH_PROFILE_RECORD_NOT_CANONICAL_JSON"), (rec(), {VER: "1"}, "HEALTH_PROFILE_RECORD_SHAPE"), (rec(), rec(**{ID: " "}), "HEALTH_PROFILE_RECORD_SHAPE")):
        r, st = mk(auth); d = r.admit(presented); assert d.status == "UNSATISFIED" and (why is None or d.reason == why), (why, d)
        assert code(r.resolve, "P", "1") == "HEALTH_PROFILE_NOT_ADMITTED_HELD"
    assert R(InMemoryObjectStore(), lambda i, v: None, "T").admit(rec()).reason == "NO_AUTHORITY_RECORD"
    r = R(InMemoryObjectStore(), lambda i, v: (_ for _ in ()).throw(RuntimeError()), "T"); assert r.admit(rec()).reason == "AUTHORITY_LOOKUP_RAISED"
    assert code(R, None, lambda i, v: None, "x") == "HEALTH_PROFILE_REGISTRY_PORT_MISSING" and code(R, InMemoryObjectStore(), None, "x") == "HEALTH_PROFILE_REGISTRY_PORT_MISSING"
def test_a_corrupted_stored_record_is_refused_on_readback():
    r, st = mk(); r.admit(rec()); k = [k for k in st._d if k.startswith("health-profile/")][0]; raw, et = st.get(k); assert st.put_if_match(k, raw.replace(b'"P"', b'"Q"'), et)
    assert code(r.resolve, "P", "1") == "HEALTH_PROFILE_STORED_RECORD_CORRUPT"
