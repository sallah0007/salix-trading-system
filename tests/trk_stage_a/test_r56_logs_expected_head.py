"""R56: the OPTIONAL SUPPLIED expected-history seam (see test_r56_claims_expected_head) on the OTHER four durable ML owning recoveries: DurableDatasetRegistry, DurableGenerationRegistry, DurableGenerationAuthority, DurableDatasetAuthority.
The expected `{n, last}` is held OUTSIDE each log's store; it reuses the EXISTING event-log head fields (no sentinel, registry, codec or authority invented). Without a port the legacy gap stays (whole-log deletion == fresh namespace) and is SHOWN. The anchor's custody is NOT established; no production supplier exists."""
import unittest
from stage_a.ml import durable_ml as DML
from .test_r56_durable_ml import MemL, code, fresh
from .test_r56_consumer_request import H
from .test_r35_dataset_manifest import ds
from .test_r29_generation_lifecycle import man
GR = {"MANIFEST_WRITER": {"w1"}, "FINALIZER": {"f1"}}; LB = "TEST-LABELS-NOT-PRINCIPALS"
L = lambda st, n: DML.EventLog(st, n, H)
def build(datasets=("D1", "D2")):
    st = MemL(); dsr, reg, ld, lg = fresh(st)
    wf = DML.DurableGenerationAuthority(reg, GR, LB, L(st, "ml/wf")); auth = DML.DurableDatasetAuthority(dsr, reg, L(st, "ml/union"))
    for g in ("G1", "G2"): wf.write_manifest("w1", man(g)); wf.finalize("f1", g, 10, "cert")
    for d in datasets: dsr.register("w", ds(d)); auth.declare_union("w", d, ())
    return st
def anchor(st, name): lg = L(st, name); lg.events(); return {"n": lg._n, "last": lg._last}
def recover_all(st):
    """name -> recover(expected_head) for that ONE log (dependencies recovered WITHOUT a port, so only the named log is under test)"""
    d2 = DML.DurableDatasetRegistry.recover(L(st, "ml/ds"), {"w"}, "TEST-GRANT-LABEL"); g2 = DML.DurableGenerationRegistry.recover(L(st, "ml/gen"))
    return {"ml/ds": lambda e: DML.DurableDatasetRegistry.recover(L(st, "ml/ds"), {"w"}, "TEST-GRANT-LABEL", True, expected_head=e),
            "ml/gen": lambda e: DML.DurableGenerationRegistry.recover(L(st, "ml/gen"), True, expected_head=e),
            "ml/wf": lambda e: DML.DurableGenerationAuthority.recover(g2, GR, LB, L(st, "ml/wf"), True, expected_head=e),
            "ml/union": lambda e: DML.DurableDatasetAuthority.recover(d2, g2, L(st, "ml/union"), True, expected_head=e)}
NAMES = ("ml/ds", "ml/gen", "ml/wf", "ml/union")
class LogsExpectedHead(unittest.TestCase):
    def test_whole_log_deletion_is_refused_per_log_with_the_supplied_history_legacy_unchanged_and_exact_restoration(self):
        for name in NAMES:
            st = build(); a = anchor(st, name); self.assertGreater(a["n"], 0, name)
            rec = lambda e, name=name: recover_all(st)[name](e)
            self.assertIsNone(code(rec, lambda: dict(a)), name)                                                                 # positive: exact history
            seen = []; rec(lambda: seen.append(1) or dict(a)); self.assertEqual(seen, [1], name)                                # read ONCE
            saved = {k: v for k, v in st.d.items() if k.startswith(name)}; self.assertTrue(saved, name)
            pre = recover_all(st)                                                                                               # dependencies recovered while intact
            for k in saved: del st.d[k]                                                                                         # the WHOLE log, HEAD included
            self.assertIsNone(code(pre[name], None), name)                                                                      # LEGACY: indistinguishable from a fresh namespace (disclosed gap, unchanged)
            self.assertEqual(code(pre[name], lambda: dict(a)), "DURABLE_ML_LOG_EXPECTED_HISTORY_MISSING", name)                 # supplied history: refused
            self.assertIsNone(code(pre[name], lambda: {"n": 0, "last": None}), name)                                            # genuinely fresh expectation still allowed
            st.d.update(saved); self.assertIsNone(code(rec, lambda: dict(a)), name)                                             # exact restoration
    def test_stale_other_last_foreign_anchor_and_unusable_anchor_never_read_as_absence(self):
        boom = lambda: (_ for _ in ()).throw(RuntimeError())
        for name in NAMES:
            st = build(); a = anchor(st, name); rec = lambda e, name=name: recover_all(st)[name](e)
            self.assertEqual(code(rec, lambda: {"n": a["n"] - 1, "last": "x"}), "DURABLE_ML_LOG_EXPECTED_HEAD_STALE_OR_ADVANCED", name)
            self.assertEqual(code(rec, lambda: {"n": 0, "last": None}), "DURABLE_ML_LOG_EXPECTED_HEAD_STALE_OR_ADVANCED", name)
            self.assertEqual(code(rec, lambda: {"n": a["n"] + 1, "last": "x"}), "DURABLE_ML_LOG_EXPECTED_HISTORY_MISSING", name)
            self.assertEqual(code(rec, lambda: {"n": a["n"], "last": "other"}), "DURABLE_ML_LOG_EXPECTED_HEAD_MISMATCH", name)  # same count, foreign history
            foreign = anchor(st, "ml/ds" if name != "ml/ds" else "ml/gen"); self.assertNotEqual(foreign, a)
            self.assertIsNotNone(code(rec, lambda: dict(foreign)), name)                                                        # another log's anchor is refused
            for bad in (boom, lambda: None, lambda: "x", lambda: {"n": a["n"]}, lambda: dict(a, extra=1), lambda: {"n": True, "last": "x"}, lambda: {"n": -1, "last": None}, lambda: {"n": 0, "last": "x"}, lambda: {"n": a["n"], "last": ""}):
                self.assertEqual(code(rec, bad), "DURABLE_ML_EXPECTED_HEAD_HELD", name)
            self.assertIsNone(code(rec, lambda: dict(a)), name)                                                                 # restoration
    def test_a_coherent_shorter_history_is_accepted_by_legacy_and_refused_by_the_supplied_full_history(self):
        full = build(); short = build(("D1",))
        for name in ("ml/ds", "ml/union"):
            a = anchor(full, name); self.assertLess(anchor(short, name)["n"], a["n"], name); r = recover_all(short)[name]
            self.assertIsNone(code(r, None), name); self.assertEqual(code(r, lambda: dict(a)), "DURABLE_ML_LOG_EXPECTED_HISTORY_MISSING", name)
if __name__ == "__main__": unittest.main()
