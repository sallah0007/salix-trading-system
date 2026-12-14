"""R86 C1 (DESIGN AND TEST ONLY: no runtime trigger, no policy adoption, no exemption, no Core change; SIM; CODER_AUTHORED_EXECUTION). The R85 recompute model (`test_r85_c1_recompute.Verifier/use_recomputed`, `test_r83_c1_preuse.prove`) is run against a REAL `TrackerCore` (real journal, real `_replay`, real `required_coverage`/`awaiting`, real restart) instead of the stub. LIMIT (stated, observed below): the four real strict SIM paths (Legacy/Typed x current/historical, legacy shortcut disabled) are NOT driven here; the observations come from the real Core's verification API. What the connection FOUND: (1) the model's coverage term reads `health[k]['covers']`, which the real Core does not carry (its `cov` map is the REQUIRED obligation list; achieved cover is supplied by a sealed snapshot), so a real PASS/PASS verification stays HELD as COVERAGE_INCOMPLETE; (2) the model has no evidence-class term, so CALLER_ASSERTED L2 passes as if independent."""
import copy, unittest
from stage_a.candidate_s3a.sim_fixtures import fx_r25_scheduler as S25, fx_r24_core as C24
from stage_a.core.tracker_core import TrackerCore
from . import test_r83_c1_preuse as P, test_r85_c1_recompute as M

def real(key="K", l1="PASS", l2="PASS", **k):
    c = S25.core(); C24.ver(c, key, version="1", req="REQUIRED", l2=l2, l1=l1, at=10, age=5, **k); return c
class RealView:
    """the MODEL's read surface over a REAL core, with achieved coverage SUPPLIED (labelled: there is no real source in the health record)"""
    def __init__(self, core, covers=("ROWS",)): self.core, self._covers = core, tuple(covers); self._j = core._j
    def _replay(self):
        r = copy.deepcopy(self.core._replay()); [h.update(covers=self._covers) for h in r["health"].values()]; return r
    def required_coverage(self, k): return self.core.required_coverage(k)
    def awaiting(self, k): return self.core.awaiting(k)
def rebuilt(core):
    """a read-only snapshot: a NEW Core over a COPY of the durable journal store (also the restart path)"""
    from stage_a.storage.object_store import InMemoryObjectStore
    from stage_a.storage.authority_class import SimulationStore
    from stage_a.coordination.object_store_journal import ObjectStoreJournal
    inner = copy.deepcopy(core._j._s._i._d); s = InMemoryObjectStore(); s._d = inner; j = ObjectStoreJournal(SimulationStore(s), core._j._ns, "snap"); return TrackerCore(j, simulation=True)

class T(unittest.TestCase):
    def test_1_a_real_pass_pass_verification_stays_held_because_achieved_coverage_has_no_real_source(self):
        c = real(); p = P.prove(c, "K"); self.assertFalse(p.ok); self.assertEqual(p.reasons, ("COVERAGE_INCOMPLETE",))
        self.assertNotIn("covers", c._replay()["health"]["K"]); self.assertEqual(c._replay()["cov"], {})                      # the real Core has no 'covers' in health and no obligation yet
    def test_2_with_supplied_coverage_the_real_core_proof_passes_and_the_recompute_fence_accepts_only_the_issued_genuine_proof(self):
        v = M.Verifier(); view = RealView(real()); p = v.prove(view, "K"); self.assertTrue(p.ok)
        self.assertEqual(M.use_recomputed(view, "K", p, v, factory=lambda c: RealView(rebuilt(c.core), c._covers)), (True, "OK"))
        forged = P.Proof("K", True, (), view._j.head()); self.assertEqual(M.use_recomputed(view, "K", forged, v, factory=lambda c: RealView(rebuilt(c.core), c._covers)), (False, "PROOF_NOT_ISSUED_BY_VERIFIER"))
        self.assertTrue(P.use_ok(view, "K", forged))                                                                              # the old head+key fence accepts the forgery
    def test_3_a_stale_writer_and_a_restart_over_the_same_journal(self):
        c = real(); v = M.Verifier(); view = RealView(c); p = v.prove(view, "K"); fac = lambda x: RealView(rebuilt(x.core), x._covers)
        c2 = rebuilt(c); self.assertEqual(c2._replay()["health"], c._replay()["health"]); self.assertEqual(c2._j.head().seq, c._j.head().seq)        # restart agrees
        C24.ver(c, "K", version="1", req="REQUIRED", l2="FAIL", l1="PASS", at=11, age=5)                                            # a later (stale-proof) verification moves the real journal
        self.assertEqual(M.use_recomputed(view, "K", p, v, factory=fac)[0], False)                                                  # the proof issued before the move is refused (head and content)
        C24.ver(c, "OTHER", version="1", req="REQUIRED", l2="PASS", l1="PASS", at=12, age=5); pk = v.prove(RealView(c), "OTHER"); self.assertTrue(pk.ok)      # an unrelated subject proves on its own head
    def test_4_caller_asserted_l2_is_not_independent_in_the_real_record_and_the_model_has_no_term_for_it(self):
        c = real(); h = c._replay()["health"]["K"]; self.assertEqual((h["l2"], h["evidence_class"]), ("PASS", "CALLER_ASSERTED")); self.assertTrue(P.prove(RealView(c), "K").ok)      # FOUND: the current model accepts it
        def prove_independent(core, k):                                                                                                  # DESIGN-ONLY extension: a CALLER_ASSERTED L2 never proves independence
            p = P.prove(core, k); r = core._replay()["health"].get(k) or {}; bad = list(p.reasons) + (["L2_EVIDENCE_NOT_INDEPENDENT"] if r.get("evidence_class") == "CALLER_ASSERTED" else [])
            return P.Proof(k, not bad, bad, p.head)
        q = prove_independent(RealView(c), "K"); self.assertEqual((q.ok, q.reasons), (False, ("L2_EVIDENCE_NOT_INDEPENDENT",)))
    def test_5_grow_only_obligations_and_unrelated_scope_on_the_real_core(self):
        c = real(); view = RealView(c, covers=("ROWS",)); self.assertTrue(P.prove(view, "K").ok); c.require_coverage("K", "SEGMENTS")
        self.assertEqual(P.prove(view, "K").reasons, ("COVERAGE_INCOMPLETE",)); self.assertEqual(sorted(view.required_coverage("K")), ["SEGMENTS"])                 # a NEW obligation makes the earlier proof insufficient; it can only grow
        self.assertTrue(P.prove(RealView(c, covers=("ROWS", "SEGMENTS")), "K").ok); self.assertEqual(c._replay()["cov"].get("OTHER"), None)
if __name__ == "__main__": unittest.main()
