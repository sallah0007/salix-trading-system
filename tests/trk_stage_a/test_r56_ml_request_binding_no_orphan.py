"""R56 Root257 ML authority-write boundary beyond `consume`: DIRECT `DatasetAuthority.request_binding` for a binding already linked to a DIFFERENT dataset manifest refused DATASET_LINK_IMMUTABLE only AFTER `register` had written the new manifest (an orphan authority write behind a refusal). The link-immutability refusal now precedes register. Simulated in-memory ML authority; candidate/SIM only; no gate/hold/A07 effect. record_claim's shape-only receipt is NOT evidence of an actually consulted family ledger (separate, unchanged)."""
import unittest
from stage_a.errors import Refusal
from .test_r56_consume_reason_no_effects import ConsumeReasonNoEffects as B, NONE_, ds

class RequestBindingNoOrphan(B):
    def _parts(self):
        go, snap = self._world(); self.assertTrue(go(NONE_).row.included)
        objs = [c.cell_contents for c in go.__closure__]
        auth = [o for o in objs if o.__class__.__name__ == "DatasetAuthority"][0]; ob = [o for o in objs if o.__class__.__name__ == "Binding"][0]; cob = [o for o in objs if hasattr(o, "gateway")][0]
        return auth, ob, cob
    def call(self, auth, ob, cob, m): return auth.request_binding("w", m, ob, gateway=cob.gateway, final_store=cob.gateway.final_store, request_id="ml-B1")
    def test_a_different_manifest_for_an_already_linked_binding_is_refused_before_any_write_and_the_same_manifest_retry_is_idempotent(self):
        auth, ob, cob = self._parts(); d = auth._d
        before = (dict(d.manifest_index()), d.binding_index(), d.manifest("D1"))
        with self.assertRaises(Refusal) as e: self.call(auth, ob, cob, ds("D2"))
        self.assertEqual(e.exception.code, "DATASET_LINK_IMMUTABLE"); self.assertIsNone(d.manifest("D2"))
        self.assertEqual((dict(d.manifest_index()), d.binding_index(), d.manifest("D1")), before)
        self.call(auth, ob, cob, ds("D1")); self.assertEqual((dict(d.manifest_index()), d.binding_index()), before[:2])                  # own exact retry still passes, nothing added
    def test_a_malformed_manifest_keeps_the_registers_own_refusal_and_writes_nothing(self):
        auth, ob, cob = self._parts(); before = (dict(auth._d.manifest_index()), auth._d.binding_index())
        with self.assertRaises(Refusal) as e: self.call(auth, ob, cob, object())
        self.assertNotEqual(e.exception.code, "DATASET_LINK_IMMUTABLE"); self.assertEqual((dict(auth._d.manifest_index()), auth._d.binding_index()), before)
if __name__ == "__main__": unittest.main()
