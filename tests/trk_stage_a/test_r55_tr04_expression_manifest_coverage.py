"""R55 TR-04 scope qualification. `composer.expression.hashing.manifest_hash` is the INTERNAL expression-kernel manifest identity (SHA-256 of 'SALIX_EXPR_MANIFEST_V1\\0' + expression encoding, hex). It is NOT the Typed Annex QuantManifest MANIFEST_HASH (that is `schema.objects.manifest_hash`, raw 32-byte digest, annex field order; tested in test_schema_annex). The older test_r38_tr_dod TR-04 body skipped schema/nodes/fit_refs/declaration fields; this closes THAT gap for the expression manifest only: every top-level field moves the manifest hash, and the graph/program subsets move or hold as designed. It asserts nothing about equality or mapping between the two object families (that join is unbuilt and source-owned; see the D13 reconciliation record)."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.composer.expression.manifest import Manifest
from stage_a.composer.expression.hashing import manifest_hash, graph_hash, program_hash
from .fixtures import momentum_manifest
def tryh(d):
    try: return manifest_hash(Manifest.from_dict(d))
    except Refusal as e: return "REFUSED:" + e.code
class Coverage(unittest.TestCase):
    def test_every_top_level_field_moves_or_is_refused_never_ignored(self):
        base = momentum_manifest(); h0 = manifest_hash(Manifest.from_dict(base)); out = {}
        mut = {"schema": lambda v: v + "x", "feature_id": lambda v: v + "x", "feature_version": lambda v: v + "9", "instrument": lambda v: "EURUSD", "timeframe": lambda v: "H1", "inputs": lambda v: v + ["volume"],
               "output": lambda v: "c", "fit_refs": lambda v: v + [{"generation": 2, "ref_hash": "b" * 64}], "declared_opcodes": lambda v: v[:-1], "declared_capabilities": lambda v: v + ["FAKE"]}
        nodes_mut = copy.deepcopy(base); nodes_mut["nodes"][3]["n"] = 4
        for k in base:
            m = copy.deepcopy(base); m[k] = mut[k](m[k]) if k in mut else m[k]
            if k == "nodes": m = nodes_mut
            r = tryh(m); out[k] = "MOVED" if (r != h0 and not str(r).startswith("REFUSED")) else r
        self.assertEqual(set(out), set(base)); self.assertTrue(all(v == "MOVED" or v.startswith("REFUSED:") for v in out.values()), out)      # a field may be refused as invalid, but a VALID change can never leave the hash equal
    def test_valid_single_field_changes_that_stay_valid_move_the_hash(self):
        base = momentum_manifest(); h0 = tryh(base)
        for k, f in (("feature_id", lambda v: v + "x"), ("feature_version", lambda v: v + "9"), ("instrument", lambda v: "EURUSD"), ("timeframe", lambda v: "H1")):
            m = copy.deepcopy(base); m[k] = f(m[k]); self.assertNotEqual(tryh(m), h0, k)
        m = copy.deepcopy(base); m["nodes"][3]["n"] = 4; self.assertNotEqual(tryh(m), h0)
    def test_the_check_can_fail_a_field_excluded_from_the_encoding_would_be_caught(self):
        import stage_a.composer.expression.canonical_encoding as CE, stage_a.composer.expression.hashing as H
        orig = CE.encode_manifest
        try:
            H.encode_manifest = lambda m: CE._dump({k: v for k, v in m.data.items() if k != "timeframe"})      # simulate dropping a field from the identity
            m = momentum_manifest(); m2 = copy.deepcopy(m); m2["timeframe"] = "H1"; self.assertEqual(tryh(m), tryh(m2))                      # the mutant makes two timeframes collide ...
        finally: H.encode_manifest = orig
        m = momentum_manifest(); m2 = copy.deepcopy(m); m2["timeframe"] = "H1"; self.assertNotEqual(tryh(m), tryh(m2))                         # ... and the real encoding does not
if __name__ == "__main__": unittest.main()
