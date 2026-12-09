"""Synthetic-fixture tests for tools/r57_v235_crosswalk_check.py. No private source text is used: every fixture string is invented here."""
import copy, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "tools"))
import r57_v235_crosswalk_check as C

def row(i, key="SrcA", line=10, tgt="A22", disp="INCORPORATED-AT", oracle="oracle alpha text", cmp_="comparison about widgets gadgets"):
    lines = ["synthetic widget line %d" % i]
    cur = {"source_key": key, "source_id": "SID-" + key, "line_start": line, "line_end": line, "exact_lines": ["current gadget line"], "range_LF_sha256": C.range_digest(["current gadget line"])}
    return {"id": "NL-%04d" % i, "disposition": disp, "target_requirement_id": "%s.V212-HIST-%s-%04d" % (tgt, key, line), "family": "F", "qualifier_comparison": cmp_, "V230_unit_role": "R",
            "source": {"source_key": key, "source_id": "SID-" + key, "line_start": line, "line_end": line, "exact_lines": lines, "range_LF_sha256": C.range_digest(lines)},
            "current_sources": [cur], "positive_negative_test": {"canonical_text": oracle, "canonical_sha256": C._h(oracle)}}

def doc(*rows): return {"manager_comparisons": list(rows)}

class T(unittest.TestCase):
    def test_clean_fixture_has_no_defects(self):
        r = C.analyse(doc(row(1), row(2, line=11, oracle="oracle beta text")))
        self.assertEqual(r["bad"], {}); self.assertEqual(r["rows"], 2); self.assertEqual(r["distinct_oracles"], 2)
    def test_range_digest_is_lf_terminated_per_line(self):   # pins the stored canonical form: a join without the trailing LF must NOT match
        self.assertNotEqual(C.range_digest(["a", "b"]), C._h("a\nb")); self.assertEqual(C.range_digest(["a", "b"]), C._h("a\nb\n"))
    def test_each_corruption_is_detected_and_only_that_one(self):
        base = row(1)
        for name, mut in (("historical_range_digest", lambda r: r["source"].update(exact_lines=["changed"])),
                          ("current_range_digest", lambda r: r["current_sources"][0].update(exact_lines=["changed"])),
                          ("oracle_digest", lambda r: r["positive_negative_test"].update(canonical_text="changed")),
                          ("target_id_not_source_key_and_line", lambda r: r.update(target_requirement_id="A22.V212-HIST-SrcA-0011")),
                          ("incorporated_without_same_source_current", lambda r: r["current_sources"][0].update(source_id="OTHER"))):
            r = copy.deepcopy(base); mut(r); got = C.analyse(doc(r))["bad"]
            self.assertEqual(list(got), [name], name); self.assertEqual(got[name], ["NL-0001"])
    def test_superseded_row_may_cite_other_source(self):
        r = row(1, disp="SUPERSEDED-BY"); r["current_sources"][0]["source_id"] = "OTHER"
        self.assertEqual(C.analyse(doc(r))["bad"], {})
    def test_mixed_shared_oracle_group_is_listed_but_same_source_group_is_not(self):
        same = C.analyse(doc(row(1), row(2, line=11)))
        self.assertEqual((same["rows_in_shared_oracle_groups"], same["mixed_shared_oracle_group_first_ids"]), (2, []))
        mixed = C.analyse(doc(row(1), row(2, key="SrcB", line=11, tgt="A23")))
        self.assertEqual(mixed["mixed_shared_oracle_group_first_ids"], ["NL-0001"])
        # each axis alone must be enough: different source/same target, and same source/different target
        self.assertEqual(C.analyse(doc(row(1), row(2, key="SrcB", line=11)))["mixed_shared_oracle_group_first_ids"], ["NL-0001"])
        self.assertEqual(C.analyse(doc(row(1), row(2, line=11, tgt="A23")))["mixed_shared_oracle_group_first_ids"], ["NL-0001"])
    def test_low_agreement_flags_unrelated_comparison_only(self):
        ok = row(1, cmp_="synthetic widget behaviour"); bad = row(2, line=11, cmp_="entirely different pelican subject", oracle="oracle beta text")
        self.assertEqual(C.analyse(doc(ok, bad))["low_agreement_comparison_ids"], ["NL-0002"])
    def test_register_units_missing_and_A17_absence(self):
        r = C.analyse(doc(row(1), row(2, line=11)), ["NL-0001", "NL-9999"])
        self.assertEqual((r["register_units_in_crosswalk"], r["register_units_missing"], r["rows_without_register_unit"], r["A17_rows"]), (1, ["NL-9999"], 1, 0))
        self.assertEqual(C.analyse(doc(row(1, tgt="A17")))["A17_rows"], 1)
    def test_output_carries_no_source_comparison_or_oracle_text(self):
        d = doc(row(1, oracle="SECRETORACLETEXT", cmp_="SECRETCOMPARISON"), row(2, line=11, key="SrcB", tgt="A23"))
        d["manager_comparisons"][0]["source"]["exact_lines"] = ["SECRETSOURCE"]; d["manager_comparisons"][0]["source"]["range_LF_sha256"] = C.range_digest(["SECRETSOURCE"])
        with tempfile.TemporaryDirectory() as t:
            p = os.path.join(t, "x.json"); json.dump(d, open(p, "w")); out = io.StringIO(); self.assertEqual(C.main([p], out), 0)
        for s in ("SECRETORACLETEXT", "SECRETCOMPARISON", "SECRETSOURCE", "synthetic widget line"): self.assertNotIn(s, out.getvalue())
    def test_bad_arguments_refused(self):
        self.assertEqual(C.main([], io.StringIO()), 2)

if __name__ == "__main__": unittest.main()
