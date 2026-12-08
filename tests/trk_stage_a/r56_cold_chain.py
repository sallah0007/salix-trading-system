"""R56 ONE-WORKER COLD CHAIN (NOT a test module). `Parent` seeds ONE shared TEST FileObjectStore directory: the separated-child accepted feature, committed SIM status + row publications, accepted/published rows, a journal-backed Tracker Core (health/ancestry/association), the durable final-resolution store, durable ML registries/claims and the durable FeatureViewStore. `worker(d, mode)` runs in a SEPARATE OS process
that receives ONLY the directory (plus labelled static code/SUPPLIED profile below): it replays the Core from its journal, rebuilds the owning stores/journals/publication path over the directory, cold-recovers the publication (`Composition.recover_publication`), reads the view back from its durable record, recovers the ML registries/claims, re-reads the stored windows through the durable final store and calls the ACTUAL
`MLConsumerPath.consume(feature_view=...)`. NO world_obj/_feature, no retained parent object, no manual view re-registration. SUPPLIED/static (not durable, unqualified): the test code profile (table/schema/spec constants), grants labels, the test codec for the view, resolver lambdas that read the RECOVERED stores, the instrument/timeframe labels. The snapshot composition IS replayed (snap-core journal -> real snapshot_carrier -> `snapshot=`), but its manifest/held relation is the SUPPLIED test one. The six-join evidence is only PARTLY recovered: J4/J5 come from the recovered generation state and the dataset manifest is read from the recovered registry (`dsr.manifest`); J1/J2/J3/J6 (hash/ds-f-g/event/family literals), `catalog_snapshot` and `HF.ml_supplier` health are re-SUPPLIED fixture literals, NOT recovered facts. The view pin (`expected_replay_identity`) is REQUIRED for the exact route (missing/undecodable -> exact not consumed, state reported) and is persisted as labelled TEST request evidence under TESTREQ/ and read back. `legacy_same_feature_no_view` is the SAME feature FB/mom4/D1/G1 consumed WITHOUT a view; it is not an independent unrelated feature. NOT covered here: the issuer/H1/H2 request path, deleted (missing) row/transition negatives."""
import dataclasses as dc, json, sys
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.ml import consumer_path as CP, durable_ml as DML, tracker_ml_contract as TM
from stage_a.storage.file_object_store import FileObjectStore
from stage_a.storage.authority_class import SimulationStore, approve_test_adapter
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.core.tracker_core import TrackerCore
from stage_a.identifiers import Scope, FeatureKey
from stage_a.tracker import composition as CO, sim_publication_path as SP, row_acceptance as RA, accepted_manifest as AM
from stage_a.tracker.materialization import row_store as RS
from . import health_fixtures as HF
G.SimulatedGateway.legacy_fixture_scope = "TEST_LEGACY_FIXTURE_SCOPE_PRE_REV1"      # BATCH 103: this child process builds pre-settlement fixture Gateways; the scope is explicit and labelled (the package conftest cannot reach a subprocess)
from .fixtures import Rig
from .test_boundaries import I, _entry, R
from .test_r43_ml_integration import MLIntegration as MI_, NONE_, EXCL
from .test_r37_sim_publication_path import SPEC
from .test_r38_composition import RES
from .test_r41_separated_caller import FB
from .test_r53_row_route_delivery import GTAB, _gw
from .test_r53_row_acceptance import T as RT
from .test_r29_generation_lifecycle import ev
from .test_r26_snapshot import REG
from .test_r24_core import facts
from stage_a.tracker import snapshot_carrier as SC
from .test_r44_snapshot_carrier import HI
from .test_r56_consumer_request import H, req
from .test_r56_response_issue import registry as _registry, issuer as _issuer, CTX as RCTX
from .r56_consume_world import MLF
from stage_a.gateway import binding_registry as BR, context_delivery as CD, consumer_request as CRQ, response_issue as RI
from stage_a.gateway import durable_final_store as DF
from stage_a.ml import revocation_currentness as RCG, consumption_claim as CCL
from stage_a.ops.context_delivery_wiring import store_resolver
from stage_a.context.event_context_store import EventContextStore as ECS
from .test_r55_stored_context_route import enc as cenc, dec as cdec, ident as cident, cols as ccols, validator as cvalid
from .test_r55_consumer_context_path import mlh1
from .test_r56_feature_view_durable import enc, dec
from .r56_consume_world import GRANTS, summ
from .test_r53_ml_view_in_consumer_path import ident
approve_test_adapter(FileObjectStore)
from .test_r37_sim_publication_path import supplied as _supplied
FA_ID = _supplied().feature_id
FKC = FeatureKey(Scope("XAUUSD", "H4"), "mom5", "1"); FC_ID = b"C" * 16        # a third, USABLE separate feature (no required upstream)
H1_KEY = "TESTREQ/h1/I1"; PKG_KEY = "TESTREQ/package/I1"; FACT_BIND = dict(requirement="REQUIRED", daily_ident="D", event_idents=["E1"], window_start=1, window_end=9)
def ctx_store(fs): return ECS(fs, encode=cenc, decode=cdec, identity_of=cident, columns_of=ccols, semantic_validator=cvalid)       # the EXISTING EventContextStore over the SHARED store (labelled SUPPLIED test codec/validator; stored facts are the TEST evidence)
def h2_from(fs, h1): return CD.bind_event_context(store_resolver(ctx_store(fs)), h1, **FACT_BIND)["h2"]
def req_manifests(gw):
    rm = _registry(); rm._fk = lambda x: (x.feature_id.hex(), int(x.feature_version)); gw.request_manifests = rm; return rm
