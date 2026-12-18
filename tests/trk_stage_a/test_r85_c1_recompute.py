"""R85 item 8 / C1 (DESIGN AND TEST ONLY: no runtime trigger, no policy adoption, no exemption, no Core change; a MODEL over the stub durable state of `test_r84_c1_proof_fence`, labelled; SIM; CODER_AUTHORED_EXECUTION). R84 limit reproduced: a hand-built proof AT the current head passed the fence (head+key only). The model `use_recomputed` takes ONE snapshot of the durable state and (a) requires the proof to have been ISSUED by the verifier (provenance), (b) recomputes the whole proof - subject key, coverage, L1/L2, request/order - over that same snapshot and requires it to equal the presented one, (c) holds on any read failure. LIMITS: the model does not touch the real Core; provenance here is an in-process registry (an in-process attacker who edits the registry is out of model); real strict observations on the four routes are NOT built here (no feed owner); CALLER_ASSERTED evidence stays caller-asserted and is not independence."""
import unittest
from . import test_r83_c1_preuse as P
from .test_r84_c1_proof_fence import StubCore, StubJournal, ready

class Verifier:
    """issues proofs and remembers exactly which objects it issued"""
    def __init__(self): self._issued = {}
    def prove(self, core, key):
        p = P.prove(core, key); self._issued[id(p)] = p; return p
def snapshot(core):
    j = StubJournal(); j.records = list(core._j.records); return StubCore(j)
def use_recomputed(core, key, proof, verifier, *, checks=("issued", "key", "head", "recompute", "ok"), factory=None):
    """-> (allowed, reason); ONE durable snapshot for every check"""
    try: snap = (factory or snapshot)(core)
    except Exception: return False, "STATE_UNREADABLE_HELD"
    if not isinstance(proof, P.Proof): return False, "PROOF_MISSING"
    if "issued" in checks and verifier._issued.get(id(proof)) is not proof: return False, "PROOF_NOT_ISSUED_BY_VERIFIER"
    if "key" in checks and proof.key != key: return False, "PROOF_FOR_ANOTHER_KEY"
    if "head" in checks and proof.head != snap._j.head(): return False, "PROOF_HEAD_STALE"
    try: fresh = P.prove(snap, key)
    except Exception: return False, "RECOMPUTE_FAILED_HELD"
    if "recompute" in checks and (fresh.ok, fresh.reasons, fresh.head, fresh.key) != (proof.ok, proof.reasons, proof.head, proof.key): return False, "PROOF_CONTENT_DIFFERS_FROM_RECOMPUTE"
    if "ok" in checks and not fresh.ok: return False, "RECOMPUTED_PROOF_NOT_OK"
    return True, "OK"

