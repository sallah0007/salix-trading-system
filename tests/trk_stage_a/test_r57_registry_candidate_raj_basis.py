"""Isolated witness for spec 2.2 (candidate RAJ basis representation). Public candidate codec and checkers only; no candidate source is changed.
Candidate scope: consistency of a PROPOSED representation. Nothing here is a provider, an effect or authority."""
import dataclasses, unittest
from stage_a.tracker.registry_candidate_synthetic import objects as O
from stage_a.tracker.registry_candidate_synthetic import checkers as K
from stage_a.tracker.registry_candidate_synthetic.wire import Basis, BasisSlot, BasisVector, CodecError, Scope, ScopeHeads
from tests.trk_stage_a.r57_candidate_fixtures import H, CQ, VIS_FULL, SEARCHPOL
from tests.trk_stage_a.r57_raj_witness import RajModel, RAJ

SA = Scope(b"XAUUSD", b"D1", b"ERA_1"); SB = Scope(b"XAUUSD", b"H4", b"ERA_1"); SC = Scope(b"EURUSD", b"D1", b"ERA_1")   # SC is never written: an empty namespace


def interleaved():
    """Namespace A last changes at seq 10, namespace B at seq 20 (the Manager's witness), with unrelated appends around them."""
    m = RajModel()
    for i in range(1, 23):
        m.append(SA if i == 10 else SB if i == 20 else None, "K%d" % i)
    return m


class Withdrawn(unittest.TestCase):
    def test_per_namespace_last_record_heads_are_not_representable(self):                                    # the Manager's executed witness, reproduced
        m = interleaved(); a, b = m.withdrawn_derived_basis(SA), m.withdrawn_derived_basis(SB)
        self.assertEqual((a.seq, b.seq), (10, 20)); self.assertEqual((a.journal_id, b.journal_id), (RAJ, RAJ))
        with self.assertRaises(CodecError) as c: BasisVector((a, b)).encode()
        self.assertEqual(str(c.exception).split()[0], "MALFORMED_ORDER")
    def test_an_empty_namespace_has_no_per_namespace_head_at_all(self):
        self.assertIsNone(interleaved().withdrawn_derived_basis(SC))
    def test_distinct_projection_ids_would_need_a_consistency_rule_change(self):                               # candidate A2 is NOT representable under today's rules
        m = interleaved(); a, b = m.withdrawn_derived_basis(SA), m.withdrawn_derived_basis(SB)
        pa, pb = dataclasses.replace(a, journal_id=b"RAJ.A"), dataclasses.replace(b, journal_id=b"RAJ.B")
        vec = BasisVector((m.cut(), pa, pb))                                                                    # the RAJ entry is needed for the fence
        heads = ScopeHeads(((SA, b"RAJ.A"), (SB, b"RAJ.B")))
        v = O.AbsentComplete(2, (SA, SB), heads, 1)
        with self.assertRaises(CodecError) as c: O.encode_result(v, BasisSlot(vec))
        self.assertEqual(str(c.exception).split()[0], "MALFORMED_CONSISTENCY")


