"""Step 1 (Manager verdict on Batch 96; Registry s12 'the response identifies the resolver policy actually used'; adopted P6): a NEW GOVERNED response package takes its resolver-policy ID (and the key for the full-response resolver-policy hash) from the exact policy reference carried by the stored sub-outcomes, the issuer's configuration may only AGREE with it,
and conflicting configuration, disagreeing governed references or mixed governed/ungoverned provenance never produce, save or serve a governed package. The legacy ungoverned route is unchanged. SYNTHETIC fixtures only: no hash format, D13 value, provider, clock or registry instance is admitted."""
import dataclasses, json, unittest
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, durable_final_store as D, response_issue as RI, resolver_policy as RP
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.fw import outcome_desk as OD
from stage_a.ml import receiver as MLR, consumer_path as MLC
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker import chain_status as C
from tests.trk_stage_a import test_boundaries as TB
from tests.trk_stage_a.test_boundaries import R
from tests.trk_stage_a.test_r56_consumer_request import H, content, req
from tests.trk_stage_a.test_r36_outcome_desk import pkg, ctx
from tests.trk_stage_a.test_r56_response_issue import registry, CTX, LA, MB
from tests.trk_stage_a.test_r56_issue_full_source import Src, KINDS
from tests.trk_stage_a.test_r56_durable_issue import Mem
from tests.trk_stage_a.test_r56_step1_adopted_policy_and_creation_time import Reg, ent, Tick, POL

GOV = "tracker.gateway.resolver"
F1, F2 = TB.I, TB.J
K1, K2 = (F1.hex(), 1), (F2.hex(), 1)
FORM = {(F1.hex(), "f1"): "FORMULA-F1", (F2.hex(), "f1"): "FORMULA-F2"}
class ExactSrc(Src):
    """FIXTURE full-response source whose resolver-policy hash is KEYED BY THE EXACT REFERENCE (version and hash), with a DIFFERENT stable answer for the ID-only lookup (as a source that tracks only the latest version would give)."""
    def __init__(s, exact=None): super().__init__(); s.exact = {POL: "HASH-V1-EXACT"} if exact is None else exact; s.pol = {"p": "HASH-P", GOV: "HASH-ID-ONLY-LATEST"}
    def resolver_policy_hash_of_ref(s, ref): return s.exact.get(ref)
def code(f, *a, **k):
    with pytest.raises(Refusal) as e: f(*a, **k)
    return e.value.code

def man(consumer, two=False, full=False, **k):
    feats = ((F1.hex(), 1, "REQUIRED"),) + (((F2.hex(), 1, "REQUIRED"),) if two else ())
    if full: k["raw_semantic_requirements"] = ((F1.hex(), 1, "RAW"),)
    return req(consumer=consumer, features=feats, timeframes=("H4",), **k)
def issuer(g, reg, rp=GOV, **k):
    kw = dict(gateway=g, registry=reg, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=lambda e: FORM.get((e.feature_id.hex(), e.feature_version)), resolver_policy=rp, label_access_classes=LA, missingness_behaviors=MB); kw.update(k)
    return RI.ResponseIssuer(**kw)

def rig(consumer="FW", two=False, full=False, governed=True, raw=None, tick=None, second_governed=True):
    """A Gateway (governed by default) with the issued request manifest and window outcomes for sub-requests s1 (and s2)."""
    g = TB._gw(); g.publish(TB._row(fid=F2)); g.status.append(C.StatusFact((F2, "f1", TB.I, TB.I, "m1"), 1, C.CURRENT, 1, False))
    g.final_store = D.DurableFinalResolutionStore(raw or InMemoryObjectStore(), time_port=tick or Tick())
    reg = registry(); reg._rsk = KINDS; reg._fk = lambda e: (e.feature_id.hex(), int(e.feature_version[1:])); g.request_manifests = reg
    reg.register("rq1", man(consumer, two, full)); reg.bind_sub("s2", "rq1")
    if governed: g.set_policy_authority(Reg(ent()), POL)
    w1 = FI(consumer, "M1", "XAUUSD", "W1"); o1 = g.resolve_window("rq1", w1, TB._entry(), TB.I, TB.I, 3, 10, TB._health()); outs = [o1]
    if two:
        if not second_governed: g.policy_registry = None
        w2 = FI(consumer, "M1", "XAUUSD", "W2"); outs.append(g.resolve_window("s2", w2, TB._entry(fid=F2), TB.I, TB.I, 3, 10, TB._health()))
        if not second_governed and governed: g.set_policy_authority(Reg(ent()), POL)
    return g, reg, outs
