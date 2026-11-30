"""R56: OPTIONAL SUPPLIED typed program/certification/projection wiring through the EXISTING owning row route (`CommittedRowChain.step_typed` -> `StateRowBuilder`) and the independent `verify_row_step` (`typed_projection`), then the actual `RowAcceptor`. Programs/classes/vectors/resolver/codec are TEST stand-ins (no grammar/opcode/instance invented). The projection is the manifest-declared PROJECTION_PROGRAM_REFS entry the caller SELECTS (Annex p111: the key IS the PROJECTION_NAME); the row keeps its ONE name/8-byte bits. HELD = missing/unresolved/unanswering supplied piece; FAIL = false/foreign/mismatch; both refuse BEFORE any commit. Legacy `step` is unchanged. Clears no gate."""
import copy, struct
import pytest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.schema.encoding import Ref
from stage_a.tracker import typed_manifest_store as TM, typed_certification as TC, row_acceptance as RA
from stage_a.tracker.registry import FeatureJournalSet
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from stage_a.tracker.materialization.typed_row_route import TypedRowRoute
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.verification.verification_result import PASS as VPASS, FAIL as VFAIL, INSUFFICIENT_EVIDENCE as VHELD
from tests.trk_stage_a import test_schema_annex as SA, test_r53_row_step_verifier as RV
from tests.trk_stage_a.test_r53_row_acceptance import T, FX, kw, SCHEMA, enc, dec, step_fn, Time, CP
from tests.trk_stage_a.test_r55_typed_manifest_port import store
from tests.trk_stage_a.test_r56_typed_certification import ports, _chk
EX = "ab" * 32; PH = b"\x33" * 32
def acc_of(prior, inputs): return RV.ref_step(prior, inputs)
def make_resolver(proj=lambda st: st["acc"], trans=acc_of, cls=lambda prior, inputs: "C0"):
    def r(ref):
        if ref.target_id == b"cl": return (PH, cls, ref)
        if ref.target_id == b"t": return (PH, trans, ref)
        if ref.target_id == b"p": return (PH, proj, ref)
        return None
    return r
class W:
    """one world: typed manifest store + the row profile BOUND to it + chain/route."""
    def __init__(self, **o):
        self.ts = store(); self.m = SA.manifest(feature_id=FX["feature_id"], feature_version=FX["feature_version"]); self.th = self.ts.put(self.m).manifest_hash
        self.binding = TM.TypedManifestBinding(self.ts, {EX: self.th}.get)
        self.obj = InMemoryObjectStore(); self.rows = RS.PendingRowStore(self.obj, T); self.fx = dict(FX, quant_manifest_hash=bytes.fromhex(self.th))
        self.b = StateRowBuilder(SCHEMA, T, enc, dec, self.fx); self.chain = RS.CommittedRowChain(self.b, self.rows)
        self.cert = TC.typed_certification_port(self.binding, ports(self.th, **o.pop("ports", {})))
        d = dict(binding=self.binding, expression_hash=EX, certification=self.cert, program_resolver=make_resolver(), resolve_step_classes=lambda r: ["C0"], transition_class_of=lambda n, r: "C0", projection_name="p1", tables=SA.T); d.update(o)
        self.route = TypedRowRoute(**d)
    def keys(self): return sorted(self.obj._d)
    def run(self, n=3, route=None):
        out, ph = [], None
        for i, x in enumerate([1.0, 2.0, 4.0][:n]):
            r, rc = self.chain.step_typed(route or self.route, ph, {"x": x}, **kw(i, origin=ph is None)); out.append((r, rc)); ph = rc.row_hash
        return out
    def typed_proj(self, th=None, fn=None, name="p1"):
        f = fn or (lambda st: (name, struct.pack(">d", st["acc"]))); f.manifest_hash = self.th if th is None else th; return f
    def verify(self, row, pred, **o):
        a = dict(row=row, predecessor=pred, schema=SCHEMA, reference_step=RV.ref_step, decode=RV.i_dec, encode=RV.i_enc, resolve_inputs=RV.resolver, input_symbols={"x": 0}, recompute_row_hash=RV.rh, expect_row_hash=RV.O.row_content_hash(T, row).hex(), schema_registry=lambda v: copy.deepcopy(SCHEMA),
                 typed_manifest_check=_chk(self.binding, EX), typed_projection=self.typed_proj(), invariant_resolver=lambda ref: (PH, (lambda st, prior, inputs: True), ref))
        a.update(o); return VR.verify_row_step(**a)
