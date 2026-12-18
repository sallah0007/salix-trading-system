"""R56: OPTIONAL SUPPLIED typed CERTIFICATION seam (Parent V1.2 s27 CERTIFICATION / s28) on the EXISTING owning routes: `TrackerPipeline` CERTIFICATION stage (before materialization) and `verify_row_step` (row route), bound to the SAME exact typed manifest the existing `TypedManifestBinding` maps/loads/re-verifies. Every certification input is a TEST stand-in (no grammar/opcode/code/class/vector/profile instance invented; real instances are source-owned and unsupplied). HELD = missing/unanswering port, FAIL = false/mismatch, neither is PASS; a PASS is function-identity over SUPPLIED inputs, `qualified` is always False. Legacy SIM route (port absent) is unchanged and labelled NOT typed-certified. Clears no gate."""
import copy, dataclasses, struct
import pytest
from stage_a.errors import Refusal
from stage_a.tracker import typed_manifest_store as TM, typed_certification as TC
from stage_a.tracker.typed_program_runtime import PASS, FAIL, HELD
from stage_a.tracker.verification.verification_result import PASS as VPASS, FAIL as VFAIL, INSUFFICIENT_EVIDENCE as VHELD
from tests.trk_stage_a import test_r53_row_step_verifier as RV, test_schema_annex as SA
from tests.trk_stage_a.test_r53_row_acceptance import T as RT
from tests.trk_stage_a.test_r55_typed_manifest_port import store
from tests.trk_stage_a.test_r56_typed_program_runtime import good_resolver, H
from tests.trk_stage_a.fixtures import Rig, package, momentum_manifest

def _va(i): return b"A" + struct.pack(">q", i)
def vectors():
    return [{"id": "v%d" % i, "category": c, "inputs": {"n": i}, "expect": ("OK", _va(i))} for i, c in enumerate(("boundary", "signed_zero", "subnormal", "overflow")) ] + [{"id": "v9", "category": "domain_failure", "inputs": {"n": 9}, "expect": ("REFUSE", "DOMAIN_FAIL")}]
def impl_a(inp):
    if inp["n"] == 9: raise Refusal("x", code="DOMAIN_FAIL")
    return _va(inp["n"])
def impl_b(inp):
    if inp["n"] == 9: raise Refusal("y", code="DOMAIN_FAIL")
    return b"A" + int(inp["n"]).to_bytes(8, "big", signed=True)
def ports(th, **o):
    a = lambda i: impl_a(i); b = lambda i: impl_b(i); a.manifest_hash = b.manifest_hash = th
    p = dict(state_schema_compatible=lambda m: True, parameter_schema_compatible=lambda m: True, input_dependencies_compatible=lambda m: True, invariants_typecheck=lambda m: True, operator_set_supported=lambda m: True, refit_rule_valid=lambda m: True, health_definitions_valid=lambda m: True,
             resolve_step_classes=lambda r: ["C0"], transition_class_of=lambda n, r: "C0", classifier_outputs=lambda r: ["C0"], declared_projections=lambda r: ["P0"], projection_outputs=lambda n, r: ["P0"], golden_vectors=lambda r: vectors(), impl_a=a, impl_b=b)
    p.update(o); return p
def fx(**kw):
    s = store(); m = SA.manifest(**kw); return s, m, s.put(m).manifest_hash
def status(th, m, **o): return TC.certify_typed_manifest(th, m, ports(th, **o))

def test_genuine_inputs_pass_with_identity_limits_and_never_qualified():
    s, m, th = fx(); r = status(th, m); assert r.status == PASS and r.qualified is False and r.typed_manifest_hash == th and len(r.checks) == 11 and r.reasons == ()
    assert ("IMPLEMENTATION_INDEPENDENCE", "IDENTITY_CHECK_ONLY_NOT_INDEPENDENT_AUTHORSHIP") in r.limits
    assert status(th, m).cert_hash == r.cert_hash

