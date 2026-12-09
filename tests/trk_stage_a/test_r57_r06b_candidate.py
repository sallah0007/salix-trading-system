"""R57 Step 2 (#408): tests of tools/r57_r06b_candidate.py on SYNTHETIC stand-ins only (no private source bytes in the repository). The real original archive members are exercised locally by the Coder (receipts in the record).
Pins: exact changed-path set, rebinding, deterministic bytes, refusal paths (missing/size/hash/duplicate key/BOM/symlink/output location), and the V03 reference model with deliberate mutants that must be caught."""
import hashlib, importlib.util, json, os, pathlib, sys, tempfile, types, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]; TOOL = ROOT / "tools" / "r57_r06b_candidate.py"
def load(src=None):
    m = types.ModuleType("r06b_t"); m.__file__ = str(TOOL); exec(compile(src if src is not None else TOOL.read_text(), str(TOOL), "exec"), m.__dict__); return m
H = lambda b: hashlib.sha256(b).hexdigest()
OLDV03 = "Old V03 stand-in text with the author exclusion."; OLDIR = "Stand-in relied return field; its author differs from the terminal assessor."
def force_write(path, data):
    """Published sets are read-only; a tamper must lift that first (CI is not root, so the permission is real there)."""
    d = os.path.dirname(str(path)); os.chmod(d, 0o700); os.chmod(path, 0o600); pathlib.Path(path).write_bytes(data)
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
    def tearDown(self):
        self.mod._drop(str(self.d)); self.t.cleanup()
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
            force_write(R, edit(good.decode()).encode()); rc, err = self.go("verify")
            if code: self.assertEqual((rc, err), (2, "REFUSED:" + code))
            force_write(R, good)
        os.chmod(self.out, 0o700); (self.out / self.mod.OUT["body"]).unlink(); self.assertEqual(self.go("verify"), (2, "REFUSED:OUTPUT_MEMBER_MISSING:body"))
    def test_cases_refuse_when_the_successor_cases_are_not_the_reproducible_bytes(self):
        self.go("build"); force_write(self.out / self.mod.OUT["cases"], b"{}"); self.assertEqual(self.go("cases"), (2, "REFUSED:SUCCESSOR_CASES_NOT_REPRODUCIBLE"))
