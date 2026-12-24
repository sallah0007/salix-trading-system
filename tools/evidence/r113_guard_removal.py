"""R113: guard-removal cases for the R113 guards (V6 settlement-port requirement, owned and registry-bound declaration, daily-package type contract / coverage window / identity / definitions / basis, recall authority and scope, evidence order, close-id whitespace), run with the R107 harness machinery (same classification; disposable copy; restoration verified). Replacement text may use `if False` / `or True` HERE (this harness is not a test file)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
C = H.C; SF = H.SF; SP = C + "sim_settled_parent.py"; SPR = C + "sim_strict_profile.py"; SN = C + "sim_native_schedule.py"; SD = C + "sim_daily_package.py"
T = lambda n: "tests/trk_stage_a/test_r113_%s.py" % n
CASES = [
 ("V6 needs the settlement port (no raw Boolean gate)", SPR, 'if principals is not None and settled_parent is None: raise Refusal(', 'if False: raise Refusal(', T("v6"), 1),
 ("declaration is owned (edit after start held)", SP, 'if repr(self.sides) != self._seal: raise Refusal(', 'if False: raise Refusal(', T("v6"), 1),
 ("registry membership", SP, 'if {k for k, v in par.items() if v == sd["parent"]} != set(sd["subs"]): raise Refusal(', 'if False: raise Refusal(', T("v6"), 1),
 ("registry manifest context", SP, 'if m.consumer != side or any(c.get(f) != getattr(m, f) for f in ("build", "run", "attempt", "policy")): raise Refusal(', 'if False: raise Refusal(', T("v6"), 1),
 ("feed holds a removed settlement port", SF, 'getattr(getattr(self.w, "settlement", None), "gate", None) != self._gate_port or self._gate_port is None', 'False', T("v6"), 1),
 ("daily: required type contract", SD, '_hold("REQUIRED_TYPE_UNSUPPORTED_HELD")', 'pass', T("ledger"), 1),
 ("daily: demand type contract", SD, '_hold("DEMAND_TYPE_UNSUPPORTED_HELD", side)', 'pass', T("ledger"), 1),
 ("daily: claimed vs verified basis", SD, 'in self._ver else "CLAIMED_ONLY"', 'in self._ver or True else "CLAIMED_ONLY"', T("ledger"), 1),
 ("daily: independent coverage window", SD, '_hold("COVERAGE_WINDOW_INCOMPLETE_HELD", n)', 'pass', T("native"), 1),
 ("daily: interval is part of the value identity (value id AND parents digest)", [(SD, 'value_id=_h(f.fid, f.version, f.interval, f.n, f.formula, [b[0] for b in have], v, pd)', 'value_id=_h(f.fid, f.version, [b[0] for b in have], v, pd)', 1), (SD, 'pd = _h("PARENTS", f.fid, f.version, f.units, f.formula, f.interval, f.n, parents)', 'pd = _h("PARENTS", f.fid, f.version, f.units, f.formula, parents)', 1)], "", "", T("native"), 1),
 ("daily: approved definitions", SD, '_hold("FEATURE_DEFINITION_REBINDING_HELD", str(f.fid))', 'pass', T("native"), 1),
 ("gate: padded close id", SN, 'or s["close_id"] != s["close_id"].strip(): _hold("DUE_STREAM_MISSING_OR_HELD", n)', ': _hold("DUE_STREAM_MISSING_OR_HELD", n)', T("native"), 1),
 ("recall: requester and authority", SN, '_hold("RECALL_REQUESTER_OR_AUTHORITY_MISSING_HELD", rid)', 'pass', T("recall"), 1),
 ("recall: supersession authority", SN, '_hold("RECALL_SUPERSESSION_UNAUTHORISED_HELD", rid)', 'pass', T("recall"), 1),
 ("recall: out-of-order evidence", SN, 'if bits != (True,) * n + (False,) * (4 - n): out[c] =', 'if False: out[c] =', T("recall"), 1),
 ("recall: incomplete legacy record is not ENDED", SN, 'rc["reason_status"] != "OK" or rc["who_status"] != "OK" or ', 'False or ', T("recall"), 1),
 ("JOINT: V6 port requirement + owned declaration + registry membership", [(SPR, 'if principals is not None and settled_parent is None: raise Refusal(', 'if False: raise Refusal(', 1), (SP, 'if repr(self.sides) != self._seal: raise Refusal(', 'if False: raise Refusal(', 1), (SP, 'if {k for k, v in par.items() if v == sd["parent"]} != set(sd["subs"]): raise Refusal(', 'if False: raise Refusal(', 1)], "", "", T("v6"), 1),
]
H.CASES = CASES
if __name__ == "__main__": H.main(sys.argv[1] if len(sys.argv) > 1 else None)
