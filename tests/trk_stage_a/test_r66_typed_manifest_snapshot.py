"""R66 (TR-04): `TypedManifestStore.put` reads the caller's manifest ONCE. Reproducers: a tuple subclass yielding different items on later iterations wrote both keys before TYPED_MANIFEST_BYTES_HASH_MISMATCH (and a valid retry then hit KEY_CONFLICT); a put_if_absent callback mutating the caller's plain dependency list corrupted the sidecar. Code tables are the PROVISIONAL test tables; the mapping is a TEST INSTANCE."""
import dataclasses, json
import pytest
from stage_a.errors import Refusal, UnknownCommit
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.schema import objects as O
from stage_a.schema.encoding import Ref
from stage_a.tracker import typed_manifest_store as TM
from tests.trk_stage_a import test_schema_annex as SA
from tests.trk_stage_a.test_schema_annex import R
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    assert False, "no refusal was raised"          # R66: an AssertionError (not pytest's DID NOT RAISE `Failed`), so a missing protection is an exact assertion failure
def store(): return TM.TypedManifestStore(InMemoryObjectStore(), SA.T)
class Drift(tuple):
    """yields the original on the FIRST iteration and a different value afterwards (the reported reproducer)."""
    n = 0
    def __iter__(self):
        Drift.n += 1
        return iter(tuple.__iter__(self)) if Drift.n == 1 else iter((("new", R("x")),))
class SubStr(str): pass
class SubBytes(bytes): pass
class SubRef(Ref): pass
def keys(s): return sorted(s._st.list_prefix("typed-manifest"))
def reset(): Drift.n = 0

def test_reproducer_tuple_subclass_second_read_writes_nothing_and_a_valid_retry_lands():
    s = store(); reset(); m = SA.manifest(input_dependencies=Drift(SA.manifest().input_dependencies))
    assert code(s.put, m) == "TYPED_MANIFEST_INPUT_NOT_PLAIN"; assert keys(s) == []                                      # nothing written
    good = SA.manifest(); r = s.put(good); assert r.manifest_hash == O.manifest_hash(SA.T, good).hex(); assert s.load(r.manifest_hash) == good      # the valid retry is not a KEY_CONFLICT
def test_nonplain_aliases_are_refused_before_any_write_at_every_level():
    base = SA.manifest(); r0 = R("a")
    cases = {"list_sub": dict(input_dependencies=type("L", (list,), {})([("a", r0)])), "tuple_sub_outer": dict(transition_program_refs=type("T", (tuple,), {})((("t", r0),))),
             "inner_list": dict(input_dependencies=(["a", r0],)), "name_sub": dict(input_dependencies=((SubStr("a"), r0),)), "ref_sub": dict(initialization_rule_set_ref=SubRef("REF", b"i")),
             "ref_id_sub": dict(step_class_set_ref=Ref("REF", SubBytes(b"s"))), "refType_sub": dict(step_classifier_ref=Ref(SubStr("REF"), b"c")), "feature_id_sub": dict(feature_id=SubBytes(base.feature_id)),
             "str_sub": dict(feature_version=SubStr("f1")), "ref_hash_sub": dict(refit_rule_ref=Ref("REF", b"r", b"", SubBytes(b"\x00" * 32)), refit_mode="SCHEDULED_REFIT"),
             "cap_sub": dict(program_capability_declarations=type("T", (tuple,), {})(base.program_capability_declarations)),
             "opcode_bool": dict(program_capability_declarations=(O.ProgramCapability(Ref("PROGRAM", b"p1"), "TRANSITION", (True,), R("rc")),)), "opcode_list_sub": dict(program_capability_declarations=(O.ProgramCapability(Ref("PROGRAM", b"p1"), "TRANSITION", type("L", (list,), {})([1]), R("rc")),)),
             "cap_class_sub": dict(program_capability_declarations=(O.ProgramCapability(Ref("PROGRAM", b"p1"), SubStr("TRANSITION"), (1,), R("rc")),))}
    for tag, kw in cases.items():
        with pytest.MonkeyPatch.context():
            s = store(); m = SA.manifest(**kw); assert code(s.put, m) == "TYPED_MANIFEST_INPUT_NOT_PLAIN", tag; assert keys(s) == [], tag
    s = store(); assert code(s.put, "not a manifest") == "TYPED_MANIFEST_INPUT_NOT_PLAIN"; assert code(s.put, type("M", (O.QuantManifest,), {})(**dataclasses.asdict(SA.manifest()))) == "TYPED_MANIFEST_INPUT_NOT_PLAIN"
