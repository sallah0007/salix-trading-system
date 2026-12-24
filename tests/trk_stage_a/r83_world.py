"""R83 test support: builds the r81_world through the OPT-IN `SimStrictRoute` (supplied owning-path ports). Imports tests; the implementation under `stage_a/` imports NO test file."""
import dataclasses as dc
from stage_a.candidate_s3a import sim_route as SR
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage.authority_class import SimulationStore
from stage_a.tracker import row_publication as RP, accepted_manifest as AM
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from . import r81_world as W, test_r53_row_route_delivery as RR
from .test_r81_value_chain import _Base
from .test_r53_row_acceptance import T, FX, kw as rkw, SCHEMA, enc, dec, step_fn, H as RH
from .test_r53_row_route_delivery import R, I

from stage_a.tracker import sim_value_chain as V

class RouteWorld(_Base):
    def setUp(self):
        super().setUp(); self.rights = lambda key, f, av, asof: V.RightsEvidence("ALLOWED", 0, "rights-syn-1", None, 1)          # a VERSIONED supplied rights evidence (the strict use basis requires a version)
    def make(self, tag="B", n="a", step=0, pending=True, ledger_store=None):
        """-> (route, row_hashes) ; the route's ports are the world's actual owning calls"""
        fk, co = self.o[tag][0], self.o[tag][1]; mh = AM.read_accepted_manifest(self.a.rig.journals.journal(fk.namespace()), self.a.rig.store, fk).manifest_hash
        fixed = dict(FX, feature_id=RR.FA if tag == "A" else RR.FB, feature_version=fk.feature_version, quant_manifest_hash=bytes.fromhex(mh), instrument_id=I, timeframe_id=I, materialization_version="mrow")
        self.rc = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), self.rows); self.ph = None; self.hashes = []; self.row_tag = tag
        rp = RP.RowPublication(co._path, self.a.rig.journals, self.rows, T, self.a.rig.store); ch = self.chain_obj(strict=True)
        def commit(i, d, v):
            ref, hh = ch.row_ref(d, i, v); k = dict(rkw(i, origin=self.ph is None), event_time=30 + i); k["input_refs_and_hashes"] = ((ref, hh),)
            row, rc = self.rc.step(step_fn, self.ph, {"x": v}, **k); self.ph = rc.row_hash; self.hashes.append(rc.row_hash); self.chain.setdefault(tag, []).append((row, rc)); return rc.row_hash
        def published(h):
            pub = co._path.published_row_for(h); auth, _ = rp.authoritative_inputs(fk, h, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol")); return pub, auth, self.rows.load(h)
        def deliver(kind, d, v, snapshot, intent=None):
            o = self.consume(tag, n, intent.step, snapshot=snapshot, which=(kind.lower(),), pending=pending, intent=intent)[kind.lower()]
            if isinstance(o, Exception): raise o
            return o
        def receipt(kind, d, o):
            rid = ("fw-" if kind == "FW" else "ml-") + n; fs = co.gateway.final_store; e = o.entry if kind == "FW" else o.bindings[0].entry
            return any(getattr(so, "request_id", None) == rid and so.entry.published_projection_bits == e.published_projection_bits and so.entry.canonical_transition_ref == e.canonical_transition_ref for _, so in fs.outcomes())
        def intent_fields(kind):
            """SUPPLIED synthetic owning-path selectors of the consumer request the route is about to make (request id, FinalResolutionIdentity parts, instrument/timeframe ids, fence); the GATEWAY compares them with the actual call"""
            i = W.FI(kind, ("M-" if kind == "FW" else "D-") + n, "XAUUSD", "W" + n)
            return dict(request_id=("fw-" if kind == "FW" else "ml-") + n, consumer_id=i.consumer_id, scope=i.scope, binding_id=i.manifest_or_dataset_binding_id, window_fence_id=i.window_fence_id, instrument_id=I, timeframe_id=I, fence=W.FENCE)
        def stored_outcome(kind):
            """read-only owning lookup: the Gateway final store's stored outcome for this window identity (None when none is stored); never evaluates"""
            return co.gateway.final_store.outcome_for(W.FI(kind, ("M-" if kind == "FW" else "D-") + n, "XAUUSD", "W" + n))
        def row_projection(h): return self.rows.load(h).published_projection_bits
        def replay(kind, d, v, snapshot): return self.consume(tag, n, step, snapshot=snapshot, which=(kind.lower(),), pending=False)[kind.lower()]
        self.ledger = SR.PinLedger(ledger_store or SimulationStore(InMemoryObjectStore()))
        return SR.SimStrictRoute(ch, self.ledger, dict(commit_row=commit, accept_row=lambda h: self.accept(h), publish_row=lambda h: self.publish(tag, self.hashes.index(h)), published=published, deliver=deliver, receipt=receipt, replay=replay, intent_fields=intent_fields, row_projection=row_projection, stored_outcome=stored_outcome))
    def go_route(self, steps=((("P1", 110.0, 3.0, 8, 20)),), tag="B"):
        """supplied raw observations -> Core (admit) -> route.derive -> evaluate -> record -> accept -> publish; leaves the world ready for route.use"""
        r = self.make(tag); out = []
        for i, (bar, x, y, av, fence) in enumerate(steps):
            self.admit(bar, x, y, av); self.admit("P4", 1.0, 1.0, 5, "H4"); d = r.derive(fence); v, _ = r.evaluate(d); h = r.record(i, d, v); r.accept(d, v, h); r.publish(d, v, h); out.append((d, v, h))
        self.o[tag][1]._gf = lambda proj, c=self.c, rw=self.a.raws[tag]: RR._gw(proj, c, rw); self.res = self.o[tag][1].recover_publication(self.o[tag][0]); self.wire(tag); return r, out
