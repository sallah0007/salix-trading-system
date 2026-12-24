"""R56: generic step-cover certification, golden-vector gate and typed reference step (Parent V1.2 s27 CERTIFICATION / s28 GENERIC PROGRAM CERTIFICATION). Programs, classes, vectors and the resolver are TEST stand-ins (no grammar/opcode/instance invented; real instances HELD). The typed reference step is exercised through the ACTUAL verify_row_step with the persisted typed manifest. Clears no gate."""
import dataclasses, struct
import pytest
from stage_a.errors import Refusal
from stage_a.schema.encoding import Ref
from stage_a.tracker import typed_program_runtime as P, typed_manifest_store as TM
from stage_a.tracker.verification.verification_result import PASS as VPASS, FAIL as VFAIL
from stage_a.composer.expression import sqe_opset
from tests.trk_stage_a import test_r53_row_step_verifier as RV, test_schema_annex as SA
from tests.trk_stage_a.test_r53_row_acceptance import T as RT
from tests.trk_stage_a.test_r55_typed_manifest_port import store, _chk
H = b"\x22" * 32
def manifest(**kw): return SA.manifest(**kw)
def classes(ref): return ["C0"]
def tclass(name, ref): return "C0"
def good_resolver(prog=None, cls=lambda prior, inputs: "C0"):
    prog = prog or RV.ref_step
    def r(ref):
        if ref.target_id == b"cl": return (H, cls, ref)
        if ref.target_id == b"t": return (H, prog, ref)
        return None
    return r
def step_for(m, **kw):
    d = dict(tables=SA.T, resolve_step_classes=classes, transition_class_of=tclass, program_resolver=good_resolver()); d.update(kw); return P.typed_reference_step(m, **d)
def test_step_cover_is_one_to_one_and_unresolved_is_held():
    m = manifest(); assert P.certify_step_cover(m, resolve_step_classes=classes, transition_class_of=tclass)[0] == P.PASS
    assert P.certify_step_cover(m, resolve_step_classes=lambda r: None, transition_class_of=tclass)[0] == P.HELD
    assert P.certify_step_cover(m, resolve_step_classes=classes, transition_class_of=lambda n, r: None)[0] == P.HELD
    assert P.certify_step_cover(m, resolve_step_classes=lambda r: ["C0", "C1"], transition_class_of=tclass) [:2] == (P.FAIL, ["CLASS_WITHOUT_TRANSITION:C1"])
    assert P.certify_step_cover(m, resolve_step_classes=classes, transition_class_of=lambda n, r: "C9")[0] == P.FAIL
    m2 = manifest(transition_program_refs=(("t1", SA.R("t")), ("t2", SA.R("u")))); assert P.certify_step_cover(m2, resolve_step_classes=classes, transition_class_of=tclass)[1] == ["CLASS_HAS_TWO_TRANSITIONS:C0"]
    for bad in ([], ["C0", "C0"], [1], "C0C"): assert P.certify_step_cover(m, resolve_step_classes=lambda r, b=bad: b, transition_class_of=tclass)[0] == P.FAIL
def _verify(row, ref_step, th, s):
    return RV.V.verify_row_step(row=row, predecessor=None, schema=RV.SCHEMA, reference_step=ref_step, decode=RV.i_dec, encode=RV.i_enc, resolve_inputs=RV.resolver, input_symbols={"x": 0}, recompute_row_hash=lambda x: RV.X.row_hash(RV.RS.independent_dict(RT, x), RT.enums).hex(),
        expect_row_hash=RV.O.row_content_hash(RT, row).hex(), schema_registry=lambda v: __import__("copy").deepcopy(RV.SCHEMA), typed_manifest_check=_chk(TM.TypedManifestBinding(s, {"ab" * 32: th}.get), "ab" * 32), invariant_resolver=lambda ref: (H, (lambda st, p, i: True), ref))