class V03Model(unittest.TestCase):
    RULE = "a" * 64
    def table(self, mod=None): m = mod or load(); return m, [(i, e, m.v03_r06b(fx, self.RULE, att, m.STEP2_BIND if b else None), att) for i, n, r, fx, e, att, b in m.case_table(self.RULE)]
    def test_every_case_matches_the_expected_reference_result(self):
        m, rows = self.table(); self.assertEqual([(i, e, g) for i, e, g, _ in rows if e != g], []); self.assertEqual(sorted(i for i, e, _, _ in rows if e == "PASS"), ["R06B-P12-37A", "R06B-P12-37M"])
    def test_historical_refusal_is_retained_under_the_original_rule(self):
        m = load(); C = m.pf01(self.RULE); self.assertEqual(m.v03_original(C), "ASSESSOR_IS_RETURN_AUTHOR"); self.assertEqual(m.v03_original(dict(C, assessor_actor_id="ACTOR-P")), "ASSESSOR_IS_CANDIDATE_AUTHOR"); self.assertEqual(m.v03_original(dict(C, assessor_actor_id="ACTOR-O")), "PASS")
    def test_unapproved_overlap_and_self_award_refuse_even_with_every_other_field_valid(self):
        m = load(); C = m.pf01(self.RULE); self.assertEqual(m.v03_r06b(m.without(C, "overlap_exception"), self.RULE, "ATT-R06B-1", m.STEP2_BIND), "OVERLAP_NOT_APPROVED"); self.assertEqual(m.v03_r06b(dict(C, assessor_actor_id="ACTOR-P"), self.RULE, "ATT-R06B-1"), "ASSESSOR_IS_CANDIDATE_AUTHOR")
    def test_malformed_input_fails_closed_never_raises(self):
        m = load()
        for bad in ({}, {"actors": 5}, {"actors": [], "assessor_actor_id": 1}, dict(m.pf01(self.RULE), overlap_exception="yes"), dict(m.pf01(self.RULE), overlap_exception={}), dict(m.pf01(self.RULE), actors=[None])):
            self.assertNotEqual(m.v03_r06b(bad, self.RULE, "ATT-R06B-1"), "PASS", bad)
    def test_each_deliberate_mutant_of_the_model_is_caught_by_the_case_table(self):
        src = TOOL.read_text()
        muts = {"candidate-author exclusion removed": ('    if a == cand: return "ASSESSOR_IS_CANDIDATE_AUTHOR"\n', ""), "rule-hash binding removed": ('    if exc["bound_rule_sha256"] != rule_sha256: return "EXCEPTION_NOT_BOUND_TO_THIS_RULE"\n', ""),
                "attempt/scope binding removed": ('    if exc["attempt_id"] != attempt_id or exc["scope"] != SCOPE: return "EXCEPTION_NOT_BOUND_TO_THIS_ATTEMPT_OR_SCOPE"\n', ""),
                "owner-signature claim ignored": ('    if exc["owner_signature_claimed"] is not False: return "OWNER_SIGNATURE_CLAIMED"\n', ""), "unapproved overlap passes": ('    if exc is None: return "OVERLAP_NOT_APPROVED"\n', ""),
                "third-party claim in record ignored": ('    if exc["third_party_approval_claimed"] is not False: return "THIRD_PARTY_APPROVAL_CLAIMED"\n', ""),
                "role evidence not required": ('    if not all(_ref(exc[k]) for k in ("record_ref", "owner_direction_ref", "role_evidence_ref", "attempt_id")): return "EXCEPTION_ROLE_EVIDENCE_MISSING"\n', ""),
                "references may be whitespace": ('return type(x) is str and x == x.strip() and any(c.isalnum() for c in x) and x.upper() not in PLACEHOLDERS', 'return type(x) is str and x != ""'),
                "owner may issue": ('    if role_of[a] != "MANAGER_REVIEWER": return "ISSUER_NOT_DECLARED_MANAGER"\n', ""),
                "instance binding dropped": ('        if any(x.get("principal_label") != bind[x["role"]] for x in fx["actors"]): return "INSTANCE_ROLE_BINDING_MISMATCH"\n', ""),
                "bound reviewer not required": ('        if role_of[ra] != "MANAGER_REVIEWER": return "RELIED_REVIEW_AUTHOR_NOT_BOUND_REVIEWER"\n', ""),
                "body third-party claim list ignored": ('        if u.startswith("THIRD_PARTY"): return "THIRD_PARTY_INDEPENDENCE_CLAIMED"\n', ""),
                "body third-party approval flag ignored": ('        if k in fx and fx[k] is not False: return code\n', "        pass\n"),
                "unknown claim accepted": ('        if u != "NARROW_REVIEWER_OVERLAP_DECLARED": return "CLAIM_NOT_RECOGNISED"\n', ""),
                "exception without overlap accepted": ('"PASS" if exc is None else "EXCEPTION_WITHOUT_OVERLAP"', '"PASS"'),
                "owner final approval not required": ('    if exc["owner_final_approval_retained"] is not True: return "OWNER_FINAL_APPROVAL_NOT_RETAINED"\n', "")}
        for name, (old, new) in muts.items():
            self.assertEqual(src.count(old), 1, name); m, rows = self.table(load(src.replace(old, new))); self.assertTrue([r for r in rows if r[1] != r[2]], "mutant survived: " + name)

