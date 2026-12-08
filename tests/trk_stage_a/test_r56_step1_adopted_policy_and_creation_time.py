"""Step 1 adoption (Trading Change Register decision of 7 Dec 2026): `tracker.gateway.resolver` v1 (P1-P9), exact-version reference lookup, and Option A creation time, through the normal Gateway / final-store / V0.38 completion paths.
EVERY registry entry, policy reference and time port here is a SYNTHETIC FIXTURE: none is an admitted instance, a qualified clock/provider, an atomic primitive, a binary reference type, a grant or an appointment, and passing opens no gate."""
import json, pytest
from stage_a.errors import Refusal
from stage_a.clocks import FixedClock
from stage_a.schema.encoding import Ref
from stage_a.gateway import contracts as G, v038 as V, durable_final_store as D, resolver_policy as RP
from stage_a.storage.object_store import InMemoryObjectStore
from tests.trk_stage_a.test_boundaries import _gw, _entry, _health, I, R
from tests.trk_stage_a.test_r56_non_delivery_request_context import OK

IDF = V.FinalResolutionIdentity("FW", "MAN-1", "EURUSD", "WIN-9")
POL = Ref(RP.RESOLVER_POLICY_REF_TYPE, b"tracker.gateway.resolver", b"1", b"\x11" * 32)      # FIXTURE reference (no real hash)

class Reg:
    """FIXTURE registry port. `entries` answered verbatim; `calls` counts reads; `boom` makes it unavailable."""
    def __init__(self, *entries, boom=False, tc=True, ca=True):
        self.entries, self.calls, self.boom = list(entries), 0, boom
        if tc: self.entries.append(RP.GovernedEntry(R("tc"), "temporal-contract-fixture", RP.CURRENT))      # the dependency's temporal contract (a governed reference every new decision must verify)
        if ca: self.entries.append(RP.GovernedEntry(R("pol"), "causal-policy-fixture", RP.CURRENT))
    def entries_for(self, t, i, v):
        self.calls += 1
        if self.boom: raise OSError("registry down")
        return list(self.entries)
def ent(state=RP.CURRENT, ref=POL, idstr="tracker.gateway.resolver"): return RP.GovernedEntry(ref, idstr, state)

class Tick:
    """FIXTURE time port (NOT a qualified Tracker clock)."""
    def __init__(self, start=1000): self.t, self.n = start, 0
    def mint(self): self.n += 1; self.t += 1; return self.t

def rig(reg=None, tick=None, raw=None, wired=True):
    raw = raw or InMemoryObjectStore(); gw = _gw(avail=4)
    gw.final_store = D.DurableFinalResolutionStore(raw, time_port=tick)
    if wired: gw.set_policy_authority(reg, POL)
    return gw, raw
def win(gw, rid="w1"): return gw.resolve_window(rid, IDF, _entry(), I, I, 3, 10, _health(ok=False))

# ---------------- (1) policy adoption: new decisions ----------------
def test_new_decision_is_stored_under_the_exact_current_entry_and_the_policy_text_is_p1_to_p9():
    assert [c[0] for c in RP.POLICY_V1_CLAUSES] == ["P%d" % i for i in range(1, 10)]
    gw, raw = rig(Reg(ent())); nd = win(gw)
    assert type(nd) is G.NonDeliveryResolution and nd.resolver_policy_ref == POL

@pytest.mark.parametrize("reg,code", [
    (Reg(), "GOVERNED_REF_NOT_FOUND"), (Reg(ent(), ent()), "GOVERNED_REF_AMBIGUOUS"), (Reg(ent(RP.SUPERSEDED)), "GOVERNED_REF_STALE"), (Reg(ent(RP.REVOKED)), "GOVERNED_REF_REVOKED"),
    (Reg(ent(ref=Ref(POL.ref_type, POL.target_id, POL.target_version, b"\x22" * 32))), "GOVERNED_REF_INCONSISTENT"), (Reg(ent(idstr="other")), "GOVERNED_REF_INCONSISTENT"),
    (Reg(boom=True), "GOVERNED_REF_UNVERIFIABLE"), (Reg(ent(state="WEIRD")), "GOVERNED_REF_UNVERIFIABLE")])