def test_plain_list_inputs_are_accepted_and_equivalent_to_tuples():
    s = store(); a = SA.manifest(); b = SA.manifest(input_dependencies=list(a.input_dependencies), transition_program_refs=list(a.transition_program_refs))
    assert s.put(b).manifest_hash == s.put(a).manifest_hash == O.manifest_hash(SA.T, a).hex()                         # keyed ordering and content preserved
def test_reproducer_callback_mutating_the_callers_plain_list_cannot_corrupt_the_sidecar():
    s = store(); deps = [("in_b", R("b")), ("in_a", R("a"))]; m = SA.manifest(input_dependencies=deps); real = s._st.put_if_absent; calls = []
    def mut(k, data):
        calls.append(k); deps.append(("late", R("z")))                                                                  # the caller mutates ITS list during the first write
        return real(k, data)
    s._st.put_if_absent = mut; r = s.put(m); s._st.put_if_absent = real
    assert len(calls) >= 2 and r.manifest_hash == O.manifest_hash(SA.T, SA.manifest()).hex()                           # the stored identity is the manifest as it was when passed
    assert s.load(r.manifest_hash) == SA.manifest()                                                                  # the sidecar describes the SAME manifest as the bytes
def test_keyed_ordering_is_preserved_by_the_snapshot():
    s = store(); a = SA.manifest(); b = SA.manifest(input_dependencies=tuple(reversed(a.input_dependencies)), program_capability_declarations=tuple(reversed(a.program_capability_declarations)))
    assert s.put(a).manifest_hash == s.put(b).manifest_hash; assert TM.snapshot_manifest(a).input_dependencies == a.input_dependencies
def test_mismatching_hash_or_independent_hash_or_sidecar_blocks_every_write(monkeypatch):
    s = store(); monkeypatch.setattr(TM.O, "manifest_hash", lambda t, m: b"\x01" * 32); assert code(s.put, SA.manifest()) == "TYPED_MANIFEST_BYTES_HASH_MISMATCH"; assert keys(s) == []; monkeypatch.undo()
    monkeypatch.setattr(TM, "_to_json", lambda m: b'{"x":1}'); assert code(s.put, SA.manifest()) == "TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES"; assert keys(s) == []
def test_conflicting_old_bytes_and_corrupt_sidecar_are_never_overwritten():
    s = store(); m = SA.manifest(); h = O.manifest_hash(SA.T, m).hex(); s._st.put_if_absent(TM.key(h), b"OTHER"); assert code(s.put, m) == "TYPED_MANIFEST_KEY_CONFLICT"; assert s._st.get(TM.key(h))[0] == b"OTHER"
    s = store(); r = s.put(m); side = s._st.get(TM.sidecar_key(r.manifest_hash)); st = s._st; raw, et = st._d[TM.sidecar_key(r.manifest_hash)]; st._d[TM.sidecar_key(r.manifest_hash)] = (raw.replace(b'"f1"', b'"f9"', 1), et)
    assert code(s.put, m) == "TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES"; assert b'"f9"' in st._d[TM.sidecar_key(r.manifest_hash)][0]