class CommonCut(unittest.TestCase):
    def setUp(self):
        self.m = interleaved(); self.cut = self.m.cut(); self.vec = self.m.common_cut_vector()
    def _absent(self, scopes, m=None):
        m = m or self.m
        return O.AbsentComplete(2, tuple(sorted(scopes, key=lambda s: s.key())), m.common_cut_heads(scopes), 1), BasisSlot(m.common_cut_vector())

    def test_two_scope_response_is_one_basis_entry_and_round_trips_through_the_unchanged_codec(self):
        v, slot = self._absent((SA, SB)); b = O.encode_result(v, slot)
        v2, slot2 = O.decode_result(b)
        self.assertEqual(len(slot2.vector.entries), 1); self.assertEqual(slot2.vector.entries[0], self.cut)
        self.assertEqual([j for _, j in v2.scope_heads.items], [RAJ, RAJ]); self.assertEqual(O.encode_result(v2, slot2), b)
    def test_the_empty_namespace_has_a_defined_cut(self):
        v, slot = self._absent((SC, SA)); self.assertEqual(O.decode_result(O.encode_result(v, slot))[1].vector.entries[0], self.cut)
        self.assertEqual(self.m.project(SC), ())
    def test_interleaving_both_namespaces_are_evaluated_at_the_same_cut(self):
        self.assertEqual([r[0] for r in self.m.project(SA)], [10]); self.assertEqual([r[0] for r in self.m.project(SB)], [20])
        self.assertEqual(self.cut.seq, 22)
    def test_an_unrelated_raj_append_moves_the_head_p9_refuses_but_a_lower_bound_still_holds(self):
        evaluated = self.m.common_cut_vector(); self.m.append(None, "UNRELATED_GRANT_RECORD"); now = self.m.common_cut_vector()
        self.assertFalse(K.exact_heads_equal(now, evaluated))                                                   # P9: PREDECESSOR_CHANGED (the coarser invalidation tradeoff)
        self.assertTrue(K.satisfies(now, evaluated))                                                            # S2 freshness is only a lower bound
        self.assertIsNone(K.fork_scan(now, evaluated))                                                          # a prefix extension is not a fork
        self.assertEqual(self.m.project(SA), self.m.project(SA, 22))                                            # the namespace's own content did not change
    def test_a_stale_projection_is_refused_against_min_basis_and_a_stale_variant_is_accepted(self):
        old = self.m.common_cut_vector(); self.m.append(SA, "A_CHANGE"); newer = self.m.common_cut_vector()
        q = dataclasses.replace(CQ, min_basis=newer)
        found = O.NearMatch(((b"ENTRY-REF-3", b"ACTIVE_NAME", (b"PRICE_BASIS",)),))
        code, _ = K.validate_result_against_query(q, VIS_FULL, found, BasisSlot(old)); self.assertEqual(code, "MIN_BASIS_NOT_SATISFIED")
        code, _ = K.validate_result_against_query(q, VIS_FULL, O.Stale(newer), BasisSlot(old)); self.assertIsNone(code)
    def test_two_histories_with_one_epoch_and_sequence_are_a_fork(self):
        other = RajModel()
        for i in range(1, 23): other.append(SA if i == 10 else SB if i == 20 else None, "DIVERGENT%d" % i)
        self.assertNotEqual(other.cut(), self.cut); self.assertEqual(K.fork_scan(self.m.common_cut_vector(), other.common_cut_vector()), (RAJ, 1, 22))
        self.assertFalse(K.satisfies(other.common_cut_vector(), self.m.common_cut_vector()))
    def test_an_epoch_change_is_not_comparable_and_never_exact(self):
        e2 = RajModel(epoch=2)
        for i in range(1, 30): e2.append(None, "K%d" % i)
        self.assertFalse(K.satisfies(e2.common_cut_vector(), self.vec)); self.assertFalse(K.exact_heads_equal(e2.common_cut_vector(), self.vec)); self.assertIsNone(K.fork_scan(e2.common_cut_vector(), self.vec))
    def test_historical_read_serves_only_a_retained_cut_whose_hash_matches(self):
        at20 = self.m.cut(20); self.assertTrue(self.m.cut_matches(at20))
        self.assertFalse(self.m.cut_matches(Basis(RAJ, 1, 20, H("not-the-history"))))                          # candidate response: UNAVAILABLE, never a guessed projection
        self.assertFalse(self.m.cut_matches(Basis(RAJ, 1, 99, H("future"))))
        self.assertFalse(self.m.cut_matches(Basis(RAJ, 2, 20, at20.head_hash)))
        before = self.m.project(SB, 20); self.m.append(SB, "LATER"); self.assertEqual(self.m.project(SB, 20), before)   # deterministic: later appends never change a past cut's projection
        q = dataclasses.replace(CQ, basis_at=BasisVector((at20,)), required_scopes=(SA, SB))
        self.assertEqual(O.ContentRequest.decode(q.encode()).basis_at.entries[0], at20)
    def test_the_projection_helper_can_fail(self):                                                              # a witness that cannot fail is not evidence
        self.assertNotEqual(self.m.project(SA, 9), self.m.project(SA, 10))
        self.assertNotEqual(self.m.cut(21), self.m.cut(22))


if __name__ == "__main__":
    unittest.main()
