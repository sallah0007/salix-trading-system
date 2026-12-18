"""R113 item 3 (SIM synthetic; CODER_AUTHORED_EXECUTION; `qualified` False): daily-package demand and required types are normalised once or refused; claimed use is shown apart from independently verified use. Controls: clean, failing, restored."""
import unittest
from stage_a.candidate_s3a import sim_daily_package as D
from .test_r107_daily_package import six, cutoff_of, FEATS, code
from .test_r110_ledger_schedule import full
from .test_r109_ledger import pk
P = "SIM_DAILY_"
class Types(unittest.TestCase):
    def build(self, **kw):
        s = six(); return D.build(s, FEATS, cutoff_of(s), **kw)
    def test_1_demand_that_is_not_a_list_or_tuple_or_unknown_is_refused_not_dropped_and_not_a_type_error(self):
        for bad in ("H1_LAST", iter(["H1_LAST"]), {"H1_LAST"}, [1], [""], 5):
            self.assertEqual(code(self.build, demand={"FW": bad}), P + "DEMAND_TYPE_UNSUPPORTED_HELD", repr(bad))
        self.assertEqual(code(self.build, demand=[("FW", "x")]), P + "DEMAND_TYPE_UNSUPPORTED_HELD"); self.assertEqual(code(self.build, demand={"XX": ["H1_LAST"]}), P + "DEMAND_TYPE_UNSUPPORTED_HELD")
    def test_8_an_explicit_none_demand_is_refused_not_a_type_error(self):
        self.assertEqual(code(self.build, demand={"FW": None}), P + "DEMAND_TYPE_UNSUPPORTED_HELD")
    def test_2_required_as_an_iterator_set_or_string_is_refused_and_a_list_holds_the_same_as_before(self):
        for bad in (iter(["H1_LAST"]), {"H1_LAST"}, "H1_LAST", [], ["H1_LAST", "H1_LAST"], [3]):
            self.assertEqual(code(self.build, demand={"FW": ["H1_LAST"]}, required={"FW": bad}), P + "REQUIRED_TYPE_UNSUPPORTED_HELD", repr(bad))
    def test_3_the_manager_example_a_required_variable_with_lookback_13_on_12_bars_holds_for_list_and_tuple_alike(self):
        f = FEATS + [D.Feature("M", "1", "MN1", 13, "mean")]
        for need in (["M"], ("M",)):
            s = six(); self.assertEqual(code(D.build, s, f, cutoff_of(s), demand={"FW": ["M"]}, required={"FW": need}), P + "REQUIRED_VARIABLE_NOT_ISSUED_PACKAGE_HELD", need)
        s = six(); self.assertEqual(code(D.build, s, f, cutoff_of(s), demand={"FW": ["M"]}, required={"FW": iter(["M"])}), P + "REQUIRED_TYPE_UNSUPPORTED_HELD", "the iterator no longer yields a package with empty issued")
    def test_4_the_clean_list_and_tuple_forms_build_the_same_package(self):      # restored control
        a = self.build(demand={"FW": ["H1_LAST"], "ML": ("MN1_MEAN12",)}, required={"FW": ["H1_LAST"]}); b = self.build(demand={"FW": ("H1_LAST",), "ML": ["MN1_MEAN12"]}, required={"FW": ("H1_LAST",)})
        self.assertEqual(a["digest"], b["digest"]); self.assertEqual(a["issued"], ("H1_LAST", "MN1_MEAN12"))
class Basis(unittest.TestCase):
    def test_5_a_strict_ledger_without_a_verifier_shows_the_use_as_claimed_only_and_so_does_its_bound_replay(self):
        p = pk(); L, _ = full(p); a = L.account("r"); self.assertEqual(a["used"], ("H1_LAST",)); self.assertEqual(set(a["basis"].values()), {"CLAIMED_ONLY"}); self.assertEqual(set(a["basis"]), set(L.ORDER))
        self.assertEqual(D.ConsumerLedger.replay(p, L.export_bound(), strict=True).account("r")["basis"], a["basis"])
    def test_6_a_verified_ledger_shows_every_receipt_kind_as_verified_by_id_and_the_dispatch_stays_claimed(self):
        p = pk(); L, _ = full(p, lambda rid, kind, ref, want, ids: ref.startswith("RC-")); b = L.account("r")["basis"]
        self.assertEqual(b["dispatched"], "CLAIMED_ONLY"); self.assertEqual({v for k, v in b.items() if k != "dispatched"}, {"V1_VERIFIED_UNBOUND_TO_THE_DELIVERY:V1"})      # R114 (15) dated deliberate change: a V1 verifier sees only (rid, kind, ref, want, ids) and so can no longer be shown as an INDEPENDENTLY verified delivery
        R = D.ConsumerLedger.replay(p, L.export_bound(), strict=True, receipt_verify=lambda rid, kind, ref, want, ids: ref.startswith("RC-"), verifier_id="V1"); self.assertEqual(R.account("r")["basis"], b)
    def test_7_the_claimed_and_the_verified_accounts_differ_even_though_the_used_ids_are_equal(self):
        p = pk(); U, _ = full(p); V, _ = full(p, lambda *a: True); au, av = U.account("r"), V.account("r")
        self.assertEqual(au["used"], av["used"]); self.assertNotEqual(au["basis"], av["basis"])
if __name__ == "__main__": unittest.main()
