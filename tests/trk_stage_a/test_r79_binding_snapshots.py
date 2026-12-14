"""R79 items 1 and 2: (1) the resolver answer is detached into an immutable snapshot at validation and the at-use read is compared with the CERTIFIED snapshot (a mutable ceiling dict, a shared answer object, bytearray echoes); (2) the SUPPLIED typed RESOURCE_CEILING_REF binding (pin, resolver, role expectations, linkage to program artifact and values, second read of both at use) through the real candidate caller `run_candidate_program_bound_typed`.
CANDIDATE ONLY: unadopted, unqualified; candidate CAND_BOUND_* codes; no governed id/registry/hash rule invented. SIM fixtures; CODER_AUTHORED_EXECUTION."""
import copy, unittest
from stage_a.schema.encoding import Ref
from stage_a.candidate_s3a import scalar as Z, adapter as A, artifact_binding as AB
from stage_a.composer.expression import evaluator as EV, ceilings as DC
from . import test_r70_candidate_adapter as T, r70_fixtures as X
from . import test_r76_wire_declaration as W

PA, PB2, RA, SER, OPSET, CEIL2 = W.PA, W.PB2, W.RA, W.SER, W.OPSET, W.CEIL2
code = W.code
RC = Ref("CEILING_REF_SYN", b"ceil-syn-1", b"c1", b"\x0c" * 32)
def art(pb=PA, ref=RA, **kw):
    d = dict(ceiling_target_version=RC.target_version, ceiling_identity=RC.target_hash); d.update(kw); return W.art(ref, pb, **d)
def cart(**kw):
    d = dict(ref_type=RC.ref_type, target_id=RC.target_id, target_version=RC.target_version, identity=RC.target_hash, current=True, revoked=False, values=dict(CEIL2)); d.update(kw); return AB.ResolvedCeilingArtifact(**d)
def typed(pb=PA, ref=RA, pres=None, cpin=RC, cres=None, ept="PROGRAM_REF_SYN", ect="CEILING_REF_SYN", ceil=CEIL2, cref="ceil-syn-1", name=None, series=None):
    pres = pres or (lambda r, _a=art(pb, ref): _a); cres = cres or (lambda r, _a=cart(): _a)
    return A.run_candidate_program_bound_typed(pb, T.META, series or SER, W.decl_of(pb, name or ref.target_id.decode()), cref, ceil, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES), ref, OPSET, pres, cpin, cres, ept, ect)
def bound(pb=PA, resolver=None): return W.bound(pb, **({"resolver": resolver} if resolver else {}))

class Hook:
    def setUp(self):
        self.evals = []; self.orig = EV.evaluate; EV.evaluate = lambda *a, **k: self.evals.append(1) or self.orig(*a, **k)
    def tearDown(self): EV.evaluate = self.orig
    def refuses(self, c, f, *a, **k):
        self.evals.clear(); self.assertEqual(code(f, *a, **k), c); self.assertEqual(self.evals, [], c)           # no evaluation after any refusal

def second(first, then):
    """a resolver answering `first` once and `then(n)` afterwards"""
    n = []
    def r(ref):
        n.append(1); return first if len(n) == 1 else then()
    return r