@pytest.mark.parametrize("port", [p for p, _ in TC.BOOL_PORTS])
def test_each_boolean_certification_port_missing_unanswering_or_untyped_is_HELD_false_is_FAIL(port):
    s, m, th = fx()
    for bad in (None, lambda m: None, lambda m: 1, lambda m: "yes", lambda m: (_ for _ in ()).throw(RuntimeError())):
        assert status(th, m, **{port: bad}).status == HELD, (port, bad)
    assert status(th, m, **{port: lambda m: False}).status == FAIL

def test_step_cover_classifier_and_projection_breaks_fail_unresolved_is_held():
    s, m, th = fx()
    assert status(th, m, resolve_step_classes=lambda r: ["C0", "C1"]).status == FAIL                     # a class with no transition
    assert status(th, m, transition_class_of=lambda n, r: "C9").status == FAIL
    assert status(th, m, resolve_step_classes=None).status == HELD and status(th, m, transition_class_of=None).status == HELD
    assert status(th, m, classifier_outputs=lambda r: ["C0", "CX"]).status == FAIL                         # classifier returns an undeclared class
    assert status(th, m, classifier_outputs=None).status == HELD and status(th, m, classifier_outputs=lambda r: None).status == HELD
    assert status(th, m, projection_outputs=lambda n, r: ["P0", "PX"]).status == FAIL
    assert status(th, m, declared_projections=lambda r: None).status == HELD and status(th, m, projection_outputs=None).status == HELD

class Moving:
    """Root #255 finding: a resolve_step_classes port that answers DIFFERENTLY on a second call for the SAME ref."""
    def __init__(self, *answers): self.a = list(answers); self.calls = 0
    def __call__(self, ref): i = min(self.calls, len(self.a) - 1); self.calls += 1; return copy.deepcopy(self.a[i])
def test_the_class_set_is_resolved_ONCE_and_pinned_for_both_coverage_and_classifier_membership():
    s, m, th = fx()
    mv = Moving(["C1"], ["C0"]); r = status(th, m, resolve_step_classes=mv, transition_class_of=lambda n, r: "C0", classifier_outputs=lambda r: ["C1"])
    assert mv.calls == 1 and r.status == FAIL and any(c[0].startswith("STEP_CLASS_SET") and c[1] == FAIL for c in r.checks)             # one population ['C1']: the C0 transition is for an undeclared class
    mv = Moving(["C0"], ["C1"]); r = status(th, m, resolve_step_classes=mv); assert mv.calls == 1 and r.status == PASS               # a later different answer is never read
    mv = Moving(["C0"], ["C0"]); assert status(th, m, resolve_step_classes=mv).status == PASS and mv.calls == 1                       # genuine stable positive, restored same own inputs
    for bad, want in ((None, HELD), (["C0", "C0"], FAIL), ([1], FAIL), ("C0C", FAIL), ([], FAIL), (5, FAIL)):
        mv = Moving(bad, ["C0"]); r = status(th, m, resolve_step_classes=mv); assert r.status == want and mv.calls == 1, bad
    assert status(th, m, resolve_step_classes=lambda ref: (_ for _ in ()).throw(RuntimeError())).status == HELD
    live = ["C0"]; assert status(th, m, resolve_step_classes=lambda ref: live).status == PASS and live == ["C0"]                           # the pinned copy is detached from the port's own object
def test_a_moving_class_set_is_refused_before_materialization_in_the_pipeline_and_is_non_pass_on_the_row_route():
    st = __import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore(); holder = {}
    rig = Rig(store=st, typed_certification=lambda ex: holder["port"](ex)); pkg = package(); rig.issue(pkg)
    mv = Moving(["C1"], ["C0"]); holder["port"], _ = _mapped(st, pkg, resolve_step_classes=mv, classifier_outputs=lambda r: ["C1"]); out = rig.pipe.run(pkg)
    assert (out.accepted_ok, out.stage, out.materialization) == (False, "CERTIFICATION", None) and out.typed_certification.status == FAIL and mv.calls == 1
    pkg2 = package(request_id="REQ-2", attempt_id="ATT-2", order_id="ORD-2"); rig.issue(pkg2); holder["port"], _ = _mapped(st, pkg2); assert rig.pipe.run(pkg2).accepted_ok                      # same own inputs, stable: accepted
    s = store(); row, m, th = _row(s); b = TM.TypedManifestBinding(s, {"ab" * 32: th}.get)
    assert _verify(row, th, s, TC.typed_certification_port(b, ports(th, resolve_step_classes=Moving(["C1"], ["C0"]), classifier_outputs=lambda r: ["C1"]))).status == VFAIL
    assert _verify(row, th, s, TC.typed_certification_port(b, ports(th))).status == VPASS

