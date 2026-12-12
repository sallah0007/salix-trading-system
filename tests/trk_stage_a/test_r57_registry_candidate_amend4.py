"""R57 amendment 4, item 4: isolated Registry Batch 1. Every selector form is arity/type-validated before encoding (typed FAIL, never an escaped ValueError/AttributeError), and the helper relation paths enforce the same wire bounds the codec does (journal id 1..64 bytes, head hash 32 bytes, epoch/seq u64, 1..8 entries). Consistency only; authority HELD; no Batch 2."""
import dataclasses, unittest
from stage_a.tracker.registry_candidate_synthetic import checkers as K
from stage_a.tracker.registry_candidate_synthetic.wire import Basis, BasisVector, Scope, PolicyRef
from tests.trk_stage_a.r57_candidate_fixtures import *
from tests.trk_stage_a.test_r57_registry_candidate_checkers import trace_a

class Selectors(unittest.TestCase):
    def chain(self, q): return build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, query=q)
    def test_malformed_selectors_for_every_kind_are_typed_fails_and_the_valid_ones_are_not_malformed(self):
        sc = Scope(b"XAUUSD", b"H4", b"E1"); pol = Q_STALE.search_policy; bad = []
        for kind, sels in ((1, [(), (b"r", b"x"), (1,), (object(),), ("s",)]), (2, [(), (b"x" * 16,), (b"x" * 16, b"v1"), (b"x" * 16, b"v1", object()), (b"x" * 16, 1, None), (1, b"v1", None), (b"x" * 16, b"v1", None, b"x")]),
                           (3, [(), (b"d" * 32, b"c"), (b"d" * 32, b"c", object()), (b"d" * 32, 5, pol), (object(), b"c", pol), (b"d" * 32, b"c", pol, 1)])):
            for sel in sels: bad.append((kind, sel))
        bad += [(0, (b"r",)), (4, (b"r",)), (True, (b"r",)), ("1", (b"r",)), (None, (b"r",))]
        for kind, sel in bad:
            with self.subTest(kind=kind, selector=repr(sel)[:60]):
                q = dataclasses.replace(Q_STALE, selector_kind=kind, selector=sel); r = trace_a(self.chain(Q_STALE), own_query=q)          # NEVER raises
                self.assertFalse(r.ok); self.assertTrue(r.code.startswith("MALFORMED:MALFORMED_TYPE:own_query.") or (type(kind) is int and kind in (0, 4) and r.code == "MALFORMED:MALFORMED_TAG"), r.code)          # out-of-range integer kinds keep the codec's established MALFORMED_TAG
    def test_the_exact_selector_forms_still_pass_the_shape_check(self):
        for q in (CQ, Q_STALE): self.assertIsNone(K._query_shape_defect(q))
        pol = Q_STALE.search_policy; sc = Scope(b"XAUUSD", b"H4", b"E1")
        for kind, sel in ((1, (b"ref",)), (2, (b"x" * 16, b"v1", sc)), (2, (b"x" * 16, b"v1", None)), (3, (b"d" * 32, b"content", pol))): self.assertIsNone(K._query_shape_defect(dataclasses.replace(Q_STALE, selector_kind=kind, selector=sel)), (kind, sel))
    def test_the_two_reported_escapes_are_gone(self):
        for q in (dataclasses.replace(Q_STALE, selector=()), dataclasses.replace(Q_STALE, selector_kind=2, selector=(b"x" * 16, b"v1", object()))):
            self.assertFalse(trace_a(self.chain(Q_STALE), own_query=q).ok)

class Bounds(unittest.TestCase):
    def variants(self):
        return {"empty hash": Basis(b"J1", 1, 41, b""), "short hash": Basis(b"J1", 1, 41, b"x" * 31), "long hash": Basis(b"J1", 1, 41, b"x" * 33), "epoch -1": Basis(b"J1", -1, 41, B41.head_hash), "epoch 2**64": Basis(b"J1", 2 ** 64, 41, B41.head_hash),
                "seq 2**64": Basis(b"J1", 1, 2 ** 64, B41.head_hash), "seq -1": Basis(b"J1", 1, -1, B41.head_hash), "empty journal id": Basis(b"", 1, 41, B41.head_hash), "journal id 65 bytes": Basis(b"j" * 65, 1, 41, B41.head_hash)}
    def test_each_out_of_bounds_entry_is_refused_by_exact_heads_compare_and_by_the_helpers(self):
        for name, bad in self.variants().items():
            with self.subTest(case=name):
                ok, why = K.exact_heads_compare([bad], [B41]); self.assertEqual((ok, why is not None), (False, True), name)          # the decoded-path reference refuses it
                for act, req in (([bad], [bad]), ([B41], [bad]), ([bad], [B41])):
                    ok, why = K.satisfies_checked(act, req); self.assertEqual((ok, why is not None), (False, True), (name, "satisfies"))          # a typed refusal, never a True and never a silent (False, None)
                for vs in (([bad],), ([B41], [bad]), ([bad], [B41])):
                    v, why = K.fork_scan_checked(*vs); self.assertIsNone(v); self.assertIsNotNone(why, (name, "fork scan"))          # never (None, None), which means "no fork found"
    def test_legitimate_vectors_behave_as_before(self):
        self.assertEqual(K.satisfies_checked([B41], [B41]), (True, None)); self.assertEqual(K.satisfies_checked([B50], [B41]), (True, None)); self.assertEqual(K.satisfies_checked([B41], [B50]), (False, None))          # lower-bound semantics
        self.assertEqual(K.fork_scan_checked([B41]), (None, None)); self.assertEqual(K.fork_scan_checked([B41, B50]), (None, None))
        edge = Basis(b"j" * 64, 0, 0, b"h" * 32); top = Basis(b"J1", 2 ** 64 - 1, 2 ** 64 - 1, b"h" * 32)
        for e in (edge, top): self.assertEqual(K.satisfies_checked([e], [e]), (True, None)); self.assertEqual(K.fork_scan_checked([e]), (None, None))
        self.assertEqual(K.satisfies_checked(None, None), (True, None))
    def test_more_than_eight_entries_is_not_a_vector(self):
        many = [Basis(b"J%d" % i, 1, 1, b"h" * 32) for i in range(9)]; ok, why = K.satisfies_checked(many, [many[0]]); self.assertEqual((ok, why is not None), (False, True))
class JournalProfile(unittest.TestCase):
    def test_journal_ids_follow_the_existing_token64_profile_in_the_helpers_as_in_exact_heads_compare(self):
        for name, jid in (("trailing LF", b"J1\n"), ("slash", b"bad/journal"), ("NUL", b"J\x001"), ("space", b"a b"), ("high byte", b"J\xff")):
            with self.subTest(case=name):
                bad = Basis(jid, 1, 41, B41.head_hash); ok, why = K.exact_heads_compare([bad], [B41]); self.assertEqual((ok, why is not None), (False, True))
                for act, req in (([bad], [bad]), ([B41], [bad]), ([bad], [B41])): ok, why = K.satisfies_checked(act, req); self.assertEqual((ok, why is not None), (False, True), name)
                v, why = K.fork_scan_checked([bad]); self.assertEqual((v, why is not None), (None, True), name)
        self.assertEqual(K.satisfies_checked([B41], [B41]), (True, None)); self.assertEqual(K.fork_scan_checked([B41, B50]), (None, None))
if __name__ == "__main__": unittest.main()
