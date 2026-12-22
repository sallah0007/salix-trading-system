"""R125 S2 (6) (SIM; CODER_AUTHORED_EXECUTION; `qualified` False). TB74: (a) `build_by_side` with ML required=None escaped as a TypeError (the other side was not built either) -> now a typed per-side hold with both sides present; (b) a package built WITHOUT the effective manifest (nine of ten silently admitted) could be frozen by the strict recipient -> now `freeze` holds `PACKAGE_NOT_BUILT_FROM_THE_EFFECTIVE_MANIFEST_HELD`; (c) D1, W1 and MN1 are shown as the ACTUAL values the package returns for them (independent expected values from the stream definitions: 111.0, 111.0, 112.0), M15 / H1 / H4 stay the default intervals and no M20 exists. Wiring D1/W1 through storage, recipient and report needs an approved variable-to-wire mapping that only H1_LAST and MN1_LAST have: NOT BUILT for D1/W1 (owner: Manager, next dependency: the approved wire for those variables)."""
import unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_daily_package as D, sim_consumer_evidence as CE
from . import test_r107_daily_package as TP
from .test_r124_obligations import man, feats, streams, IDS9, IDS10, P
def code(f, *a, **k):
    try: f(*a, **k); return None
    except Refusal as e: return e.code
class ByName(unittest.TestCase):
    def test_1_a_none_or_non_list_obligation_is_a_typed_hold_for_that_side_only(self):
        s = streams(12); c = TP.cutoff_of(s)
        for bad in (None, "V1", 5, {"V1"}):
            m = man(); m["ML"]["required"] = bad
            try: got = D.build_by_side(s, feats(), c, manifest=m)
            except Exception as e: self.fail("an untyped %s escaped for %r" % (type(e).__name__, bad))
            self.assertEqual(sorted(got), ["FW", "ML"], bad); self.assertEqual(got["ML"]["held"], P + "MANIFEST_MALFORMED_HELD", bad); self.assertIsNone(got["FW"]["held"], "the other side is built from its own manifest"); self.assertIsNotNone(got["FW"]["package"])
        m = man(); m["FW"]["optional"] = None
        try: got = D.build_by_side(s, feats(), c, manifest=m)
        except Exception as e: self.fail("an untyped %s escaped" % type(e).__name__)
        self.assertEqual((got["FW"]["held"], got["ML"]["held"] is None), (P + "MANIFEST_MALFORMED_HELD", True))
    def test_2_shared_and_per_side_dependencies_keep_each_missing_reason(self):
        s = streams(11); c = TP.cutoff_of(s); got = D.build_by_side(s, feats(), c, manifest=man())      # MN1 has eleven closes: only ML needs the tenth
        self.assertIsNone(got["FW"]["held"]); self.assertEqual(got["ML"]["held"], P + "REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD")
        got = D.build_by_side({k: v for k, v in TP.six().items() if k != "H1"}, feats()[:9], c, manifest=man(ml=IDS9)); self.assertEqual((got["FW"]["held"], got["ML"]["held"]), (P + "STREAM_MISSING_PACKAGE_HELD",) * 2)
class Strict(unittest.TestCase):
    def freeze(self, pkg, side="ML", ids=("H1_LAST",)):
        import tempfile
        d = tempfile.mkdtemp(); rec = CE.RecipientEvidence(d + "/r.db", "R1", wires=lambda v: {k: "x" for k in CE.ENTRY_IDENTITY_KEYS})
        try: rec.freeze("RQ-1", side, ids, "v1", "S", "D1", pkg, {i: "p" for i in ids}, entry_identity={k: "x" for k in CE.ENTRY_IDENTITY_KEYS}); return None
        except Refusal as e: return e.code
        except Exception as e: return "CRASH:" + type(e).__name__      # a guard removed must show as an assertion failure, not as a crash of the helper
    def test_3_a_package_without_the_effective_manifest_is_not_served_by_the_strict_recipient(self):
        s = TP.six(); c = TP.cutoff_of(s); fs = [D.Feature("H1_LAST", "1", "H1", 1, "last")]
        legacy = D.build(s, fs, c, demand={"ML": ["H1_LAST"]})
        self.assertIn("PACKAGE_NOT_BUILT_FROM_THE_EFFECTIVE_MANIFEST_HELD", str(self.freeze(legacy)))
        good = D.build(s, fs, c, manifest={"ML": {"required": ["H1_LAST"], "optional": []}}); self.assertNotIn("PACKAGE_NOT_BUILT", str(self.freeze(good)))
        self.assertIn("REQUESTED_ID_OUTSIDE_THE_EFFECTIVE_MANIFEST", str(self.freeze(good, ids=("H4_LAST",))), "an id the manifest does not name is not served")
class Intervals(unittest.TestCase):
    def test_4_d1_w1_mn1_are_returned_as_the_actual_values_and_the_default_intervals_stay(self):
        s = TP.six(); s["MN1"] = TP.stream("MN1", count=12); c = TP.cutoff_of(s)
        fs = [D.Feature("D1_LAST", "1", "D1", 1, "last"), D.Feature("W1_LAST", "1", "W1", 1, "last"), D.Feature("MN1_LAST", "1", "MN1", 1, "last")]
        p = D.build(s, fs, c, manifest={"ML": {"required": ["D1_LAST", "W1_LAST", "MN1_LAST"], "optional": []}}); v = {r["variable_definition_id"]: r["value"] for r in p["features"]}
        self.assertEqual(v, {"D1_LAST": 111.0, "W1_LAST": 111.0, "MN1_LAST": 112.0}); self.assertEqual(p["qualified"], False)
        self.assertTrue({"M15", "H1", "H4"} <= set(D.INTERVALS)); self.assertNotIn("M20", D.INTERVALS)
if __name__ == "__main__": unittest.main()
