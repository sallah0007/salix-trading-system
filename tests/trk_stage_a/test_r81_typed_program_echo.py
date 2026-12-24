"""R81 F05 (TR-09): `typed_program_runtime._program` enforces the EXACT echoed ref identity (types, id, version, target_hash), in BOTH phases (construction and the per-step currentness re-resolution for the classifier and the transition). Pinned, unpinned (legacy) and contradictory cases are separate. R78-R80 controls preserved (test_r56_typed_program_runtime unchanged). SIM; CODER_AUTHORED_EXECUTION.
R80 reproduction (Manager): an equal bytearray target_id/target_version and a contradictory echo.target_hash were accepted although the resolved identity matched at construction and use."""
import dataclasses, pytest
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.tracker import typed_program_runtime as P
from tests.trk_stage_a import test_r53_row_step_verifier as RV
from tests.trk_stage_a.test_r56_typed_program_runtime import manifest, classes, tclass, step_for, good_resolver, H

def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
class SBytes(bytes): pass
class SStr(str): pass
class FakeEcho:
    def __init__(self, ref, **ch): self.ref_type, self.target_id, self.target_version, self.target_hash = ref.ref_type, ref.target_id, ref.target_version, ref.target_hash; self.__dict__.update(ch)
def resolver_echo(**ch):
    base = good_resolver()
    def r(ref):
        b = base(ref); return None if b is None else (b[0], b[1], FakeEcho(ref, **ch))
    return r
def test_positive_control_exact_echo_and_the_valid_legacy_unpinned_echo_still_build_and_run():
    m = manifest(); st = step_for(m); assert callable(st)
    assert code(step_for, m, program_resolver=resolver_echo()) is None                       # an exact echo built from the requested ref's own fields: accepted (unpinned legacy)
def test_construction_phase_each_inexact_echo_is_refused_with_its_own_code():
    m = manifest()
    for label, ch, c in (("bytearray id", dict(target_id=bytearray(b"cl")), "PROGRAM_RESOLVED_REF_MISMATCH"), ("bytes subclass id", dict(target_id=SBytes(b"cl")), "PROGRAM_RESOLVED_REF_MISMATCH"),
                         ("bytearray version", dict(target_version=bytearray(b"v1")), "PROGRAM_RESOLVED_REF_MISMATCH"), ("str subclass type", dict(ref_type=SStr("x")), "PROGRAM_RESOLVED_REF_MISMATCH"),
                         ("contradictory hash on an unpinned request", dict(target_hash=b"\x09" * 32), "PROGRAM_RESOLVED_REF_MISMATCH"), ("hash type", dict(target_hash="aa"), "PROGRAM_RESOLVED_REF_MISMATCH")):
        got = code(step_for, m, program_resolver=resolver_echo(**ch)); assert got == "PROGRAM_RESOLVED_REF_MISMATCH", (label, got)
def test_pinned_request_echo_must_carry_the_exact_pin_and_the_resolved_identity_must_match():
    pinned = lambda ref: dataclasses.replace(ref, target_hash=H)
    base = good_resolver()
    def r(ref, echo_hash, ident=H):
        b = base(ref); return None if b is None else (ident, b[1], FakeEcho(ref, target_hash=echo_hash))
    mm = manifest()
    ok = dataclasses.replace(mm, step_classifier_ref=pinned(mm.step_classifier_ref), transition_program_refs=tuple((n, pinned(rf)) for n, rf in mm.transition_program_refs))
    assert code(step_for, ok, program_resolver=lambda ref: r(ref, H)) is None                                                    # pinned + exact echo + matching identity
    assert code(step_for, ok, program_resolver=lambda ref: r(ref, b"\x09" * 32)) == "PROGRAM_RESOLVED_REF_MISMATCH"             # R80: contradictory echoed hash ACCEPTED when the identity matched the pin
    assert code(step_for, ok, program_resolver=lambda ref: r(ref, None)) == "PROGRAM_RESOLVED_REF_MISMATCH"                      # the echo dropped the pin
    assert code(step_for, ok, program_resolver=lambda ref: r(ref, H, ident=b"\x07" * 32)) == "PROGRAM_HASH_MISMATCH"             # identity differs from the pin
