"""R82 item 10: `SimJointAuthority` detaches what is put, returns ONE coherent (program, ceiling, sequence) read under one lock, and its joint version covers the FULL content of both artifacts. The R81 defect is reproduced by `Legacy` (the R81 body, kept here as a labelled control) and closed on the current class. Limits: SELF-ASSERTED; no cross-authority guarantee; the lock covers THIS in-memory object only."""
import copy, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_chain as SC, artifact_binding as AB
from stage_a.storage.byte_primitives import domain_hash
from . import test_r79_binding_snapshots as B79

class Legacy:
    """the R81 class body, as a negative control (retains the caller's mutable artifact; version over identity/current/revoked only)"""
    def __init__(self): self._p, self._c, self._seq = {}, {}, 0
    def put_ceiling(self, a): self._c[(a.ref_type, a.target_id)] = a; self._seq += 1
    def put_program(self, a): self._p[(a.ref_type, a.target_id)] = a; self._seq += 1
    def resolve(self, pr, cp):
        p, c = self._p.get((pr.ref_type, pr.target_id)), self._c.get((cp.ref_type, cp.target_id))
        return AB.JointResolved(copy.deepcopy(p), copy.deepcopy(c), domain_hash("TRK/L", repr((self._seq, p.identity, c.identity, c.current, c.revoked)).encode()).encode(), self._seq)

class T(unittest.TestCase):
    def test_1_the_r81_defect_is_reproduced_on_the_legacy_body_and_closed_on_the_current_class(self):
        for cls, detached in ((Legacy, False), (SC.SimJointAuthority, True)):
            a = cls(); prog, ceil = B79.art(), B79.cart(); a.put_program(prog); a.put_ceiling(ceil); r1 = a.resolve(B79.RA, B79.RC)
            ceil.values["MAX_OPCODE_COUNT_PER_PROGRAM"] = 0                                                      # the CALLER changes its own object after put
            r2 = a.resolve(B79.RA, B79.RC); changed = r2.ceiling.values["MAX_OPCODE_COUNT_PER_PROGRAM"] == 0
            self.assertEqual(changed, not detached, cls.__name__)
            if not detached: self.assertEqual((r1.joint_version, r1.decision_seq), (r2.joint_version, r2.decision_seq))      # identical version and sequence with DIFFERENT values: the reported defect
            else: self.assertEqual(r2.ceiling.values["MAX_OPCODE_COUNT_PER_PROGRAM"], B79.CEIL2["MAX_OPCODE_COUNT_PER_PROGRAM"]); self.assertEqual(r1, r2)
    def test_2_a_returned_answer_is_a_detached_copy_and_the_version_covers_full_content(self):
        a = SC.SimJointAuthority(); a.put_program(B79.art()); a.put_ceiling(B79.cart()); r = a.resolve(B79.RA, B79.RC); r.ceiling.values["MAX_OPCODE_COUNT_PER_PROGRAM"] = 0
        self.assertEqual(a.resolve(B79.RA, B79.RC).ceiling.values, B79.CEIL2)                                    # mutating a returned answer does not reach the store
        v0 = a.resolve(B79.RA, B79.RC).joint_version; a.mutate_ceiling(B79.RC, values=dict(B79.CEIL2, MAX_OPCODE_COUNT_PER_PROGRAM=0)); v1 = a.resolve(B79.RA, B79.RC)
        self.assertNotEqual(v0, v1.joint_version); self.assertEqual(v1.decision_seq, 3)
    def test_3_aba_revoke_restore_and_same_content_reput_change_version_and_sequence(self):
        a = SC.SimJointAuthority(); a.put_program(B79.art()); a.put_ceiling(B79.cart()); j0 = a.resolve(B79.RA, B79.RC)
        a.mutate_program(B79.RA, revoked=True); a.mutate_program(B79.RA, revoked=False); j2 = a.resolve(B79.RA, B79.RC)
        self.assertEqual((j0.program, j0.ceiling), (j2.program, j2.ceiling)); self.assertNotEqual(j0.joint_version, j2.joint_version); self.assertEqual(j2.decision_seq, j0.decision_seq + 2)
        a.put_program(B79.art()); self.assertEqual(a.resolve(B79.RA, B79.RC).decision_seq, j2.decision_seq + 1)               # re-putting identical content still advances the sequence: no rollback to an earlier (version, sequence)
    def test_4_concurrent_mutation_and_reads_never_return_a_torn_answer(self):
        a = SC.SimJointAuthority(); a.put_program(B79.art()); a.put_ceiling(B79.cart()); stop = threading.Event(); bad = []
        def writer():
            i = 0
            while not stop.is_set(): i += 1; a.mutate_ceiling(B79.RC, values=dict(B79.CEIL2, MAX_OPCODE_COUNT_PER_PROGRAM=i)); a.mutate_program(B79.RA, revoked=bool(i % 2))
        t = threading.Thread(target=writer); t.start(); seen = {}
        try:
            for n in range(40000):                                                                                              # R83: read until the writer has demonstrably advanced (the fixed 400 reads could finish before the writer thread was scheduled: a flaky precondition, not a torn read)
                r = a.resolve(B79.RA, B79.RC); k = r.decision_seq; img = (SC._full(r.program), SC._full(r.ceiling))
                if seen.setdefault(k, (r.joint_version, img)) != (r.joint_version, img): bad.append(k)                          # one sequence number must always mean one content and one version
                if n >= 400 and len(seen) > 5: break
        finally: stop.set(); t.join()
        self.assertEqual(bad, []); self.assertGreater(len(seen), 5)
    def test_5_both_orders_of_publication_give_distinct_sequences_and_no_fallback_to_separate_reads(self):
        for order in (("p", "c"), ("c", "p")):
            a = SC.SimJointAuthority()
            for w in order: a.put_program(B79.art()) if w == "p" else a.put_ceiling(B79.cart())
            r = a.resolve(B79.RA, B79.RC); self.assertEqual((r.decision_seq, r.program is not None, r.ceiling is not None), (2, True, True))
        a = SC.SimJointAuthority(); a.put_program(B79.art()); r = a.resolve(B79.RA, B79.RC); self.assertIsNone(r.ceiling)           # half published: the answer says so; the evaluator holds it (R81 test_5 code), it never reads the ceiling elsewhere
