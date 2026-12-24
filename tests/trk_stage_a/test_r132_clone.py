"""R132 item 5 (SIM; CODER_AUTHORED_EXECUTION; `qualified` False): clone policy for the tick journal. REPRODUCED on d1e6622c (TB74): two CURRENT_WRITER copies of gen1 [104]; A publishes gen2 (130); B had also written seq2=109 (its own gen2 is refused as already published), then appended seq3=105 and published gen3: the directory accepted [104,109,105] as the CURRENT generation with zero conflicts, in both orders and with longer stale branches.
R132: only the SUCCESSOR of the exact current committed parent (generation AND manifest digest, compared under the directory lock) may become current; a clone whose recorded parent is not the head, or which has no recorded parent, stays historical. NOT built here: writer epochs, the shared authority record across health/withdrawal/disputed-22, R104_PAUSE_AT (named in the return)."""
import os, unittest
from .test_r129_journal import J, tmp, tick, code, T
def clones():
    j = J(); tick(j, "XAUUSD", 1, 104.0); d = tmp(); a1 = j.publish(d)
    a = T.recover(d, a1, os.path.join(tmp(), "a.db"), None, "CURRENT_WRITER"); b = T.recover(d, a1, os.path.join(tmp(), "b.db"), None, "CURRENT_WRITER"); return d, a1, a, b
class Clone(unittest.TestCase):
    def test_1_the_stale_branch_cannot_publish_gen3_over_a_gen2_it_never_saw_in_either_order(self):
        for first in ("a", "b"):
            d, a1, a, b = clones(); w = {"a": a, "b": b}; one, two = w[first], w["b" if first == "a" else "a"]
            tick(one, "XAUUSD", 2, 130.0); pub = one.publish(d)
            tick(two, "XAUUSD", 2, 109.0); self.assertEqual(code(two.publish, d), "SIM_TICK_JOURNAL_GENERATION_ALREADY_PUBLISHED", first)
            tick(two, "XAUUSD", 3, 105.0); self.assertEqual(code(two.publish, d), "SIM_TICK_JOURNAL_PUBLISH_NOT_A_SUCCESSOR_OF_THE_CURRENT_PARENT", first)
            self.assertEqual(T.committed_generations(d), [a1["generation"], pub["generation"]], first)       # the directory head is still the first publisher's
    def test_2_a_longer_stale_branch_is_refused_too_and_the_head_never_moves(self):
        d, a1, a, b = clones(); tick(a, "XAUUSD", 2, 130.0); pa = a.publish(d)
        for s in range(2, 8): tick(b, "XAUUSD", s, 100.0 + s)
        self.assertEqual(code(b.publish, d), "SIM_TICK_JOURNAL_PUBLISH_NOT_A_SUCCESSOR_OF_THE_CURRENT_PARENT"); self.assertEqual(max(T.committed_generations(d)), pa["generation"])
    def test_3_the_true_successor_chain_publishes_and_a_second_recovery_of_the_head_continues_it(self):
        d, a1, a, b = clones(); tick(a, "XAUUSD", 2, 130.0); pa = a.publish(d); tick(a, "XAUUSD", 3, 105.0); pa2 = a.publish(d); self.assertGreater(pa2["generation"], pa["generation"])
        c = T.recover(d, pa2, os.path.join(tmp(), "c.db"), None, "CURRENT_WRITER"); tick(c, "XAUUSD", 4, 106.0); self.assertGreater(c.publish(d)["generation"], pa2["generation"])
    def test_4_a_parent_replaced_by_another_publisher_between_two_of_its_own_publications_is_refused(self):
        d, a1, a, b = clones(); tick(a, "XAUUSD", 2, 130.0); a.publish(d); tick(b, "XAUUSD", 2, 109.0); tick(b, "XAUUSD", 3, 1.0); tick(b, "XAUUSD", 4, 1.0)
        self.assertEqual(code(b.publish, d), "SIM_TICK_JOURNAL_PUBLISH_NOT_A_SUCCESSOR_OF_THE_CURRENT_PARENT")
    def test_5_a_journal_with_no_recorded_parent_cannot_publish_into_a_directory_that_has_a_generation_and_a_historical_clone_stays_historical(self):
        d, a1, a, b = clones(); o = J(); tick(o, "XAUUSD", 1, 104.0); tick(o, "XAUUSD", 2, 130.0); self.assertEqual(code(o.publish, d), "SIM_TICK_JOURNAL_PUBLISH_NOT_A_SUCCESSOR_OF_THE_CURRENT_PARENT")
        h = T.recover(d, a1, os.path.join(tmp(), "h.db")); self.assertEqual(code(h.append, "XAUUSD", 2, 1001, 130.0, 140.0, 100.0, 20.0, 2), "SIM_TICK_JOURNAL_SEALED_READ_ONLY")
    def test_6_a_deleted_or_corrupt_lineage_sidecar_fails_closed_and_a_new_directory_publishes_normally(self):
        d, a1, a, b = clones(); tick(b, "XAUUSD", 2, 109.0); os.remove(b.path + ".lineage"); self.assertEqual(code(b.publish, d), "SIM_TICK_JOURNAL_PUBLISH_NOT_A_SUCCESSOR_OF_THE_CURRENT_PARENT")
        open(b.path + ".lineage", "w").write("{not json"); self.assertEqual(code(b.publish, d), "SIM_TICK_JOURNAL_PUBLISH_NOT_A_SUCCESSOR_OF_THE_CURRENT_PARENT")
        self.assertGreater(b.publish(tmp())["generation"], 0)      # an EMPTY directory has no parent to be a successor of
if __name__ == "__main__": unittest.main()
