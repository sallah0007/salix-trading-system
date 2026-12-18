"""R111: guard-removal cases for R111 guards, run with the R107 harness machinery (same classification; disposable copy; restoration verified). Includes the REAL guard removals the Manager's independent review asked for (closure `not in closure`, typed prior `set(p) !=`, daily `_coverage_complete`). Usage: python -B tools/evidence/r111_guard_removal.py [name-substring]."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
SF = H.SF; C = H.C; ML = C + "sim_ml_feed.py"; SN = C + "sim_native_schedule.py"; SD = C + "sim_daily_package.py"
T = lambda n: "tests/trk_stage_a/test_r111_%s.py" % n
CASES = [
 ("review: closure must contain the entry (real removal)", SF, ' or self.w.o["B"][4].feature_id not in closure', "", T("guards"), 1),
 ("review: typed prior exact key set (real removal)", SN, ' or set(p) != {"close_id", "available", "stream", "state"}', "", T("guards"), 1),
 ("review: daily raw coverage complete (real removal)", SD, "if not _coverage_complete(s, cutoff): _hold(", "if False: _hold(", T("guards"), 1),
 ("actual effect gate in _effect (record / issue)", SF, 'self._pre_effect_all("EFFECT_" + name.upper())', "pass", T("connected"), 1),
 ("actual consumer receipt gate (_receive)", ML, 'self._pre_effect_all("ACTUAL_FINAL")', "pass", T("connected"), 1),
 ("pre_effect port integrity", SF, 'if self.r.ports.get("pre_effect") != self._pre_effect: raise', "if False: raise", T("connected"), 1),
 ("closure immutable setter", SF, 'def failed_closure(self, v): raise Refusal("failed_closure", code="SIM_FEED_FAILED_CLOSURE_IMMUTABLE_HELD")', "def failed_closure(self, v): self._fc = tuple(sorted((k, tuple(x)) for k, x in v.items()))", T("connected"), 1),
 ("closure digest integrity", SF, 'if self._fc_digest != self.closure_digest(self.failed_closure): raise', "if False: raise", T("connected"), 1),
 ("response gate must answer exactly True", SF, 'if ok is not True: raise Refusal(where, code="SIM_FEED_RESPONSE_NOT_ISSUED_OR_NOT_CURRENT_HELD")', "pass", T("gate"), 1),
 ("response gate cannot be removed", SF, 'and self._gate_port is None: raise', "and False: raise", T("gate"), 1),
 ("ledger: verifier recorded at export is the one replayed", SD, 'if b.get("verifier") != verifier_id: _hold(', "if False: _hold(", T("guards"), 1),
 ("daily: ordered parents are part of the value identity", SD, "[b[0] for b in have], v, pd)", "[b[0] for b in have], v)", T("guards"), 1),
 ("recall: later evidence without dispatch is contradictory", SN, 'elif any(ev[k] is not None and c in ev[k] for k in ("acknowledged", "received", "used")): out[c] = "CONTRADICTORY', 'elif False and any(ev[k] is not None and c in ev[k] for k in ("acknowledged", "received", "used")): out[c] = "CONTRADICTORY', T("guards"), 1),
 ("JOINT: actual effect gate + actual consumer receipt gate + port integrity", [(SF, 'self._pre_effect_all("EFFECT_" + name.upper())', "pass", 1), (ML, 'self._pre_effect_all("ACTUAL_FINAL")', "pass", 1), (SF, 'if self.r.ports.get("pre_effect") != self._pre_effect: raise', "if False: raise", 1)], None, None, T("connected"), 1),
]
H.CASES = CASES
if __name__ == "__main__": H.main(sys.argv[1] if len(sys.argv) > 1 else None)
