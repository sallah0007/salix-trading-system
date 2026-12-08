"""R57 Step 2 (#408): tests of tools/r57_r06b_candidate.py on SYNTHETIC stand-ins only (no private source bytes in the repository). The real original archive members are exercised locally by the Coder (receipts in the record).
Pins: exact changed-path set, rebinding, deterministic bytes, refusal paths (missing/size/hash/duplicate key/BOM/symlink/output location), and the V03 reference model with deliberate mutants that must be caught."""
import hashlib, importlib.util, json, os, pathlib, sys, tempfile, types, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]; TOOL = ROOT / "tools" / "r57_r06b_candidate.py"
def load(src=None):
    m = types.ModuleType("r06b_t"); m.__file__ = str(TOOL); exec(compile(src if src is not None else TOOL.read_text(), str(TOOL), "exec"), m.__dict__); return m
H = lambda b: hashlib.sha256(b).hexdigest()
OLDV03 = "Old V03 stand-in text with the author exclusion."; OLDIR = "Stand-in relied return field; its author differs from the terminal assessor."
def synth(d, dup=False):
    """Write four stand-in members into d, return (pins, old-hashes)."""
    body = {"id": "BODY-ID", "required_fields": {"independent_return_ref": OLDIR, "x": "y"}}
    bb = json.dumps(body, indent=1).encode() + b"\n"; closed = json.dumps({"k": 1}, indent=1).encode() + b"\n"
    rule = {"rule_id": "RULE-ID", "predicate_all_of": [{"id": "V02", "require": "two"}, {"id": "V03", "require": OLDV03}], "required_body_fields": {"independent_return_ref": OLDIR},
            "bound_rule_dependencies": [{"path": "CLOSED.json", "bytes": len(closed), "sha256": H(closed)}, {"path": "BODY.json", "bytes": len(bb), "sha256": H(bb)}]}
    rb = json.dumps(rule, indent=1).encode() + b"\n"; cases = json.dumps({"cases": [{"id": "C1"}]}, indent=1).encode() + b"\n"
    files = {"RULE.json": rb, "BODY.json": bb, "CLOSED.json": closed, "CASES.json": cases}
    for n, b in files.items(): (pathlib.Path(d) / n).write_bytes(b)
    return {"rule": ("RULE.json", len(rb), H(rb)), "body": ("BODY.json", len(bb), H(bb)), "closed": ("CLOSED.json", len(closed), H(closed)), "cases": ("CASES.json", len(cases), H(cases))}, \
           {"rule_id": H(b"RULE-ID"), "V03": H(OLDV03.encode()), "independent_return_ref": H(OLDIR.encode()), "body_id": H(b"BODY-ID")}
class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.d = pathlib.Path(self.t.name); self.orig = self.d / "orig"; self.orig.mkdir(); self.out = self.d / "out"
        self.mod = load(); pins, old = synth(self.orig); self.mod.ORIG.update(pins); self.mod.OLD.update(old)
    def tearDown(self): self.t.cleanup()
    def run_cmd(self, *a):
        try: self.mod.main(list(a)); return 0, None
        except SystemExit as e: return e.code, None
    def go(self, cmd, orig=None, out=None):
        import io, contextlib
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err): rc = self.mod.main([cmd, "--orig", str(orig or self.orig), "--out", str(out or self.out)])
        return rc, err.getvalue().strip()
class Build(Base):
    def test_reproduce_builds_verifies_runs_cases_deterministically_and_leaves_originals_intact(self):
        before = {p.name: p.read_bytes() for p in self.orig.iterdir()}; self.assertEqual(self.go("reproduce")[0], 0)
        self.assertEqual({p.name: p.read_bytes() for p in self.orig.iterdir()}, before)
        o2 = self.d / "out2"; self.assertEqual(self.go("build", out=o2)[0], 0)
        for p in self.out.iterdir(): self.assertEqual(p.read_bytes(), (o2 / p.name).read_bytes(), p.name)
        r = json.loads((self.out / self.mod.OUT["rule"]).read_text()); b = json.loads((self.out / self.mod.OUT["body"]).read_text())
        self.assertEqual(r["rule_id"], self.mod.NEW["rule_id"]); self.assertEqual(r["required_body_fields"]["independent_return_ref"], self.mod.NEW["independent_return_ref"]); self.assertEqual(b["required_fields"]["independent_return_ref"], self.mod.NEW["independent_return_ref"])
        dep = [x for x in r["bound_rule_dependencies"] if x["path"] == self.mod.OUT["body"]][0]; nb = (self.out / self.mod.OUT["body"]).read_bytes(); self.assertEqual((dep["bytes"], dep["sha256"]), (len(nb), H(nb)))
    def test_the_changed_path_sets_are_exactly_the_reviewed_ones_and_the_closed_schema_binding_is_untouched(self):
        self.go("build"); r0 = json.loads((self.orig / "RULE.json").read_text()); r1 = json.loads((self.out / self.mod.OUT["rule"]).read_text())
        self.assertEqual(sorted(self.mod.diff_paths(r0, r1)), self.mod.expected_rule_paths(r0)); self.assertEqual(r1["bound_rule_dependencies"][0], r0["bound_rule_dependencies"][0])
