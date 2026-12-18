"""R109: guard-removal cases for R109 guards, run with the R107 harness machinery (same classification; disposable copy; restoration verified). Usage: python -B tools/evidence/r109_guard_removal.py [name-substring]."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
SF = H.SF; C = H.C
T9 = lambda n: "tests/trk_stage_a/test_r109_%s.py" % n
USE = ('self._recheck_receipts(len(self.steps), "USE"); o = r.use(d', "o = r.use(d")
DER = ('self._recheck_receipts(i + 1, "DERIVE"); d = r.derive(fence); self._selected(d, bar, av); st("derived%d" % i)', 'd = r.derive(fence); self._selected(d, bar, av); st("derived%d" % i)')
CASES = [
 ("late ambiguity: receipt re-resolved before use", SF, USE[0], USE[1], T9("late"), 1),
 ("late ambiguity: receipt re-resolved before derive", SF, DER[0], DER[1], T9("late"), 1),
 ("shared failed-subject gate before use (feed)", SF, 'if self.failed_source is not None: self._failed_gate(("FW", "ML"))', "if False: self._failed_gate((\"FW\", \"ML\"))", T9("failed"), 1),
 ("shared failed-subject gate before publication (feed)", SF, 'self._failed_gate(("FW", "ML")) if self.failed_source is not None else None;', "None;", T9("failed"), 1),
 ("ledger: write-once evidence", C + "sim_daily_package.py", '_hold("CONSUMER_EVIDENCE_CONFLICT_HELD", request_id + ":" + kind)', "pass", T9("ledger"), 1),
 ("ledger: extra variable needs its own authority", C + "sim_daily_package.py", "if set(extra) - set(ae): _hold(", "if False: _hold(", T9("ledger"), 1),
 ("ledger: owned frozen snapshot", C + "sim_daily_package.py", "self.pkg = copy.deepcopy(pkg);", "self.pkg = pkg;", T9("ledger"), 1),
 ("recovery: full outcome identity bound", "stage_a/gateway/response_issue.py", 'if self._h({"k": repr(k), "o": repr(o)}) not in [x[1] for x in ob if x[0] == repr(k)]:', "if False:", T9("recovery"), 1),
 ("recall: new change needs a reason", C + "sim_native_schedule.py", "if not reason_ok and not legacy: _hold(", "if False: _hold(", T9("schedule"), 1),
 ("snapshot: strict available < cutoff", C + "sim_native_schedule.py", "or not a < cutoff: _hold(\"DUE_STREAM_NOT_AVAILABLE_BEFORE_THE_CUTOFF_HELD\"", ": _hold(\"DUE_STREAM_NOT_AVAILABLE_BEFORE_THE_CUTOFF_HELD\"", T9("schedule"), 1),
 ("JOINT removal: receipt recheck at use + derive + failed gate at use", [(SF, USE[0], USE[1], 1), (SF, DER[0], DER[1], 1), (SF, 'if self.failed_source is not None: self._failed_gate(("FW", "ML"))', "if False: self._failed_gate((\"FW\", \"ML\"))", 1)], None, None, T9("late"), 1),
]
H.CASES = CASES
if __name__ == "__main__": H.main(sys.argv[1] if len(sys.argv) > 1 else None)