class SetCompleteness(Base):
    """verify and cases (and so reproduce) must refuse an incomplete, inconsistent or altered six-file set."""
    def setUp(self): super().setUp(); self.assertEqual(self.go("build")[0], 0); self.keys = list(self.mod.OUT)
    def mutate(self, key, fn):
        p = self.out / self.mod.OUT[key]; os.chmod(self.out, 0o700); os.chmod(p, 0o600); good = p.read_bytes(); p.write_bytes(fn(good)); return p, good
    def test_every_missing_member_is_refused_by_verify_and_cases(self):
        for k in self.keys:
            p = self.out / self.mod.OUT[k]; os.chmod(self.out, 0o700); keep = p.read_bytes(); p.unlink()
            for cmd in ("verify", "cases"): self.assertEqual(self.go(cmd), (2, "REFUSED:OUTPUT_MEMBER_MISSING:" + k), (cmd, k))
            p.write_bytes(keep); os.chmod(p, 0o600)
    def test_an_extra_member_or_a_symlinked_member_is_refused(self):
        os.chmod(self.out, 0o700); (self.out / "extra.txt").write_text("x")
        for cmd in ("verify", "cases"): self.assertEqual(self.go(cmd), (2, "REFUSED:OUTPUT_UNEXPECTED_MEMBER"))
        (self.out / "extra.txt").unlink(); p = self.out / self.mod.OUT["change_list"]; keep = p.read_bytes(); p.unlink(); os.symlink(self.d / "elsewhere", p); (self.d / "elsewhere").write_bytes(keep)
        for cmd in ("verify", "cases"): self.assertEqual(self.go(cmd), (2, "REFUSED:OUTPUT_MEMBER_MISSING:change_list"))
    def test_each_altered_member_is_refused_even_when_the_rule_and_body_still_look_right(self):
        for k in ("cases", "readability", "rebinding", "change_list"):
            p, good = self.mutate(k, lambda b: b + b" ")
            for cmd in ("verify", "cases"): rc, err = self.go(cmd); self.assertEqual(rc, 2, (cmd, k)); self.assertTrue(err.startswith("REFUSED:") and ("NOT_REPRODUCIBLE" in err), err)
            p.write_bytes(good)
        self.assertEqual(self.go("verify")[0], 0)
    def test_an_unrelated_rule_identity_is_refused(self):
        p, good = self.mutate("rule", lambda b: b.replace(self.mod.NEW["rule_id"].encode(), b"SOME-OTHER-RULE"))
        for cmd in ("verify", "cases"): self.assertEqual(self.go(cmd), (2, "REFUSED:IDENTITY_NOT_AS_SPECIFIED"))
        p.write_bytes(good); p2, g2 = self.mutate("body", lambda b: b.replace(self.mod.NEW["body_id"].encode(), b"OTHER-BODY"))
        for cmd in ("verify", "cases"): rc, err = self.go(cmd); self.assertEqual(rc, 2)
        p2.write_bytes(g2); self.assertEqual(self.go("cases")[0], 0)
    def test_the_manifest_must_agree_with_the_actual_member_hashes(self):
        import json as j
        p, good = self.mutate("rebinding", lambda b: b.replace(self.mod.H((self.out / self.mod.OUT["cases"]).read_bytes()).encode(), b"0" * 64))
        for cmd in ("verify", "cases"): self.assertEqual(self.go(cmd), (2, "REFUSED:OUTPUT_NOT_REPRODUCIBLE:rebinding"))
        p.write_bytes(good); m = j.loads(good); self.assertEqual(m["new_supporting"]["cases"]["sha256"], self.mod.H((self.out / self.mod.OUT["cases"]).read_bytes()))
    def test_reproduce_on_an_existing_complete_set_refuses_and_leaves_it_untouched(self):
        before = {p.name: p.read_bytes() for p in self.out.iterdir()}; self.assertEqual(self.go("reproduce"), (2, "REFUSED:OUTPUT_NOT_NEW_EMPTY_DIRECTORY"))
        self.assertEqual({p.name: p.read_bytes() for p in self.out.iterdir()}, before)