PIN_KEY = "TESTREQ/view-pin/fv-1"        # labelled TEST request evidence, not a canonical wire/principal
FACTS_KEY = "TESTREQ/consume-facts/v1"; FKA = FeatureKey(Scope("XAUUSD", "H4"), "mom3", "1")   # facts are stored per consumed feature under FACTS_KEY + "/" + feature_id.hex(); FKA = the DISTINCT second feature (mom3)     # labelled SUPPLIED TEST request evidence (the join/catalog/health FACT INPUTS); persisting an assertion does not qualify it
def facts_record(fid=None, ver=None):
    """The SUPPLIED fact inputs a consume request carries (values are the fixture's, now PERSISTED and READ BACK, not re-typed in the worker)."""
    return {"feature_id": (fid if fid is not None else FB).hex(), "feature_version": ver if ver is not None else FK.feature_version, "dataset": "D1", "generation": "G1",
            "j1": {"dataset_manifest_hash": "h-D1"}, "j2": {"definition_hash": "d", "formula_hash": "f", "graph_hash": "g", "closure_ref": "c"}, "j3": {"EVIDENCE_REF": "ev"},
            "j6": {"family_ref": "fam", "ledger_ref": "l", "ledger_version": "1", "ledger_hash": "lh", "consulted_available_asof": 5}, "catalog": ["d", "f", "g"],
            "health": {"kind": "ML", "closure": [(fid if fid is not None else FB).hex()], "deps": {(fid if fid is not None else FB).hex(): []}, "failed": [], "unread": []}}
class FactsHeld(Exception): pass
def load_facts(fs, e):
    """Recovered record or FactsHeld(state). Missing / unparseable / wrong shape / FOREIGN (names another feature, version, dataset or generation) is HELD - never a default fixture substitute."""
    g = fs.get(FACTS_KEY + "/" + e.feature_id.hex())
    if g is None: raise FactsHeld("MISSING")
    try: r = json.loads(g[0].decode("utf-8")); assert isinstance(r, dict) and all(k in r for k in ("feature_id", "feature_version", "dataset", "generation", "j1", "j2", "j3", "j6", "catalog", "health"))
    except Exception: raise FactsHeld("MALFORMED")
    if (r["feature_id"], r["feature_version"], r["dataset"], r["generation"]) != (e.feature_id.hex(), e.feature_version, "D1", "G1"): raise FactsHeld("FOREIGN")
    return r
def joins_from(r, e, bind, gid, gm, reg):
    return {"J1_DATASET_MANIFEST": {"binding_id": bind, "dataset_manifest_id": r["dataset"], "dataset_manifest_hash": r["j1"]["dataset_manifest_hash"]},
            "J2_INCLUDED_FEATURES": [dict(feature_id=e.feature_id.hex(), feature_version=e.feature_version, **r["j2"])], "J3_BIND_TIME_HEALTH": dict(r["j3"]),
            "J4_GENERATION_COMPONENTS": {"manifest_id": gid, "manifest_hash": gm.manifest_hash, "components": dict(gm.components)},        # J4/J5 from the RECOVERED generation state
            "J5_LIFECYCLE_LEDGER": {"manifest_id": gid, "manifest_hash": gm.manifest_hash, "epoch": reg.epoch}, "J6_RESEARCH_FAMILY_EXPOSURE": dict(r["j6"])}