def test_golden_vectors_need_two_distinct_implementations_bound_to_THIS_manifest_and_bit_exact_answers():
    s, m, th = fx(); g = lambda r: vectors()
    assert status(th, m, golden_vectors=None).status == HELD and status(th, m, golden_vectors=lambda r: (_ for _ in ()).throw(RuntimeError())).status == HELD
    assert status(th, m, golden_vectors=lambda r: [v for v in vectors() if v["category"] != "subnormal"]).status == HELD
    p = ports(th); same = p["impl_a"]; assert status(th, m, impl_b=same).status == HELD
    unbound = lambda i: impl_b(i); assert status(th, m, impl_b=unbound).status == HELD                                              # no declared manifest binding
    other = lambda i: impl_b(i); other.manifest_hash = "ab" * 32; assert status(th, m, impl_b=other).status == FAIL                  # 'same frozen manifest': another manifest's implementation
    def off(i): return impl_b(i) if i["n"] != 2 else b"A" + b"\x00" * 8
    off.manifest_hash = th; r = status(th, m, impl_b=off); assert r.status == FAIL and any("B_MISMATCH:v2" in c[2] for c in r.checks)
    bad = copy.deepcopy(vectors()); bad[0]["expect"] = ("OK", b"zz"); assert status(th, m, golden_vectors=lambda r: bad).status == FAIL

def test_binding_port_holds_unmapped_or_unpersisted_and_certifies_only_the_mapped_persisted_manifest():
    s, m, th = fx(); ex = "ab" * 32
    unbound = TC.typed_certification_port(TM.TypedManifestBinding(s, None), ports(th))(ex); assert unbound.status == HELD and unbound.checks[0][2] == "TYPED_MANIFEST_MAPPING_PORT_UNBOUND_HELD"
    assert TC.typed_certification_port(TM.TypedManifestBinding(s, lambda e: None), ports(th))(ex).status == HELD
    assert TC.typed_certification_port(TM.TypedManifestBinding(s, lambda e: "cd" * 32), ports(th))(ex).status == HELD                  # mapped hash never persisted
    assert TC.typed_certification_port(TM.TypedManifestBinding(s, {ex: th}.get), ports(th))(ex).status == PASS
    for a in (None, "x"): 
        with pytest.raises(Refusal): TC.typed_certification_port(a, ports(th)) if a is None else TC.typed_certification_port(TM.TypedManifestBinding(s, None), a)

# ------------------------------------------------------------------ the row route
def _chk(b, expr):
    f = lambda x: b.check_row(x, expr); f.declared_invariants = lambda x: b.check_row_declared(x, expr); f.expression_of = lambda x: expr; return f
def _row(s, **kw):
    row = RV.chain()[0]; m = SA.manifest(feature_id=row.feature_id, feature_version=row.feature_version, **kw); th = s.put(m).manifest_hash; return dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(th)), m, th
def _verify(row, th, s, tc="ABSENT", step=None):
    kw = {} if tc == "ABSENT" else dict(typed_certification=tc)
    return RV.V.verify_row_step(row=row, predecessor=None, schema=RV.SCHEMA, reference_step=step or RV.ref_step, decode=RV.i_dec, encode=RV.i_enc, resolve_inputs=RV.resolver, input_symbols={"x": 0}, recompute_row_hash=lambda x: RV.X.row_hash(RV.RS.independent_dict(RT, x), RT.enums).hex(),
        expect_row_hash=RV.O.row_content_hash(RT, row).hex(), schema_registry=lambda v: copy.deepcopy(RV.SCHEMA), typed_manifest_check=_chk(TM.TypedManifestBinding(s, {"ab" * 32: th}.get), "ab" * 32), invariant_resolver=lambda ref: (H, (lambda st, p, i: True), ref), **kw)
