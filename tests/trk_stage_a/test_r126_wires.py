"""R126 decision 8 (SIM only; CODER_AUTHORED_EXECUTION; `qualified` False; NO production wire is appointed): separate, VERSIONED SIM test mappings D1_LAST / W1_LAST / MN1_LAST -> owning-result identity with independent expected values, an equal-price substitution control (D1 and W1 both return 111.0, MN1 112.0) and wrong-wire / wrong-version / unmapped-variable controls at the strict recipient's freeze. Default intervals stay M15/H1/H4 (no M20); the direct six including D1/W1/MN1 is the opt-in profile; wiring D1/W1 through route, storage, recipient and report end to end is NOT BUILT (owner Coder, next dependency: a SIM world that produces D1/W1 owning results)."""
import os, tempfile, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_consumer_evidence as CE, sim_daily_package as D
from . import test_r107_daily_package as TP
def ident(tag, ver): return {"feature_id": tag * 16, "feature_version": ver, "instrument_id": "00" * 16, "timeframe_id": tag * 16}
def registry(ver): return {"D1_LAST": ident("d1", ver), "W1_LAST": ident("w1", ver), "MN1_LAST": ident("a1", ver)}      # SIM test mapping, version = `ver`; independent of any result object
def pkg():
    s = TP.six(); s["MN1"] = TP.stream("MN1", count=12); fs = [D.Feature("D1_LAST", "1", "D1", 1, "last"), D.Feature("W1_LAST", "1", "W1", 1, "last"), D.Feature("MN1_LAST", "1", "MN1", 1, "last")]
    return D.build(s, fs, TP.cutoff_of(s), manifest={"ML": {"required": ["D1_LAST", "W1_LAST", "MN1_LAST"], "optional": []}})
def freeze(var, entry, ver="v1", regs=None):
    reg = (registry if regs is None else regs)(ver)
    rec = CE.RecipientEvidence(os.path.join(tempfile.mkdtemp(), "r.db"), "R-W", wires=lambda v: reg.get(v))
    try: rec.freeze("RQ", "ML", (var,), "v1", "S", "D", pkg(), {var: "p"}, entry_identity=entry); return None
    except Refusal as e: return e.code
class Wires(unittest.TestCase):
    def test_1_each_variable_freezes_only_with_its_own_mapped_identity(self):
        for var in ("D1_LAST", "W1_LAST", "MN1_LAST"): self.assertIsNone(freeze(var, registry("v1")[var]), var)
    def test_2_an_equal_price_substitution_or_wrong_wire_is_held_in_every_direction(self):
        p = pkg(); v = {r["variable_definition_id"]: r["value"] for r in p["features"]}; self.assertEqual((v["D1_LAST"], v["W1_LAST"], v["MN1_LAST"]), (111.0, 111.0, 112.0), "D1 and W1 carry the SAME price: the substitution is invisible to the value")
        for var in registry("v1"):
            for other in registry("v1"):
                if other != var: self.assertIn("ENTRY_IDENTITY_NOT_THE_APPROVED_WIRE_HELD", str(freeze(var, registry("v1")[other])), (var, other))
    def test_3_a_changed_version_or_an_unmapped_variable_is_held(self):
        self.assertIn("ENTRY_IDENTITY_NOT_THE_APPROVED_WIRE_HELD", str(freeze("D1_LAST", registry("v1")["D1_LAST"], ver="v2")), "a v1 identity under the v2 mapping")
        self.assertIsNone(freeze("D1_LAST", registry("v2")["D1_LAST"], ver="v2"), "the v2 identity under the v2 mapping")
        self.assertIn("ENTRY_IDENTITY_NOT_THE_APPROVED_WIRE_HELD", str(freeze("D1_LAST", registry("v1")["D1_LAST"], regs=lambda ver: {})), "no mapping for the variable")
    def test_4_defaults_and_the_opt_in_six(self):
        self.assertEqual(D.PROFILES["DEFAULT_THREE_V1"], ("M15", "H1", "H4")); self.assertTrue({"D1", "W1", "MN1"} <= set(D.PROFILES["OPT_IN_SIX_V1"])); self.assertTrue(all("M20" not in v for v in D.PROFILES.values()))
if __name__ == "__main__": unittest.main()
