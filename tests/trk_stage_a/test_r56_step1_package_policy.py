"""Step 1 (Manager verdict on Batch 96; Registry s12 'the response identifies the resolver policy actually used'; adopted P6): a NEW GOVERNED response package takes its resolver-policy ID (and the key for the full-response resolver-policy hash) from the exact policy reference carried by the stored sub-outcomes, the issuer's configuration may only AGREE with it,
and conflicting configuration, disagreeing governed references or mixed governed/ungoverned provenance never produce, save or serve a governed package. The legacy ungoverned route is unchanged. SYNTHETIC fixtures only: no hash format, D13 value, provider, clock or registry instance is admitted."""
import dataclasses, json, unittest
import pytest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G, durable_final_store as D, response_issue as RI, resolver_policy as RP
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.fw import outcome_desk as OD
from stage_a.ml import receiver as MLR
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
def restarted(raw, fk):
    """A new process: new Gateway, durable final store recovered, outcomes re-read through the ordinary retry (stored, zero evaluations), then a NEW EMPTY manifest registry."""
    g2 = TB._gw(); g2.final_store = D.DurableFinalResolutionStore(raw); g2.final_store.recover()
    g2.resolve_window("rq1", FI("FW", "M1", "XAUUSD", "W1"), TB._entry(), TB.I, TB.I, 3, 10, TB._health()); assert g2.final_store.evaluations == 0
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
