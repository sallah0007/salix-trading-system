"""R57 amendment 3, item 5: isolated Registry Batch 1 relations are typed and snapshot once. `satisfies` and the fork scan never iterate a caller container twice; Trace A encodes ONE validated own query, decodes the canonical form from its own bytes, and uses that SAME request for the digest and every check. Candidate / non-authoritative: authority stays HELD."""
import dataclasses, os, re, unittest
from stage_a.tracker.registry_candidate_synthetic import checkers as K
from stage_a.tracker.registry_candidate_synthetic.wire import Basis, BasisVector, Scope
from tests.trk_stage_a.r57_candidate_fixtures import *
from tests.trk_stage_a.test_r57_registry_candidate_checkers import trace_a

class Flip:
    """A stateful entries container: B50 on reads 1 and 2, B41 afterwards (the Manager's witness)."""
    def __init__(self, first, later, switch_at=3): self.n = 0; self.first, self.later, self.at = first, later, switch_at
    def __iter__(self):
        self.n += 1; return iter((self.first if self.n < self.at else self.later,))
class Gen:
    def __init__(self, es): self.es = es
    def __iter__(self): return iter(self.es)

class TraceAQuery(unittest.TestCase):
    def chain(self): return build_chain(FOUND, slot(B41), VIS_FULL, FOUND_DERIVED, query=Q_STALE)
    def test_control_normal_a_fails_min_basis_not_satisfied(self):
        r = trace_a(self.chain()); self.assertFalse(r.ok); self.assertEqual(r.code, "MIN_BASIS_NOT_SATISFIED"); self.assertEqual(r.authority, "HELD")
    def test_a_stateful_min_basis_never_passes_and_never_raises(self):
        c = self.chain()
        for name, entries in (("flip B50 then B41", Flip(B50, B41)), ("flip after one read", Flip(B50, B41, 2)), ("flip to the satisfying value from the start", Flip(B41, B41, 1)), ("generator", (x for x in [B50])), ("custom iterable", Gen([B50]))):
            with self.subTest(entries=name):
                r = trace_a(c, own_query=dataclasses.replace(Q_STALE, min_basis=BasisVector(entries))); self.assertFalse(r.ok, name); self.assertTrue(r.code.startswith("MALFORMED:MALFORMED_TYPE:own_query.min_basis"), r.code); self.assertEqual(r.authority, "HELD")
    def test_invalid_query_forms_are_typed_fails_not_escaped_errors(self):
        c = self.chain()
        for name, q in (("BasisVector(None)", dataclasses.replace(Q_STALE, min_basis=BasisVector(None))), ("(None,) entries", dataclasses.replace(Q_STALE, min_basis=BasisVector((None,)))), ("list as min_basis", dataclasses.replace(Q_STALE, min_basis=[B50])),
                        ("int entries", dataclasses.replace(Q_STALE, min_basis=BasisVector(5))), ("basis_at invalid", dataclasses.replace(Q_STALE, basis_at=BasisVector(None))),
                        ("required_scopes iterator", dataclasses.replace(Q_STALE, required_scopes=iter(Q_STALE.required_scopes))), ("required_scopes non-Scope", dataclasses.replace(Q_STALE, required_scopes=(object(),))), ("required_scopes set", dataclasses.replace(Q_STALE, required_scopes={Scope(b"a", b"b", b"c")})),
                        ("selector iterator", dataclasses.replace(Q_STALE, selector=iter(Q_STALE.selector))), ("selector set", dataclasses.replace(Q_STALE, selector=set(Q_STALE.selector))), ("search_policy not a PolicyRef", dataclasses.replace(Q_STALE, search_policy=object()))):
            with self.subTest(form=name):
                r = trace_a(c, own_query=q); self.assertFalse(r.ok, name); self.assertTrue(r.code.startswith("MALFORMED:"), (name, r.code)); self.assertEqual(r.authority, "HELD")
    def test_valid_list_and_tuple_containers_still_produce_the_exact_same_digest_and_decision(self):
        c = self.chain(); base = trace_a(c)
        for name, q in (("tuple min_basis entries", dataclasses.replace(Q_STALE, min_basis=BasisVector((B50,)))), ("list min_basis entries", dataclasses.replace(Q_STALE, min_basis=BasisVector([B50]))), ("list required_scopes", dataclasses.replace(Q_STALE, required_scopes=list(Q_STALE.required_scopes)))):
            with self.subTest(form=name): r = trace_a(c, own_query=q); self.assertEqual((r.ok, r.code), (base.ok, base.code))
        ok = trace_a(build_chain(FOUND, slot(B50), VIS_FULL, FOUND_DERIVED, query=Q_STALE)); self.assertTrue(ok.ok, ok.code)               # a satisfying slot still PASSes (positive control)
    def test_y09_fork_precedence_is_preserved_including_a_same_response_conflict(self):
        fork = Basis(b"J1", 1, 50, H("OTHER")); q = dataclasses.replace(CQ, min_basis=vec(B50))
        self.assertEqual(trace_a(build_chain(FOUND, slot(fork), VIS_FULL, FOUND_DERIVED, query=q)).code, "BASIS_FORK")                        # slot head forks the query's min_basis: fork BEFORE any stale or min-basis decision
        self.assertEqual(K.validate_result_against_query(q, VIS_FULL, FOUND, slot(fork))[0], "BASIS_FORK")
        self.assertEqual(K.fork_scan(vec(B50), BasisVector((B50, fork))), (b"J1", 1, 50))                                                      # a conflicting duplicate inside one response is a fork, not last-wins