def code(f, *a, **k):
    with pytest.raises(Refusal) as e: f(*a, **k)
    return e.value.code

def test_own_typed_route_commits_rows_from_the_exact_prior_tuple_with_the_declared_projection_and_the_independent_verifier_passes():
    w = W(); out = w.run(); rows = [r for r, _ in out]
    assert [r.published_projection_name for r in rows] == ["p1"] * 3 and [struct.unpack(">d", r.published_projection_bits)[0] for r in rows] == [1.0, 3.0, 7.0]
    for i, r in enumerate(rows):
        res = w.verify(r, None if i == 0 else rows[i - 1]); assert res.status == VPASS and ("typed_projection_equals_row", True) in res.checks and ("typed_projection_bound_to_row_manifest", True) in res.checks and ("successor_state_equals_reference", True) in res.checks
    res = w.verify(rows[1], rows[0], typed_projection=None); assert res.status == VFAIL                     # without the typed projection the legacy name rule (component 'acc') rejects the declared name: typed rows are not legacy-valid
def test_every_missing_false_foreign_or_raising_certification_refuses_before_any_commit_and_restoration_commits():
    keys0 = None
    for why, o, want in (("golden missing", dict(ports=dict(golden_vectors=None)), "TYPED_ROW_CERTIFICATION_HELD"), ("false", dict(ports=dict(state_schema_compatible=lambda m: False)), "TYPED_ROW_CERTIFICATION_FAIL"), ("raising port", dict(certification=lambda e: (_ for _ in ()).throw(RuntimeError())), "TYPED_ROW_CERTIFICATION_PORT_RAISED_HELD"),
                         ("no answer", dict(certification=lambda e: None), "TYPED_ROW_CERTIFICATION_HELD")):
        w = W(**o); k0 = w.keys(); assert code(w.run) == want, why; assert w.keys() == k0, why                                           # nothing stored
    w = W(); foreign = TC.certify_typed_manifest("ef" * 32, w.m, ports("ef" * 32)); assert foreign.status == "PASS"
    w2 = W(certification=lambda e: foreign); k0 = w2.keys(); assert code(w2.run) == "TYPED_ROW_CERTIFICATION_NOT_FOR_THIS_TYPED_MANIFEST" and w2.keys() == k0
    w3 = W(); w3.fx = dict(w3.fx, quant_manifest_hash=b"\x01" * 32); b3 = StateRowBuilder(SCHEMA, T, enc, dec, w3.fx); c3 = RS.CommittedRowChain(b3, w3.rows); k0 = w3.keys()
    assert code(c3.step_typed, w3.route, None, {"x": 1.0}, **kw(0, origin=True)) == "TYPED_ROW_PROFILE_NOT_THE_TYPED_MANIFEST" and w3.keys() == k0
    unmapped = W(); unmapped.binding = TM.TypedManifestBinding(unmapped.ts, None); r = TypedRowRoute(binding=unmapped.binding, expression_hash=EX, certification=TC.typed_certification_port(unmapped.binding, ports(unmapped.th)), program_resolver=make_resolver(), resolve_step_classes=lambda r: ["C0"], transition_class_of=lambda n, r: "C0", projection_name="p1", tables=SA.T)
    assert code(unmapped.run, 1, r) == "TYPED_ROW_CERTIFICATION_HELD" and unmapped.keys() == sorted(unmapped.obj._d)
    good = W(); assert len(good.run()) == 3                                                                                                # restoration: the same own inputs commit

