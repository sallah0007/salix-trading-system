"""R100 item 12 (S2; B03 B14 B21 TR-07/11/13/14/15; opt-in SIM causal demonstration; CODER_AUTHORED_EXECUTION; NOT a Tracker readiness claim).
WHAT IS DEMONSTRATED through the REAL chain (admitted raw observations -> real Core/Tracker admission -> derived save -> Gateway resolve_window -> `deliver`/`receive_verified` -> `deliver_ml`/`build_row` -> `MLConsumerPath.consume` -> both verified receipts): perturbing ONE admitted H1 input changes, on exactly the legs it reaches, the saved derived value (993/994/993-style bits), the FW identity finals and the ML commit (`prepared_sha`), and restoring it restores each exactly; a perturbation of the OTHER admitted input leaves the saved value untouched (unaffected sibling) while the FW identity finals and the ML commit move.
WHAT IS NOT CONNECTED (stated, never invented): the stored-value series the composite re-derives is the H4 `close` fixture source (`sim_stored_values.default_source`, supplied and hash-validated); no mapping from the admitted H1 raw observations to that H4 feature-input series, and no H1 = H4 equivalence, is used or authorised in this repository. The legs are therefore PROVEN SEPARATED: the stored-value plan digest and the ML readback digest are constant under every H1 perturbation. The exact missing seam is the governed source mapping from admitted raw observations to the feature input series (blueprint clause not opened in R100: read limit), reported as INSUFFICIENT_EVIDENCE and not stubbed."""
import hashlib, inspect, json, unittest
from stage_a.candidate_s3a import sim_composite as K, sim_ancestry as AN, sim_stored_values as SV
from .r91_world import world
from .test_r92_provider import ledger_for
from .test_r98_ancestry import expected
def blob(v): return v if isinstance(v, bytes) else (v[0] if isinstance(v[0], bytes) else repr(v).encode())
def run(steps):
    f, c = world(True, steps=steps); L, ver = ledger_for(c, available_at=9); g, p = expected(c, "direct"); src = AN.AuthoritativeSource(g, p); k = K.Composite(f, c, L, ver, src.get); k.run(); a = k.seal(); im = f.images()
    d = [json.loads(blob(v)) for v in im["derived"].values()]; sv = SV.digest(SV.derive(im, None)[0])
    ids = tuple(hashlib.sha256(blob(v)).hexdigest()[:8] for x, v in sorted(im["outcomes"].items()) if "/id/" in x)
    pre = json.loads(blob(im["issuer"][next(x for x in im["issuer"] if x.endswith("/prepared"))])); com = json.loads(blob(im["issuer"][next(x for x in im["issuer"] if x.endswith("/commit"))]))
    return {"saved": d[0], "fw_ids": ids, "ml_commit": com["prepared_sha"][:12], "ml_readback": pre["request"]["readback_digest"][:12], "stored": sv[:12], "status": k.read(a)["status"], "effects": (len(im["derived"]), len([x for x in im["issuer"] if x.endswith("/commit")]))}
def steps(p1=110., p2=990.): return (("P1", p1, 3., 8, 20), ("P2", p2, 3., 10, 21))
class Causal(unittest.TestCase):
    def test_1_perturbing_one_admitted_input_changes_exactly_the_legs_it_reaches_and_restoring_restores_each(self):
        a, b, a2 = run(steps()), run(steps(p2=991.)), run(steps())
        for r in (a, b, a2): self.assertEqual((r["status"], r["effects"]), ("COMPLETE_VERIFIED", (1, 1)))
        self.assertEqual(a["saved"]["content"][:5], ["DERIVED", "POLICY-SIM-1", 1, "XAUUSD", "H1"]); self.assertEqual(a["saved"]["content"][8:10], [10, 10], "original and wall time of the save")
        self.assertEqual((a["saved"]["bits"], b["saved"]["bits"]), ("408f080000000000", "408f100000000000"), "990.0+3 and 991.0+3 style derived values, exact bits")
        for leg in ("saved", "fw_ids", "ml_commit"): self.assertNotEqual(a[leg], b[leg], leg); self.assertEqual(a[leg], a2[leg], "restored: " + leg)
    def test_2_the_sibling_input_changes_the_fw_and_ml_legs_but_not_the_saved_value(self):
        a, c = run(steps()), run(steps(p1=111.))
        self.assertEqual(a["saved"]["bits"], c["saved"]["bits"], "the saved derived VALUE does not depend on P1 (its recorded source view does: it names the window it was derived from)"); self.assertNotEqual(a["saved"]["content"][7], c["saved"]["content"][7]); self.assertNotEqual(a["fw_ids"], c["fw_ids"]); self.assertNotEqual(a["ml_commit"], c["ml_commit"])
    def test_3_the_stored_value_leg_and_the_ml_readback_are_proven_separated_from_every_h1_perturbation(self):
        runs = [run(steps()), run(steps(p2=991.)), run(steps(p1=111.)), run(steps(p2=7.))]
        self.assertEqual({r["stored"] for r in runs}, {runs[0]["stored"]}); self.assertEqual({r["ml_readback"] for r in runs}, {runs[0]["ml_readback"]})
    def test_4_no_code_path_maps_h1_observations_into_the_stored_value_series(self):
        import re
        roles = set(re.findall(r'images(?:\.get\(|\[)"(\w+)"', inspect.getsource(SV)))
        self.assertEqual(roles, {"rows", "core"}, "the stored-value derivation reads only the rows and Core roles, never the Feed's outcomes, derived or issuer legs")
        self.assertEqual(SV.default_source()[1], SV.H(SV.default_source()[0]["close"]), "the supplied source is the H4 fixture series and its own hash")
if __name__ == "__main__": unittest.main()