class Snapshots(Hook, unittest.TestCase):
    def test_the_manager_case_a_shared_answer_object_mutated_in_place_on_the_second_read_refuses_and_does_not_evaluate(self):
        for key in DC.CEILING_KEYS:
            for delta in (1, -1):
                a = art(); n = []
                def r(ref, a=a, n=n, key=key, delta=delta):
                    n.append(1)
                    if len(n) == 2: a.ceiling_values[key] += delta                            # the SAME object, mutated in place (the frozen dataclass does not freeze the dict)
                    return a
                self.refuses("CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", bound, PA, r)
                self.assertEqual(len(n), 2, (key, delta))
    def test_the_original_manager_scenario_count_2_to_0_in_place(self):
        a = art(); n = []
        def r(ref):
            n.append(1)
            if len(n) == 2: a.ceiling_values["MAX_OPCODE_COUNT_PER_PROGRAM"] = 0
            return a
        self.refuses("CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", bound, PA, r)
    def test_separate_containers_and_fresh_wrappers_are_compared_with_the_certified_snapshot_not_each_other(self):
        for key in DC.CEILING_KEYS:
            self.refuses("CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", bound, PA, second(art(), lambda key=key: art(ceiling_values=dict(CEIL2, **{key: CEIL2[key] + 1}))))
            self.refuses("CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", bound, PA, second(art(), lambda key=key: art(ceiling_values=dict(CEIL2, **{key: CEIL2[key] - 1}))))
    def test_mutation_of_the_FIRST_answer_after_certification_but_before_use_is_not_trusted_either(self):
        a = art(); first = []
        def r(ref):
            first.append(1)
            if len(first) == 2: a.ceiling_values["MAX_BRANCH_COUNT"] = 99                       # the second answer is the same, already-validated object, now changed
            return a
        self.refuses("CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", bound, PA, r)
    def test_equal_twins_and_the_same_unmutated_object_twice_are_accepted(self):
        self.evals.clear(); self.assertEqual(bound(PA, lambda r: art())["values"], [5.0]); self.assertEqual(self.evals, [1])            # fresh equal object per read
        a = art(); self.assertEqual(bound(PA, lambda r: a)["values"], [5.0])                          # one object, never mutated
    def test_bytearray_and_other_non_bytes_echoes_refuse_on_either_read(self):
        for fld in ("target_id", "target_version", "identity", "program_bytes"):
            good = getattr(art(), fld); bad = bytearray(good)
            self.refuses("CAND_BOUND_RESOLVED_MALFORMED", bound, PA, lambda r, fld=fld, bad=bad: art(**{fld: bad}))                                         # first read
            self.refuses("CAND_BOUND_RESOLVED_MALFORMED", bound, PA, second(art(), lambda fld=fld, bad=bad: art(**{fld: bad})))                               # second read
        class B(bytes): pass
        self.refuses("CAND_BOUND_RESOLVED_MALFORMED", bound, PA, lambda r: art(target_id=B(RA.target_id)))                                                   # a bytes SUBCLASS is not exact bytes
        self.refuses("CAND_BOUND_RESOLVED_MALFORMED", bound, PA, lambda r: art(ref_type=type("S", (str,), {})(RA.ref_type)))
        self.assertEqual(bound(PA, lambda r: art(target_id=bytes(RA.target_id)))["values"], [5.0])                                                         # control: exact bytes accepted
    def test_stale_revoked_foreign_malformed_and_raising_second_reads(self):
        for label, c, then in (("stale", "CAND_BOUND_ARTIFACT_NOT_CURRENT", lambda: art(current=False)), ("revoked", "CAND_BOUND_ARTIFACT_REVOKED", lambda: art(revoked=True)),
                               ("foreign id", "CAND_BOUND_RESOLVED_REF_MISMATCH", lambda: art(target_id=b"other")), ("foreign version", "CAND_BOUND_RESOLVED_REF_MISMATCH", lambda: art(target_version=b"v9")),
                               ("changed identity", "CAND_BOUND_HASH_MISMATCH", lambda: art(identity=b"\x09" * 32)), ("none", "CAND_BOUND_RESOLVED_MALFORMED", lambda: None), ("raises", "CAND_BOUND_RESOLVER_RAISED", lambda: 1 / 0),
                               ("changed bytes", "CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", lambda: art(PB2)), ("changed operator set", "CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", lambda: art(operator_set_version="OPSET-X")),
                               ("changed ceiling ref", "CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", lambda: art(ceiling_ref="other")), ("dict with extra key", "CAND_BOUND_RESOLVED_MALFORMED", lambda: art(ceiling_values=dict(CEIL2, EXTRA=1))),
                               ("bool value", "CAND_BOUND_RESOLVED_MALFORMED", lambda: art(ceiling_values=dict(CEIL2, MAX_BRANCH_COUNT=True)))):
            self.refuses(c, bound, PA, second(art(), then))
    def test_caller_owned_inputs_are_detached_before_any_resolver_runs(self):
        ceil = dict(CEIL2); ser = {"x": [2.0], "y": [3.0]}; n = []
        def r(ref):
            n.append(1)
            if len(n) == 2: ceil["MAX_OPCODE_COUNT_PER_PROGRAM"] = 0; ser["x"][0] = 100.0           # the resolver reaches the caller's own objects between certification and use
            return art()
        out = A.run_candidate_program_bound(PA, T.META, ser, W.decl_of(PA, "prog-syn-1"), "ceil-syn-1", ceil, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES), RA, OPSET, r)
        self.assertEqual(out["values"], [5.0]); self.assertEqual(out["count_report"]["MAX_OPCODE_COUNT_PER_PROGRAM"], 1)             # the certified copies were used, not the mutated caller objects