def subs(two): return {K1: "rq1", **({K2: "s2"} if two else {})}

# ---------------- accepted: matching governed issuance, FW and ML, minimal and full ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
@pytest.mark.parametrize("two", [False, True])
def test_a_governed_package_names_the_selected_policy_from_the_stored_outcomes_across_subrequests(consumer, two):
    g, reg, outs = rig(consumer, two); assert all(o.resolver_policy_ref == POL for o in outs)
    iss = issuer(g, reg); p = iss.issue("rq1", subs(two), query_asof=15)
    assert p.resolver_policy == GOV and iss.readback("rq1", consumer, p, CTX) is p and iss.issue("rq1", subs(two), query_asof=15) is p

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_the_full_response_hash_is_bound_to_the_exact_selected_reference_not_to_an_id_only_answer(consumer):
    g, reg, outs = rig(consumer, full=True); store = Mem(); iss = issuer(g, reg, full_source=ExactSrc(), durable=store); p = iss.issue("rq1", subs(False), query_asof=15)
    assert p.resolver_policy_hash == "HASH-V1-EXACT" != "HASH-ID-ONLY-LATEST" and iss.policy_status("rq1") == RI.GOVERNED_EXACT          # the stable ID-only answer (another version's) is NOT used
    assert iss.readback("rq1", consumer, p, CTX) is p
    assert json.loads(store.d["issue/package/rq1"][0])["package"]["resolver_policy_hash"] == "HASH-V1-EXACT"
    bad = dataclasses.replace(p, resolver_policy_hash="HASH-ID-ONLY-LATEST"); bad = dataclasses.replace(bad, package_hash=H(content(bad)))
    assert code(iss.readback, "rq1", consumer, bad, CTX) == "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"                                  # a re-hashed package carrying the conflicting stable answer is not the issued one

@pytest.mark.parametrize("consumer", ["FW", "ML"])
@pytest.mark.parametrize("src,expect", [
    (lambda: Src(), "RESPONSE_ISSUE_FULL_GOVERNED_POLICY_HASH_HELD_NO_EXACT_REF_PORT"),                      # only an ID-only port: the binding cannot be demonstrated, the governed full operation is HELD
    (lambda: ExactSrc({}), "RESPONSE_ISSUE_FULL_SOURCE_HELD:resolver_policy_hash_of_ref"),                    # the source has no answer for THIS version/hash
    (lambda: ExactSrc({POL: ""}), "RESPONSE_ISSUE_FULL_SOURCE_HELD:resolver_policy_hash_of_ref"),
])
def test_a_governed_full_response_is_held_when_the_hash_cannot_be_tied_to_the_exact_reference(consumer, src, expect):
    g, reg, outs = rig(consumer, full=True); store = Mem()
    assert code(issuer(g, reg, full_source=src(), durable=store).issue, "rq1", subs(False), query_asof=15) == expect and store.d == {}

def test_a_source_answer_for_another_version_does_not_authorize_the_selected_one():
    g, reg, outs = rig("FW", full=True); other = dataclasses.replace(POL, target_version=b"2"); store = Mem()
    assert code(issuer(g, reg, full_source=ExactSrc({other: "HASH-V2"}), durable=store).issue, "rq1", subs(False), query_asof=15) == "RESPONSE_ISSUE_FULL_SOURCE_HELD:resolver_policy_hash_of_ref" and store.d == {}

def test_the_legacy_full_path_still_uses_the_id_keyed_lookup():
    g, reg, outs = rig("FW", full=True, governed=False); p = issuer(g, reg, rp="rp", full_source=Src()).issue("rq1", subs(False), query_asof=15)
    assert p.resolver_policy_hash == "HASH-RP"