class AtomicPublication(Base):
    def stages(self): return [p for p in self.d.iterdir() if p.name.startswith(".r06b-stage-")]
    def inject(self, **fns):
        saved = {k: getattr(self.mod.IO, k) for k in fns}
        for k, f in fns.items(): setattr(self.mod.IO, k, f)
        self.addCleanup(lambda: [setattr(self.mod.IO, k, v) for k, v in saved.items()])
    def test_the_published_set_is_complete_read_only_and_leaves_no_staging(self):
        self.assertEqual(self.go("build")[0], 0); self.assertEqual(sorted(p.name for p in self.out.iterdir()), sorted(self.mod.OUT.values())); self.assertEqual(self.stages(), [])
        for p in self.out.iterdir(): self.assertEqual(p.stat().st_mode & 0o777, 0o400, p.name)
        self.assertEqual(self.out.stat().st_mode & 0o777, 0o500)
    def test_a_write_error_on_a_later_file_publishes_nothing_and_a_retry_succeeds_identically(self):
        real = self.mod.IO.write; n = {"c": 0}
        def flaky(fd, data):
            n["c"] += 1
            if n["c"] == 3: raise OSError(28, "No space left on device")
            return real(fd, data)
        self.inject(write=flaky); self.assertEqual(self.go("build"), (2, "REFUSED:OUTPUT_WRITE_FAILED")); self.assertFalse(self.out.exists()); self.assertEqual(self.stages(), [])
        self.inject(write=real); self.assertEqual(self.go("build")[0], 0); ref = {p.name: p.read_bytes() for p in self.out.iterdir()}; self.assertEqual(len(ref), 6)
        self.assertEqual(self.go("verify")[0], 0)
    def test_failure_leaves_a_pre_existing_empty_target_empty_and_a_pre_existing_complete_set_untouched(self):
        self.out.mkdir(); real = self.mod.IO.write
        def boom(fd, data): raise OSError(5, "I/O error")
        self.inject(write=boom); self.assertEqual(self.go("build"), (2, "REFUSED:OUTPUT_WRITE_FAILED")); self.assertEqual(list(self.out.iterdir()), []); self.assertEqual(self.stages(), [])
        self.inject(write=real); self.assertEqual(self.go("build")[0], 0); before = {p.name: p.read_bytes() for p in self.out.iterdir()}
        self.inject(write=boom); self.assertEqual(self.go("build"), (2, "REFUSED:OUTPUT_NOT_NEW_EMPTY_DIRECTORY")); self.assertEqual({p.name: p.read_bytes() for p in self.out.iterdir()}, before)
    def test_short_writes_are_completed_and_a_zero_write_is_a_failure(self):
        real = self.mod.IO.write; self.inject(write=lambda fd, data: real(fd, bytes(data[:7]))); self.assertEqual(self.go("build")[0], 0); self.assertEqual(self.go("verify")[0], 0)
        o2 = self.d / "o2"; self.inject(write=lambda fd, data: 0); self.assertEqual(self.go("build", out=o2), (2, "REFUSED:OUTPUT_WRITE_FAILED")); self.assertFalse(o2.exists())
    def test_fsync_and_rename_failures_publish_nothing(self):
        def bad(*a): raise OSError(5, "I/O error")
        self.inject(fsync=bad); self.assertEqual(self.go("build"), (2, "REFUSED:OUTPUT_WRITE_FAILED")); self.assertFalse(self.out.exists()); self.assertEqual(self.stages(), [])
        real = self.mod.IO.fsync; self.inject(fsync=real, rename=bad); self.assertEqual(self.go("build"), (2, "REFUSED:OUTPUT_WRITE_FAILED")); self.assertFalse(self.out.exists()); self.assertEqual(self.stages(), [])
    def test_an_interrupt_mid_write_is_not_swallowed_and_publishes_nothing(self):
        def intr(fd, data): raise KeyboardInterrupt()
        self.inject(write=intr)
        with self.assertRaises(KeyboardInterrupt): self.mod.cmd_build(str(self.orig), str(self.out), None)
        self.assertFalse(self.out.exists()); self.assertEqual(self.stages(), [])
    def test_concurrent_writers_exactly_one_complete_set_wins_and_the_loser_refuses_cleanly(self):
        import threading, io, contextlib
        real = self.mod.IO.rename; gate = threading.Barrier(2, timeout=10)
        def rendezvous(a, b): gate.wait(); return real(a, b)
        self.inject(rename=rendezvous); res = []
        def w():
            try: self.mod.cmd_build(str(self.orig), str(self.out), None); res.append("OK")
            except self.mod.Refuse as e: res.append(e.code)
        with contextlib.redirect_stdout(io.StringIO()):
            ts = [threading.Thread(target=w) for _ in range(2)]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sorted(res), ["OK", "OUTPUT_NOT_NEW_EMPTY_DIRECTORY"]); self.assertEqual(self.stages(), []); self.assertEqual(self.go("verify")[0], 0)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), sorted(self.mod.OUT.values()))
    def test_a_writer_that_loses_a_race_to_a_pre_existing_directory_does_not_disturb_it(self):
        real = self.mod.IO.rename
        def racer(a, b): os.mkdir(b); open(os.path.join(b, "other"), "w").write("x"); return real(a, b)
        self.inject(rename=racer); self.assertEqual(self.go("build"), (2, "REFUSED:OUTPUT_NOT_NEW_EMPTY_DIRECTORY")); self.assertEqual([p.name for p in self.out.iterdir()], ["other"]); self.assertEqual(self.stages(), [])
    def test_mutant_publication_that_writes_directly_into_the_target_is_caught(self):
        src = TOOL.read_text(); self.assertEqual(src.count("        for name, data in files.items(): _write_file(os.path.join(stage, name), data)\n"), 1)
        direct = src.replace("    stage = tempfile.mkdtemp(prefix=\".r06b-stage-\", dir=parent)\n", "    stage = str(out); os.makedirs(stage, exist_ok=True)\n").replace("        try: IO.rename(stage, out)\n        except OSError as e:", "        try: pass\n        except OSError as e:").replace("def _drop(path):\n    try:", "def _drop(path):\n    return\n    try:")
        self.assertNotEqual(direct, src); m = load(direct); pins, old = synth(self.orig); m.ORIG.update(pins); m.OLD.update(old); real = m.IO.write; n = {"c": 0}
        def flaky(fd, data):
            n["c"] += 1
            if n["c"] == 3: raise OSError(28, "full")
            return real(fd, data)
        m.IO.write = flaky
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): m.main(["build", "--orig", str(self.orig), "--out", str(self.out)])
        self.assertTrue(self.out.exists() and 0 < len(list(self.out.iterdir())) < 6, "the mutant must leave a partial set visible, proving the atomic test can fail")