class Refusals(Base):
    def refused(self, cmd="build", **kw):
        rc, err = self.go(cmd, **kw); self.assertEqual(rc, 2); return err
    def test_missing_size_hash_symlink_and_old_value_refuse_and_leave_no_output(self):
        (self.orig / "CASES.json").rename(self.d / "x"); self.assertEqual(self.refused(), "REFUSED:MEMBER_MISSING:cases"); (self.d / "x").rename(self.orig / "CASES.json")
        p = self.orig / "CLOSED.json"; raw = p.read_bytes(); p.write_bytes(raw + b" "); self.assertEqual(self.refused(), "REFUSED:MEMBER_SIZE_MISMATCH:closed")
        p.write_bytes(raw[:-2] + b"X\n"); self.assertEqual(self.refused(), "REFUSED:MEMBER_HASH_MISMATCH:closed"); p.write_bytes(raw)
        c = self.orig / "CASES.json"; real = c.read_bytes(); c.unlink(); os.symlink(self.d / "elsewhere", c); (self.d / "elsewhere").write_bytes(real); self.assertEqual(self.refused(), "REFUSED:MEMBER_IS_SYMLINK:cases"); c.unlink(); c.write_bytes(real)
        self.mod.OLD["V03"] = "0" * 64; self.assertEqual(self.refused(), "REFUSED:OLD_VALUE_HASH_MISMATCH:V03"); self.assertFalse(self.out.exists())
    def test_output_location_rules(self):
        self.assertEqual(self.refused(out=self.orig), "REFUSED:OUTPUT_EQUALS_INPUT"); self.assertEqual(self.refused(out=ROOT / "r06b_out_must_not_exist"), "REFUSED:OUTPUT_INSIDE_REPOSITORY"); self.assertFalse((ROOT / "r06b_out_must_not_exist").exists())
        self.out.mkdir(); (self.out / "x").write_text("x"); self.assertEqual(self.refused(), "REFUSED:OUTPUT_NOT_NEW_EMPTY_DIRECTORY")
        ln = self.d / "ln"; os.symlink(self.d, ln); self.assertEqual(self.refused(out=ln), "REFUSED:OUTPUT_NOT_NEW_EMPTY_DIRECTORY")
    def test_duplicate_keys_bom_and_non_json_refuse(self):
        for raw, code in ((b'{"a": 1, "a": 2}', "DUPLICATE_JSON_KEY"), (b"\xef\xbb\xbf{}", "BOM_PRESENT"), (b"{\xff}", "NOT_UTF8"), (b"{not json", "NOT_JSON"), (b'{"a": NaN}', "NONFINITE_NUMBER")):
            with self.assertRaises(self.mod.Refuse) as cm: self.mod.load_strict(raw)
            self.assertEqual(cm.exception.code, code)
    def test_verify_catches_each_tampering_of_the_built_output(self):
        self.go("build"); R = self.out / self.mod.OUT["rule"]; good = R.read_bytes(); self.assertEqual(self.go("verify")[0], 0)
        for edit, code in ((lambda s: s.replace(self.mod.NEW["V03"], "something else"), "NEW_TEXT_NOT_AS_SPECIFIED"), (lambda s: s.replace("RULE-ID", "x") if "RULE-ID" in s else s.replace('"scope', '"x'), None),
                           (lambda s: s.replace(H((self.out / self.mod.OUT["body"]).read_bytes()), "0" * 64), "REBINDING_DOES_NOT_MATCH_NEW_BODY_SCHEMA"), (lambda s: s.replace('"required_body_fields"', '"required_body_fields_"'), "RULE_CHANGED_PATH_SET_UNEXPECTED")):
            R.write_bytes(edit(good.decode()).encode()); rc, err = self.go("verify")
            if code: self.assertEqual((rc, err), (2, "REFUSED:" + code))
            R.write_bytes(good)
        (self.out / self.mod.OUT["body"]).unlink(); self.assertEqual(self.go("verify"), (2, "REFUSED:OUTPUT_MEMBER_MISSING:body"))
    def test_cases_refuse_when_the_successor_cases_are_not_the_reproducible_bytes(self):
        self.go("build"); (self.out / self.mod.OUT["cases"]).write_bytes(b"{}"); self.assertEqual(self.go("cases"), (2, "REFUSED:SUCCESSOR_CASES_NOT_REPRODUCIBLE"))