def test_row_route_requires_the_certification_of_the_rows_own_typed_manifest_when_supplied_and_legacy_is_unchanged():
    s = store(); row, m, th = _row(s); b = TM.TypedManifestBinding(s, {"ab" * 32: th}.get)
    legacy = _verify(row, th, s); assert legacy.status == VPASS and not any(c[0] == "typed_certification_passed" for c in legacy.checks)
    own = _verify(row, th, s, TC.typed_certification_port(b, ports(th))); assert own.status == VPASS and ("typed_certification_passed", True) in own.checks
    held = _verify(row, th, s, TC.typed_certification_port(b, ports(th, golden_vectors=None))); assert held.status == VHELD
    fail = _verify(row, th, s, TC.typed_certification_port(b, ports(th, state_schema_compatible=lambda m: False))); assert fail.status == VFAIL
    assert _verify(row, th, s, lambda e: (_ for _ in ()).throw(RuntimeError())).status == VHELD and _verify(row, th, s, lambda e: "PASS").status == VHELD            # raising / non-certification answers are held
    foreign = TC.certify_typed_manifest("ef" * 32, m, ports("ef" * 32)); assert foreign.status == PASS
    assert _verify(row, th, s, lambda e: foreign).status == VFAIL                                                                     # a PASS for ANOTHER typed manifest never certifies this row
    assert _verify(row, th, s, TC.typed_certification_port(b, ports(th))).status == VPASS                                            # restoration

# ------------------------------------------------------------------ the owning intake route
def _mapped(rig_store, pkg, **o):
    ex = pkg.declared_manifest_hash; s = TM.TypedManifestStore(rig_store, SA.T); m = SA.manifest(); th = s.put(m).manifest_hash
    return TC.typed_certification_port(TM.TypedManifestBinding(s, {ex: th}.get), ports(th, **o)), th
def test_the_existing_pipeline_certifies_before_materialization_held_or_false_refuses_before_effects_and_restoration_accepts():
    st = __import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore(); holder = {}
    rig = Rig(store=st, typed_certification=lambda ex: holder["port"](ex)); n = [0]
    def nxt():
        n[0] += 1; p = package(request_id="REQ-%d" % n[0], attempt_id="ATT-%d" % n[0], order_id="ORD-%d" % n[0]); rig.issue(p); return p
    pkg = nxt()
    for why, o in (("golden", dict(golden_vectors=None)), ("false", dict(operator_set_supported=lambda m: False)), ("cover", dict(resolve_step_classes=lambda r: ["C0", "C1"]))):
        holder["port"], _ = _mapped(st, pkg, **o); out = rig.pipe.run(pkg)
        assert (out.accepted_ok, out.stage) == (False, "CERTIFICATION") and out.materialization is None and out.typed_certification.status in (HELD, FAIL) and any(f[0] == "TYPED_CERTIFICATION" for f in out.failures), why
        pkg = nxt()                                                                                              # the refused attempt released its claim; a retry is a new governed attempt
    holder["port"] = lambda ex: (_ for _ in ()).throw(RuntimeError()); out = rig.pipe.run(pkg); assert (out.accepted_ok, out.stage) == (False, "CERTIFICATION") and out.failures[0][1].startswith("TYPED_CERTIFICATION_PORT_RAISED"); pkg = nxt()
    holder["port"] = lambda ex: None; assert rig.pipe.run(pkg).accepted_ok is False; pkg = nxt()                  # no result is never PASS
    holder["port"], th = _mapped(st, pkg); out = rig.pipe.run(pkg)
    assert out.accepted_ok and out.typed_certification.status == PASS and out.typed_certification.typed_manifest_hash == th                                    # restoration
    assert out.typed_certification_label == "SUPPLIED_PASS_FUNCTION_IDENTITY_ONLY_NOT_QUALIFIED" and ("IMPLEMENTATION_INDEPENDENCE", "IDENTITY_CHECK_ONLY_NOT_INDEPENDENT_AUTHORSHIP") in out.typed_certification.limits and "TYPED_CERTIFICATION" not in dict(out.limits)