class RoleModelDirect(unittest.TestCase):
    RULE = "b" * 64
    def setUp(self): self.m = load(); self.C = self.m.pf01(self.RULE); self.B = self.m.STEP2_BIND
    def r(self, fx, bind=True, att="ATT-R06B-1"): return self.m.v03_r06b(fx, self.RULE, att, self.B if bind else None)
    def test_true_positive_binds_claude_codex_sallah_and_every_historical_negative_still_refuses(self):
        self.assertEqual(self.r(self.C), "PASS"); self.assertEqual([self.B[x["role"]] for x in self.C["actors"]], ["CLAUDE", "CODEX", "SALLAH"])
        self.assertEqual(self.m.v03_original(self.C), "ASSESSOR_IS_RETURN_AUTHOR"); self.assertEqual(self.m.v03_original(dict(self.C, assessor_actor_id="ACTOR-O")), "PASS")   # the historic generic control keeps its own scope
    def test_owner_issuer_is_refused_on_r06b_with_or_without_overlap_or_binding(self):
        for bind in (True, False):
            self.assertEqual(self.r(dict(self.m.without(self.C, "overlap_exception"), assessor_actor_id="ACTOR-O"), bind), "ISSUER_NOT_DECLARED_MANAGER")
            self.assertEqual(self.r(dict(self.C, assessor_actor_id="ACTOR-O", relied_return_author_id="ACTOR-O"), bind), "ISSUER_NOT_DECLARED_MANAGER")
    def test_blank_whitespace_padded_and_placeholder_references_are_refused_everywhere(self):
        for bad in ("", "   ", "\t\n", " X-1 ", "TBD", "n/a", "--", None, 7):
            for k in ("owner_direction_ref", "role_evidence_ref", "record_ref"):
                self.assertEqual(self.r(dict(self.C, overlap_exception=self.m.exception_record(self.RULE, **{k: bad}))), "EXCEPTION_ROLE_EVIDENCE_MISSING", (k, bad))
            self.assertEqual(self.r(self.m.relabel(self.C, **{"ACTOR-M": {"provenance_ref": bad}})), "NO_ROLE_PROVENANCE", bad)
    def test_third_party_approval_and_independence_and_owner_signature_claims_are_refused_in_body_and_record(self):
        for fx, exp in ((dict(self.C, independence_claims=["THIRD_PARTY_APPROVAL"]), "THIRD_PARTY_INDEPENDENCE_CLAIMED"), (dict(self.C, independence_claims=[" third_party_independent "]), "THIRD_PARTY_INDEPENDENCE_CLAIMED"),
                        (dict(self.C, third_party_approval_claimed=True), "THIRD_PARTY_APPROVAL_CLAIMED"), (dict(self.C, third_party_independence_claimed="no"), "THIRD_PARTY_INDEPENDENCE_CLAIMED"),
                        (dict(self.C, owner_signature_claimed=True), "OWNER_SIGNATURE_CLAIMED"), (dict(self.C, independence_claims="THIRD_PARTY"), "CLAIMS_MALFORMED"), (dict(self.C, independence_claims=[1]), "CLAIMS_MALFORMED"),
                        (dict(self.C, overlap_exception=self.m.exception_record(self.RULE, third_party_approval_claimed=True)), "THIRD_PARTY_APPROVAL_CLAIMED")):
            self.assertEqual(self.r(fx), exp, fx)
        self.assertEqual(self.r(dict(self.C, independence_claims=["NARROW_REVIEWER_OVERLAP_DECLARED"], third_party_approval_claimed=False)), "PASS")
    def test_instance_binding_requires_exactly_claude_codex_sallah(self):
        for pid, lab in (("ACTOR-P", "CODEX"), ("ACTOR-M", "CLAUDE"), ("ACTOR-O", "CODEX"), ("ACTOR-M", "codex"), ("ACTOR-P", "")): self.assertEqual(self.r(self.m.relabel(self.C, **{pid: {"principal_label": lab}})), "INSTANCE_ROLE_BINDING_MISMATCH", (pid, lab))
        self.assertEqual(self.r(self.m.relabel(self.C, **{"ACTOR-M": {"principal_label": "OTHER"}}), bind=False), "PASS")   # the label binding is instance scope only
    def test_the_historic_original_rule_controls_are_not_changed_by_the_new_checks(self):
        res = self.m.run_cases(self.RULE, self.m.ORIG["rule"][2]); self.assertEqual([r for r in res if not r[3]], []); self.assertEqual([r[0] for r in res if r[0].startswith("ORIG-")], ["ORIG-V03-ON-APPROVED-OVERLAP", "ORIG-V03-SELF-AWARD", "ORIG-V03-OWNER-ASSESSOR-PASSES"])