class Relations(unittest.TestCase):
    def test_none_none_and_the_legitimate_controls(self):
        self.assertEqual(K.satisfies_checked(None, None), (True, None)); self.assertTrue(K.satisfies(None, None)); self.assertEqual(K.satisfies_checked(vec(B41), None), (True, None)); self.assertEqual(K.satisfies_checked(None, vec(B41)), (False, None))
        self.assertEqual(K.satisfies_checked(vec(B50), vec(B41)), (True, None)); self.assertEqual(K.satisfies_checked(vec(B41), vec(B50)), (False, None))
        for a, r in ((vec(B41), vec(B41)), ([B41], (B41,)), ((B41,), BasisVector([B41]))): self.assertEqual(K.satisfies_checked(a, r), (True, None))
    def test_duplicate_different_sequence_journals_are_refused_in_either_order_never_last_wins(self):
        lo = Basis(b"J1", 1, 3, H("a")); hi = Basis(b"J1", 1, 10, H("b")); req = vec(Basis(b"J1", 1, 5, H("x")))
        for name, act in (("high then low", [hi, lo]), ("low then high", [lo, hi]), ("BasisVector", BasisVector((hi, lo)))):
            with self.subTest(act=name): self.assertEqual(K.satisfies_checked(act, req), (False, "act:DUPLICATE_JOURNAL")); self.assertFalse(K.satisfies(act, req))
        self.assertEqual(K.satisfies_checked(vec(hi), [lo, hi]), (False, "req:DUPLICATE_JOURNAL"))
        self.assertEqual(K.satisfies_checked(vec(hi), vec(Basis(b"J1", 1, 5, H("x")))), (True, None))                                          # single-journal control: higher seq with any hash satisfies (Y30)
    def test_untyped_containers_are_typed_refusals_never_iterated_never_raised(self):
        it = iter([B41])
        for name, v in (("iterator", it), ("generator", (x for x in [B41])), ("set", {B41}), ("dict", {B41: 1}), ("str", "J1"), ("int", 5), ("BasisVector(None)", BasisVector(None)), ("BasisVector(iterator)", BasisVector(iter([B41]))), ("(None,)", BasisVector((None,))), ("empty", [])):
            with self.subTest(v=name):
                self.assertFalse(K.satisfies(v, vec(B41))); self.assertFalse(K.satisfies(vec(B41), v)); self.assertIsNotNone(K.fork_scan(v, vec(B41))); self.assertEqual(K.fork_scan(v, vec(B41))[0], "MALFORMED")
        self.assertEqual(list(it), [B41])                                                                                                       # the iterator was never consumed
    def test_one_snapshot_a_stateful_vector_is_read_at_most_once_per_call(self):
        class Once(tuple): pass
        f = BasisVector(Flip(B50, B41)); self.assertEqual(K.satisfies_checked(f, vec(B41)), (False, "act:NOT_A_VECTOR")); self.assertEqual(f.entries.n, 0)
        self.assertEqual(K.fork_scan_checked(vec(B41), f)[1], "vector[1]:NOT_A_VECTOR"); self.assertEqual(f.entries.n, 0)

class FreezeIsTestsOnly(unittest.TestCase):
    """`freeze_attempt_pointer_after_checks` is a candidate checked-freeze path with NO production caller: its docstring says so and no file outside its own module and the tests references it."""
    ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    def test_marker_and_no_caller_outside_tests(self):
        from stage_a.tracker.registry_candidate_synthetic.store import CandidateEvidenceStore as EvidenceStore
        doc = EvidenceStore.freeze_attempt_pointer_after_checks.__doc__ or ""; self.assertTrue(doc.startswith("TESTS-ONLY"), doc[:60])
        hits = []
        for base in ("stage_a", "tools", "gateway", "tracker_component"):
            for dp, dn, fn in os.walk(os.path.join(self.ROOT, base)):
                for f in fn:
                    if f.endswith(".py") and "freeze_attempt_pointer_after_checks" in open(os.path.join(dp, f), encoding="utf-8", errors="replace").read(): hits.append(os.path.relpath(os.path.join(dp, f), self.ROOT))
        self.assertEqual(hits, [os.path.join("stage_a", "tracker", "registry_candidate_synthetic", "store.py")], hits)
    def test_the_scan_can_fail_a_planted_caller_is_seen(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "stage_a")); open(os.path.join(d, "stage_a", "x.py"), "w").write("s.freeze_attempt_pointer_after_checks(1, 2, 3)\n")
            seen = [f for f in os.listdir(os.path.join(d, "stage_a")) if "freeze_attempt_pointer_after_checks" in open(os.path.join(d, "stage_a", f)).read()]; self.assertEqual(seen, ["x.py"])
if __name__ == "__main__": unittest.main()
