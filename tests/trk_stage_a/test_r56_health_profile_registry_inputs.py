"""R56 D17 direct tests for the Health profile registry (Root225: the #372/#374 bodies exercised expectation, not the registry). Allowed values, malformed inputs, key aliasing by a str subclass, pin shape, restoration.
Pre-fix observation: a record whose HEALTH_PROFILE_ID was a str subclass overriding encode() was admitted under the store key of ANOTHER id when the supplied authority returned that same object (aliasing)."""
import pytest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.health.profile_registry import HealthProfileRegistry as R, ID, VER

class Alias(str):
    def encode(s, *a, **k): return b"OTHER"
class Forged(str):
    def __eq__(s, o): return True
    def __ne__(s, o): return False
    __hash__ = str.__hash__

def rec(**kw): d = {ID: "P", VER: "1", "body": {"x": ["a", 1, True, None, {"k": "v"}]}}; d.update(kw); return d
def mk(auth=None, store=None):
    st = store or InMemoryObjectStore(); return R(st, auth if auth is not None else (lambda i, v: rec(**{ID: i, VER: v})), "TEST-AUTH"), st
def code(f, *a):
    with pytest.raises(Refusal) as e: f(*a)
    return e.value.code

@pytest.mark.parametrize("r", [rec(), rec(**{ID: "profile/α", VER: "v1.2"}), rec(body={}), rec(body={"n": None, "t": True, "l": []}), rec(body={"deep": {"a": {"b": [1, 2, {"c": "d"}]}}}), rec(extra="field")])
def test_allowed_records_admit_resolve_and_are_idempotent(r):
    reg, st = mk(lambda i, v: r); d = reg.admit(r)
    assert d.status == "ADMITTED_AGAINST_SUPPLIED_AUTHORITY" and d.qualified is False and len(d.record_hash) == 64
    assert reg.resolve(r[ID], r[VER], d.record_hash) == (r, d.record_hash) and reg.admit(r).record_hash == d.record_hash and reg.resolve(r[ID], r[VER])[1] == d.record_hash

@pytest.mark.parametrize("r,why", [("not a dict", "HEALTH_PROFILE_RECORD_SHAPE"), (None, "HEALTH_PROFILE_RECORD_SHAPE"), ([rec()], "HEALTH_PROFILE_RECORD_SHAPE"), ({VER: "1"}, "HEALTH_PROFILE_RECORD_SHAPE"), ({ID: "P"}, "HEALTH_PROFILE_RECORD_SHAPE"),
                                   (rec(**{ID: ""}), "HEALTH_PROFILE_RECORD_SHAPE"), (rec(**{ID: "  "}), "HEALTH_PROFILE_RECORD_SHAPE"), (rec(**{VER: " "}), "HEALTH_PROFILE_RECORD_SHAPE"),
                                   (rec(**{ID: 1}), "HEALTH_PROFILE_RECORD_SHAPE"), (rec(**{ID: ["P"]}), "HEALTH_PROFILE_RECORD_SHAPE"), (rec(**{VER: b"1"}), "HEALTH_PROFILE_RECORD_SHAPE"),
                                   (rec(**{ID: Alias("P")}), "HEALTH_PROFILE_RECORD_SHAPE"), (rec(**{VER: Forged("1")}), "HEALTH_PROFILE_RECORD_SHAPE"),
                                   (rec(body={"x": 1.5}), "HEALTH_PROFILE_RECORD_NOT_CANONICAL_JSON"), (rec(body={1: "x"}), "HEALTH_PROFILE_RECORD_NOT_CANONICAL_JSON"), (rec(body={"x": {1, 2}}), "HEALTH_PROFILE_RECORD_NOT_CANONICAL_JSON")])
def test_malformed_records_admit_nothing_and_store_nothing(r, why):
    reg, st = mk(lambda i, v: rec()); d = reg.admit(r)
    assert d.status == "UNSATISFIED" and d.reason == why and d.qualified is False and st.list_prefix("health-profile/") == []

def test_a_str_subclass_id_cannot_choose_the_store_key_it_is_admitted_under():
    r = rec(**{ID: Alias("P")}); reg, st = mk(lambda i, v: r)                                  # the authority returns the SAME object: only the registry's own exact-type check stops it
    d = reg.admit(r); assert d.status == "UNSATISFIED" and st.list_prefix("health-profile/") == []

def test_authority_failures_are_unsatisfied_never_admitted():
    def boom(i, v): raise RuntimeError("x")
    for auth, why in ((boom, "AUTHORITY_LOOKUP_RAISED"), (lambda i, v: None, "NO_AUTHORITY_RECORD"), (lambda i, v: "junk", "AUTHORITY_RECORD_MALFORMED"), (lambda i, v: {ID: "P"}, "AUTHORITY_RECORD_MALFORMED"),
                      (lambda i, v: rec(body={"z": 0}), "RECORD_DIFFERS_FROM_AUTHORITY"), (lambda i, v: rec(body={"x": ["a", 1, 1, None, {"k": "v"}]}), "RECORD_DIFFERS_FROM_AUTHORITY")):
        reg, st = mk(auth); d = reg.admit(rec()); assert (d.status, d.reason) == ("UNSATISFIED", why) and st.list_prefix("health-profile/") == []

@pytest.mark.parametrize("pin", ["", "0" * 63, "0" * 65, 1, b"0" * 64, ["0" * 64], Forged("0" * 64)])
def test_malformed_pin_is_refused(pin):
    reg, _ = mk(); reg.admit(rec()); assert code(reg.resolve, "P", "1", pin) == "HEALTH_PROFILE_PIN_MALFORMED"

@pytest.mark.parametrize("pid,ver", [("", "1"), ("P", ""), (1, "1"), ("P", None), (Alias("P"), "1"), ("P", Forged("1")), (["P"], "1")])
def test_malformed_resolve_key_is_refused(pid, ver):
    reg, _ = mk(); reg.admit(rec()); assert code(reg.resolve, pid, ver) == "HEALTH_PROFILE_KEY_MALFORMED"

def test_ports_must_be_exact():
    for args in ((None, lambda i, v: None, "A"), (InMemoryObjectStore(), None, "A"), (InMemoryObjectStore(), "notcallable", "A"), (InMemoryObjectStore(), lambda i, v: None, ""), (InMemoryObjectStore(), lambda i, v: None, "  "),
                 (InMemoryObjectStore(), lambda i, v: None, Forged("A")), (InMemoryObjectStore(), lambda i, v: None, 5)):
        assert code(R, *args) == "HEALTH_PROFILE_REGISTRY_PORT_MISSING"

def test_restoration_after_refusals_still_admits_the_good_record():
    reg, st = mk(); assert reg.admit({ID: ""}).status == "UNSATISFIED"; d = reg.admit(rec()); assert d.status == "ADMITTED_AGAINST_SUPPLIED_AUTHORITY"
    assert len(st.list_prefix("health-profile/")) == 1
