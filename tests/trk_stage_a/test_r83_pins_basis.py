"""R83 items 7-8 (SIM; CODER_AUTHORED_EXECUTION): (7) the row/pin verifier source binds the COMPUTED program digest and an exact typed input ref; (8) the strict evaluation captures ONE versioned coherent basis (joint answer, rights evidence, pin, program digest, ceiling) before and after the evaluation. The legacy unguarded routes are exercised as labelled characterizations."""
import unittest
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.candidate_s3a import artifact_binding as AB
from stage_a.tracker import sim_value_chain as V
from . import r81_world as W, test_r79_binding_snapshots as B79
from .test_r82_sealed_binding import mk, code

def rights_v(n=1, ev="rights-1"): return lambda key, f, av, asof: V.RightsEvidence("ALLOWED", 0, ev, None, n)
def strict(w, **k): return w.chain_obj(strict=True, **k)
class Hook:
    """wraps a callable; `at` maps call number (1-based) to a side effect run BEFORE that call answers"""
    def __init__(s, f, at): s.f, s.at, s.n = f, at, 0
    def __call__(s, *a, **k):
        s.n += 1
        if s.n in s.at: s.at[s.n]()
        return s.f(*a, **k)
class Auth:
    def __init__(s, real, at): s.real, s.h = real, Hook(real.resolve, at)
    def resolve(s, *a): return s.h(*a)
    def __getattr__(s, n): return getattr(s.real, n)

class Pins(unittest.TestCase):
    def setUp(self): self.c = mk(100., 13.); self.c.rights = rights_v()
    def test_1_wrong_digest_label_is_refused_at_construction_and_the_computed_digest_is_what_rows_bind(self):
        self.assertEqual(code(lambda: self.c.chain_obj(program_digest="WRONG")), "SIM_CHAIN_PROGRAM_DIGEST_DIFFERS_HELD")                              # R82 accepted this (probe: `ch.resolve_inputs([(r,h)])` succeeded)
        ch = self.c.chain_obj(); self.assertEqual(ch.pd, B79.Z.program_digest_of_bytes(B79.PA)[1])
        self.assertEqual(code(lambda: self.c.chain_obj(eval_kw=dict(self.c.chain_obj().kw, program_bytes=b"x"))), "SIM_CHAIN_PROGRAM_BYTES_UNREADABLE_HELD")
    def test_2_each_typed_ref_tamper_is_refused_by_the_verifier_source_and_the_exact_ref_is_accepted(self):
        ch = self.c.chain_obj(); d = ch.derive(20, None, "H1"); v, _ = ch.evaluate(d); r, h = ch.row_ref(d, 0, v); self.assertIsNotNone(ch.resolve_inputs([(r, h)]))
        tid = r.target_id; padded = tid.replace(b"|20|20|", b"|020|20|"); self.assertNotEqual(padded, tid)
        for bad in (Ref("OTHER", tid, r.target_version, None), Ref(r.ref_type, tid, b"other", None), Ref(r.ref_type, padded, r.target_version, None), Ref(r.ref_type, tid, r.target_version, b"\0" * 32),
                    Ref(r.ref_type, b"\xff" + tid, r.target_version, None), Ref(r.ref_type, tid + b"|x", r.target_version, None), Ref(r.ref_type, tid.replace(b"|20|20|", b"|+20|20|"), r.target_version, None)):
            self.assertIsNone(ch.resolve_inputs([(bad, h)]), bad)
        self.assertIsNone(ch.resolve_inputs([(r, h), (r, h)]))                  # duplicates
        self.assertIsNone(ch.resolve_inputs([(r, h + b"x")])); self.assertIsNone(ch.resolve_inputs([(r, "00" * 32)])); self.assertIsNone(ch.resolve_inputs(["bad"])); self.assertIsNone(ch.resolve_inputs([(tid, h)]))
    def test_3_strict_pin_parse_has_typed_refusals(self):
        ok = V.parse_pin_id(b"a|XAUUSD|H1|20|20|SEG,ROW|0"); self.assertEqual(ok, (("a", "XAUUSD", "H1", 20, 20, ("SEG", "ROW")), 0))
        for bad in (b"a|X|H1|020|20||0", b"a|X|H1|20|20||-1", b"a|X|H1|20|20|A,A|0", b"a|X|H1|20|20|A,|0", b"a|X|H1|20|20||0|x", b"\xff|X|H1|20|20||0", "str", b"a||H1|20|20||0", b"a|X|H1|2 0|20||0"):
            self.assertEqual(code(lambda: V.parse_pin_id(bad)), "SIM_PIN_ID_MALFORMED", bad)