def test_the_typed_manifests_own_programs_drive_the_actual_row_verification_and_every_break_is_non_pass():
    row = RV.chain()[0]; s = store(); m = manifest(feature_id=row.feature_id, feature_version=row.feature_version); th = s.put(m).manifest_hash; row = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(th))
    r = _verify(row, step_for(m), th, s); assert r.status == VPASS and ("successor_state_equals_reference", True) in r.checks
    wrong = lambda prior, inputs: {k: (v + 1.0 if isinstance(v, float) else v) for k, v in RV.ref_step(prior, inputs).items()}
    assert _verify(row, step_for(m, program_resolver=good_resolver(prog=wrong)), th, s).status == VFAIL                                            # a different program computes a different successor
    assert _verify(row, step_for(m, program_resolver=good_resolver(cls=lambda p, i: "C9")), th, s).status == VFAIL                                 # classifier returns an undeclared class
    for bad, code in ((lambda ref: None, "PROGRAM_UNRESOLVED_OR_MALFORMED"), (lambda ref: (H[:31], RV.ref_step, ref), "PROGRAM_IDENTITY_MALFORMED"), (lambda ref: (H, RV.ref_step, dataclasses.replace(ref, target_id=b"z")), "PROGRAM_RESOLVED_REF_MISMATCH"),
                      (lambda ref: (_ for _ in ()).throw(RuntimeError()), "PROGRAM_RESOLVER_RAISED")):
        with pytest.raises(Refusal) as e: step_for(m, program_resolver=bad)
        assert e.value.code == code
    pinned = manifest(step_classifier_ref=Ref("RULE", b"cl", b"v1", b"\x33" * 32))
    with pytest.raises(Refusal) as e: step_for(pinned)
    assert e.value.code == "PROGRAM_HASH_MISMATCH"
    with pytest.raises(Refusal) as e: step_for(m, resolve_step_classes=lambda r: None)
    assert e.value.code == "STEP_COVER_HELD"
    assert _verify(row, step_for(m, program_resolver=good_resolver()), th, s).status == VPASS                                                         # restoration
def _bits(x): return struct.pack(">d", x)
def impl_a(inp):
    op, a, b = inp; return _bits(sqe_opset.scalar(op, a, b))
def impl_b(inp):
    """Independent reference: exact rational arithmetic rounded once (ties-to-even) by float(Fraction); same fail-closed rules written separately."""
    from fractions import Fraction; import math
    op, a, b = inp
    if not (math.isfinite(a) and math.isfinite(b)): raise Refusal("x", code="NON_FINITE_INPUT")
    fa, fb = Fraction(a), Fraction(b)
    if op == "DIVIDE_GUARDED" and fb == 0: raise Refusal("x", code="DOMAIN_DIV_ZERO")
    exact = {"ADD": fa + fb, "SUBTRACT": fa - fb, "MULTIPLY": fa * fb, "DIVIDE_GUARDED": (fa / fb if fb else 0)}[op]
    try: r = float(exact)
    except OverflowError: raise Refusal("x", code="NON_FINITE_RESULT")
    if not math.isfinite(r): raise Refusal("x", code="NON_FINITE_RESULT")
    return _bits(0.0 if r == 0.0 else r)
MAXF = 1.7976931348623157e308
VEC = [dict(id="b", category="boundary", inputs=("ADD", MAXF, 0.0), expect=("OK", _bits(MAXF))), dict(id="z", category="signed_zero", inputs=("ADD", 0.0, -0.0), expect=("OK", b"\x00" * 8)), dict(id="zz", category="signed_zero", inputs=("MULTIPLY", -0.0, 5.0), expect=("OK", b"\x00" * 8)),
       dict(id="s", category="subnormal", inputs=("ADD", 5e-324, 0.0), expect=("OK", _bits(5e-324))), dict(id="o", category="overflow", inputs=("MULTIPLY", MAXF, 2.0), expect=("REFUSE", "NON_FINITE_RESULT")), dict(id="d", category="domain_failure", inputs=("DIVIDE_GUARDED", 1.0, -0.0), expect=("REFUSE", "DOMAIN_DIV_ZERO")),
       dict(id="r", category="boundary", inputs=("ADD", 0.1, 0.2), expect=("OK", _bits(0.1 + 0.2)))]
def test_golden_gate_requires_all_categories_two_distinct_implementations_and_bit_exact_agreement():
    assert P.golden_vector_gate(VEC, impl_a, impl_b) == (P.PASS, [])
    assert P.golden_vector_gate(VEC, impl_a, impl_a)[0] == P.HELD and P.golden_vector_gate(VEC, impl_a, lambda i: impl_a(i))[0] == P.PASS                         # a wrapper has its own code object: identity check only, disclosed
    assert P.golden_vector_gate([v for v in VEC if v["category"] != "subnormal"], impl_a, impl_b) == (P.HELD, ["CATEGORIES_MISSING:subnormal"])
    assert P.golden_vector_gate([], impl_a, impl_b)[0] == P.HELD
    bad = [dict(v) for v in VEC]; bad[3]["expect"] = ("OK", _bits(0.0)); assert P.golden_vector_gate(bad, impl_a, impl_b) == (P.FAIL, ["A_MISMATCH:s", "B_MISMATCH:s"])      # flush-to-zero expectation is caught on BOTH
    flush = lambda inp: b"\x00" * 8 if inp == ("ADD", 5e-324, 0.0) else impl_b(inp); r = P.golden_vector_gate(VEC, impl_a, flush); assert r == (P.FAIL, ["B_MISMATCH:s"])
    neg0 = lambda inp: _bits(-0.0) if inp[0] == "MULTIPLY" and inp[1] == -0.0 else impl_b(inp); assert P.golden_vector_gate(VEC, impl_a, neg0) == (P.FAIL, ["B_MISMATCH:zz"])
    assert P.golden_vector_gate([dict(VEC[0], extra=1)] + VEC[1:], impl_a, impl_b)[0] == P.FAIL