def test_unmapped_expression_manifest_is_held_while_an_unrelated_legacy_route_is_unchanged_and_labelled_not_typed_certified():
    pkg = package(); st = __import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore(); s = TM.TypedManifestStore(st, SA.T); th = s.put(SA.manifest()).manifest_hash
    rig = Rig(store=st, typed_certification=TC.typed_certification_port(TM.TypedManifestBinding(s, {"ee" * 32: th}.get), ports(th))); rig.issue(pkg)
    out = rig.pipe.run(pkg); assert (out.accepted_ok, out.stage) == (False, "CERTIFICATION") and out.typed_certification.status == HELD and "TYPED_MANIFEST_MAPPING_ABSENT_HELD" in out.failures[0][1]
    legacy = Rig(); lp = package(); legacy.issue(lp); lo = legacy.pipe.run(lp)
    assert lo.accepted_ok and lo.typed_certification is None and lo.typed_certification_label == "NOT_SUPPLIED_LEGACY_SIM_ROUTE_NOT_TYPED_CERTIFIED" and "TYPED_CERTIFICATION" not in dict(lo.limits)
    with pytest.raises(Refusal): Rig(typed_certification="x")


def test_one_iteration_of_resolved_classes_governs_both_checks():
    class Answers:
        calls = 0

        def __iter__(self):
            self.calls += 1
            return iter(["C1"] if self.calls == 1 else ["C0"])

    _, m, th = fx()
    answers = Answers()
    result = status(th, m, resolve_step_classes=lambda ref: answers, classifier_outputs=lambda ref: ["C1"])
    assert result.status == FAIL
    assert answers.calls == 1
    assert status(th, m, resolve_step_classes=lambda ref: iter(["C0"])).status == PASS


@pytest.mark.parametrize("mode", ["clear", "rewrite", "bytes_alias", "different_input"])
def test_golden_evidence_is_fixed_before_either_evaluator_in_the_pipeline(mode):
    from stage_a.storage.object_store import InMemoryObjectStore
    st, holder = InMemoryObjectStore(), {}
    rig = Rig(store=st, typed_certification=lambda ex: holder["port"](ex))
    pkg = package()
    rig.issue(pkg)
    cases, called = vectors(), [[], []]

    def first(x):
        called[0].append(x["n"])
        if x["n"] == 0:
            if mode == "clear":
                cases.clear()
            elif mode == "rewrite":
                cases[0]["expect"] = ("OK", b"changed")
                return b"changed"
            elif mode == "bytes_alias":
                return bytearray(impl_a(x))
            else:
                cases[0]["inputs"]["n"] = 20
        return impl_a(x)

    def second(x):
        called[1].append(x["n"])
        if mode == "rewrite" and x["n"] == 0:
            return b"changed"
        if mode == "different_input" and x["n"] == 20:
            return _va(0)
        return impl_b(x)

    holder["port"], th = _mapped(st, pkg, golden_vectors=lambda ref: cases, impl_a=first, impl_b=second)
    first.manifest_hash = second.manifest_hash = th
    result = rig.pipe.run(pkg)
    assert called == [[0, 1, 2, 3, 9], [0, 1, 2, 3, 9]]
    if mode in ("rewrite", "bytes_alias"):
        assert (result.accepted_ok, result.stage, result.materialization) == (False, "CERTIFICATION", None)
        assert result.typed_certification.status == FAIL
    else:
        assert result.accepted_ok and result.typed_certification.qualified is False


def test_a_changed_expected_result_cannot_certify_a_row():
    s = store()
    row, _, th = _row(s)
    cases = vectors()

    def first(x):
        if x["n"] == 0:
            cases[0]["expect"] = ("OK", b"wrong")
            return b"wrong"
        return impl_a(x)

    def second(x):
        return b"wrong" if x["n"] == 0 else impl_b(x)

    first.manifest_hash = second.manifest_hash = th
    b = TM.TypedManifestBinding(s, {"ab" * 32: th}.get)
    port = TC.typed_certification_port(b, ports(th, golden_vectors=lambda ref: cases, impl_a=first, impl_b=second))
    assert _verify(row, th, s, port).status == VFAIL