class OwnerOnlyPermissions(Base):
    """The private packet must never be group/other accessible: staging, publication and cleanup, even under a permissive umask and a shared (0777) parent."""
    def setUp(self):
        super().setUp(); self.old_umask = os.umask(0); self.addCleanup(os.umask, self.old_umask); self.shared = self.d / "shared"; self.shared.mkdir(); os.chmod(self.shared, 0o777); self.target = self.shared / "packet"
    def modes(self, root):
        return {p.name: p.stat().st_mode & 0o777 for p in root.iterdir()}
    def test_published_set_and_directory_are_owner_only_under_a_shared_parent_and_umask_zero(self):
        self.assertEqual(self.go("build", out=self.target)[0], 0)
        self.assertEqual(self.target.stat().st_mode & 0o777, 0o500); self.assertEqual(set(self.modes(self.target).values()), {0o400}); self.assertEqual([p for p in self.shared.iterdir() if p.name != "packet"], [])
        for p in [self.target] + list(self.target.iterdir()): self.assertEqual(p.stat().st_mode & 0o077, 0, p.name)
    def test_staging_directory_and_files_are_owner_only_while_being_written(self):
        seen = []; real = self.mod.IO.write
        def spy(fd, data):
            for p in self.shared.iterdir():
                if p.name.startswith(".r06b-stage-"): seen.append(p.stat().st_mode & 0o777); seen.extend(q.stat().st_mode & 0o777 for q in p.iterdir())
            return real(fd, data)
        self.mod.IO.write = spy; self.addCleanup(setattr, self.mod.IO, "write", real); self.assertEqual(self.go("build", out=self.target)[0], 0)
        self.assertTrue(seen); self.assertEqual([m for m in seen if m & 0o077], [])
    def test_a_newly_created_parent_is_owner_only_and_failed_builds_leave_no_group_readable_residue(self):
        nested = self.shared / "new" / "deeper" / "packet"; self.assertEqual(self.go("build", out=nested)[0], 0); self.assertEqual((self.shared / "new").stat().st_mode & 0o077, 0)
        def boom(fd, data): raise OSError(5, "I/O error")
        real = self.mod.IO.write; self.mod.IO.write = boom; self.addCleanup(setattr, self.mod.IO, "write", real)
        self.assertEqual(self.go("build", out=self.shared / "p2"), (2, "REFUSED:OUTPUT_WRITE_FAILED")); self.assertEqual(sorted(p.name for p in self.shared.iterdir()), ["new"])
    def test_mutant_with_world_readable_modes_is_caught(self):
        src = TOOL.read_text(); self.assertEqual(src.count("0o400"), 1); m = load(src.replace("0o400", "0o444").replace("os.chmod(stage, 0o500)", "os.chmod(stage, 0o555)")); pins, old = synth(self.orig); m.ORIG.update(pins); m.OLD.update(old)
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()): m.main(["build", "--orig", str(self.orig), "--out", str(self.target)])
        self.assertNotEqual(set(self.modes(self.target).values()), {0o400})

