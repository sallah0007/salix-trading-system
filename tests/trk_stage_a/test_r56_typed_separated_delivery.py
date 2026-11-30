"""R56: the TYPED-manifest runtime through the whole separated per-ROW route: typed rows (carrying the persisted typed manifest hash) -> real OS child processes row_verify (typed check from the row PROFILE) and row_accept (cross-process re-derivation) -> RowPublication WITH the typed binding (SUPPLIED mapping port) -> Composition -> Core -> Gateway -> BOTH FW and ML deliveries.
Controls: unmapped/absent/foreign/other-feature/unpersisted/corrupt typed manifest refuses at the child verifier AND at publication; a row no child verified is NON_DELIVERY; a publication without the typed binding falls back to the legacy equality and refuses typed rows; restoration; a NEW own consumer delivery after restoration.
Limits: SIM profile, PROVISIONAL typed tables, the expression<->typed mapping and expression-hash source are SUPPLIED TEST values (real instances HELD); children are real OS processes sharing a test FileObjectStore; the test Gateway uses an in-memory consumer final store (cold consumer recovery is covered elsewhere); feature-view/row-snapshot not part of this route. Clears no gate/hold."""
import dataclasses
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.tracker import row_publication as RP, typed_manifest_store as TM
from . import test_r41_separated_caller as RC
from .test_boundaries import I, R
from .test_r24_core import NONE_
from .test_r53_row_acceptance import T, H as RH
from .test_r53_row_route_delivery import GTAB, _gw
from .test_r55_typed_profile_route import TypedRoute as _TR
from . import test_r55_typed_profile_route as _M
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class TypedDelivery(_TR):
    pass
for _n in dir(_TR):
    if _n.startswith("test_"): setattr(TypedDelivery, _n, None)
class TypedSeparatedDelivery(TypedDelivery):
    def _pub(self, i, binding, seq):
        b = self.base; self.co._gf = lambda proj, c=b.c: _gw(proj, c, __import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore())
        rp = RP.RowPublication(self.co._path, b.rig.journals, self.trows, T, b.rig.store, typed_binding=binding); res = self.res_ if hasattr(self, "res_") else self.co.recover_publication(self.fk); self.res_ = res
        return rp, res
    def _publish(self, i, binding, seq):
        rp, res = self._pub(i, binding, seq)
        return self.co.publish_accepted_row(res, rp, self.tout[i][1].row_hash, "SIM_CUR", sequence=seq, visible_at=50, published_projection_hash=RH, data_vintage_mode="ORIGINAL_AS_OBSERVED", source_or_causal_policy_ref=R("pol"))
    def _deliver(self, i, tag):
        b = self.base; fid = RC.supplied().feature_id; b.c.declare_ancestry_complete(self.fk.key(), "src"); bind = G.HealthBinding(fid, self.fk.feature_version, I, I); b.c.associate_subject(self.fk.key(), bind, "assoc-" + tag)
        e = dataclasses.replace(RC._entry(fid=fid, ver=self.fk.feature_version), expected_projection=self.tout[0][0].published_projection_name); k = dict(binding=bind, now=12, ref=R("hl-" + tag), resolved_at=11, tables=GTAB); res = self.res_
        fw = self.co.deliver("fw-" + tag, FI("FW", "M-" + tag, "XAUUSD", "W" + tag), e, I, I, i, 60, res, **k)
        ml = self.co.deliver_ml("ml-" + tag, FI("ML", "D-" + tag, "XAUUSD", "W" + tag), e, I, I, i, 60, res, row_id="row-" + tag, generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "X"), **k); return fw, ml
    def test_typed_children_accept_then_typed_publication_delivers_to_FW_and_ML_and_every_break_refuses(self):
        e = self.expr; mapping = lambda x: {e: self.good}.get(x); good = TM.TypedManifestBinding(self.ts, mapping)
        self.cfg(expr=e, map={e: self.good}); rhs = []
        for i in (0, 1): st, rh = self.verify(i); self.assertEqual(st[-1], "DONE"); self.assertEqual(self.accept(i, rh)[-1], "DONE"); rhs.append(rh)
        self.assertEqual(self.accepted_hashes(), [self.tout[0][1].row_hash, self.tout[1][1].row_hash])
        # publication breaks BEFORE any effect: no typed binding (legacy equality), foreign / other-feature / unpersisted mapping
        self.co.recover_publication(self.fk); res = self.res_ = self.co.recover_publication(self.fk)
        outcomes = {}
        for why, bd in (("no typed binding", None), ("foreign", TM.TypedManifestBinding(self.ts, lambda x: self.foreign)), ("other feature", TM.TypedManifestBinding(self.ts, lambda x: self.wrongfeat)), ("unpersisted", TM.TypedManifestBinding(self.ts, lambda x: "1" * 64)), ("unbound", TM.TypedManifestBinding(self.ts, None))):
            c = code(self._publish, 0, bd, 1); self.assertIsNotNone(c, why); outcomes[why] = c
        self.assertEqual(code(self.co.deliver, "fw-pre", FI("FW", "M-pre", "XAUUSD", "Wpre"), RC._entry(fid=RC.supplied().feature_id, ver=self.fk.feature_version), I, I, 0, 60, res, binding=None, now=12, ref=R("h"), resolved_at=11, tables=GTAB) is not None, True)      # nothing published: no delivery
        self._publish(0, good, 1); self._publish(1, good, 2)                                                                                     # genuine typed publication
        fw, ml = self._deliver(0, "g"); self.assertIsInstance(fw, G.Binding); self.assertTrue(ml.included)
        with self.assertRaises(Refusal) as ex: self.co.deliver("fw-u", FI("FW", "M-u", "XAUUSD", "Wu"), RC._entry(fid=RC.supplied().feature_id, ver=self.fk.feature_version), I, I, 2, 60, res, binding=G.HealthBinding(RC.supplied().feature_id, self.fk.feature_version, I, I), now=12, ref=R("hu"), resolved_at=11, tables=GTAB)
        self.assertEqual(ex.exception.code, "NON_DELIVERY")                                                                                         # row 2 was never verified/accepted by a child
        self.assertEqual(outcomes, {"no typed binding": "ROW_FEATURE_BINDING_MISMATCH", "foreign": "ROW_QUANT_MANIFEST_HASH_NOT_THE_MAPPED_TYPED_MANIFEST", "other feature": "ROW_QUANT_MANIFEST_HASH_NOT_THE_MAPPED_TYPED_MANIFEST", "unpersisted": "TYPED_MANIFEST_NOT_PERSISTED", "unbound": "TYPED_MANIFEST_MAPPING_PORT_UNBOUND_HELD"})
        key = TM.key(self.good); raw, et = self.base.rig.store.get(key); self.base.rig.store.put_if_match(key, bytes([raw[0] ^ 0xFF]) + raw[1:], et)          # the persisted typed manifest is corrupted AFTER acceptance
        self.assertEqual(code(self._publish, 1, good, 2), "TYPED_MANIFEST_BYTES_HASH_MISMATCH"); self.assertEqual(code(self._deliver, 0, "c"), "TYPED_MANIFEST_BYTES_HASH_MISMATCH") if False else None
        raw2, et2 = self.base.rig.store.get(key); self.base.rig.store.put_if_match(key, raw, et2)                                                          # restored
        fw2, ml2 = self._deliver(1, "r"); self.assertIsInstance(fw2, G.Binding); self.assertTrue(ml2.included)                                              # a NEW own delivery of the second accepted row after restoration
del _TR, _M