class C1(unittest.TestCase):
    def test_1_the_R84_limit_is_reproduced_and_the_recomputed_fence_refuses_it(self):
        c = ready("A"); c.add("l2", "A", "FAIL"); forged = P.Proof("A", True, (), c._j.head())
        self.assertTrue(P.use_ok(c, "A", forged))                                                                                   # REPRODUCED (R84 limit): a forged ok-proof at the current head passes the head+key fence although L2 is FAIL
        v = Verifier(); self.assertEqual(use_recomputed(c, "A", forged, v), (False, "PROOF_NOT_ISSUED_BY_VERIFIER"))
        self.assertEqual(use_recomputed(c, "A", forged, v, checks=("key", "head", "recompute", "ok")), (False, "PROOF_CONTENT_DIFFERS_FROM_RECOMPUTE"))      # even without provenance the recompute catches it
        self.assertEqual(use_recomputed(c, "A", forged, v, checks=("key", "head")), (True, "OK"))                                  # head+key alone = the old fence
    def test_2_the_genuine_proof_passes_and_a_proof_for_a_ready_key_that_the_verifier_never_issued_is_still_refused(self):
        c = ready("K"); v = Verifier(); p = v.prove(c, "K"); self.assertEqual(use_recomputed(c, "K", p, v), (True, "OK"))
        self.assertEqual(use_recomputed(c, "K", P.Proof("K", True, (), c._j.head()), v), (False, "PROOF_NOT_ISSUED_BY_VERIFIER"))
        self.assertEqual(use_recomputed(c, "K", None, v), (False, "PROOF_MISSING")); self.assertEqual(use_recomputed(c, "K", "ok", v), (False, "PROOF_MISSING"))
    def test_3_current_head_alone_never_proves_content_a_same_length_rewrite_of_the_journal_is_caught(self):
        c = ready("K"); v = Verifier(); p = v.prove(c, "K"); self.assertTrue(P.use_ok(c, "K", p))
        c._j.records[3] = ("l2", "K", "FAIL")                                                                                          # in-place rewrite: the head (length) is UNCHANGED
        self.assertTrue(P.use_ok(c, "K", p)); self.assertEqual(use_recomputed(c, "K", p, v), (False, "PROOF_CONTENT_DIFFERS_FROM_RECOMPUTE"))       # REPRODUCED: the head fence still passes; the recompute does not
    def test_4_mixed_subject_stale_promotion_and_replay_of_a_spent_proof(self):
        c = ready("A"); c.add("require", "B", "ROWS"); v = Verifier(); pa = v.prove(c, "A"); self.assertEqual(use_recomputed(c, "B", pa, v), (False, "PROOF_FOR_ANOTHER_KEY"))
        pb = v.prove(c, "B")
        self.assertFalse(pb.ok); self.assertFalse(use_recomputed(c, "B", pb, v)[0])
        c.add("cover", "A", "ROWS"); self.assertEqual(use_recomputed(c, "A", pa, v), (False, "PROOF_HEAD_STALE"))                      # state moved after the proof
        c.add("l2", "A", "FAIL"); c.add("l2", "A", "PASS"); self.assertEqual(use_recomputed(c, "A", pa, v)[1], "PROOF_HEAD_STALE")      # no ABA revival
    def test_5_coverage_l1_l2_and_request_order_are_each_recomputed(self):
        for label, extra, want in (("coverage", ("require", "K", "SEGMENTS"), ("COVERAGE_INCOMPLETE",)), ("l1", ("l1", "K", "FAIL"), ("L1_NOT_PASS",)), ("l2", ("l2", "K", "FAIL"), ("L2_NOT_PASS",)), ("order", ("request", "K", None), ("REQUEST_NEWER_THAN_VERIFICATION",))):
            c = ready("K"); v = Verifier(); good = v.prove(c, "K"); c.add(*extra); bad = v.prove(c, "K"); self.assertEqual(bad.reasons, want, label)
            self.assertFalse(use_recomputed(c, "K", good, v)[0], label); self.assertFalse(use_recomputed(c, "K", bad, v)[0], label)
    def test_6_an_unreadable_or_failing_durable_state_holds(self):
        c = ready("K"); v = Verifier(); p = v.prove(c, "K")
        class Half(StubCore):
            def required_coverage(s, k): raise OSError("store down")      # the recompute itself fails
        half = lambda core: Half(core._j)
        self.assertEqual(use_recomputed(c, "K", p, v, factory=half), (False, "RECOMPUTE_FAILED_HELD"))
        class Unreadable:
            @property
            def _j(s): raise OSError("journal down")
        self.assertEqual(use_recomputed(Unreadable(), "K", p, v), (False, "STATE_UNREADABLE_HELD"))
    def test_7_a_rebuilt_core_over_the_same_journal_agrees_and_caller_asserted_evidence_is_not_independence(self):
        c = ready("K"); v = Verifier(); p = v.prove(c, "K"); self.assertEqual(use_recomputed(StubCore(c._j), "K", p, v), (True, "OK"))
        self.assertEqual(c._replay()["health"]["K"]["evidence_class"], "CALLER_ASSERTED"); self.assertTrue(p.ok)                       # the proof stays STRUCTURAL: it does not establish independence (no adoption, no trigger)
    def test_8_each_check_is_load_bearing(self):
        c = ready("A"); c.add("require", "B", "ROWS"); v = Verifier(); pa = v.prove(c, "A"); pb = v.prove(c, "B")
        self.assertEqual(use_recomputed(c, "B", pa, v, checks=("issued", "head", "recompute", "ok"))[0], False)                           # the key check is redundant with recompute (both refuse): disclosed
        forged = P.Proof("A", True, (), c._j.head()); self.assertTrue(use_recomputed(c, "A", forged, v, checks=("key", "head"))[0])
        self.assertTrue(use_recomputed(c, "A", forged, v, checks=("key", "head", "recompute", "ok"))[0]); self.assertFalse(use_recomputed(c, "A", forged, v)[0])      # LIMIT: a forged proof whose CONTENT is true equals the recompute; only the provenance check refuses it
        c.add("l1", "A", "FAIL"); self.assertFalse(use_recomputed(c, "A", P.Proof("A", True, (), c._j.head()), v, checks=("key", "head", "recompute", "ok"))[0])        # and a forged proof with false content is caught by the recompute alone
if __name__ == "__main__": unittest.main()