class PrincipalIdentity(unittest.TestCase):
    """Principal identity (short distinct ids such as P, M, O) is separate from evidence-reference checking."""
    RULE = "c" * 64
    def setUp(self):
        self.m = load(); C = self.m.pf01(self.RULE); ren = {"ACTOR-P": "P", "ACTOR-M": "M", "ACTOR-O": "O"}
        self.C = dict(C, actors=[dict(a, principal_id=ren[a["principal_id"]]) for a in C["actors"]], candidate_author_id="P", relied_return_author_id="M", assessor_actor_id="M")
    def test_short_distinct_ids_are_valid_in_both_models(self):
        self.assertEqual(self.m.v03_r06b(self.C, self.RULE, "ATT-R06B-1", self.m.STEP2_BIND), "PASS")
        self.assertEqual(self.m.v03_original(self.C), "ASSESSOR_IS_RETURN_AUTHOR"); self.assertEqual(self.m.v03_original(dict(self.C, assessor_actor_id="O")), "PASS"); self.assertEqual(self.m.v03_original(dict(self.C, assessor_actor_id="P")), "ASSESSOR_IS_CANDIDATE_AUTHOR")
    def test_ids_must_still_be_distinct_nonempty_and_in_the_role_set(self):
        for acts in ([dict(a, principal_id="M") for a in self.C["actors"]], [dict(a, principal_id="") if a["role"] == "OWNER" else a for a in self.C["actors"]]):
            for f in (lambda x: self.m.v03_original(x), lambda x: self.m.v03_r06b(x, self.RULE, "ATT-R06B-1")): self.assertEqual(f(dict(self.C, actors=acts)), "ROLES_NOT_DISTINCT_PRINCIPALS")
        self.assertEqual(self.m.v03_r06b(dict(self.C, assessor_actor_id="Z"), self.RULE, "ATT-R06B-1"), "ACTOR_NOT_IN_ROLE_SET")
    def test_evidence_references_stay_strict_for_the_successor_and_wrong_issuers_still_refuse_with_short_ids(self):
        bad = dict(self.C, actors=[dict(a, provenance_ref="  ") if a["role"] == "OWNER" else a for a in self.C["actors"]]); self.assertEqual(self.m.v03_r06b(bad, self.RULE, "ATT-R06B-1"), "NO_ROLE_PROVENANCE")
        self.assertEqual(self.m.v03_r06b(dict(self.C, overlap_exception=self.m.exception_record(self.RULE, role_evidence_ref="   ")), self.RULE, "ATT-R06B-1"), "EXCEPTION_ROLE_EVIDENCE_MISSING")
        self.assertEqual(self.m.v03_r06b(dict(self.m.without(self.C, "overlap_exception"), assessor_actor_id="O"), self.RULE, "ATT-R06B-1"), "ISSUER_NOT_DECLARED_MANAGER")
        self.assertEqual(self.m.v03_r06b(dict(self.C, assessor_actor_id="P"), self.RULE, "ATT-R06B-1"), "ASSESSOR_IS_CANDIDATE_AUTHOR")
    def test_short_valid_evidence_references_are_accepted(self):
        self.assertEqual(self.m.v03_r06b(dict(self.C, overlap_exception=self.m.exception_record(self.RULE, role_evidence_ref="E1", owner_direction_ref="D1", record_ref="R1")), self.RULE, "ATT-R06B-1", self.m.STEP2_BIND), "PASS")
    def test_the_original_model_keeps_its_original_nonempty_provenance_rule(self):
        self.assertEqual(self.m.v03_original(dict(self.C, actors=[dict(a, provenance_ref="TBD") for a in self.C["actors"]])), "ASSESSOR_IS_RETURN_AUTHOR")   # a placeholder the successor refuses stays acceptable to the original model
        self.assertEqual(self.m.v03_r06b(dict(self.C, actors=[dict(a, provenance_ref="TBD") for a in self.C["actors"]]), self.RULE, "ATT-R06B-1"), "NO_ROLE_PROVENANCE")
        self.assertEqual(self.m.v03_original(dict(self.C, actors=[dict(a, provenance_ref="") for a in self.C["actors"]])), "NO_ROLE_PROVENANCE")

