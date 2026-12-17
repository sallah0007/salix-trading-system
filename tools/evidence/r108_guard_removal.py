"""R108: guard-removal cases for R108 guards, run with the R107 harness machinery (same classification: ASSERTION_BROKEN / CRASH_NOT_AN_ASSERTION / STILL_PASSES / TARGET_NOT_FOUND / BASELINE_FAILS; disposable copy; restoration verified). Usage: python -B tools/evidence/r108_guard_removal.py [name-substring]. The R107 cases stay in r107_guard_removal.py."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
SF = H.SF; C = H.C
T8 = lambda n: "tests/trk_stage_a/test_r108_%s.py" % n
CASES = [
 ("adopted prefix verified (R107 STILL_PASSES, now discriminated)", SF, "r.adopt_published_prefix(i, prow[i][0]): self._verify_admitted(bar, x, y, av); continue", "r.adopt_published_prefix(i, prow[i][0]): continue", T8("adopted"), 1),
 ("durable profile fence in the plan (no strip / no downgrade)", SF, "if cp != pf: raise Refusal(\"profile\"", "if False: raise Refusal(\"profile\"", T8("profile"), 1),
 ("daily: exact finite typed bars", C + "sim_daily_package.py", "or type(b[1]) not in (int, float) or not math.isfinite(b[1]): _hold", "or False: _hold", T8("daily"), 1),
 ("daily: finite result", C + "sim_daily_package.py", "if type(v) not in (int, float) or not math.isfinite(v): _hold", "if False: _hold", T8("daily"), 1),
 ("daily: consumer evidence order", C + "sim_daily_package.py", "if prev is not None and not set(ids) <= set(self._ev.get((request_id, prev), ())): _hold", "if False: _hold", T8("daily"), 1),
 ("daily: required not issued holds", C + "sim_daily_package.py", 'if any(r["status"] != "ISSUED" for r in out if r["variable_definition_id"] in need): _hold', "if False: _hold", T8("daily"), 1),
 ("strict composition needs a StrictReturn", "stage_a/tracker/strict_return.py", "if type(pipeline) is not StrictReturn: raise", "if False: raise", T8("composition"), 1),
 ("strict composition refuses a supplied outcome", "stage_a/tracker/strict_return.py", 'if kw.get("accept_fn") is not None:', "if False:", T8("composition"), 1),
 ("source receipt resolved by the Core and matched", SF, "if res != (\"RESOLVED\", rr[0]) or domain_hash(\"TRK/RAW\", raw) != rr[1]: raise", "if False: raise", T8("receipts"), 1),
 ("source receipt required for every bar", SF, "if rr is None: raise Refusal(bar, code=\"SIM_FEED_SOURCE_RECEIPT_MISSING_HELD\")", "if False: raise Refusal(bar, code=\"SIM_FEED_SOURCE_RECEIPT_MISSING_HELD\")", T8("receipts"), 1),
 ("profile V2 requires receipts port", SF, '("source_receipts", pf != "SIM_STRICT_CONNECTED_V2" or getattr(self, "_receipts", None) is not None)', '("source_receipts", True)', T8("receipts"), 1),
 ("JOINT removal: adopted verification + profile fence + receipt match", [(SF, "r.adopt_published_prefix(i, prow[i][0]): self._verify_admitted(bar, x, y, av); continue", "r.adopt_published_prefix(i, prow[i][0]): continue", 1), (SF, "if cp != pf: raise Refusal(\"profile\"", "if False: raise Refusal(\"profile\"", 1), (SF, "if res != (\"RESOLVED\", rr[0]) or domain_hash(\"TRK/RAW\", raw) != rr[1]: raise", "if False: raise", 1)], None, None, T8("receipts"), 1),
]
def extra(): return []
H.CASES = CASES + extra()
if __name__ == "__main__": H.main(sys.argv[1] if len(sys.argv) > 1 else None)
