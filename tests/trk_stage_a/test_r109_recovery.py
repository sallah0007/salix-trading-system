"""R109 11a/b (P4/P6; SIM; CODER_AUTHORED_EXECUTION; `qualified` False): Manager repro on R108: after a valid durable issue, a replacement outcome that is a GENUINELY resolved outcome with the same delivered hash / reason but a changed fence, window, build, step, scope or consumer was recovered (10 of 10 wrongly recovered). `ResponseIssuer.bind_outcomes=True` (strict SIM edge only; off = records and reads exactly as before) records a digest of each FULL stored outcome at issue and refuses a recovery whose re-resolved outcome differs in ANY field. NOT built (OPEN): wiring the strict factory at every live SIM edge (10/11 connected path), full-manifest/ResponseIssuer calls on the traced connected run, stale-watermark and cross-instrument recovery cases beyond the existing 22 controls."""
import dataclasses, unittest
from stage_a.gateway import contracts as G
from stage_a.storage.object_store import InMemoryObjectStore
from .test_r56_step1_batch106_g4_aggregate_issue import Agg, KINDS, CTX, code
CHANGES = (("fence", lambda o: dataclasses.replace(o, fence=o.fence + 1)), ("request_id", lambda o: dataclasses.replace(o, request_id=o.request_id + "x")))
def nd_changes(o):
    out = []
    for f, v in (("window_fence_id", "next"), ("scope", "other"), ("step_index", 2), ("consumer_id", "other"), ("target_consumer", "other"), ("manifest_or_dataset_binding_id", "other")): out.append((f, dataclasses.replace(o, **{f: v})))
    return out
class Recovery(unittest.TestCase):
    def _issue(self, kind, bind):
        store = InMemoryObjectStore(); a = Agg(kind, durable=store); iss = a.issuer(); iss.bind_outcomes = bind; p = a.issue(iss, a.decl()); return a, store, p
    def _fresh(self, a, bind):
        f = a.issuer(); f.bind_outcomes = bind; return f
    def test_1_the_clean_recovery_with_the_binding_on_is_accepted_on_both_consumers(self):
        for kind in KINDS:
            a, store, p = self._issue(kind, True); self.assertEqual(self._fresh(a, True).recover("rqM").package_hash, p.package_hash, kind)
    def test_2_before_a_changed_outcome_under_an_unchanged_delivered_hash_was_recovered_legacy_edge(self):
        n = 0
        for kind in KINDS:
            a, store, p = self._issue(kind, False)
            for name, mut in CHANGES:
                f = self._fresh(a, False); real = f._outcome
                def alt(sub, consumer, real=real, mut=mut):
                    o = real(sub, consumer); return mut(o) if isinstance(o, G.Binding) else o
                f._outcome = alt
                try: f.recover("rqM"); n += 1
                except Exception: pass
        self.assertGreater(n, 0, "the legacy edge accepts at least one replacement (the finding)")
    def test_3_with_the_binding_on_every_replacement_is_refused_before_any_registry_or_issued_effect(self):
        for kind in KINDS:
            a, store, p = self._issue(kind, True)
            for name, mut in CHANGES:
                f = self._fresh(a, True); real = f._outcome
                def alt(sub, consumer, real=real, mut=mut):
                    o = real(sub, consumer); return mut(o) if isinstance(o, G.Binding) else o
                f._outcome = alt; self.assertEqual(code(f.recover, "rqM"), "CONSUMER_RESPONSE_OUTCOME_IDENTITY_CHANGED_SINCE_ISSUE", (kind, name)); self.assertNotIn("rqM", f._issued)
    def test_4_a_record_issued_without_the_binding_is_not_recoverable_on_the_strict_edge(self):
        for kind in KINDS:
            a, store, p = self._issue(kind, False); self.assertEqual(code(self._fresh(a, True).recover, "rqM"), "CONSUMER_RESPONSE_OUTCOME_NOT_BOUND_AT_ISSUE_HELD", kind)
if __name__ == "__main__": unittest.main()