class OwnerOnlyCustodyAtReadback(Base):
    """verify / cases / reproduce (the readback used for filing) require owner-only custody; `integrity` is separate byte evidence that never claims custody."""
    def setUp(self): super().setUp(); self.assertEqual(self.go("build")[0], 0)
    def old_modes(self):
        for p in self.out.iterdir(): os.chmod(p, 0o444)
        os.chmod(self.out, 0o555)
    def test_fresh_set_passes_all_readback_commands_and_says_custody_was_checked(self):
        import io, contextlib
        for cmd in ("verify", "cases"): self.assertEqual(self.go(cmd)[0], 0)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): self.mod.main(["verify", "--orig", str(self.orig), "--out", str(self.out)])
        self.assertIn('"owner_only_custody_checked": true', buf.getvalue())
    def test_the_old_0555_0444_output_is_refused_by_verify_cases_and_reproduce_but_its_bytes_remain_checkable(self):
        self.old_modes()
        self.assertEqual(self.go("verify"), (2, "REFUSED:OUTPUT_CUSTODY_NOT_OWNER_ONLY:dir")); self.assertEqual(self.go("cases"), (2, "REFUSED:OUTPUT_CUSTODY_NOT_OWNER_ONLY:dir")); os.chmod(self.out, 0o500); self.assertEqual(self.go("verify"), (2, "REFUSED:OUTPUT_CUSTODY_NOT_OWNER_ONLY:member:rule"))
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf): rc = self.mod.main(["integrity", "--orig", str(self.orig), "--out", str(self.out)])
        self.assertEqual(rc, 0); self.assertIn('"owner_only_custody_checked": false', buf.getvalue()); self.assertIn('"valid_for_filing": false', buf.getvalue())
    def test_directory_alone_and_each_member_alone_with_any_group_or_other_bit_is_refused(self):
        for bits in (0o040, 0o004, 0o050, 0o005, 0o070, 0o007):
            os.chmod(self.out, 0o500 | bits); self.assertEqual(self.go("verify"), (2, "REFUSED:OUTPUT_CUSTODY_NOT_OWNER_ONLY:dir"), oct(bits)); os.chmod(self.out, 0o500)
        for k in self.mod.OUT:
            p = self.out / self.mod.OUT[k]
            for bits in (0o040, 0o004, 0o020, 0o002):
                os.chmod(p, 0o400 | bits); self.assertEqual(self.go("cases"), (2, "REFUSED:OUTPUT_CUSTODY_NOT_OWNER_ONLY:member:" + k), (k, oct(bits))); os.chmod(p, 0o400)
        self.assertEqual(self.go("verify")[0], 0)
    def test_an_unreadable_wrong_owner_is_refused(self):
        real = os.geteuid; self.mod.os.geteuid = lambda: real() + 12345
        try: self.assertEqual(self.go("verify"), (2, "REFUSED:OUTPUT_CUSTODY_NOT_OWNED_BY_CALLER:dir"))
        finally: self.mod.os.geteuid = real
    def test_mutant_without_the_custody_check_is_caught(self):
        src = TOOL.read_text(); o = "    if custody: check_custody(out)\n"; self.assertEqual(src.count(o), 1); m = load(src.replace(o, "")); pins, old = synth(self.orig); m.ORIG.update(pins); m.OLD.update(old); self.old_modes()
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): rc = m.main(["verify", "--orig", str(self.orig), "--out", str(self.out)])
        self.assertEqual(rc, 0, "the mutant accepts the unsafe modes, which proves the custody tests can fail")
if __name__ == "__main__": unittest.main()