def test_use_phase_classifier_and_transition_are_re_resolved_and_an_inexact_echo_is_refused_before_any_state():
    m = manifest(); row = RV.chain()[0]
    for target, label in ((b"cl", "classifier"), (b"t", "transition")):
        base = good_resolver(); state = {"use": False}
        def r(ref, target=target):
            b = base(ref)
            if b is None or not state["use"] or ref.target_id != target: return b
            return (b[0], b[1], FakeEcho(ref, target_id=bytearray(ref.target_id)))
        st = step_for(m, program_resolver=r); state["use"] = True
        assert code(st, None, {"x": 1.0}) == "PROGRAM_RESOLVED_REF_MISMATCH", label
        state["use"] = False; assert st(None, {"x": 1.0})                                                                             # restored: runs
def test_a_lying_property_cannot_answer_differently_on_the_second_read():
    n = []
    class Lie(FakeEcho):
        @property
        def target_id(self): n.append(1); return b"cl" if len(n) == 1 else b"zz"
        @target_id.setter
        def target_id(self, v): pass
    base = good_resolver()
    def r(ref):
        b = base(ref); return None if b is None else (b[0], b[1], Lie(ref)) if ref.target_id == b"cl" else b
    code(step_for, manifest(), program_resolver=r); assert len(n) == 1                                                            # read ONCE per resolution
def test_unsupported_malformed_shapes_stay_held_unchanged():
    m = manifest()
    for bad, c in ((lambda ref: None, "PROGRAM_UNRESOLVED_OR_MALFORMED"), (lambda ref: (H[:31], RV.ref_step, ref), "PROGRAM_IDENTITY_MALFORMED"), (lambda ref: (_ for _ in ()).throw(RuntimeError()), "PROGRAM_RESOLVER_RAISED")):
        assert code(step_for, m, program_resolver=bad) == c

# ---- golden-vector corpus identity (separate candidate evidence; governed certificate bytes untouched) ----
from tests.trk_stage_a.test_r56_typed_program_runtime import VEC, _bits, impl_a, impl_b
def _same_example_five_labels():
    ex = dict(inputs=("ADD", 1.0, 2.0), expect=("OK", _bits(3.0)))
    return [dict(id="v%d" % i, category=c, **ex) for i, c in enumerate(P.CATEGORIES)]
def test_five_labels_over_one_trivial_example_still_pass_the_gate_as_before_and_the_evidence_exposes_it():
    v = _same_example_five_labels(); assert P.golden_vector_gate(v, impl_a, impl_b) == (P.PASS, [])                                  # UNCHANGED governed gate behaviour (the Manager's finding stays visible)
    e = P.golden_corpus_evidence(v, impl_a, impl_b); assert e["gate_status"] == P.PASS and e["distinct_input_expect_pairs"] == 1 and e["categories_sharing_one_example"] == tuple(sorted(P.CATEGORIES)); assert e["vector_count"] == 5
    r = P.golden_corpus_evidence(VEC, impl_a, impl_b); assert r["distinct_input_expect_pairs"] == len({repr((x["inputs"], x["expect"])) for x in VEC}) > 1 and r["categories_sharing_one_example"] == ()
def test_two_different_corpora_have_two_identities_and_the_same_corpus_the_same_identity():
    a = _same_example_five_labels(); b = [dict(v, inputs=("ADD", 2.0, 2.0), expect=("OK", _bits(4.0))) for v in a]
    ea, eb = P.golden_corpus_evidence(a, impl_a, impl_b), P.golden_corpus_evidence(b, impl_a, impl_b)
    assert ea["gate_status"] == eb["gate_status"] == P.PASS and ea["corpus_identity"] != eb["corpus_identity"] and ea["corpus_identity"] == P.golden_corpus_evidence(_same_example_five_labels(), impl_a, impl_b)["corpus_identity"]
    assert P.golden_corpus_evidence(VEC, impl_a, impl_b)["corpus_identity"] not in (ea["corpus_identity"], eb["corpus_identity"])
def test_evidence_is_diagnostic_only_malformed_corpora_and_the_certificate_digest_is_unchanged():
    assert P.golden_corpus_evidence(None, impl_a, impl_b)["corpus_identity"] is None and P.golden_corpus_evidence([object()], impl_a, impl_b)["gate_status"] == P.FAIL
    from stage_a.tracker import typed_certification as TC
    import dataclasses as dc; assert [f.default for f in dc.fields(TC.TypedCertification) if f.name == "qualified"] == [False]          # the governed certificate still defaults qualified=False and gains no field
    assert P.golden_corpus_evidence(VEC, impl_a, impl_b)["labels"][2] == "NO_ASSURANCE_AWARDED"
