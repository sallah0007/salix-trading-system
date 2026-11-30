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
from .test_r56_consumer_request import H
from .test_r56_feature_view_durable import enc, dec
from .r56_consume_world import GRANTS, summ
from .test_r53_ml_view_in_consumer_path import ident
approve_test_adapter(FileObjectStore)
PIN_KEY = "TESTREQ/view-pin/fv-1"        # labelled TEST request evidence, not a canonical wire/principal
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
    def consume(tag, bind, e, o, **k):
        pth = CP.MLConsumerPath(gateway=co.gateway, final_store=co.gateway.final_store, authority=auth, generations=reg, writer=wf, tables=GTAB)
        j = MI_.joins(None, e, bind, "D1", "G1", reg.manifest_of("G1"), reg)
        kw = dict(row_id="row-" + tag, generation_ref=R("gen"), generation_manifest_id="G1", event=ev(100), request_start_ts=100, fence=10, eligibility_reason=NONE_, exclusion_reason_for_missing=lambda x: EXCL, health=HF.ml_supplier(e, "D1"), catalog_snapshot={(e.feature_id.hex(), e.feature_version): ("d", "f", "g")})
        kw.update(k)
        assert dsr.manifest("D1") is not None, "recovered dataset registry holds no D1"
        return pth.consume("w", dsr.manifest("D1"), e, o, "ml-" + tag, joins=j, **kw)
    def run(name, f):
        try: out[name] = summ(f())
        except Refusal as e: out[name] = {"refused": e.code}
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
    print(json.dumps(out))
def main(d, mode):
    try: worker(d, mode)
    except Refusal as e: print(json.dumps({"fatal_refused": e.code}))
    except Exception as e: print(json.dumps({"fatal": type(e).__name__, "msg": str(e)[:300]}))
if __name__ == "__main__": main(*sys.argv[1:3])