def test_fw_desk_and_ml_row_building_accept_the_governed_package_and_outcome():
    g, reg, outs = rig("FW"); iss = issuer(g, reg); p = iss.issue("rq1", subs(False), query_asof=15); w = FI("FW", "M1", "XAUUSD", "W1")
    d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w)
    assert d.request("rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX).delivered is False
    gm, regm, om = rig("ML"); NONE_ = ("ENUM", "REASON", "NONE")
    assert MLR.build_row("r1", R("gen"), [TB._entry()], [om[0]], gm, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=gm.t).included

# ---------------- refused: nothing produced or saved ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_a_conflicting_issuer_configuration_produces_and_saves_no_governed_package(consumer):
    g, reg, outs = rig(consumer); store = Mem()
    assert code(issuer(g, reg, rp="some.other.policy", durable=store).issue, "rq1", subs(False), query_asof=15) == "RESPONSE_ISSUE_CONFIGURED_POLICY_CONFLICTS_WITH_SELECTED"
    assert store.d == {}
    assert issuer(g, reg, durable=store).issue("rq1", subs(False), query_asof=15).resolver_policy == GOV and len(store.d) == 1       # the matching configuration is accepted afterwards

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_mixed_governed_and_ungoverned_outcomes_refuse_before_any_package_write(consumer):
    g, reg, outs = rig(consumer, two=True, second_governed=False); store = Mem()
    assert outs[0].resolver_policy_ref == POL and outs[1].resolver_policy_ref is None
    assert code(issuer(g, reg, durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_MIXED_GOVERNED_AND_UNGOVERNED_PROVENANCE" and store.d == {}
    assert code(issuer(g, reg, rp="rp", durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_MIXED_GOVERNED_AND_UNGOVERNED_PROVENANCE"      # the legacy label cannot launder a mixed set

@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_disagreeing_or_foreign_governed_references_refuse_before_any_package_write(consumer):
    g, reg, outs = rig(consumer, two=True); store = Mem()
    other = dataclasses.replace(POL, target_version=b"2")
    g._window_issued[(consumer, "s2")] = dataclasses.replace(outs[1], resolver_policy_ref=other)
    assert code(issuer(g, reg, durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_OUTCOME_POLICY_REFS_DISAGREE" and store.d == {}
    g._window_issued[(consumer, "rq1")] = dataclasses.replace(outs[0], resolver_policy_ref=other); g._window_issued[(consumer, "s2")] = dataclasses.replace(outs[1], resolver_policy_ref=other)
    assert code(issuer(g, reg, durable=store).issue, "rq1", subs(True), query_asof=15) == "RESPONSE_ISSUE_SELECTED_POLICY_NOT_THE_ADOPTED_ONE" and store.d == {}

# ---------------- legacy / synthetic route stays explicit and unchanged ----------------
@pytest.mark.parametrize("consumer", ["FW", "ML"])
def test_the_legacy_ungoverned_route_keeps_the_configured_string_and_writes_no_governed_marker(consumer):
    g, reg, outs = rig(consumer, governed=False); store = Mem(); assert outs[0].resolver_policy_ref is None
    p = issuer(g, reg, rp="rp", durable=store).issue("rq1", subs(False), query_asof=15)
    assert p.resolver_policy == "rp" and "governed_resolver_policy" not in json.loads(store.d["issue/package/rq1"][0])
    assert issuer(g, reg, rp=GOV).issue("rq1", subs(False), query_asof=15).resolver_policy == GOV       # an ungoverned outcome may be issued under any configured string (legacy, labelled)

# ---------------- durable retry / recovery ----------------
def restarted(raw, fk, consumer="FW"):
    """A new process: new Gateway, durable final store recovered, outcomes re-read through the ordinary retry (stored, zero evaluations), then a NEW EMPTY manifest registry."""
    g2 = TB._gw(); g2.final_store = D.DurableFinalResolutionStore(raw); g2.final_store.recover()
    g2.resolve_window("rq1", FI(consumer, "M1", "XAUUSD", "W1"), TB._entry(), TB.I, TB.I, 3, 10, TB._health()); assert g2.final_store.evaluations == 0
    r2 = registry(); r2._fk = fk; g2.request_manifests = r2; return g2, r2
def test_durable_recovery_rebuilds_and_rechecks_the_governed_package_and_refuses_a_changed_policy():
    raw, store = InMemoryObjectStore(), Mem(); g, reg, outs = rig("FW", raw=raw); iss = issuer(g, reg, durable=store); p = iss.issue("rq1", subs(False), query_asof=15)
    rec = json.loads(store.d["issue/package/rq1"][0]); assert rec["governed_resolver_policy"]["id"] == POL.target_id.hex()
    def restart(mutate=None, rp=GOV):
        g2, r2 = restarted(raw, reg._fk)
        if mutate: mutate(g2)
        return issuer(g2, r2, rp=rp, durable=store), g2
    i2, g2 = restart(); i2.recover("rq1")
    assert i2.readback("rq1", "FW", p, CTX) == p and i2.issue("rq1", subs(False), query_asof=15) == p                                  # recovered from the durable record, identical retry
    def drop_policy(g2): g2._window_issued[("FW", "rq1")] = dataclasses.replace(g2.outcome("rq1", "FW"), resolver_policy_ref=None)
    i3, g3 = restart(drop_policy); assert code(i3.recover, "rq1") == "CONSUMER_RESPONSE_RESOLVER_POLICY_CHANGED_SINCE_ISSUE"      # the outcome no longer carries the policy the package named
    i4, g4 = restart(rp="some.other.policy"); assert i4.recover("rq1") == p                                                         # recovery follows the SAVED package, not a new configuration; the saved package still names the selected policy
    assert i2.policy_status("rq1") == RI.GOVERNED_EXACT
    st = dict(store.d); k = "issue/package/rq1"; r = json.loads(st[k][0]); r.pop("governed_resolver_policy"); r.pop("check"); r["check"] = H(r); store.d[k] = (RI._enc(r), 1)
    i5, g5 = restart(); assert i5.recover("rq1") == p and i5.policy_status("rq1") == RI.REPLAY_ONLY                                   # a stripped marker is indistinguishable from an earlier-writer record: REPLAYED as committed, never reported as verified
    r = json.loads(st[k][0]); r["governed_resolver_policy"]["id"] = "00"; r.pop("check"); r["check"] = H(r); store.d[k] = (RI._enc(r), 1)
    i6, g6 = restart(); assert code(i6.recover, "rq1") == "CONSUMER_RESPONSE_RESOLVER_POLICY_CHANGED_SINCE_ISSUE"                   # current-format integrity: a marker that contradicts the outcomes refuses
    r = json.loads(st[k][0]); r["governed_resolver_policy"]["format"] = 3; r.pop("check"); r["check"] = H(r); store.d[k] = (RI._enc(r), 1)
    i7, g7 = restart(); assert code(i7.recover, "rq1") == "DURABLE_ISSUE_RECORD_CORRUPT"
    r = json.loads(st[k][0]); r["governed_resolver_policy"] = {"type": "x"}; r.pop("check"); r["check"] = H(r); store.d[k] = (RI._enc(r), 1)
    i8, g8 = restart(); assert code(i8.recover, "rq1") == "CONSUMER_RESPONSE_RESOLVER_POLICY_CHANGED_SINCE_ISSUE"
    store.d.update(st)

def test_a_legacy_package_saved_before_this_correction_recovers_with_its_original_bytes():
    raw, store = InMemoryObjectStore(), Mem(); g, reg, outs = rig("FW", raw=raw, governed=False); p = issuer(g, reg, rp="rp", durable=store).issue("rq1", subs(False), query_asof=15)
    before = dict(store.d)
    g2, r2 = restarted(raw, reg._fk); i2 = issuer(g2, r2, rp="rp", durable=store); assert i2.recover("rq1") == p and store.d == before


# ---------------- records written by the ACTUAL earlier writer (commit 42593281; no governed marker) ----------------
import pathlib
FIX = json.loads((pathlib.Path(__file__).parent / "fixtures" / "r56_batch96_writer.json").read_text())
def load_old(name):
    d = FIX[name]; raw = InMemoryObjectStore(); store = Mem()
    for k, v in d["final_store"].items(): raw._d[k] = (bytes.fromhex(v), 1)
    for k, v in d["issue_store"].items(): store.d[k] = (v.encode(), 1)
    return raw, store, d
def old_issuer(raw, store, rp, full=False):
    g2, r2 = restarted(raw, lambda e: (e.feature_id.hex(), int(e.feature_version[1:])))
    r2._rsk = KINDS
    class S(Src):
        def __init__(s): super().__init__(); s.pol = {"p": "HASH-P", "rp": "HASH-RP", GOV: "HASH-GOV"}
    return issuer(g2, r2, rp=rp, durable=store, **(dict(full_source=S()) if full else {}))

def test_the_fixtures_really_come_from_the_earlier_writer_no_marker_and_current_code_would_write_one():
    for n in ("governed_matching", "governed_conflicting", "ungoverned", "governed_matching_full"): assert "governed_resolver_policy" not in json.loads(FIX[n]["issue_store"]["issue/package/rq1"])
    g, reg, outs = rig("FW"); st = Mem(); issuer(g, reg, durable=st).issue("rq1", subs(False), query_asof=15); assert "governed_resolver_policy" in json.loads(st.d["issue/package/rq1"][0])

def test_an_earlier_writer_governed_matching_package_replays_with_original_bytes_but_is_not_called_verified():
    for name, full in (("governed_matching", False), ("governed_matching_full", True)):
        raw, store, d = load_old(name); before = dict(store.d); raw_before = dict(raw._d)
        iss = old_issuer(raw, store, GOV, full); p = iss.recover("rq1")
        assert json.loads(json.dumps(dataclasses.asdict(p))) == d["package"] and iss.policy_status("rq1") == RI.REPLAY_ONLY and store.d == before and raw._d == raw_before
        assert iss.readback("rq1", "FW", p, CTX) is p and iss.issue("rq1", subs(False), query_asof=15) == p            # cold retry: the saved package, tied to the saved record
        assert RI.GOVERNED_EXACT != iss.policy_status("rq1")

def test_an_earlier_writer_conflicting_package_still_refuses_and_an_ungoverned_one_stays_legacy():
    raw, store, d = load_old("governed_conflicting"); assert d["package"]["resolver_policy"] == "some.other.policy"
    assert code(old_issuer(raw, store, "some.other.policy").recover, "rq1") == "RESPONSE_ISSUE_CONFIGURED_POLICY_CONFLICTS_WITH_SELECTED"      # the earlier writer let this be saved; it can never be served as governed
    raw, store, d = load_old("ungoverned"); before = dict(store.d); iss = old_issuer(raw, store, "rp")
    assert json.loads(json.dumps(dataclasses.asdict(iss.recover("rq1")))) == d["package"] and iss.policy_status("rq1") == RI.LEGACY and store.d == before

def test_evidence_limit_a_markerless_record_whose_outcomes_lost_their_policy_reads_as_legacy_never_as_verified():
    raw, store, d = load_old("governed_matching"); k = next(k for k in raw._d if "final-resolution/id/" in k); b = json.loads(raw._d[k][0]); b["outcome"]["f"]["resolver_policy_ref"] = None
    raw._d[k] = (D._dump(b), 1)                                                                               # a legacy-looking outcome under a marker-less record: the record alone cannot show which history this is
    iss = old_issuer(raw, store, GOV); iss.recover("rq1"); assert iss.policy_status("rq1") == RI.LEGACY != RI.GOVERNED_EXACT      # replayed as committed; no verification claim; stronger verification is held (no marker to compare)

# ---------------- what each consumer boundary actually accepts ----------------
def test_fw_boundary_accepts_only_the_issued_package_before_any_effect_and_refuses_a_policy_mismatch():
    g, reg, outs = rig("FW"); iss = issuer(g, reg); p = iss.issue("rq1", subs(False), query_asof=15); w = FI("FW", "M1", "XAUUSD", "W1")
    d = OD.OutcomeSeriesDesk(g, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w)
    seen = []; orig = iss.readback
    iss.readback = lambda *a, **k: (seen.append(a[:2]), orig(*a, **k))[1]
    bad = dataclasses.replace(p, resolver_policy="rp"); bad = dataclasses.replace(bad, package_hash=H(content(bad)))
    assert code(d.request, "rq1", pkg(), ctx(), identity=w, response_package=bad, response_context=CTX) == "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE" and d.return_for("rq1") is None      # refused at the package boundary, no effect
    r = d.request("rq1", pkg(), ctx(), identity=w, response_package=p, response_context=CTX)
    assert seen[-1] == ("rq1", "FW") and orig("rq1", "FW", p, CTX) is p                                              # the boundary the desk calls is `readback`, which ACCEPTED the package
    assert r.delivered is False                                                                                  # what the desk then does is its own held-H3 decision (unchanged); acceptance is shown by readback, not by `delivered`

def test_ml_boundary_is_readback_with_the_actual_outcome_and_row_building_is_a_separate_step():
    g, reg, outs = rig("ML"); iss = issuer(g, reg); p = iss.issue("rq1", subs(False), query_asof=15)
    assert iss.readback("rq1", "ML", p, CTX, outs[0]) is p                                                     # ML `consume` calls exactly this, passing the outcome (membership)
    assert code(iss.readback, "rq1", "ML", p, CTX, dataclasses.replace(outs[0])) == "CONSUMER_RESPONSE_OUTCOME_NOT_IN_ISSUED_PACKAGE"      # an equal-looking copy is not the pinned outcome
    assert code(iss.readback, "rq1", "FW", p, CTX) == "CONSUMER_RESPONSE_FOREIGN_CONSUMER"
    bad = dataclasses.replace(p, resolver_policy="rp"); bad = dataclasses.replace(bad, package_hash=H(content(bad)))
    assert code(iss.readback, "rq1", "ML", bad, CTX, outs[0]) == "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"
    NONE_ = ("ENUM", "REASON", "NONE")                                                                          # `build_row` takes NO package: it checks the outcome against the Gateway only
    assert MLR.build_row("r1", R("gen"), [TB._entry()], [outs[0]], g, "ORIGINAL_AS_OBSERVED", NONE_, lambda o: NONE_, tables=g.t).included

# ---------------- cold retry through the owning paths: technical retrieval vs verified recovery (BATCH 99) ----------------
class Down:
    """FIXTURE full-response source that is UNAVAILABLE: every port raises; counts calls."""
    raw_semantic_kinds = KINDS; n = 0
    def __getattr__(s, name):
        if name.startswith("_"): raise AttributeError(name)
        def f(*a, **k): s.n += 1; raise RuntimeError("source unavailable: " + name)
        return f
class Counting(ExactSrc):
    """FIXTURE exact-ref source that counts every port call."""
    def __init__(s, *a, **k): super().__init__(*a, **k); s.n = 0
    def __getattribute__(s, name):
        v = object.__getattribute__(s, name)
        if callable(v) and name in RI.FULL_PORTS + ("resolver_policy_hash_of_ref",):
            def w(*a, **k): object.__setattr__(s, "n", s.n + 1); return v(*a, **k)
            return w
        return v
def cold(raw, store, rp=GOV, src=None):
    """A fresh process: EMPTY Gateway (nothing resolved, no window re-read), empty manifest registry, a counted Gateway outcome read."""
    g2 = TB._gw(); g2.final_store = D.DurableFinalResolutionStore(raw); g2.final_store.recover(); calls = []; o = g2.outcome
    g2.outcome = lambda *a, **k: (calls.append(a), o(*a, **k))[1]
    r2 = registry(); r2._rsk = KINDS; r2._fk = lambda e: (e.feature_id.hex(), int(e.feature_version[1:])); g2.request_manifests = r2
    return issuer(g2, r2, rp=rp, durable=store, **({} if src is None else dict(full_source=src))), g2, calls

def warm(raw, store, src=None, rp=GOV, consumer="FW"):
    """A fresh process whose stored outcomes ARE read back (ordinary retry, zero evaluations) but whose full source is `src`."""
    g2, r2 = restarted(raw, lambda e: (e.feature_id.hex(), int(e.feature_version[1:])), consumer); r2._rsk = KINDS
    return issuer(g2, r2, rp=rp, durable=store, **({} if src is None else dict(full_source=src))), g2
def current_full():
    raw, store = InMemoryObjectStore(), Mem(); g, reg, outs = rig("FW", full=True, raw=raw); iss = issuer(g, reg, full_source=ExactSrc(), durable=store); p = iss.issue("rq1", subs(False), query_asof=15)
    return raw, store, p, g, outs
def test_a_current_full_record_is_retrieved_unchanged_when_the_source_is_missing_down_or_changed_and_nothing_is_re_evaluated():
    raw, store, p, g, outs = current_full(); before = dict(store.d); rawb = dict(raw._d)
    for label, mk in (("no source", lambda: None), ("source down", Down), ("source changed", lambda: Counting({POL: "HASH-CHANGED"})), ("source current", Counting)):
        src = mk(); iss, g2, calls = cold(raw, store, src=src); r = iss.retrieve_committed("rq1")
        assert isinstance(r, RI.CommittedRetrieval) and r.package == p and r.package is not p and r.verified is False and r.record_format == "2" and r.evidence == "TECHNICAL_RETRIEVAL_ONLY_NOT_VERIFIED", label
        assert calls == [] and g2.final_store.evaluations == 0 and getattr(src, "n", 0) == 0 and store.d == before and raw._d == rawb and "rq1" not in iss._issued and "rq1" not in iss._r._m, label      # zero re-evaluations, zero effects
    assert not isinstance(r, CR_PKG) and r != p                                                                  # not a package a consumer would accept
CR_PKG = RI.CR.ResponsePackage

def test_fresh_issue_and_verified_use_stay_held_when_the_evidence_is_missing_or_changed_and_pass_when_it_is_present():
    raw, store, p, g, outs = current_full(); before = dict(store.d)
    assert code(cold(raw, store)[0].issue, "rq1", subs(False), query_asof=15) == "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD"          # issue after restart still needs the source
    assert code(cold(raw, store)[0].readback, "rq1", "FW", p, CTX) == "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD"
    assert code(cold(raw, store, src=Counting())[0].issue, "rq1", subs(False), query_asof=15) == "RESPONSE_ISSUE_OUTCOME_NOT_RESOLVED"      # outcomes not readable here: held too
    d = Down(); i, g2 = warm(raw, store, d)
    assert code(i.issue, "rq1", subs(False), query_asof=15) == "RESPONSE_ISSUE_FULL_SOURCE_PORT_RAISED_HELD"          # an unavailable source never yields a package: the repository's technical `*_PORT_RAISED_HELD` hold (BATCH 100), not a guessed fact
    assert "rq1" not in i._issued and "rq1" not in i._r._m and store.d == before and d.n >= 1
    i, g2 = warm(raw, store, Counting({POL: "HASH-CHANGED"}))
    with pytest.raises(Refusal) as e: i.issue("rq1", subs(False), query_asof=15)
    assert e.value.code.startswith("CONSUMER_RESPONSE") or e.value.code.startswith("RESPONSE_ISSUE"); assert "rq1" not in i._issued and store.d == before          # a changed hash answer is refused, not served
    raw2, store2, p2, g3, outs2 = current_full()                                                                    # positive control: same record, evidence present (exact source + the stored outcomes read back, zero evaluations)
    g4, r4 = restarted(raw2, lambda e: (e.feature_id.hex(), int(e.feature_version[1:]))); r4._rsk = KINDS
    iss = issuer(g4, r4, full_source=ExactSrc(), durable=store2); assert iss.issue("rq1", subs(False), query_asof=15) == p2 and iss.policy_status("rq1") == RI.GOVERNED_EXACT and g4.final_store.evaluations == 0

def test_the_fw_and_ml_receiving_methods_refuse_a_technical_retrieval_and_a_package_without_its_evidence_and_accept_with_it():
    raw, store, p, g, outs = current_full(); w = FI("FW", "M1", "XAUUSD", "W1")
    def fw(iss, g2, package):
        d = OD.OutcomeSeriesDesk(g2, issuer=iss); d.register_consumer_binding(OD.ConsumerBindingRecord("B1", "FW", "rq1", w.manifest_or_dataset_binding_id), identity=w)
        return d, lambda: d.request("rq1", pkg(), ctx(), identity=w, response_package=package, response_context=CTX)
    iss, g2 = warm(raw, store); r = iss.retrieve_committed("rq1")
    d, call = fw(iss, g2, r)
    with pytest.raises(Refusal) as e: call()
    assert e.value.code == "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD" and d.return_for("rq1") is None                # FW: held before any effect; the retrieval is not an accepted package
    i2, g3 = warm(raw, store, Counting({POL: "HASH-CHANGED"})); r2 = i2.retrieve_committed("rq1"); d, call = fw(i2, g3, r2.package)
    with pytest.raises(Refusal): call()
    assert d.return_for("rq1") is None                                                                           # even the exact original package is refused when its evidence changed
    class Path(MLC.MLConsumerPath):
        def __init__(s, iss, g): super().__init__(gateway=g, final_store=g.final_store, authority=object(), generations=object(), writer=object(), tables=object(), issuer=iss)
    def ml(iss, g2, package, outcome):
        return Path(iss, g2).consume("c", object(), TB._entry(), outcome, "rq1", row_id="r", generation_ref=None, generation_manifest_id="G", event=None, request_start_ts=0, joins=(), fence=0, eligibility_reason=None, exclusion_reason_for_missing=None, response_package=package, response_context=CTX)
    raw3, store3, p3, g5, outs3 = current_full()
    raw3 = InMemoryObjectStore(); store3 = Mem(); gm, rm, om = rig("ML", full=True, raw=raw3); im = issuer(gm, rm, full_source=ExactSrc(), durable=store3); pm = im.issue("rq1", subs(False), query_asof=15)
    ic, gc = warm(raw3, store3, consumer="ML"); rr = ic.retrieve_committed("rq1")
    with pytest.raises(Refusal) as e: ml(ic, gc, rr, om[0])
    assert e.value.code == "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD"                                              # ML: held at the same readback, before any ML effect
    with pytest.raises(Refusal) as e: ml(im, gm, dataclasses.replace(pm, package_hash="0"), om[0])
    assert e.value.code == "CONSUMER_RESPONSE_PACKAGE_NOT_THE_ISSUED_ONE"                                              # positive-control route, mismatching package
    with pytest.raises(AttributeError) as e: ml(im, gm, pm, om[0])
    assert "check_binding_request" in str(e.value)      # BOUND (BATCH 100): the matching package passes the package boundary (readback) and the call then stops at the FIXTURE `object()` authority. This control proves ONLY that `readback` accepted the package; it proves nothing about ML authority checks, row building, binding or writes, which are other owners' tests

def test_genuine_batch96_full_record_is_retrieved_unchanged_on_a_fresh_instance_while_verified_use_stays_held():
    raw, store, d = load_old("governed_matching_full"); before = dict(store.d); rawb = dict(raw._d)
    for src in (None, Down(), Counting({POL: "X"})):
        iss, g2, calls = cold(raw, store, rp=GOV, src=src); r = iss.retrieve_committed("rq1")
        assert json.loads(json.dumps(dataclasses.asdict(r.package))) == d["package"] and r.record_format == "NO_MARKER" and r.verified is False
        assert calls == [] and g2.final_store.evaluations == 0 and getattr(src, "n", 0) == 0 and store.d == before and raw._d == rawb
    assert code(cold(raw, store)[0].readback, "rq1", "FW", r.package, CTX) == "RESPONSE_ISSUE_FULL_SOURCE_NOT_SUPPLIED_HELD" and store.d == before          # verified/fresh use needs its evidence
    iss = old_issuer(raw, store, GOV, True); p = iss.recover("rq1")                                              # with the evidence present it still replays as before (replay-only, not verified)
    assert iss.policy_status("rq1") == RI.REPLAY_ONLY and iss.readback("rq1", "FW", p, CTX) is p and store.d == before
    for n in ("governed_matching", "governed_conflicting", "ungoverned"):                                         # minimal / other earlier-writer records are retrievable too, as committed
        raw, store, d = load_old(n); r = cold(raw, store, rp="rp" if n == "ungoverned" else GOV)[0].retrieve_committed("rq1"); assert json.loads(json.dumps(dataclasses.asdict(r.package))) == d["package"]

def test_retrieval_keeps_the_identity_integrity_and_ownership_checks():
    raw, store, p, g, outs = current_full(); k = "issue/package/rq1"; good = store.d[k]; rec = json.loads(good[0])
    def put(r, rehash=True):
        r = dict(r); r.pop("check", None)
        if rehash: r["check"] = H(r)
        else: r["check"] = "00"
        store.d[k] = (RI._enc(r), 1); return cold(raw, store)[0]
    assert code(cold(raw, Mem())[0].retrieve_committed, "rq1") == "CONSUMER_RESPONSE_NOT_ISSUED"
    assert code(RI.ResponseIssuer(gateway=g, registry=g.request_manifests, hasher=H, content_of=content, successor_of=lambda f, v: None, formula_identity_of=lambda e: None, resolver_policy=GOV, label_access_classes=LA, missingness_behaviors=MB).retrieve_committed, "rq1") == "CONSUMER_RESPONSE_NOT_ISSUED"      # no durable store
    assert code(put(rec, rehash=False).retrieve_committed, "rq1") == "DURABLE_ISSUE_RECORD_CORRUPT"                 # self-check
    bad = json.loads(good[0]); bad["package"]["resolver_policy_hash"] = "TAMPERED"; assert code(put(bad).retrieve_committed, "rq1") == "DURABLE_ISSUE_RECORD_CORRUPT"      # package hash, even with a re-computed record check
    bad = json.loads(good[0]); bad["request_id"] = "other"; assert code(put(bad).retrieve_committed, "rq1") == "DURABLE_ISSUE_RECORD_CORRUPT"
    bad = json.loads(good[0]); bad["package"]["instrument"] = "EURUSD"; bad["package"]["package_hash"] = H(content(CR_PKG(**{a: _t2(b) for a, b in bad["package"].items()}))); assert code(put(bad).retrieve_committed, "rq1") == "DURABLE_ISSUE_RECORD_CORRUPT"      # package/manifest identity
    bad = json.loads(good[0]); bad["sub_ids"] = []; assert code(put(bad).retrieve_committed, "rq1") == "DURABLE_ISSUE_RECORD_CORRUPT"
    for mk in ({"id": "00", "format": 2}, {"id": POL.target_id.hex(), "format": 3}, "x"):
        bad = json.loads(good[0]); bad["governed_resolver_policy"] = mk; assert code(put(bad).retrieve_committed, "rq1") == "DURABLE_ISSUE_RECORD_CORRUPT"
    store.d[k] = good; i, g2, c = cold(raw, store)                                                                 # ownership: a DIFFERENT manifest already registered for this id
    i._r.register("rq1", man("FW", False, True, policy="other-policy")) if False else i._r._m.__setitem__("rq1", dataclasses.replace(man("FW", False, True), policy="other"))
    assert code(i.retrieve_committed, "rq1") == "RESPONSE_ISSUE_RETRIEVED_MANIFEST_NOT_THE_REGISTERED_ONE"
def _t2(v): return RI._t(v)