def health_from(r, e):
    from stage_a.fw import lanes as LN
    from stage_a.tracker.health_wiring import make_supplier as HS
    h = r["health"]; cl = tuple(bytes.fromhex(x) for x in h["closure"]); deps = {bytes.fromhex(k): tuple(bytes.fromhex(x) for x in v) for k, v in h["deps"].items()}
    m = LN.ConsumerManifest(r["dataset"], h["kind"], cl)
    return HS({r["dataset"]: m}, deps, (lambda f=tuple(h["failed"]): f), tuple(h["unread"]))                                    # the EXISTING make_supplier over RECOVERED fact inputs
FK = FeatureKey(Scope("XAUUSD", "H4"), "mom4", "1")        # SUPPLIED label (the test feature); version re-checked against the recovered accepted manifest
L = lambda fs, p: DML.EventLog(fs, p, H)
def registries(fs, fresh):
    if fresh:
        dsr = DML.DurableDatasetRegistry({"w"}, "TEST-GRANT-LABEL", L(fs, "ml/ds")); reg = DML.DurableGenerationRegistry(L(fs, "ml/gen")); wf = DML.DurableGenerationAuthority(reg, GRANTS, "TEST-LABELS-NOT-PRINCIPALS", L(fs, "ml/wf")); claims = DML.DurableClaimLedger(L(fs, "ml/claims")); auth = DML.DurableDatasetAuthority(dsr, reg, L(fs, "ml/union"), claims)
    else:
        dsr = DML.DurableDatasetRegistry.recover(L(fs, "ml/ds"), {"w"}, "TEST-GRANT-LABEL"); reg = DML.DurableGenerationRegistry.recover(L(fs, "ml/gen")); wf = DML.DurableGenerationAuthority.recover(reg, GRANTS, "TEST-LABELS-NOT-PRINCIPALS", L(fs, "ml/wf"))
        claims = DML.DurableClaimLedger.recover(L(fs, "ml/claims"), allow_empty=True); auth = DML.DurableDatasetAuthority.recover(dsr, reg, L(fs, "ml/union"), claims=claims)
    return reg, wf, dsr, auth
def core_over(store, writer):
    j = ObjectStoreJournal(store, "core-ml", writer); j.acquire_epoch(); return TrackerCore(j, simulation=True)
def snap_core(store, writer):
    j = ObjectStoreJournal(store, "snap-core", writer); j.acquire_epoch(); return TrackerCore(j, simulation=True, timeframes=REG())
def snap_put(c, tf, bar, av, v): f = facts(timeframe=tf, bar_identity=bar); c.admit_observation(f, ("p-" + bar).encode(), av, v)
def snap_keys(c): return {n: c.obs_key(facts(timeframe=tf, bar_identity=n)) for n, tf in (("P4", "H4"), ("P1", "H1"))}
def snap_compose(c, fence=100):
    """The consumer's SNAPSHOT QUERY (static/SUPPLIED label inputs: instrument, fence, parents, watermarks, held inputs) over a Core's journaled sealed observations; the manifest is DERIVED from the Core's own records by the real snapshot_carrier. Returns the `snapshot=` dict."""
    k = snap_keys(c); r = SC.resolve_and_bind(c, instrument="XAUUSD", query_asof=fence, fence=fence, member_keys=[k["P4"], k["P1"]], parents_by_tf={"H4": [(k["P4"], True)], "H1": [(k["P1"], True)]}, watermark_source={"H4": 9, "H1": fence}.get, timeframe="H1", held_inputs=HI)
    d = dict(core=c, resolved_manifest_hash=r["resolved_manifest_hash"], instrument_of=lambda b: "XAUUSD" if b == I else None, timeframe_of=lambda b: "H1" if b == I else None)
    if r["manifest"] is not None: d["manifest"] = r["manifest"]
    return d, r["state"]