class Basis(unittest.TestCase):
    def setUp(self): self.w = mk(990., 3.); self.w.rights = rights_v()
    def test_1_the_manager_probe_the_legacy_route_evaluates_then_the_strict_route_refuses_the_moved_rights(self):
        w = self.w; d = w.derive(); revoke = lambda: setattr(w, "rights", lambda *a: V.RightsEvidence("REVOKED", 0, "REVOKED"))
        legacy = w.chain_obj(authority=Auth(w.auth, {2: revoke})); self.assertEqual(legacy.evaluate(d)[0], 993.0)                                  # LEGACY (labelled): rights revoked mid-way, still evaluated
        w.rights = rights_v(); w.auth = Auth(w.auth.real if isinstance(w.auth, Auth) else w.auth, {2: revoke}); s = strict(w); self.assertIsNotNone(code(lambda: s.evaluate_strict(d))); w.rights = rights_v()
    def test_2_a_change_at_every_lookup_position_is_held_and_a_stable_basis_evaluates(self):
        w = self.w; base = w.auth; s0 = strict(w); d = s0.derive(20, None, "H1"); self.assertEqual(s0.evaluate_strict(d)[0], 993.0)                 # positive control
        key = (B79.RA.ref_type, B79.RA.target_id); same = lambda: base.put_program(base._p[key])                                                       # identical content, sequence advances
        w.auth = Auth(base, {1: same}); w.rights = rights_v(); self.assertEqual(strict(w).evaluate_strict(d)[0], 993.0)      # a change BEFORE the first lookup is simply the basis (both lookups agree): same content, evaluates
        for n in (2, 3, 4):                                                                                           # joint lookups: calls 1,2 (first capture), 3,4 (second capture)
            w.auth = Auth(base, {n: same}); w.rights = rights_v(); self.assertEqual(code(lambda: strict(w).evaluate_strict(d)), "SIM_USE_BASIS_MOVED_HELD", n)
        w.auth = base; w.rights = rights_v(); self.assertEqual(strict(w).evaluate_strict(d)[0], 993.0)
    def test_3_rights_scope_evidence_or_version_change_between_captures_is_held(self):
        w = self.w; d = strict(w).derive(20, None, "H1"); state = {"v": rights_v(1, "r1")}
        for n, new in ((1, rights_v(2, "r2")), (2, rights_v(2, "r2")), (3, rights_v(2, "r2")), (3, rights_v(1, "r1b")), (3, lambda *a: V.RightsEvidence("ALLOWED", 0, "r1", ("XAUUSD", "H1"), 1))):
            state["v"] = rights_v(1, "r1"); w.rights = Hook(lambda *a: state["v"](*a), {n: (lambda new=new: state.__setitem__("v", new))})
            self.assertIn(code(lambda: strict(w).evaluate_strict(d)), ("SIM_USE_BASIS_MOVED_HELD", "SIM_DERIVED_DIFFERS_FROM_PINNED_RECHECK"), n)
        w.rights = rights_v(); self.assertEqual(strict(w).evaluate_strict(d)[0], 993.0)
    def test_4_aba_on_the_joint_source_is_seen_because_the_sequence_only_moves_forward(self):
        import copy
        w = self.w; base = w.auth; d = strict(w).derive(20, None, "H1"); key = (B79.RA.ref_type, B79.RA.target_id); orig = copy.deepcopy(base._p[key])
        def aba(): base.put_program(orig); base.put_program(orig)                                                     # the same content put back: A -> A, but the decision sequence advanced twice
        w.auth = Auth(base, {3: aba}); self.assertEqual(code(lambda: strict(w).evaluate_strict(d)), "SIM_USE_BASIS_MOVED_HELD"); w.auth = base
    def test_4b_a_constant_version_token_with_an_advancing_sequence_is_still_a_moved_basis(self):
        w = self.w; base = w.auth; d = strict(w).derive(20, None, "H1"); seq = [100]
        class Flat:
            def resolve(s, *a):
                j = base.resolve(*a); seq[0] += 1; return AB.JointResolved(j.program, j.ceiling, b"constant-token", seq[0])
        self.assertEqual(code(lambda: strict(w, authority=Flat()).evaluate_strict(d)), "SIM_USE_BASIS_MOVED_HELD")
    def test_5_unversioned_rights_or_joint_hold_the_strict_route(self):
        w = self.w; d = strict(w).derive(20, None, "H1"); w.rights = lambda *a: V.RightsEvidence("ALLOWED", 0, "e1")
        self.assertEqual(code(lambda: strict(w).evaluate_strict(d)), "SIM_USE_BASIS_UNVERSIONED_HELD")
        w.rights = rights_v()
        class NoSeq:
            def resolve(s, *a): j = w.auth.resolve(*a); return AB.JointResolved(j.program, j.ceiling, j.joint_version, None)
        self.assertEqual(code(lambda: strict(w, authority=NoSeq()).evaluate_strict(d)), "SIM_USE_BASIS_UNVERSIONED_HELD")