class V03Model(unittest.TestCase):
    RULE = "a" * 64
    def table(self, mod=None): m = mod or load(); return m, [(i, e, m.v03_r06b(fx, self.RULE, att), att) for i, n, r, fx, e, att in m.case_table(self.RULE)]
    def test_every_case_matches_the_expected_reference_result(self):
        m, rows = self.table(); self.assertEqual([(i, e, g) for i, e, g, _ in rows if e != g], []); self.assertEqual(sum(1 for _, e, _, _ in rows if e == "PASS"), 2)
    def test_historical_refusal_is_retained_under_the_original_rule(self):
        m = load(); C = m.pf01(self.RULE); self.assertEqual(m.v03_original(C), "ASSESSOR_IS_RETURN_AUTHOR"); self.assertEqual(m.v03_original(dict(C, assessor_actor_id="ACTOR-P")), "ASSESSOR_IS_CANDIDATE_AUTHOR"); self.assertEqual(m.v03_original(dict(C, assessor_actor_id="ACTOR-O")), "PASS")
    def test_unapproved_overlap_and_self_award_refuse_even_with_every_other_field_valid(self):
        m = load(); C = m.pf01(self.RULE); self.assertEqual(m.v03_r06b(m.without(C, "overlap_exception"), self.RULE, "ATT-R06B-1"), "OVERLAP_NOT_APPROVED"); self.assertEqual(m.v03_r06b(dict(C, assessor_actor_id="ACTOR-P"), self.RULE, "ATT-R06B-1"), "ASSESSOR_IS_CANDIDATE_AUTHOR")
    def test_malformed_input_fails_closed_never_raises(self):
        m = load()
        for bad in ({}, {"actors": 5}, {"actors": [], "assessor_actor_id": 1}, dict(m.pf01(self.RULE), overlap_exception="yes"), dict(m.pf01(self.RULE), overlap_exception={}), dict(m.pf01(self.RULE), actors=[None])):
            self.assertNotEqual(m.v03_r06b(bad, self.RULE, "ATT-R06B-1"), "PASS", bad)
    def test_each_deliberate_mutant_of_the_model_is_caught_by_the_case_table(self):
        src = TOOL.read_text()
        muts = {"candidate-author exclusion removed": ('    if a == c: return "ASSESSOR_IS_CANDIDATE_AUTHOR"\n    if a != ra', '    if a != ra'), "rule-hash binding removed": ('    if exc["bound_rule_sha256"] != rule_sha256: return "EXCEPTION_NOT_BOUND_TO_THIS_RULE"\n', ""),
                "attempt/scope binding removed": ('    if exc["attempt_id"] != attempt_id or exc["scope"] != SCOPE: return "EXCEPTION_NOT_BOUND_TO_THIS_ATTEMPT_OR_SCOPE"\n', ""),
                "owner-signature claim ignored": ('    if exc["owner_signature_claimed"] is not False: return "OWNER_SIGNATURE_CLAIMED"\n', ""), "unapproved overlap passes": ('    if exc is None: return "OVERLAP_NOT_APPROVED"\n', ""),
                "third-party claim in record ignored": ('    if exc["third_party_independence_claimed"] is not False or exc["third_party_approval_claimed"] is not False: return "THIRD_PARTY_INDEPENDENCE_CLAIMED"\n', ""),
                "role evidence not required": ('    if not all(_s(exc[k]) for k in ("record_ref", "owner_direction_ref", "role_evidence_ref")): return "EXCEPTION_ROLE_EVIDENCE_MISSING"\n', ""),
                "owner final approval not required": ('    if exc["owner_final_approval_retained"] is not True: return "OWNER_FINAL_APPROVAL_NOT_RETAINED"\n', "")}
        for name, (old, new) in muts.items():
            self.assertEqual(src.count(old), 1, name); m, rows = self.table(load(src.replace(old, new))); self.assertTrue([r for r in rows if r[1] != r[2]], "mutant survived: " + name)
if __name__ == "__main__": unittest.main()