def test_wrong_key_and_nonexact_readback_are_refused():
    s = store(); m = SA.manifest(); h = O.manifest_hash(SA.T, m).hex(); real = s._st.get
    s._st.get = lambda k: (SubBytes(real(k)[0]), real(k)[1]) if real(k) is not None else None
    s2 = store(); s2._st.get = lambda k: None; assert code(s2.put, m) == "TYPED_MANIFEST_WRITE_NOT_LANDED"
    assert code(s.put, m) == "TYPED_MANIFEST_READBACK_DIFFERS"                                                         # a persisted value must be exact bytes
    for bad in (SubStr(h), h[:-1], h.upper(), None, 7): assert code(TM.key, bad) == "BAD_TYPED_MANIFEST_HASH"
def test_dropped_writes_and_lost_acks_converge_and_a_second_instance_after_restart_reads_the_same_manifest():
    st = InMemoryObjectStore(); s = TM.TypedManifestStore(st, SA.T); real = st.put_if_absent; n = {"i": 0}; m = SA.manifest()
    def flaky(k, data):
        n["i"] += 1
        if n["i"] == 1: return                                                                                           # dropped write: nothing lands
        real(k, data)
        if n["i"] == 2: raise UnknownCommit("lost ack")                                                                  # landed but the ack was lost
        return
    st.put_if_absent = flaky; r = s.put(m); st.put_if_absent = real
    s2 = TM.TypedManifestStore(st, SA.T); assert s2.load(r.manifest_hash) == m; assert s2.put(m) == r                    # restart: a new instance over the same store
def test_real_binding_and_typed_profile_paths_use_the_snapshot_and_exact_hash_str():
    from stage_a.tracker import typed_profile as TP
    s = store(); m = SA.manifest(); h = s.put(m).manifest_hash; expr = "ab" * 32
    assert TM.TypedManifestBinding(s, {expr: h}.get).typed_hash_for(expr) == (h, m)
    for bad in (SubStr(h), h[:-1], 7): assert code(TM.TypedManifestBinding(s, {expr: bad}.get).typed_hash_for, expr) == "BAD_TYPED_MANIFEST_HASH"
    chk = TP.typed_manifest_check_port(obj_store=s._st, tables=SA.T, mapping={expr: h}.get, expression_hash_of=lambda row: SubStr(expr)); assert code(chk, object()) == "TYPED_PROFILE_EXPRESSION_HASH_UNAVAILABLE"
def test_concurrent_mutation_during_put_is_not_observed():
    import threading
    s = store(); deps = [("in_b", R("b")), ("in_a", R("a"))]; m = SA.manifest(input_dependencies=deps); stop = threading.Event()
    def churn():
        while not stop.is_set(): deps.append(("x", R("x"))); del deps[2:]
    t = threading.Thread(target=churn); t.start()
    try:
        for _ in range(30):
            try: r = s.put(m)
            except Refusal as e: assert e.code == "TYPED_MANIFEST_INPUT_NOT_PLAIN"; continue
            assert s.load(r.manifest_hash).input_dependencies in (SA.manifest().input_dependencies, SA.manifest().input_dependencies + (("x", R("x")),))
    finally: stop.set(); t.join()
def test_a_callback_between_the_snapshot_and_the_sidecar_cannot_change_what_is_stored(monkeypatch):
    """the caller's plain list is mutated by a hook that runs AFTER the snapshot (inside the independent encoder); the sidecar and bytes still describe the manifest as passed."""
    s = store(); deps = [("in_b", R("b")), ("in_a", R("a"))]; m = SA.manifest(input_dependencies=deps); real = TM.X.manifest_hash
    def hook(d, e): deps.append(("late", R("z"))); return real(d, e)
    monkeypatch.setattr(TM.X, "manifest_hash", hook)
    try: r = s.put(m)
    except Refusal as e: r = None; why = e.code
    assert r is not None, "the put refused because the sidecar was built from the caller's mutated object"
    assert s.load(r.manifest_hash) == SA.manifest()