def test_missing_or_undeclared_projection_selection_and_unresolved_or_foreign_programs_refuse_before_effects():
    for sel, want in ((None, "TYPED_PROJECTION_SELECTION_NOT_SUPPLIED_HELD"), ("", "TYPED_PROJECTION_SELECTION_NOT_SUPPLIED_HELD"), ("acc", "TYPED_PROJECTION_NOT_DECLARED_BY_THE_MANIFEST"), (b"p", "TYPED_PROJECTION_SELECTION_NOT_SUPPLIED_HELD")):
        w = W(projection_name=sel); k0 = w.keys(); assert code(w.run) == want and w.keys() == k0, sel                                       # the schema's component name / an opaque ref id is not a declared PROJECTION_NAME
    for why, res, want in (("projection unresolved", lambda ref: None if ref.target_id == b"p" else make_resolver()(ref), "PROGRAM_UNRESOLVED_OR_MALFORMED"), ("projection echo", lambda ref: (PH, lambda st: st["acc"], Ref("PROGRAM", b"other", b"v1", None)) if ref.target_id == b"p" else make_resolver()(ref), "PROGRAM_RESOLVED_REF_MISMATCH"),
                           ("transition echo", lambda ref: (PH, acc_of, Ref("PROGRAM", b"other", b"v1", None)) if ref.target_id == b"t" else make_resolver()(ref), "PROGRAM_RESOLVED_REF_MISMATCH"), ("raises", lambda ref: (_ for _ in ()).throw(RuntimeError()), "PROGRAM_RESOLVER_RAISED")):
        w = W(program_resolver=res); k0 = w.keys(); assert code(w.run) == want and w.keys() == k0, why
    for bad in (1, True, float("nan"), float("inf"), "1.0", None, b"\x00" * 8):
        w = W(program_resolver=make_resolver(proj=lambda st, b=bad: b)); k0 = w.keys(); assert code(w.run) == "TYPED_PROJECTION_RESULT_NOT_FINITE_BINARY64" and w.keys() == k0, bad
def test_a_program_identity_that_changes_between_steps_is_refused_not_followed():
    state = {"n": 0}
    def res(ref):
        if ref.target_id == b"p": state["n"] += 1; return (PH if state["n"] != 2 else b"\x44" * 32, lambda st: st["acc"], ref)
        return make_resolver()(ref)
    w = W(program_resolver=res); k0 = w.keys()
    assert code(w.run) == "PROGRAM_IDENTITY_CHANGED"                                                                                         # the projection program pinned in `prepare` is no longer the one the resolver answers inside the same step (each step re-resolves and re-pins; cross-step identity currentness is the resolver owner's duty, not claimed here)
def test_the_verifier_refuses_a_foreign_same_output_unbound_wrong_or_unanswering_projection_evaluator():
    w = W(); rows = [r for r, _ in w.run()]; r0 = rows[0]
    assert w.verify(r0, None, typed_projection=w.typed_proj(th="cd" * 32)).status == VFAIL                                                  # genuine foreign same-output identity: another manifest's evaluator
    unbound = lambda st: ("p1", struct.pack(">d", st["acc"])); assert w.verify(r0, None, typed_projection=unbound).status == VHELD            # declares no manifest
    assert w.verify(r0, None, typed_projection=w.typed_proj(name="acc")).status == VFAIL                                                      # another name
    assert w.verify(r0, None, typed_projection=w.typed_proj(fn=lambda st: ("p1", struct.pack(">d", st["acc"] + 1.0)))).status == VFAIL      # other bits
    assert w.verify(r0, None, typed_projection=w.typed_proj(fn=lambda st: None)).status == VHELD
    assert w.verify(r0, None, typed_projection=w.typed_proj(fn=lambda st: (_ for _ in ()).throw(RuntimeError()))).status != VPASS
    for bad in (("p1",), ["p1", b"x" * 8], ("p1", bytearray(8)), 5): assert w.verify(r0, None, typed_projection=w.typed_proj(fn=lambda st, b=bad: b)).status == VFAIL, bad
    assert w.verify(r0, None).status == VPASS                                                                                                # restoration with the own evaluator
def test_actual_acceptor_accepts_typed_rows_only_with_a_passing_typed_verification():
    w = W(); out = w.run(); js = FeatureJournalSet(w.obj, "acceptor-1"); a = RA.RowAcceptor(js, w.rows, T, Time(), CP()); rows = [r for r, _ in out]
    def ev(i, **o):
        res = w.verify(rows[i], None if i == 0 else rows[i - 1], **o); return res, Ref("VERIFICATION_EVIDENCE_REF", b"row-step", b"v1", bytes.fromhex(res.result_hash))
    res, ref = ev(0, typed_projection=w.typed_proj(th="cd" * 32)); assert res.status == VFAIL
    with pytest.raises(Refusal): a.accept(out[0][1].row_hash, verification_result=res, verification_evidence_ref=ref, currentness_state="CURRENT", status_event="PUBLISHABLE")
    for i in range(3):
        res, ref = ev(i); assert res.status == VPASS
        assert a.accept(out[i][1].row_hash, verification_result=res, verification_evidence_ref=ref, currentness_state="CURRENT", status_event="PUBLISHABLE") is not None
