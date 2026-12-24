"""R84 item 5, part 2 (C1 stays DESIGN AND TEST ONLY: no adoption, no trigger, no exemption, no Core change; MODEL over a stub durable state, labelled; SIM; CODER_AUTHORED_EXECUTION). The pre-use proof/fence of `test_r83_c1_preuse.prove/use_ok` is challenged on the properties the R83 rows did not reach: stale promotion, two callers, mixed keys, missing proof, replay of a spent proof, recovery (state rebuilt from the same journal), evidence class, and the grow-only coverage requirement. S0/S2/S7 divergences stay as pinned by R83 (not re-asserted here)."""
import copy, unittest
from . import test_r83_c1_preuse as P

class StubJournal:
    def __init__(s): s.records = []
    def head(s): return len(s.records)
class StubCore:
    """a MODEL of the durable Core read surface used by `prove`: journal records are the ONLY state; `_replay` is a fold over them (so a rebuilt object over the same records agrees)"""
    def __init__(s, journal=None): s._j = journal or StubJournal()
    def _replay(s):
        health, rev = {}, {}
        for i, (op, k, a) in enumerate(s._j.records):
            if op == "cover": h = health.setdefault(k, {}); h["covers"] = tuple(sorted(set(h.get("covers", ())) | {a})); h["seq"] = i
            elif op in ("l1", "l2"): health.setdefault(k, {})[op] = a; health[k]["seq"] = i
            elif op == "evidence": health.setdefault(k, {})["evidence_class"] = a
            elif op == "verify": rev[k] = i
        return {"health": health, "reverify": rev}
    def required_coverage(s, k): return tuple(sorted({a for op, kk, a in s._j.records if op == "require" and kk == k}))
    def awaiting(s, k): return any(op == "request" and kk == k for op, kk, _ in s._j.records) and not any(op == "verify" and kk == k for op, kk, _ in s._j.records[[i for i, r in enumerate(s._j.records) if r[0] == "request" and r[1] == k][-1]:])
    def add(s, *r): s._j.records.append(r)
def ready(k="K"):
    c = StubCore()
    for r in (("require", k, "ROWS"), ("cover", k, "ROWS"), ("l1", k, "PASS"), ("l2", k, "PASS"), ("evidence", k, "CALLER_ASSERTED")): c.add(*r)
    return c

class Fence(unittest.TestCase):
    def test_1_positive_control_and_each_term_removal_is_caught_individually(self):
        c = ready(); p = P.prove(c, "K"); self.assertTrue(p.ok); self.assertTrue(P.use_ok(c, "K", p))
        for drop, why in ((("l1", "K", "FAIL"), "L1_NOT_PASS"), (("l2", "K", "FAIL"), "L2_NOT_PASS")):
            c2 = ready(); c2.add(*drop); self.assertEqual(P.prove(c2, "K").reasons, (why,))
        c3 = ready(); c3.add("require", "K", "SEGMENTS"); self.assertEqual(P.prove(c3, "K").reasons, ("COVERAGE_INCOMPLETE",))
        c4 = ready(); c4.add("request", "K", None); self.assertEqual(P.prove(c4, "K").reasons, ("REQUEST_NEWER_THAN_VERIFICATION",))
        self.assertEqual(P.prove(StubCore(), "K").reasons, ("COVERAGE_INCOMPLETE", "L1_NOT_PASS", "L2_NOT_PASS", "REQUEST_NEWER_THAN_VERIFICATION"))               # never-registered key: ROWS is required from registration
    def test_2_stale_promotion_two_callers_and_replay_of_a_spent_proof_are_refused_by_the_head_fence(self):
        c = ready(); p1 = P.prove(c, "K"); p2 = P.prove(c, "K"); self.assertTrue(P.use_ok(c, "K", p1)); self.assertTrue(P.use_ok(c, "K", p2))              # two callers, same head: both valid at that head
        c.add("l2", "K", "FAIL")                                                                                                                       # state moves after the proofs
        self.assertFalse(P.use_ok(c, "K", p1)); self.assertFalse(P.use_ok(c, "K", p2))                                                                  # stale proofs never promote
        c.add("l2", "K", "PASS"); self.assertFalse(P.use_ok(c, "K", p1))                                                                                # even when the SAME values return: the head moved (no ABA revival)
        p3 = P.prove(c, "K"); self.assertTrue(P.use_ok(c, "K", p3)); c.add("cover", "K", "ROWS"); self.assertFalse(P.use_ok(c, "K", p3))                  # a replayed spent proof after ANY append is refused
    def test_3_mixed_keys_missing_and_forged_proofs_are_refused(self):
        c = ready("A"); c.add("require", "B", "ROWS"); pa = P.prove(c, "A"); self.assertTrue(pa.ok); self.assertFalse(P.use_ok(c, "B", pa))              # a proof for key A never admits key B
        pb = P.prove(c, "B"); self.assertFalse(pb.ok); self.assertFalse(P.use_ok(c, "B", pb))
        with self.assertRaises(AttributeError): P.use_ok(c, "A", None)                                                                                  # a MISSING proof is not a pass (the guard in `G83.guarded` builds one; a None never silently passes)
        forged = P.Proof("A", True, (), 0); self.assertFalse(P.use_ok(c, "A", forged))                                                                  # a hand-built proof at a wrong head
        forged2 = P.Proof("A", True, (), c._j.head()); self.assertTrue(P.use_ok(c, "A", forged2))                                                       # DOCUMENTED LIMIT: a forged proof AT the current head passes the fence: the fence proves head+key, not who proved
    def test_4_recovery_a_core_rebuilt_over_the_same_journal_proves_the_same_and_a_truncated_journal_never_proves(self):
        c = ready(); p = P.prove(c, "K"); rebuilt = StubCore(c._j); self.assertEqual((P.prove(rebuilt, "K").ok, P.use_ok(rebuilt, "K", p)), (True, True))      # recovery over the same durable records agrees
        lost = StubCore(StubJournal()); lost._j.records = c._j.records[:3]; self.assertFalse(P.prove(lost, "K").ok); self.assertFalse(P.use_ok(lost, "K", p))      # a lost tail (L2 never durable): no proof, and the old proof is stale
    def test_5_caller_asserted_evidence_is_labelled_and_does_not_prove_independence(self):
        c = ready(); self.assertEqual(c._replay()["health"]["K"]["evidence_class"], "CALLER_ASSERTED"); self.assertTrue(P.prove(c, "K").ok)                # the R83 proof is STRUCTURAL over caller-asserted L1/L2
        def independent(core, k): return core._replay()["health"].get(k, {}).get("evidence_class") not in (None, "CALLER_ASSERTED")                       # the stricter predicate a real owner would add
        self.assertFalse(independent(c, "K")); c.add("evidence", "K", "OWNER_ATTESTED"); self.assertTrue(independent(c, "K"))
        self.assertEqual(P.prove(c, "K").ok, True)                                                                                                       # the proof does not read evidence class: independence is NOT established by it (no adoption)
    def test_6_the_registration_requirement_is_grow_only_in_the_model(self):
        c = ready(); before = c.required_coverage("K"); c.add("require", "K", "SEGMENTS"); after = c.required_coverage("K"); self.assertTrue(set(before) < set(after))
        self.assertTrue(all(r[0] != "unrequire" for r in c._j.records)); self.assertEqual(c.required_coverage("K"), ("ROWS", "SEGMENTS"))                  # no removal op exists; a re-fold never shrinks
        self.assertEqual(StubCore(c._j).required_coverage("K"), after)
if __name__ == "__main__": unittest.main()