class Typed(Hook, unittest.TestCase):
    def test_positive_path_reports_the_pins_used_and_stays_unbound_where_unsupplied(self):
        r = typed(); self.assertEqual(r["values"], [5.0]); self.assertEqual(r["certification_path"], "STRICT_CANDIDATE_BOUND_TYPED_RESOURCES"); self.assertEqual(r["labels"], ("SYNTHETICALLY_INTEGRATED", "OPERATIONALLY_UNQUALIFIED"))
        b = r["artifact_binding"]; self.assertEqual((b["program_pin"]["identity"], b["ceiling_pin"]["identity"], b["ceiling_pin"]["target_version"], b["ceiling_pin"]["ref_type"]), (RA.target_hash.hex(), RC.target_hash.hex(), RC.target_version.hex(), "CEILING_REF_SYN"))
        self.assertEqual((b["hash_rule"], b["operator_set_to_mapping"], b["expected_ref_types"]), ("UNBOUND_SOURCE_VALUE", "UNBOUND_SOURCE_VALUE", {"program": "PROGRAM_REF_SYN", "ceiling": "CEILING_REF_SYN"}))
    def test_same_name_different_version_or_hash_refuses_at_each_layer(self):
        for label, c, kw in (("ceiling version", "CAND_BOUND_CEILING_RESOLVED_REF_MISMATCH", dict(cres=lambda r: cart(target_version=b"c2"))), ("ceiling identity", "CAND_BOUND_CEILING_HASH_MISMATCH", dict(cres=lambda r: cart(identity=b"\x0d" * 32))),
                             ("ceiling id", "CAND_BOUND_CEILING_RESOLVED_REF_MISMATCH", dict(cres=lambda r: cart(target_id=b"ceil-syn-2"))),
                             ("pin version differs from the program artifact's own pin", "CAND_BOUND_CEILING_LINK_DIFFERS", dict(cpin=Ref(RC.ref_type, RC.target_id, b"c2", RC.target_hash), cres=lambda r: cart(target_version=b"c2"))),
                             ("pin hash differs from the program artifact's own pin", "CAND_BOUND_CEILING_LINK_DIFFERS", dict(cpin=Ref(RC.ref_type, RC.target_id, RC.target_version, b"\x0d" * 32), cres=lambda r: cart(identity=b"\x0d" * 32))),
                             ("program artifact pins no ceiling", "CAND_BOUND_CEILING_LINK_DIFFERS", dict(pres=lambda r: art(ceiling_target_version=None, ceiling_identity=None))),
                             ("declared ceiling text differs from the pin", "CAND_BOUND_CEILING_PIN_DIFFERS_FROM_DECLARED_REF", dict(cpin=Ref(RC.ref_type, b"ceil-syn-9", RC.target_version, RC.target_hash)))):
            self.evals.clear(); self.assertEqual(code(typed, **kw), c, label); self.assertEqual(self.evals, [], label)
    def test_role_mixups_with_supplied_type_expectations(self):
        for label, c, kw in (("program ref in the ceiling slot", "CAND_BOUND_REF_TYPE_ROLE_MISMATCH", dict(cpin=RA)), ("ceiling pin in the program slot", "CAND_BOUND_REF_TYPE_ROLE_MISMATCH", dict(ref=RC)),
                             ("expectations swapped", "CAND_BOUND_REF_TYPE_ROLE_MISMATCH", dict(ept="CEILING_REF_SYN", ect="PROGRAM_REF_SYN")), ("identical expectations", "CAND_BOUND_ROLE_EXPECTATION_REQUIRED", dict(ept="X", ect="X")),
                             ("empty expectation", "CAND_BOUND_ROLE_EXPECTATION_REQUIRED", dict(ect="")), ("non-str expectation", "CAND_BOUND_ROLE_EXPECTATION_REQUIRED", dict(ept=b"PROGRAM_REF_SYN")),
                             ("ceiling answers as another type", "CAND_BOUND_CEILING_RESOLVED_REF_MISMATCH", dict(cres=lambda r: cart(ref_type="PROGRAM_REF_SYN"))), ("program answers as the ceiling type", "CAND_BOUND_RESOLVED_REF_MISMATCH", dict(pres=lambda r: art(ref_type="CEILING_REF_SYN")))):
            self.evals.clear(); self.assertEqual(code(typed, **kw), c, label); self.assertEqual(self.evals, [], label)
    def test_unpinned_or_malformed_ceiling_pins_and_missing_resolver(self):
        for label, c, kw in (("unpinned", "CAND_BOUND_CEILING_PIN_NOT_PINNED", dict(cpin=Ref(RC.ref_type, RC.target_id, RC.target_version, None))), ("short hash", "CAND_BOUND_CEILING_PIN_NOT_PINNED", dict(cpin=Ref(RC.ref_type, RC.target_id, RC.target_version, b"\x0c" * 31))),
                             ("no version", "CAND_BOUND_CEILING_PIN_INVALID", dict(cpin=Ref(RC.ref_type, RC.target_id, b"", RC.target_hash))), ("not a Ref", "CAND_BOUND_CEILING_PIN_INVALID", dict(cpin=("a", b"b"))),
                             ("str id", "CAND_BOUND_CEILING_PIN_INVALID", dict(cpin=Ref(RC.ref_type, "ceil-syn-1", RC.target_version, RC.target_hash)))):
            self.evals.clear(); self.assertEqual(code(typed, **kw), c, label); self.assertEqual(self.evals, [], label)
        self.assertEqual(code(A.run_candidate_program_bound_typed, PA, T.META, SER, W.decl_of(PA, "prog-syn-1"), "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",), [1], dict(Z.OPCODES), RA, OPSET, lambda r: art(), RC, None, "PROGRAM_REF_SYN", "CEILING_REF_SYN"), "CAND_BOUND_CEILING_RESOLVER_MISSING")
    def test_ceiling_values_must_equal_both_the_supplied_values_and_the_program_artifacts(self):
        for key in DC.CEILING_KEYS:
            for delta in (1, -1):
                v = dict(CEIL2, **{key: CEIL2[key] + delta})
                self.evals.clear(); self.assertEqual(code(typed, cres=lambda r, v=v: cart(values=v)), "CAND_BOUND_CEILING_VALUES_DIFFER", (key, delta)); self.assertEqual(self.evals, [])             # ceiling REF disagrees with program artifact and supplied
                self.assertEqual(code(typed, pres=lambda r, v=v: art(ceiling_values=v), cres=lambda r, v=v: cart(values=v)), "CAND_BOUND_CEILING_VALUES_DIFFER", (key, delta, "both resolvers vs supplied"))
    def test_malformed_ceiling_answers(self):
        for label, c, cres in (("none", "CAND_BOUND_CEILING_RESOLVED_MALFORMED", lambda r: None), ("raises", "CAND_BOUND_CEILING_RESOLVER_RAISED", lambda r: 1 / 0), ("program-typed answer", "CAND_BOUND_CEILING_RESOLVED_MALFORMED", lambda r: art()),
                               ("bytearray id", "CAND_BOUND_CEILING_RESOLVED_MALFORMED", lambda r: cart(target_id=bytearray(RC.target_id))), ("bytearray version", "CAND_BOUND_CEILING_RESOLVED_MALFORMED", lambda r: cart(target_version=bytearray(RC.target_version))),
                               ("revoked", "CAND_BOUND_CEILING_ARTIFACT_REVOKED", lambda r: cart(revoked=True)), ("stale", "CAND_BOUND_CEILING_ARTIFACT_NOT_CURRENT", lambda r: cart(current=False)), ("current as int", "CAND_BOUND_CEILING_RESOLVED_MALFORMED", lambda r: cart(current=1)),
                               ("missing key", "CAND_BOUND_CEILING_RESOLVED_MALFORMED", lambda r: cart(values={k: v for k, v in CEIL2.items() if k != "MAX_BRANCH_COUNT"})), ("float value", "CAND_BOUND_CEILING_RESOLVED_MALFORMED", lambda r: cart(values=dict(CEIL2, MAX_BRANCH_COUNT=1.0)))):
            self.evals.clear(); self.assertEqual(code(typed, cres=cres), c, label); self.assertEqual(self.evals, [], label)
    def test_currentness_and_content_changes_between_the_two_reads_of_each_artifact(self):
        for label, c, kw in (("ceiling stale", "CAND_BOUND_CEILING_ARTIFACT_NOT_CURRENT", dict(cres=second(cart(), lambda: cart(current=False)))), ("ceiling revoked", "CAND_BOUND_CEILING_ARTIFACT_REVOKED", dict(cres=second(cart(), lambda: cart(revoked=True)))),
                             ("ceiling value", "CAND_BOUND_CEILING_CHANGED_BEFORE_USE", dict(cres=second(cart(), lambda: cart(values=dict(CEIL2, MAX_STATE_ELEMENTS=CEIL2["MAX_STATE_ELEMENTS"] + 1))))),
                             ("ceiling version", "CAND_BOUND_CEILING_RESOLVED_REF_MISMATCH", dict(cres=second(cart(), lambda: cart(target_version=b"c2")))),
                             ("program stale", "CAND_BOUND_ARTIFACT_NOT_CURRENT", dict(pres=second(art(), lambda: art(current=False)))), ("program revoked", "CAND_BOUND_ARTIFACT_REVOKED", dict(pres=second(art(), lambda: art(revoked=True)))),
                             ("program pin to the ceiling changes", "CAND_BOUND_ARTIFACT_CHANGED_BEFORE_USE", dict(pres=second(art(), lambda: art(ceiling_target_version=b"c2"))))):
            self.evals.clear(); self.assertEqual(code(typed, **kw), c, label); self.assertEqual(self.evals, [], label)
        a, c = art(), cart(); n = []
        def r(ref):
            n.append(1)
            if len(n) == 2: c.values["MAX_VECTOR_LENGTH"] += 1
            return c
        self.evals.clear(); self.assertEqual(code(typed, cres=r), "CAND_BOUND_CEILING_CHANGED_BEFORE_USE"); self.assertEqual(self.evals, [])                    # in-place mutation of a shared ceiling answer
        self.assertEqual(typed(cres=lambda r: cart())["values"], [5.0]); self.assertEqual(self.evals, [1])                                                 # control: equal twins accepted, evaluation fires
    def test_the_other_program_is_bound_to_its_own_pins_and_never_to_the_first(self):
        rb = W.RB; ra_for_b = lambda r: art(PB2, rb)
        self.assertEqual(typed(PB2, rb, pres=ra_for_b, name="prog-syn-2")["values"], [7.0]); self.assertEqual(code(typed, PB2, RA, pres=lambda r: art(PA, RA)), "CAND_BOUND_BYTES_DIFFER_FROM_RESOLVED")
    def test_prototype_and_earlier_routes_are_isolated(self):
        r1 = A.run_candidate_program(PA, T.META, SER, W.decl_of(PA, "prog-syn-1"), "ceil-syn-1", CEIL2, ("SCALAR_CLOSED_FORM_RATIO",)); r2 = W.bound(PA)
        self.assertNotIn("artifact_binding", r1); self.assertEqual(r2["certification_path"], "STRICT_CANDIDATE_BOUND_ARTIFACT"); self.assertNotIn("ceiling_pin", r2["artifact_binding"])                           # the R78 route is unchanged and reports no ceiling pin
        self.assertEqual(r1["wire_declaration"], "NOT_SUPPLIED")
