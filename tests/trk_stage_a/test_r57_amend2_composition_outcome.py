"""R57 amendment 2, item 1: Composition derives BOTH sides of its comparison. A supplied outcome is judged against the package's own manifest/request/attempt/order and this Composition's own durable journal, store and claims. Isolated SIMULATION; nothing here authorizes anything."""
import copy, types, unittest
from stage_a.errors import Refusal
from stage_a.tracker import composition as CO
from .fixtures import package, momentum_manifest
from .test_r37_sim_publication_path import supplied
from .test_r38_composition import comp, AP

def pub(co, pkg, fn, seq=1):
    return co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=seq, now=10, max_age=50, l2_applicability=AP, accept_fn=fn)
def state(rig, fk, path, c):
    j = rig.journals.journal(fk.namespace()); return (j.head().seq, path._sj.head().seq, path.status_projection().authoritative if path._sj.head().seq else None)

class Foreign(unittest.TestCase):
    def setUp(self):
        self.rig, self.pkg, self.fk, self.c, self.co, self.path = comp(); self.o = self.rig.pipe.run(self.pkg); self.assertEqual(self.o.accepted.kind, "CANONICAL_ACCEPTED")
        self.before = state(self.rig, self.fk, self.path, self.c)
    def refused(self, pkg, fn, why):
        r = pub(self.co, pkg, fn); self.assertEqual(r.status, "ACCEPTED_RECORD_NOT_BOUND", (why, r.steps)); self.assertEqual(state(self.rig, self.fk, self.path, self.c), self.before, why)       # no status, Core, gateway or journal write
        self.assertIsNone(self.co.gateway, why); return r.steps[-1][2]
    def test_valid_control_publishes(self):
        r = pub(self.co, self.pkg, lambda p: self.o); self.assertEqual(r.status, "PUBLISHED_SIMULATION")
    def test_v2_manifest_package_with_the_v1_outcome_is_refused(self):
        p2 = package(momentum_manifest(version="2"), order_id=self.pkg.order_id)
        self.assertEqual(self.refused(p2, lambda p: self.o, "other manifest"), "ACCEPTED_RECORD_BINDING_MISMATCH")
    def test_other_request_with_the_v1_outcome_is_refused(self):
        px = package(order_id=self.pkg.order_id, request_id="REQ-X")
        self.assertEqual(self.refused(px, lambda p: self.o, "other request"), "CLAIM_NOT_CONSUMED_FOR_THIS_REQUEST")
    def test_other_attempt_and_other_order_are_refused(self):
        self.assertEqual(self.refused(package(order_id=self.pkg.order_id, attempt_id="ATT-OTHER"), lambda p: self.o, "attempt"), "ACCEPTED_RECORD_BINDING_MISMATCH")
        self.assertEqual(self.refused(package(order_id="ORD-OTHER"), lambda p: self.o, "order"), "CLAIM_REQUEST_ORDER_SUBJECT_DIFFER")
    def test_missing_and_malformed_outcomes_are_typed_refusals_never_attribute_errors(self):
        for name, fn in (("no accepted", lambda p: types.SimpleNamespace(admission=self.o.admission)), ("accepted no kind", lambda p: types.SimpleNamespace(accepted=object(), admission=self.o.admission)),
                         ("no admission", lambda p: types.SimpleNamespace(accepted=self.o.accepted)), ("admission none-hashes", lambda p: types.SimpleNamespace(accepted=self.o.accepted, admission=types.SimpleNamespace(feature_key=self.fk, hashes=None, subject_key=None), rh=self.o.verification.result_hash)),
                         ("no verification ref", lambda p: types.SimpleNamespace(accepted=self.o.accepted, admission=self.o.admission)), ("wrong verification", lambda p: types.SimpleNamespace(accepted=self.o.accepted, admission=self.o.admission, rh="f" * 64))):
            r = pub(self.co, self.pkg, fn); self.assertIn(r.status, ("NOT_ACCEPTED", "ACCEPTED_RECORD_NOT_BOUND"), name); self.assertEqual(state(self.rig, self.fk, self.path, self.c), self.before, name)
    def test_a_substituted_outcome_hash_set_and_a_forged_witness_are_refused(self):
        a = self.o.admission; h = a.hashes; fake = types.SimpleNamespace(feature_key=a.feature_key, hashes=("0" * 64, h[1], h[2]), subject_key=a.subject_key)
        self.refused(self.pkg, lambda p: types.SimpleNamespace(accepted=self.o.accepted, admission=fake, rh=self.o.verification.result_hash), "hashes")
        self.refused(self.pkg, lambda p: types.SimpleNamespace(accepted=self.o.accepted, admission=types.SimpleNamespace(feature_key=a.feature_key, hashes=h, subject_key="SUBJECT-OTHER"), rh=self.o.verification.result_hash), "subject")
    def test_missing_durable_evidence_refuses(self):
        mk = "accepted-materialization/" + self.o.accepted.body()["materialization_hash"]; g = self.rig.store.get(mk); self.assertIsNotNone(g)
        with unittest_patch(self.rig.store, mk): self.refused(self.pkg, lambda p: self.o, "no materialization evidence")
class unittest_patch:
    """Hides one store key for the duration (a read-only view; the store is not written)."""
    def __init__(self, st, key): self.st, self.key = st, key
    def __enter__(self):
        self.orig = self.st.get; k = self.key; o = self.orig; self.st.get = lambda x, *a, **kw: None if x == k else o(x, *a, **kw)
    def __exit__(self, *a): self.st.get = self.orig

if __name__ == "__main__": unittest.main()