def test_a_new_decision_that_does_not_verify_is_refused_and_nothing_is_stored(reg, code):
    gw, raw = rig(reg)
    with pytest.raises(Refusal) as e: win(gw)
    assert e.value.code == code and raw._d == {}                  # no identity record, no pin: the window stays undecided

def test_only_the_adopted_reference_may_be_wired_and_a_missing_port_is_refused():
    for bad in (Ref(RP.RESOLVER_POLICY_REF_TYPE, b"tracker.gateway.resolver", b"2", None), Ref("X", b"tracker.gateway.resolver", b"1", None), None):
        with pytest.raises(Refusal) as e: _gw(avail=4).set_policy_authority(Reg(ent()), bad)
        assert e.value.code == "RESOLVER_POLICY_REF_NOT_THE_ADOPTED_ONE"
    with pytest.raises(Refusal) as e: _gw(avail=4).set_policy_authority(None, POL)
    assert e.value.code == "GOVERNED_REF_PORT_NOT_SUPPLIED_HELD"

def test_a_superseded_dependency_temporal_contract_refuses_the_new_decision():
    gw, raw = rig(Reg(ent(), RP.GovernedEntry(R("tc"), "tc-id", RP.SUPERSEDED), tc=False))
    with pytest.raises(Refusal) as e: win(gw)
    assert e.value.code == "GOVERNED_REF_STALE" and raw._d == {}

# ---------------- (2) retry / replay / historical ----------------
def test_a_retry_of_a_committed_outcome_never_reads_the_registry_even_if_it_is_down_or_the_policy_is_superseded():
    reg = Reg(ent()); gw, raw = rig(reg); first = win(gw); n = reg.calls
    reg.boom = True; again = win(gw, "w2")
    assert again == first and reg.calls == n                              # retry served from the store, zero registry reads
    gw2, _ = rig(Reg(boom=True), raw=raw); gw2.final_store.recover()      # restart over the same store with the registry unavailable
    assert win(gw2, "w3") == first

def test_historical_verification_uses_the_recorded_version_and_reports_superseded_as_historical():
    e, how = RP.verify_recorded(Reg(ent(RP.SUPERSEDED)), POL, expect_id="tracker.gateway.resolver"); assert how == RP.HISTORICAL_SUPERSEDED
    assert RP.verify_recorded(Reg(ent()), POL)[1] == RP.CURRENT
    for reg, code in ((Reg(ent(RP.REVOKED)), "GOVERNED_REF_REVOKED"), (Reg(), "GOVERNED_REF_NOT_FOUND"), (Reg(boom=True), "GOVERNED_REF_UNVERIFIABLE"), (Reg(ent(ref=Ref(POL.ref_type, POL.target_id, POL.target_version, b"\x33" * 32))), "GOVERNED_REF_INCONSISTENT")):
        with pytest.raises(Refusal) as x: RP.verify_recorded(reg, POL)
        assert x.value.code == code
    with pytest.raises(Refusal) as x: RP.lookup_exact(Reg(ent()), Ref(POL.ref_type, POL.target_id, b"", None))           # no implicit latest
    assert x.value.code == "GOVERNED_REF_UNVERIFIABLE" or x.value.code == "GOVERNED_REF_UNVERSIONED"

# ---------------- (3) Option A creation time ----------------
def test_creation_reading_is_taken_once_at_finalization_and_retained_on_every_replay():
    t = Tick(); gw, raw = rig(Reg(ent()), t); first = win(gw)
    assert first.created_ts == 1001 and t.n == 1
    assert win(gw, "w2").created_ts == 1001 and t.n == 1                  # replay: no second reading
    gw2, _ = rig(Reg(ent()), Tick(5000), raw=raw); gw2.final_store.recover(); assert win(gw2, "w3").created_ts == 1001    # new process, different clock, same record