def worker(d, mode):
    """Everything below is derived from the directory `d` only."""
    fs = FileObjectStore(d); rig = Rig(store=fs); core = core_over(rig.store, "wW")                                  # Core = pure replay of its journal
    journal = rig.journals.journal(FK.namespace()); am = AM.read_accepted_manifest(journal, rig.store, FK); mh = am.manifest_hash
    sj = ObjectStoreJournal(rig.store, "SIMPUB-XAUUSD-mom4", "wW"); sj.acquire_epoch(); path = SP.SimulationPublicationPath(rig.store, journal, sj, SPEC)
    co = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=core, path=path, gateway_factory=lambda proj: _gw(proj, core, fs), l2_scope_resolver=RES)
    co.recover_publication(FK)                                                                                      # committed status + rows from the path, NEW gateway, durable final store recovered
    reg, wf, dsr, auth = registries(fs, False)
    st = TM.FeatureViewStore({"ml-writer"}, durable=(fs, enc, dec)); rows = RS.PendingRowStore(rig.store, RT)
    ver = FK.feature_version; fid = FB
    def row_ns(h): return RA.row_namespace(rows.load(h))
    def avail(h):
        jj = rig.journals.journal(row_ns(h)); return [json.loads(r.body_json)["available_asof"] for r in jj.read_from(1) if json.loads(r.body_json)["row_content_hash"] == h][-1]
    def bridge(ref):                                                                                              # committed ROW_ACCEPTED record the transition ref names, over EVERY row namespace the recovered view declares
        if getattr(ref, "ref_type", None) != "CANONICAL_TRANSITION_REF": return None
        m = st.get("fv-1")
        for n_ in sorted({row_ns(h) for _f, h in (m.rows if m else ())}):
            jj = rig.journals.journal(n_)
            for r_ in (jj.read_from(1) if jj.head().seq else []):
                if r_.record_hash == ref.target_id.hex():
                    b_ = json.loads(r_.body_json); rw = rows.load(b_["row_content_hash"])
                    return (b_["row_content_hash"], rw.materialization_version, rw.step_index) if b_["transition_hash"] == ref.target_hash.hex() and RA.VERSION_TAG.encode() == ref.target_version else None
        return None
    res = dict(accepted_hash=lambda f, v: mh if (f, v) == (FK.feature_id, FK.feature_version) else None, row_availability=avail, row_scope=lambda h: (I.hex(), I.hex()), row_fit_ref=lambda h: None, eligible=lambda *x: True, identity_fn=ident,
               row_owner=lambda h: (FK.feature_id, rows.load(h).feature_version, rows.load(h).quant_manifest_hash.hex()) if rows.load(h).feature_id == FB else None, lineage_of=lambda f, v: {"SRC/close"}, target_known=lambda t, h: True, split_policy=lambda sp: True)
    pin_g = fs.get(PIN_KEY); pin = None; pin_state = "OK"                                                         # the ORIGINALLY requested identity, persisted by the parent as labelled TEST request evidence; the EXACT-view route REQUIRES it (a lost record must not silently turn the request into the legacy no-pin path)
    if pin_g is None: pin_state = "MISSING"
    else:
        try: pin = pin_g[0].decode("utf-8")
        except Exception: pin_state = "MALFORMED"
    fv = dict(store=st, manifest_id="fv-1", resolvers=res, symbol_of=lambda f: FK.feature_id if f == FB else None, row_of_transition=bridge, **({} if pin is None else {"expected_replay_identity": pin}))
    # (the legacy_same_feature_no_view path below never uses fv and is unchanged)
    out = {"exact_pin_state": pin_state, "recovered": {"core_head": core._j.head().seq, "accepted_manifest_hash": mh}}
    try: mv = st.get("fv-1"); out["recovered"]["view_rows"] = None if mv is None else len(mv.rows)
    except Refusal as e: mv = None; out["recovered"]["view_error"] = e.code
    def window(step, tag, bind, proj_from=None):
        e = _entry(fid=FB, ver=ver)
        if proj_from is not None: e = dc.replace(e, expected_projection=rows.load(proj_from).published_projection_name)
        health = core.gateway_health(FK.key(), ver, 12, R("hl-" + tag), 11, binding=G.HealthBinding(FB, ver, I, I), require_ancestry=True)
        return e, co.gateway.resolve_window("ml-" + tag, FI("ML", bind, "XAUUSD", tag), e, I, I, step, 60 if proj_from is not None else 20, health)
    def consume(tag, bind, e, o, co_=None, iss=None, cur=None, **k):
        co_ = co_ or co; pth = CP.MLConsumerPath(gateway=co_.gateway, final_store=co_.gateway.final_store, issuer=iss, authority=auth, generations=reg, writer=wf, tables=GTAB, currentness=cur)
        fr = load_facts(fs, e); j = joins_from(fr, e, bind, "G1", reg.manifest_of("G1"), reg)                       # J1/J2/J3/J6 from the PERSISTED fact record; J4/J5 from the recovered generation registry
        kw = dict(row_id="row-" + tag, generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, health=health_from(fr, e), catalog_snapshot={(e.feature_id.hex(), e.feature_version): tuple(fr["catalog"])})
        kw.update(k)
        assert dsr.manifest("D1") is not None, "recovered dataset registry holds no D1"
        return pth.consume("w", dsr.manifest("D1"), e, o, "ml-" + tag, joins=j, **kw)
    def run(name, f):
        try: out[name] = summ(f())
        except Refusal as e: out[name] = {"refused": e.code}
        except FactsHeld as e: out[name] = {"facts_held": str(e)}
        except Exception as e: out[name] = {"exc": type(e).__name__, "msg": str(e)[:160]}
    hs = [h for _f, h in (mv.rows if mv else ())]
    if not hs:                                                                                                   # view unavailable: the window's row is still found from the recovered ROW store (mrow = the consumed materialization version)
        for k in fs.list_prefix("SIMULATION/pending-row/"):
            try:
                h = k.rsplit("/", 1)[1]
                if rows.load(h).materialization_version == "mrow": hs.append(h)
            except Exception: pass
        hs.sort()
    e_ex = o_ex = None
    try: e_ex, o_ex = window(0, "E", "BIND-E", proj_from=hs[0]); out["exact_window"] = type(o_ex).__name__
    except Exception as e: out["exact_window"] = {"exc": type(e).__name__, "msg": str(e)[:160]}
    e_lg = o_lg = None
    try: e_lg, o_lg = window(3, "B1", "BIND-B1"); out["legacy_window"] = type(o_lg).__name__
    except Exception as e: out["legacy_window"] = {"exc": type(e).__name__, "msg": str(e)[:160]}
    try: sc = snap_core(rig.store, "wW"); snap, sst = snap_compose(sc); out["snapshot_state"] = sst; out["snapshot_hash"] = snap["resolved_manifest_hash"]
    except Refusal as e: snap = None; out["snapshot_state"] = {"refused": e.code}
    except Exception as e: snap = None; out["snapshot_state"] = {"exc": type(e).__name__, "msg": str(e)[:160]}
    exact_ok = pin_state == "OK"                                                                                 # exact requested-view route only; missing/undecodable pin -> NOT consumed (request continuity lost), never reinterpreted as legacy
    if exact_ok and o_ex is not None and snap is not None: run("exact_snapshot", lambda: consume("E", "BIND-E", e_ex, o_ex, feature_view=fv, snapshot=snap))
    if exact_ok and o_ex is not None: run("exact", lambda: consume("E", "BIND-E", e_ex, o_ex, feature_view=fv)); run("exact_again", lambda: consume("E", "BIND-E", e_ex, o_ex, feature_view=fv))
    if o_lg is not None: run("legacy_same_feature_no_view", lambda: consume("B1", "BIND-B1", e_lg, o_lg))
    # ---- ISSUER / H1 / H2 on THIS recovered chain: H1 (the ORIGINAL requested consumer lane) and the issued ResponsePackage are persisted TEST request evidence; H2 is rebuilt by the EXISTING EventContextStore semantic-use path from the RECOVERED stored facts; FinalBindingRegistry(fs) and ResponseIssuer recover over THIS recovered gateway
    try:
        h1g = fs.get(H1_KEY); pkgg = fs.get(PKG_KEY)
        if h1g is None or pkgg is None: out["issuer_c1"] = {"request_evidence_held": "MISSING:" + ("h1" if h1g is None else "package")}
        else:
            h1 = json.loads(h1g[0]); gw = co.gateway; gw.binding_registry = BR.FinalBindingRegistry(fs); rm = req_manifests(gw); iss = _issuer(gw, rm, formula_identity_of=MLF, durable=fs); gw.final_store = DF.DurableFinalResolutionStore(fs, expected_commit=lambda rid, ident: rid in iss.issued_sub_request_ids()); gw.final_store.recover(); h2 = h2_from(fs, h1); ev0 = gw.final_store.evaluations
            hb = G.HealthBinding(FB, ver, I, I); eC = _entry(fid=FB, ver=ver); hC = core.gateway_health(FK.key(), ver, 12, R("hl-I1"), 11, binding=hb, require_ancestry=True)
            oC = gw.resolve_window("ml-I1", FI("ML", "BIND-I1", "XAUUSD", "I1"), eC, I, I, 3, 20, hC, consumer_h1=h1, context_h2=h2); out["issuer_c1_window"] = type(oC).__name__; out["issuer_c1_evaluations"] = gw.final_store.evaluations - ev0
            pkg = CRQ.ResponsePackage(**{k: RI._t(v) for k, v in json.loads(pkgg[0]).items()})
            run("issuer_c1", lambda: consume("I1", "BIND-I1", eC, oC, iss=iss, response_package=pkg, response_context=RCTX, consumer_h1=h1, context_h2=h2))
            # ---- CURRENTNESS gate over the RECOVERED registries (observations are issued by THIS process's gate over the recovered ledgers; SUPPLIED labelled TEST policy: values are NOT source values) + CONSUMPTION CLAIMS through the recovered ledger, same issuer/H1/H2 chain
            clock = [50]; gate = RCG.RevocationCurrentnessGate(datasets=auth._d, generations=reg, clock=lambda: clock[0], policy=RCG.CurrentnessPolicy(100, frozenset({"USE-REQ"}), frozenset({"USE-STALE"}), "SUPPLIED-TEST-POLICY-NOT-SOURCE-VALUES"))
            def icons(name, **k): run(name, lambda: consume("I1", "BIND-I1", eC, oC, iss=iss, response_package=pkg, response_context=RCTX, consumer_h1=h1, context_h2=h2, cur=gate, **k))
            obs = gate.observe("w", "USE-REQ", "D1", "G1"); icons("cur_ok", currentness_observation=obs, currentness_use="USE-REQ")
            # ---- R56 carried-evidence RECORDER through THIS recovered chain (issuer readback + H1/H2 pin + currentness gate + six joins over the recovered stores): sink records the decision; a raising sink refuses opted-in consumption with nothing consumed; the same call without a sink afterwards equals cur_ok (no local mutation)
            recs = []; icons("evid_ok", currentness_observation=obs, currentness_use="USE-REQ", carried_evidence_sink=recs.append)
            out["evid_ok_records"] = [json.loads(json.dumps(dc.asdict(r), default=lambda v: v.hex() if isinstance(v, bytes) else list(v))) for r in recs]
            def _down(r): raise RuntimeError("sink down")
            icons("evid_sink_raises", currentness_observation=obs, currentness_use="USE-REQ", carried_evidence_sink=_down)
            icons("evid_restored", currentness_observation=obs, currentness_use="USE-REQ")
            icons("cur_missing", currentness_observation=None, currentness_use="USE-REQ")
            icons("cur_foreign_use", currentness_observation=gate.observe("w", "USE-STALE", "D1", "G1"), currentness_use="USE-REQ")
            icons("cur_foreign_subject", currentness_observation=gate.observe("w", "USE-REQ", "D1", None), currentness_use="USE-REQ")
            icons("cur_unclassified", currentness_observation=obs, currentness_use="USE-X")
            clock[0] = 500; icons("cur_age", currentness_observation=obs, currentness_use="USE-REQ"); clock[0] = 50
            if mode == "drift":                                                                                   # the owning DATASET ledger advances AFTER the observation (another dataset registered and revoked through the durable registry)
                dsr.register("w", dc.replace(dsr.manifest("D1"), dataset_manifest_id="D2", manifest_hash="h-D2-TEST")); dsr.revoke("w", "D2", 60, "TEST", "TEST-AUTH"); icons("cur_drift", currentness_observation=obs, currentness_use="USE-REQ")
            try:
                cons = consume("I1", "BIND-I1", eC, oC, iss=iss, response_package=pkg, response_context=RCTX, consumer_h1=h1, context_h2=h2); bid = cons.binding_health["binding_id"]; m1 = dsr.manifest("D1"); out["claim_prior"] = len(auth._claims.claims()); out["claim_binding_is_h1_manifest_or_dataset_binding"] = bid == h1.get("MANIFEST_OR_DATASET_BINDING_ID"); out["claim_binding_is_h1_consumer_binding_id"] = bid == h1.get("CONSUMER_BINDING_ID")
                def claim(name, c):
                    n = len(auth._claims.claims())
                    try: auth.record_claim(c); out[name] = "RECORDED"
                    except Refusal as e_: out[name] = {"refused": e_.code}
                    out[name + "_ledger_delta"] = len(auth._claims.claims()) - n
                FL = CCL.FamilyLedgerRef("FAMILY-TEST-REF", "v1", "hash-test", 90)
                claim("claim_ok", CCL.ConsumptionClaim("CL-I1", bid, "D1", 100, True, m1.feed_era_id, FL)); claim("claim_again", CCL.ConsumptionClaim("CL-I1", bid, "D1", 100, True, m1.feed_era_id, FL))
                claim("claim_changed", CCL.ConsumptionClaim("CL-I1", bid, "D1", 101, True, m1.feed_era_id, FL)); claim("claim_foreign_binding", CCL.ConsumptionClaim("CL-X", "BIND-FOREIGN", "D1", 100, True, m1.feed_era_id, FL))
                claim("claim_unknown_manifest", CCL.ConsumptionClaim("CL-Y", bid, "D-NONE", 100, True, m1.feed_era_id, FL)); claim("claim_era_mismatch", CCL.ConsumptionClaim("CL-Z", bid, "D1", 100, True, "ERA-OTHER", FL))
                claim("claim_no_ledger_ref", CCL.ConsumptionClaim("CL-W", bid, "D1", 100, True, m1.feed_era_id, None))
            except Refusal as e_: out["claim_chain"] = {"refused": e_.code}
            except Exception as e_: out["claim_chain"] = {"exc": type(e_).__name__, "msg": str(e_)[:200]}
            out["h1_final"] = gw.binding_registry.final_payload(h1["CONSUMER_BINDING_ID"]) == json.loads(json.dumps(dict(h1)))
    except Refusal as e_: out["issuer_c1"] = {"refused": e_.code}
    except Exception as e_: out["issuer_c1"] = {"exc": type(e_).__name__, "msg": str(e_)[:240]}
    # ---- DISTINCT features through the ACTUAL consume (each: own composition/publication path recovered from the SAME directory, own window, own persisted facts). mom3 (FA) = EXCLUDED/required-upstream-not-delivered non-interference control; mom5 (FC) = a genuinely USABLE separate feature
    for tag, FKX, FX_, key, bind in (("A1", FKA, FA_ID, "distinct_feature", "BIND-A1"), ("C1", FKC, FC_ID, "usable_separate_feature", "BIND-C1")):
        try:
            sjx = ObjectStoreJournal(rig.store, "SIMPUB-XAUUSD-" + FKX.feature_id, "wW"); sjx.acquire_epoch(); jx = rig.journals.journal(FKX.namespace())
            cox = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=core, path=SP.SimulationPublicationPath(rig.store, jx, sjx, SPEC), gateway_factory=lambda proj: _gw(proj, core, fs), l2_scope_resolver=RES); cox.recover_publication(FKX)
            ex = _entry(fid=FX_, ver=FKX.feature_version); hx = core.gateway_health(FKX.key(), FKX.feature_version, 12, R("hl-" + tag), 11, binding=G.HealthBinding(FX_, FKX.feature_version, I, I), require_ancestry=True)
            ox = cox.gateway.resolve_window("ml-" + tag, FI("ML", bind, "XAUUSD", tag), ex, I, I, 3, 20, hx); out[key + "_window"] = type(ox).__name__
            run(key, lambda: consume(tag, bind, ex, ox, co_=cox))
        except Exception as e_: out[key] = {"exc": type(e_).__name__, "msg": str(e_)[:200]}
    out["distinct_window"] = out.get("distinct_feature_window")
    print(json.dumps(out))
def main(d, mode):
    try: worker(d, mode)
    except Refusal as e: print(json.dumps({"fatal_refused": e.code}))
    except Exception as e: print(json.dumps({"fatal": type(e).__name__, "msg": str(e)[:300]}))
if __name__ == "__main__": main(*sys.argv[1:3])