def test_exact_step_identifiers_and_manifest_binding_and_interrupted_resolution():
    class Alias(str):
        pass

    _, m, th = fx()
    assert status(th, m, transition_class_of=lambda n, r: Alias("C0")).status == FAIL
    assert status(th, m, classifier_outputs=lambda r: [Alias("C0")]).status == FAIL
    a = ports(th)["impl_a"]
    a.manifest_hash = Alias(th)
    assert status(th, m, impl_a=a).status == FAIL

    def interrupted(ref):
        yield "C0"
        raise RuntimeError("incomplete answer")

    assert status(th, m, resolve_step_classes=interrupted).status == HELD


def test_mapped_certification_must_match_the_requested_expression_on_both_routes():
    from stage_a.storage.object_store import InMemoryObjectStore

    raw = InMemoryObjectStore()
    s = TM.TypedManifestStore(raw, SA.T)
    row, m, th = _row(s)
    pkg = package()
    other = "ee" * 32
    mapping = {other: th, "ab" * 32: th, pkg.declared_manifest_hash: th}
    binding = TM.TypedManifestBinding(s, mapping.get)
    port = TC.typed_certification_port(binding, ports(th))
    stale = port(other)
    assert stale.status == PASS
    rig = Rig(store=raw, typed_certification=lambda ex: stale)
    rig.issue(pkg)
    out = rig.pipe.run(pkg)
    assert (out.accepted_ok, out.stage, out.materialization) == (False, "CERTIFICATION", None)
    assert _verify(row, th, s, lambda ex: stale).status == VFAIL
    assert _verify(row, th, s, port).status == VPASS
    assert port(pkg.declared_manifest_hash).cert_hash != stale.cert_hash


def test_unmapped_pass_and_status_only_cannot_authorize_intake():
    from types import SimpleNamespace

    _, m, th = fx()
    for answer in (status(th, m), SimpleNamespace(status=PASS)):
        rig = Rig(typed_certification=lambda ex: answer)
        pkg = package()
        rig.issue(pkg)
        out = rig.pipe.run(pkg)
        assert (out.accepted_ok, out.stage, out.materialization) == (False, "CERTIFICATION", None)


@pytest.mark.parametrize("field", ["expression", "digest", "checks", "qualified", "status"])
def test_a_modified_pass_cannot_materialize_or_verify_and_a_clean_retry_works(field):
    from stage_a.storage.object_store import InMemoryObjectStore

    raw = InMemoryObjectStore()
    s = TM.TypedManifestStore(raw, SA.T)
    row, m, th = _row(s)
    pkg = package()
    binding = TM.TypedManifestBinding(s, lambda ex: th)
    port = TC.typed_certification_port(binding, ports(th))

    def altered(ex):
        real = port(ex)
        if field == "expression":
            return dataclasses.replace(port("ee" * 32), expression_manifest_hash=ex)
        if field == "digest":
            return dataclasses.replace(real, cert_hash="00" * 32)
        if field == "checks":
            return dataclasses.replace(real, checks=real.checks[:-1])
        if field == "qualified":
            return dataclasses.replace(real, qualified=True)
        return dataclasses.replace(real, status=type("Alias", (str,), {})(PASS))

    current = altered
    rig = Rig(store=raw, typed_certification=lambda ex: current(ex))
    rig.issue(pkg)
    out = rig.pipe.run(pkg)
    assert (out.accepted_ok, out.stage, out.materialization) == (False, "CERTIFICATION", None)
    assert _verify(row, th, s, altered).status in (VFAIL, VHELD)
    current = port
    retry = package(request_id="R-next", attempt_id="A-next", order_id="O-next")
    rig.issue(retry)
    assert rig.pipe.run(retry).accepted_ok
    assert _verify(row, th, s, port).status == VPASS
