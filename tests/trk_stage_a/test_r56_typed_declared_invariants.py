"""R56 (Root finding on #244): a typed manifest's own DECLARED invariant_program_refs (Annex690 p112 INVARIANT_PROGRAM_REFS [1..N]) must not vanish. They are enumerated from the same bound manifest load and resolved through the SUPPLIED invariant resolver;
unresolved -> HELD (non-PASS), false rule -> FAIL, genuine true rule -> PASS. The rule bodies here are TEST stand-ins (no grammar/opcode invented). Scope: this is declaration ENUMERATION + supplied-resolver evaluation, not an independent typed program evaluator (held)."""
import dataclasses
from tests.trk_stage_a import test_r53_row_step_verifier as RV, test_schema_annex as SA
from tests.trk_stage_a.test_r53_row_acceptance import T as RT
from tests.trk_stage_a.test_r55_typed_manifest_port import store, _chk
from stage_a.tracker import typed_manifest_store as TM
from stage_a.tracker.verification.verification_result import PASS, FAIL, INSUFFICIENT_EVIDENCE
EXPR = "ab" * 32
def _setup(**mkw):
    row = RV.chain()[0]; s = store()
    th = s.put(SA.manifest(feature_id=row.feature_id, feature_version=row.feature_version, **mkw)).manifest_hash
    return dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(th)), s, th
def _v(row, check, resolver):
    return RV.V.verify_row_step(row=row, predecessor=None, schema=RV.SCHEMA, reference_step=RV.ref_step, decode=RV.i_dec, encode=RV.i_enc, resolve_inputs=RV.resolver, input_symbols={"x": 0},
        recompute_row_hash=lambda x: RV.X.row_hash(RV.RS.independent_dict(RT, x), RT.enums).hex(), expect_row_hash=RV.O.row_content_hash(RT, row).hex(), schema_registry=lambda ver: __import__("copy").deepcopy(RV.SCHEMA),
        typed_manifest_check=check, invariant_resolver=resolver)
def test_a_declared_manifest_invariant_is_resolved_held_failed_or_passed_never_dropped():
    row, s, th = _setup(); chk = _chk(TM.TypedManifestBinding(s, {EXPR: th}.get), EXPR); calls = []
    def good(ref): calls.append(ref); return (b"\x11" * 32, (lambda st, prior, inputs: True), ref)
    r = _v(row, chk, good); assert r.status == PASS and dict(r.subject)["invariants"] == "EVALUATED_PASS" and len(calls) == 1 and calls[0].target_id == b"i" and dict(r.subject)["typed_declared_invariant_count"] == 1
    n = _v(row, chk, None); assert n.status == INSUFFICIENT_EVIDENCE and dict(n.subject)["invariants"] == "UNRESOLVED_HELD"          # was PASS/NONE_DECLARED before the repair
    f = _v(row, chk, lambda ref: (b"\x11" * 32, (lambda st, prior, inputs: False), ref)); assert f.status == FAIL and dict(f.subject)["invariants"] == "RULE_FAILED"
    m = _v(row, chk, lambda ref: (b"\x11" * 32, (lambda st, prior, inputs: True), dataclasses.replace(ref, target_id=b"other"))); assert m.status == FAIL                  # echoed ref must be the requested one
    assert _v(row, chk, good).status == PASS                                                                                               # restoration
def test_every_declared_invariant_is_resolved_and_a_typed_manifest_cannot_declare_zero():
    from stage_a.errors import Refusal
    import pytest
    with pytest.raises(Refusal) as e: store().put(SA.manifest(invariant_program_refs=()))
    assert e.value.code == "REQUIRED_LIST_EMPTY"                                                                                             # Annex p112 [1..N]: the no-declaration case does not exist on the typed route
    row, s, th = _setup(invariant_program_refs=(("i1", SA.R("i")), ("i2", SA.R("j")))); chk = _chk(TM.TypedManifestBinding(s, {EXPR: th}.get), EXPR); seen = []
    def res(rule_j):
        def f(ref): seen.append(ref.target_id); return (b"\x11" * 32, (lambda st, prior, inputs: rule_j if ref.target_id == b"j" else True), ref)
        return f
    assert _v(row, chk, res(True)).status == PASS and sorted(set(seen)) == [b"i", b"j"]
    assert _v(row, chk, res(False)).status == FAIL                                                                                           # the SECOND declared invariant fails: no short-circuit past it

def test_a_typed_check_that_cannot_enumerate_declarations_or_names_another_manifest_is_held():
    row, s, th = _setup(); b = TM.TypedManifestBinding(s, {EXPR: th}.get); good = lambda ref: (b"\x11" * 32, (lambda st, prior, inputs: True), ref)
    plain = lambda x: b.check_row(x, EXPR); r = _v(row, plain, good); assert r.status == INSUFFICIENT_EVIDENCE and dict(r.subject)["typed_invariant_declarations"] == "NOT_ENUMERABLE_HELD"
    other = _chk(b, EXPR); other.declared_invariants = lambda x: ("0" * 64, ()); assert _v(row, other, good).status == INSUFFICIENT_EVIDENCE      # declarations from a different load than the bound one are not accepted
    assert _v(row, _chk(b, EXPR), good).status == PASS