def test_classifier_returning_an_undeclared_or_non_string_class_is_refused_with_its_own_code():
    m = manifest()
    for bad in ("C9", None, 0, ["C0"]):
        step = step_for(m, program_resolver=good_resolver(cls=lambda p, i, b=bad: b))
        with pytest.raises(Refusal) as e: step(None, {"x": 1.0})
        assert e.value.code == "STEP_CLASS_UNDECLARED", bad
    assert step_for(m)(None, {"x": 1.0}) == RV.ref_step(None, {"x": 1.0})

def test_a_step_built_from_a_foreign_manifests_programs_is_not_bound_to_this_row_even_with_the_same_output():
    """Root finding on #250: a SECOND genuine persisted manifest (same feature/version, transition ref RULE/FOREIGN) produced a step computing the same correct successor; it passed the verifier bound to the row's OWN manifest. The step now declares its manifest hash and the verifier compares it with the manifest the row is bound to."""
    row = RV.chain()[0]; s = store(); own = manifest(feature_id=row.feature_id, feature_version=row.feature_version); th = s.put(own).manifest_hash
    foreign = manifest(feature_id=row.feature_id, feature_version=row.feature_version, transition_program_refs=(("t1", SA.R("FOREIGN")),)); fh = s.put(foreign).manifest_hash; assert fh != th
    row = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(th))
    def res(ref):
        if ref.target_id == b"cl": return (H, lambda prior, inputs: "C0", ref)
        if ref.target_id in (b"t", b"FOREIGN"): return (H, RV.ref_step, ref)                               # same correct successor either way
    r = _verify(row, step_for(own, program_resolver=res), th, s); assert r.status == VPASS and ("reference_programs_bound_to_row_manifest", True) in r.checks and dict(r.subject)["reference_program_manifest_hash"] == th
    assert "classifier=" in dict(r.subject)["reference_program_identities"]
    f = _verify(row, step_for(foreign, program_resolver=res), th, s); assert f.status == VFAIL and ("reference_programs_bound_to_row_manifest", False) in f.checks and dict(f.subject)["reference_program_manifest_hash"] == fh
    assert _verify(row, RV.ref_step, th, s).status == VPASS                                                                          # a plain callable (legacy SIM route) declares nothing and is not rejected
def test_a_resolver_that_changes_after_the_step_is_built_is_refused_and_restoration_passes():
    row = RV.chain()[0]; s = store(); m = manifest(feature_id=row.feature_id, feature_version=row.feature_version); th = s.put(m).manifest_hash; row = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(th))
    state = {"h": H}
    def res(ref):
        if ref.target_id == b"cl": return (state["h"], lambda prior, inputs: "C0", ref)
        return (state["h"], RV.ref_step, ref)
    step = step_for(m, program_resolver=res); assert _verify(row, step, th, s).status == VPASS
    state["h"] = b"\x44" * 32
    with pytest.raises(Refusal) as e: step(None, {"x": 1.0})
    assert e.value.code == "PROGRAM_IDENTITY_CHANGED"; assert _verify(row, step, th, s).status == VFAIL
    state["h"] = H; assert _verify(row, step, th, s).status == VPASS
    class Gone: pass
    state["h"] = None
    with pytest.raises(Refusal): step(None, {"x": 1.0})


def test_only_plain_vector_snapshots_reach_the_implementations():
    class EmptyAfterValidation(list):
        calls = 0

        def __iter__(self):
            self.calls += 1
            return super().__iter__() if self.calls == 1 else iter(())

    assert P.golden_vector_gate(EmptyAfterValidation(VEC), impl_a, impl_b)[0] != P.PASS
    assert P.golden_vector_gate([dict(VEC[0], category=[])] + VEC[1:], impl_a, impl_b)[0] == P.FAIL
    assert P.golden_vector_gate([dict(VEC[0], inputs=object())] + VEC[1:], impl_a, impl_b)[0] == P.FAIL