def test_a_losing_attempt_keeps_only_the_winning_writes_reading():
    raw = InMemoryObjectStore(); a, _ = rig(Reg(ent()), Tick(100), raw=raw); b, _ = rig(Reg(ent()), Tick(900), raw=raw)
    w = win(a); l = win(b)                                          # b never saw a's record: it evaluates, reads its clock, loses the conditional create
    assert w.created_ts == 101 and l.created_ts == 101                    # the loser adopts the stored winner; its own 901 is discarded
    stored = [json.loads(raw.get(k)[0]) for k in raw.list_prefix("") if json.loads(raw.get(k)[0]).get("outcome")]
    assert len(stored) == 1 and stored[0]["outcome"]["f"]["created_ts"] == 101

def test_unknown_commit_is_resolved_by_reading_the_store_not_by_a_second_reading():
    raw = InMemoryObjectStore(); t = Tick(); gw, _ = rig(Reg(ent()), t, raw=raw); raw.lose_ack_on_next_write = True
    first = win(gw)                                                       # commit landed, ack lost: store re-reads, treats as committed
    assert first.created_ts == 1001 and t.n == 1
    assert win(gw, "w2").created_ts == 1001 and t.n == 1

class DropIdentity(InMemoryObjectStore):
    """FIXTURE fault: the FIRST identity-record write is dropped (not committed, caller sees an unknown commit)."""
    armed = True
    def put_if_absent(self, key, data):
        if self.armed and "final-resolution/id/" in key: self.armed = False; from stage_a.errors import UnknownCommit; raise UnknownCommit("dropped")
        return super().put_if_absent(key, data)
def test_a_dropped_write_leaves_nothing_and_the_retry_takes_a_fresh_reading():
    raw = DropIdentity(); t = Tick(); gw, _ = rig(Reg(ent()), t, raw=raw)
    with pytest.raises(Exception): win(gw)
    assert t.n == 1 and not any("final-resolution/id/" in k for k in raw._d)
    ok = win(gw, "w2")
    assert ok.created_ts == t.t and t.n == 2 and ok.created_ts > 1001      # the first reading belonged to the failed attempt and is not retained

@pytest.mark.parametrize("bad", [-1, 2**63, "5", 1.0, True, None])
def test_an_invalid_clock_reading_refuses_the_attempt_and_stores_nothing(bad):
    class P:
        def mint(self): return bad
    gw, raw = rig(Reg(ent()), P())
    with pytest.raises(Refusal): win(gw)
    assert raw._d == {} or all(b"outcome" not in v[0] for v in raw._d.values())

def test_a_raising_clock_is_not_downgraded_to_not_recorded():
    class P:
        def mint(self): raise OSError("down")
    gw, raw = rig(Reg(ent()), P())
    with pytest.raises(Refusal) as e: win(gw)
    assert e.value.code == "CREATION_CLOCK_UNAVAILABLE"
    with pytest.raises(Refusal): D.DurableFinalResolutionStore(InMemoryObjectStore(), time_port=FixedClock(1))            # the identity clock is not the Tracker time source

def test_no_admitted_clock_keeps_not_recorded_permanently_and_a_later_clock_never_backfills():
    raw = InMemoryObjectStore(); gw, _ = rig(Reg(ent()), None, raw=raw); first = win(gw)
    assert first.created_ts is None
    t = Tick(7000); gw2, _ = rig(Reg(ent()), t, raw=raw); gw2.final_store.recover()
    again = win(gw2, "w2"); assert again.created_ts is None and t.n == 0
    for rid in ("a", "b"): assert win(gw2, rid).created_ts is None

