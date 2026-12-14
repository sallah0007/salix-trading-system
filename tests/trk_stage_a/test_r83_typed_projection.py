"""R83 item 9 (SIM; CODER_AUTHORED_EXECUTION): typed projection/class evidence must be ONE well-formed collection of exact VERSION_ID strings per answer (exact list/tuple; exact `str`; strict UTF-8; 1..128 bytes, checked before equality). Reproduces the Manager's accepted mismatches (bare 'P0' vs ['P'], [1] vs [True], 65 x e-acute matching both) on the R56 harness, then keeps the legitimate shapes (exact P0, 64 x e-acute)."""
from stage_a.tracker import typed_certification as TC
from stage_a.tracker.typed_program_runtime import PASS, FAIL, HELD
from . import test_r56_typed_certification as T
from .test_r56_typed_certification import fx, status, Rig, package, _mapped
import stage_a.storage.object_store as OS

def st(**o):
    s, m, th = fx(); return status(th, m, **o)
def proj(k, v): return st(declared_projections=lambda r: k, projection_outputs=lambda n, r: v)
class PX(str):
    def __eq__(s, o): return True
    def __hash__(s): return 0
def gen(*xs): return (x for x in xs)
def boom():
    yield "P0"; raise RuntimeError("x")

def test_the_manager_accepted_mismatches_are_now_non_pass_and_the_legacy_failure_is_unchanged():
    assert proj(["P0"], ["P"]).status == FAIL                                     # R82 control: already failed
    for k, v in (("P0", ["P"]), ([1], [True]), (["é" * 65], ["é" * 65]), ("P0", "P0"), ("P0", ["P0"]), (["P0"], "P0")):
        r = proj(k, v); assert r.status != PASS, (k, v)
    assert proj("P0", ["P"]).status == HELD and proj(["é" * 65], ["é" * 65]).status in (HELD, FAIL)
def test_legitimate_exact_shapes_still_pass_including_the_128_byte_boundary():
    assert proj(["P0"], ["P0"]).status == PASS and proj(("P0",), ("P0",)).status == PASS
    assert proj(["é" * 64], ["é" * 64]).status == PASS and proj(["a" * 128], ["a" * 128]).status == PASS and proj(["a" * 129], ["a" * 129]).status != PASS
def test_malformed_element_or_container_shapes_never_pass():
    bad = (PX("P0"), b"P0", bytearray(b"P0"), "\ud800", "", None, 1, True, ("P0",), frozenset(["P0"]), {"P0"})
    for x in bad:
        assert proj([x], ["P0"]).status != PASS, repr(x); assert proj(["P0"], [x]).status != PASS, repr(x)
    for c in ({"P0"}, frozenset(["P0"]), gen("P0"), boom(), b"P0", bytearray(b"P0"), 5, {}, object()):
        assert proj(c, ["P0"]).status != PASS, repr(c); assert proj(["P0"], c).status != PASS, repr(c)
    assert proj([], ["P0"]).status == HELD and proj([], []).status == HELD       # an empty declared set is never read as "anything goes"
def test_a_lying_str_subclass_cannot_match_and_the_answer_is_a_detached_copy():
    assert proj(["P0"], [PX("ZZ")]).status != PASS and proj([PX("ZZ")], ["P0"]).status != PASS
    shared = ["P0"]; r = proj(shared, shared); assert r.status == PASS; shared.append("PX"); assert proj(["P0"], shared).status == FAIL
def test_the_class_declaration_and_classifier_checks_use_the_same_collection_rules():
    for bad in ("C0", b"C0", ("C0",) + (PX("C1"),), ["é" * 65], [1], {"C0"}, boom()):
        assert st(resolve_step_classes=lambda r, b=bad: b).status != PASS, repr(bad); assert st(classifier_outputs=lambda r, b=bad: b).status != PASS, repr(bad)
    assert st(classifier_outputs=lambda r: gen("C0")).status != PASS                       # classifier output: exact list/tuple only
    assert st(resolve_step_classes=lambda r: gen("C0")).status == PASS                      # the legacy ITERABLE class-set answer is read once into a detached tuple (labelled: kept)
    assert st().status == PASS and st(classifier_outputs=lambda r: ("C0",)).status == PASS and st(resolve_step_classes=lambda r: ["é" * 64], transition_class_of=lambda n, r: "é" * 64, classifier_outputs=lambda r: ["é" * 64]).status == PASS
def test_a_bad_projection_answer_refuses_the_pipeline_before_materialization_and_a_good_one_materializes():
    s = OS.InMemoryObjectStore(); holder = {}; rig = Rig(store=s, typed_certification=lambda ex: holder["port"](ex)); n = [0]
    def nxt():
        n[0] += 1; p = package(request_id="R-%d" % n[0], attempt_id="A-%d" % n[0], order_id="O-%d" % n[0]); rig.issue(p); return p
    pkg = nxt()
    for k, v in (("P0", ["P"]), ([1], [True]), (["é" * 65], ["é" * 65])):
        holder["port"], _ = _mapped(s, pkg, declared_projections=lambda r, k=k: k, projection_outputs=lambda n, r, v=v: v); out = rig.pipe.run(pkg)
        assert (out.accepted_ok, out.stage) == (False, "CERTIFICATION") and out.materialization is None, (k, v); pkg = nxt()
    holder["port"], _ = _mapped(s, pkg); assert rig.pipe.run(pkg).accepted_ok                                             # restoration: the legitimate shapes materialize
