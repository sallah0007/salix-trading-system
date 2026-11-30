"""R56: Registry p283 (CURRENT) reactivation lineage on the real Core.reactivate callpath. Supplied evidence ONLY (dictionary keys, no wire/hash layout); real build/deploy provenance stays held; a pass here is not admission or a gate clearance."""
import unittest
from .test_r24_core import mk, adm, facts, code
D = ("DEPENDENCY", "SOURCE", "CODE", "ENVIRONMENT", "CONTRACT")
def full(n): return {d: "ref-" + d + "-" + n[:6] for d in D}
class Lineage(unittest.TestCase):
    def _c(self):
        c = mk(); adm(c); k = c.obs_key(facts()); c.declare_dependency("S", k); c.quarantine("S", "R"); c.clear_reason("S", "R", "cert", "maker"); return c, k
    def _rec(self, c): return [r for r in c._j.read_from(0) if "Q_REACTIVATE" in repr(r)][-1]
    def test_complete_lineage_reactivates_and_missing_never_does(self):
        c, k = self._c(); calls = []
        def port(n): calls.append(n); return full(n)
        c.reactivate("S", lineage=port); self.assertIn("SUPPLIED_UNADMITTED", repr(self._rec(c))); self.assertTrue(c.retry_allowed("S")); self.assertEqual(sorted(set(calls)), sorted({"S", k})); self.assertEqual(len(calls), 4)       # subject AND closure node, each read twice
        for drop in D:
            c, k = self._c()
            def bad(n, drop=drop): e = full(n); (e.pop(drop) if n == k else None); return e
            self.assertEqual(code(c.reactivate, "S", bad), "REACTIVATION_LINEAGE_INCOMPLETE"); self.assertFalse(c.retry_allowed("S"))
        c, k = self._c(); self.assertEqual(code(c.reactivate, "S", lambda n: {**full(n), "CODE": ""}), "REACTIVATION_LINEAGE_INCOMPLETE"); self.assertFalse(c.retry_allowed("S"))
    def test_malformed_disagreeing_and_foreign_dimension_refuse(self):
        c, k = self._c(); self.assertEqual(code(c.reactivate, "S", 5), "REACTIVATION_LINEAGE_PORT_INVALID")
        self.assertEqual(code(c.reactivate, "S", lambda n: None), "REACTIVATION_LINEAGE_MALFORMED"); self.assertEqual(code(c.reactivate, "S", lambda n: {**full(n), "EXTRA": "x"}), "REACTIVATION_LINEAGE_MALFORMED")
        import itertools; cnt = itertools.count()
        self.assertEqual(code(c.reactivate, "S", lambda n: {**full(n), "CODE": "v%d" % next(cnt)}), "REACTIVATION_LINEAGE_READBACK_DISAGREES"); self.assertFalse(c.retry_allowed("S"))
    def test_unsupplied_keeps_legacy_sim_path_but_is_recorded_not_supplied_and_non_reconstructable_still_refuses(self):
        c, k = self._c(); c.reactivate("S"); self.assertIn("NOT_SUPPLIED_HELD", repr(self._rec(c))); self.assertTrue(c.retry_allowed("S"))
        c2 = mk(); c2.declare_dependency("S", "missing"); c2.quarantine("S", "R"); c2.clear_reason("S", "R", "cert", "maker"); self.assertEqual(code(c2.reactivate, "S", lambda n: full(n)), "NOT_RECONSTRUCTABLE")      # lineage never substitutes reconstruction
        self.assertEqual(code(mk(False).reactivate, "S", lambda n: full(n)), "RECONSTRUCTION_PROOF_BINDING_UNBOUND_HELD")
    def test_cached_aliased_resolver_dict_cannot_fake_readback_and_evidence_is_retained(self):
        import itertools
        c, k = self._c(); cache = {}; cnt = itertools.count()
        def port(n): e = cache.setdefault(n, full(n)); e["CODE"] = "changed-%d" % next(cnt); return e
        self.assertEqual(code(c.reactivate, "S", port), "REACTIVATION_LINEAGE_READBACK_DISAGREES"); self.assertFalse(c.retry_allowed("S"))
        c, k = self._c(); cache = {n: full(n) for n in ("S", k)}; c.reactivate("S", lambda n: cache[n]); self.assertTrue(c.retry_allowed("S"))      # unchanged cached object: genuine
        import json; b = json.loads(self._rec(c).body_json); self.assertEqual(b["evidence"], {n: full(n) for n in ("S", k)}); self.assertEqual(b["lineage"], "SUPPLIED_UNADMITTED")
        cache["S"]["CODE"] = "later"; self.assertEqual(json.loads(self._rec(c).body_json)["evidence"]["S"]["CODE"], full("S")["CODE"])      # the record is detached from the resolver's object