# ---------------- (4) completion gating ----------------
def test_a_synthetic_completion_is_labelled_and_an_authoritative_one_is_refused_without_admission():
    gw, raw = rig(Reg(ent()), Tick()); nd = win(gw)
    syn = V.to_v038(nd, identity=IDF, target_consumer="FW", key=V.ExpectedDependencyKey("f1", "STEP_INDEX", 3, "ORIGINAL_AS_OBSERVED"), wm=V.VisibilityWatermark(1, 12), **{k: v for k, v in OK.items() if k != "created_ts"})
    assert syn.authoritative is False and "resolver_policy_id" in syn.unbound_inputs and "created_ts" not in syn.unbound_inputs and syn.resolver_policy_ref == POL
    with pytest.raises(Refusal) as e: V.to_v038(nd, identity=IDF, target_consumer="FW", authoritative=True, key=V.ExpectedDependencyKey("f1", "STEP_INDEX", 3, "ORIGINAL_AS_OBSERVED"), wm=V.VisibilityWatermark(1, 12), **{k: v for k, v in OK.items() if k != "created_ts"})
    assert e.value.code == "AUTHORITATIVE_COMPLETION_NOT_ADMITTED"
    with pytest.raises(Refusal) as e: V.NonDeliveryResolutionV038(**{**syn.__dict__, "authoritative": True})
    assert e.value.code == "AUTHORITATIVE_COMPLETION_HAS_UNBOUND_INPUTS"      # a record cannot claim authority while carrying caller values

def test_a_compact_refusal_with_no_clock_never_completes_authoritatively_and_a_supplied_time_is_only_a_labelled_value():
    gw, raw = rig(Reg(ent()), None); nd = win(gw); assert nd.created_ts is None
    with pytest.raises(Refusal) as e: RP.AdmittedIds("tracker.gateway.resolver", POL, "c", POL, "t", POL, (("X", RP.CURRENT),))        # a caller cannot construct verified status
    assert e.value.code == "ADMITTED_IDS_NOT_FROM_REGISTRY_READBACK"
    adm = RP.readback_completion_refs(Reg(ent()), type("N", (), dict(created_ts=1, resolver_policy_ref=POL, temporal_ref=R("tc"), source_or_causal_policy_ref=R("pol")))())      # (test-only readback over a stand-in record)
    with pytest.raises(Refusal) as e: V.to_v038(nd, identity=IDF, target_consumer="FW", admitted=adm, authoritative=True, key=V.ExpectedDependencyKey("f1", "STEP_INDEX", 3, "ORIGINAL_AS_OBSERVED"), wm=V.VisibilityWatermark(1, 12), causal_policy_id=None, resolver_policy_id=None, temporal_contract_id=None, created_ts=13)
    assert e.value.code == "AUTHORITATIVE_COMPLETION_NOT_ADMITTED"
    syn = V.to_v038(nd, identity=IDF, target_consumer="FW", key=V.ExpectedDependencyKey("f1", "STEP_INDEX", 3, "ORIGINAL_AS_OBSERVED"), wm=V.VisibilityWatermark(1, 12), **OK); assert syn.created_ts == 13 and "created_ts" in syn.unbound_inputs and not syn.authoritative

def test_a_supplied_time_that_contradicts_the_stored_reading_conflicts():
    gw, raw = rig(Reg(ent()), Tick()); nd = win(gw)
    with pytest.raises(Refusal) as e: V.to_v038(nd, identity=IDF, target_consumer="FW", **dict(OK, created_ts=5))
    assert e.value.code == "TO_V038_EVIDENCE_CONFLICT"

# ---------------- (5) preserved prior records ----------------
def test_a_record_committed_under_the_previous_layout_replays_unchanged_with_not_recorded_time():
    raw = InMemoryObjectStore(); gw, _ = rig(None, None, raw=raw, wired=False); win(gw)
    k = D._ident_key(IDF); d = json.loads(raw.get(k)[0])
    for n in ("created_ts", "resolver_policy_ref", "health_evidence_class", "rules_revision", "admission", "health_currentness", "outage_basis", "source_conflicts", "due_point", "outage_reported_at", "request_semantics"): d["outcome"]["f"].pop(n, None)
    nb = D._dump(d); raw._d[k] = (nb, raw.get(k)[1])
    t = Tick(); gw2, _ = rig(Reg(ent()), t, raw=raw); gw2.final_store.recover()
    out = win(gw2, "w2"); assert out.created_ts is None and out.resolver_policy_ref is None and t.n == 0 and raw.get(k)[0] == nb