def test_unrelated_legacy_route_is_unchanged_and_a_typed_route_does_not_alter_the_builder():
    w = W(); rows = []; ph = None
    for i, x in enumerate([1.0, 2.0]):
        r, rc = w.chain.step(step_fn, ph, {"x": x}, **kw(i, origin=ph is None)); rows.append(r); ph = rc.row_hash
    assert [r.published_projection_name for r in rows] == ["acc", "acc"]                                                                      # legacy rows keep the schema name
    res = VR.verify_row_step(row=rows[1], predecessor=rows[0], schema=SCHEMA, reference_step=RV.ref_step, decode=RV.i_dec, encode=RV.i_enc, resolve_inputs=RV.resolver, input_symbols={"x": 0}, recompute_row_hash=RV.rh, expect_row_hash=RV.O.row_content_hash(T, rows[1]).hex(), schema_registry=lambda v: copy.deepcopy(SCHEMA)); assert res.status == VPASS
    assert code(w.b.bound, None) == "PROJECTION_RULE_NOT_CALLABLE" and code(StateRowBuilder, SCHEMA, T, enc, dec, w.fx, None, "x") == "PROJECTION_RULE_NOT_CALLABLE"
    for bad in (lambda s, st: ("p", b"x"), lambda s, st: None, lambda s, st: ("p", struct.pack(">d", 1.0), 1)):
        assert code(w.b.bound(bad).row_for, w.b.decode_row_state(rows[0]) if False else __import__("stage_a.tracker.materialization.state_rows", fromlist=["x"]).build_state(w.b._schema, {"acc": 1.0, "vec": [1.0, 2.0]}), step_index=0, event_time=1, input_refs_and_hashes=kw(0, True)["input_refs_and_hashes"], state_origin_ref=kw(0, True)["state_origin_ref"]) == "PROJECTION_RULE_ANSWER_MALFORMED"

from unittest import mock
from tests.trk_stage_a import test_r53_row_l2_maintenance as RLM
from stage_a.tracker import row_maintenance as RM
class Passthrough(RLM.RowL2):
    def test_the_owning_maintenance_route_hands_the_profiles_typed_certification_and_projection_ports_to_the_independent_verifier(self):
        seen = []; real = RM.verify_row_step
        def spy(**k): seen.append((k.get("typed_certification"), k.get("typed_projection"))); return real(**k)
        tc, tp = (lambda e: None), (lambda st: None)
        with mock.patch.object(RM, "verify_row_step", spy):
            p = self.prof(self.src); p["typed_certification"], p["typed_projection"] = tc, tp; self.reg(p); self.maint(13)
            assert seen and all(x == (tc, tp) for x in seen)
            seen.clear(); self.reg(); self.maint(20); assert seen and all(x == (None, None) for x in seen)                         # legacy profile: nothing is added
for _n in [n for n in dir(RLM.RowL2) if n.startswith("test_")]: setattr(Passthrough, _n, None)

def test_a_profile_with_the_typed_hash_but_a_foreign_feature_version_or_common_identity_is_refused_before_any_commit_and_the_own_profile_restores():
    w = W(); k0 = w.keys()
    for field, val, want in (("feature_id", b"Q" * 16, "ROW_FEATURE_IDENTITY_NOT_THE_TYPED_MANIFESTS"), ("feature_version", "f9", "ROW_FEATURE_IDENTITY_NOT_THE_TYPED_MANIFESTS"), ("state_schema_version", "s9", "ROW_STATE_SCHEMA_VERSION_NOT_THE_TYPED_MANIFESTS"),
                             ("logical_encoding_version", "l9", "ROW_LOGICAL_ENCODING_VERSION_NOT_THE_TYPED_MANIFESTS"), ("arithmetic_contract_version", "a9", "ROW_ARITHMETIC_CONTRACT_VERSION_NOT_THE_TYPED_MANIFESTS")):
        b = StateRowBuilder(SCHEMA, T, enc, dec, dict(w.fx, **{field: val})); c = RS.CommittedRowChain(b, w.rows)                                 # same typed hash, one foreign identity field
        assert code(c.step_typed, w.route, None, {"x": 1.0}, **kw(0, origin=True)) == want and w.keys() == k0, field
    assert len(w.run()) == 3                                                                                                                   # own profile: restoration
    legacy = StateRowBuilder(SCHEMA, T, enc, dec, dict(w.fx, feature_id=b"Q" * 16)); r, rc = RS.CommittedRowChain(legacy, w.rows).step(step_fn, None, {"x": 1.0}, **kw(0, origin=True)); assert r.feature_id == b"Q" * 16        # the legacy route is not constrained by the typed relation
