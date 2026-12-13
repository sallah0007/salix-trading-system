"""R57 engineering item 4: exact token/hex profiles (no trimming) and independent validation of STORED structure before any traversal. Candidate/SIM only; no new grammar or policy."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.identifiers import check_token
from stage_a.composer.expression.manifest import Manifest
from stage_a.tracker.verification import independent_hashing as ih
from stage_a.tracker.verification.independent_encoding import enc_bytes
from stage_a.tracker.verification.independent_traversal import reference_evaluate, bits
from stage_a.tracker.verification.stateful_verifier import verify_materialization, probe_for

H64 = "a" * 64
def minimal():
    return {"schema": "SALIX_EXPR_MANIFEST_V1", "feature_id": "X1", "feature_version": "1", "instrument": "XAUUSD", "timeframe": "H4", "inputs": ["x"],
            "nodes": [{"id": "a", "op": "input", "name": "x"}, {"id": "b", "op": "const", "value": "3ff0000000000000"}, {"id": "c", "op": "add", "args": ["a", "b"]}], "output": "c",
            "fit_refs": [{"generation": 1, "ref_hash": H64}], "declared_opcodes": ["add", "const", "input"], "declared_capabilities": ["ARITH_BINARY64", "CONST_BINARY64", "INPUT_SERIES"]}
def code(f, *a):
    try: f(*a)
    except Refusal as e: return e.code
def store_and_verify(p):
    """Rehashes SYNTHETIC canonical bytes of `p` with matching declarations and verifies them with the independent verifier alone (no producer validation in between)."""
    raw = enc_bytes(p); mh = ih.manifest_digest(raw)
    try: ref = [bits(x) for x in reference_evaluate(p, probe_for(raw))]
    except Exception: ref = []
    def dg(f):
        try: return f(p, enc_bytes)
        except Exception: return "0" * 64                           # a digest the producer-side walk cannot even compute: the record still carries a well-formed hash, so ONLY the stored-structure check can stop it
    rec = {"feature_key": "XAUUSD/H4/X1/1", "feature_version": "1", "instrument": "XAUUSD", "timeframe": "H4", "object_key": "artifact/" + mh, "manifest_hash": mh,
           "graph_hash": dg(ih.graph_digest), "program_hash": dg(ih.program_digest), "byte_length": len(raw), "probe_batch": ref, "probe_incremental": ref}
    rec["materialization_hash"] = ih.materialization_digest(rec, enc_bytes)
    return verify_materialization(store_get=lambda k: raw if k == rec["object_key"] else None, record=rec, declared={"manifest_hash": mh, "graph_hash": rec["graph_hash"], "program_hash": rec["program_hash"]}, expect_scope_key="XAUUSD/H4/X1/1")

class Profiles(unittest.TestCase):
    def test_valid_control_passes_in_both_the_producer_schema_and_the_independent_verifier(self):
        Manifest.from_dict(minimal()); self.assertEqual(store_and_verify(minimal()).status, "PASS")
    def test_a_final_lf_is_refused_by_the_producer_schema_on_the_const_the_fit_hash_and_a_node_id_with_its_arg(self):
        cases = {}
        m = minimal(); m["nodes"][1]["value"] += "\n"; cases["const"] = (m, "CONST_NOT_BINARY64_HEX")
        m = minimal(); m["fit_refs"][0]["ref_hash"] += "\n"; cases["fit"] = (m, "FIT_REF_HASH")
        m = minimal(); m["nodes"][0]["id"] = "a\n"; m["nodes"][2]["args"][0] = "a\n"; cases["id+arg"] = (m, "BAD_IDENTIFIER_TOKEN")
        for name, (m, c) in cases.items():
            with self.subTest(name): self.assertEqual(code(Manifest.from_dict, m), c)
        self.assertEqual(code(check_token, "X1\n", "t"), "BAD_IDENTIFIER_TOKEN"); self.assertEqual(check_token("X1", "t"), "X1")
        for bad in ("", " X1", "X1 ", "_X1", "x" * 65): self.assertEqual(code(check_token, bad, "t"), "BAD_IDENTIFIER_TOKEN", repr(bad))
        self.assertEqual(check_token("x" * 64, "t"), "x" * 64)                                                                  # boundary of the existing profile is unchanged
    def test_the_independent_verifier_also_refuses_the_same_lf_variants_without_trimming(self):
        for name, mut in (("const", lambda m: m["nodes"][1].update(value="3ff0000000000000\n")), ("fit", lambda m: m["fit_refs"][0].update(ref_hash=H64 + "\n")),
                          ("id+arg", lambda m: (m["nodes"][0].update(id="a\n"), m["nodes"][2].update(args=["a\n", "b"])))):
            m = minimal(); mut(m); r = store_and_verify(m)
            with self.subTest(name): self.assertEqual(r.status, "FAIL"); self.assertIn("stored_structure_valid", [n for n, ok in r.checks if not ok])

class StoredStructure(unittest.TestCase):
    def test_each_stored_malformation_that_the_producer_refuses_is_a_typed_fail_before_traversal(self):
        def sch(m): m["schema"] = "UNKNOWN"
        def extra(m): m["nodes"][2]["extra"] = 1
        def boolgen(m): m["fit_refs"][0]["generation"] = True
        def badhash(m): m["fit_refs"][0]["ref_hash"] = "bad"
        def noval(m): del m["nodes"][1]["value"]
        def nullval(m): m["nodes"][1]["value"] = None
        def noargs(m): del m["nodes"][2]["args"]
        def notdict(m): m["nodes"][2] = 5
        def dupgen(m): m["fit_refs"].append(dict(m["fit_refs"][0]))
        def badtype(m): m["nodes"][2]["op"] = "lt"; m["declared_opcodes"] = ["const", "input", "lt"]; m["declared_capabilities"] = ["COMPARE_BINARY64", "CONST_BINARY64", "INPUT_SERIES"]
        for f in (sch, extra, boolgen, badhash, noval, nullval, noargs, notdict, dupgen, badtype):
            m = minimal(); f(m)
            with self.subTest(f.__name__):
                self.assertIsNotNone(code(Manifest.from_dict, copy.deepcopy(m)), "the producer refuses it")
                r = store_and_verify(m); self.assertEqual(r.status, "FAIL"); self.assertTrue({"stored_structure_valid", "stored_types_sound"} & {n for n, ok in r.checks if not ok})
    def test_valid_hashes_and_results_are_unchanged_by_the_new_checks(self):
        r = store_and_verify(minimal()); self.assertEqual(r.status, "PASS"); self.assertTrue(all(ok for _, ok in r.checks))
        from stage_a.tracker.verification.verification_result import PASS_PROFILE
        self.assertEqual({n for n, _ in r.checks}, set(PASS_PROFILE))                                                              # the PASS check profile is exactly the existing one
if __name__ == "__main__": unittest.main()
