"""R110: guard-removal cases for R110 guards, run with the R107 harness machinery (same classification; disposable copy; restoration verified). Usage: python -B tools/evidence/r110_guard_removal.py [name-substring]."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
SF = H.SF; C = H.C; RI = "stage_a/gateway/response_issue.py"; SR = C + "sim_route.py"; ML = C + "sim_ml_feed.py"
T = lambda n: "tests/trk_stage_a/test_r110_%s.py" % n
PRE_LEG = ('if pe is not None: pe(k, "LEG")', "pass")
PRE_RCP = ('if pe is not None: pe(k, "RECEIPT")', "pass")
CASES = [
 ("route: pre_effect port before every leg", SR, PRE_LEG[0], PRE_LEG[1], T("connected"), 1),
 ("route: pre_effect port before every receipt", SR, PRE_RCP[0], PRE_RCP[1], T("connected"), 1),
 ("feed: post-use progress gate (run)", SF, 'if self.failed_source is not None or getattr(self, "_receipts", None) is not None: self._pre_effect_all("PROGRESS")      # R110', "pass      # R110", T("connected"), 1),
 ("feed: closure must contain the entry (V4)", SF, "SIM_FEED_FAILED_SUBJECT_CLOSURE_MALFORMED_HELD", "SIM_FEED_FAILED_SUBJECT_CLOSURE_MALFORMED_HELDX", T("connected"), 1),
 ("issue: bind downgrade refused", RI, 'if not self.bind_outcomes and rec.get("outcome_bind") is not None: raise', "if False: raise", T("issue"), 1),
 ("issue: bind version required", RI, 'if rec.get("outcome_bind_version") != OUTCOME_BIND_VERSION: raise', "if False: raise", T("issue"), 1),
 ("issue: swapped omission refused", RI, "if self.bind_outcomes and not (exact_equal(self._r._fk(o), k) and o.consumer_id == m.consumer): raise", "if False: raise", T("issue"), 1),
 ("issue: typed canonical encoding refuses the unknown", RI, 'raise Refusal(type(o).__name__, code="RESPONSE_ISSUE_OUTCOME_NOT_CANONICALLY_ENCODABLE_HELD")', "return [type(o).__name__, repr(o)]", T("issue"), 1),
 ("ledger: strict replay bound to the package", C + "sim_daily_package.py", 'if b.get("package_digest") != probe.package_digest() or', "if False or", T("ledger_schedule"), 1),
 ("ledger: ledger owns its binding copy", C + "sim_daily_package.py", "import copy; binding = copy.deepcopy(binding)", "import copy", T("ledger_schedule"), 1),
 ("ledger: independent receipt verifier", C + "sim_daily_package.py", "is not True: _hold(\"CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD\"", "is not True and False: _hold(\"CONSUMER_EVIDENCE_RECEIPT_NOT_VERIFIED_HELD\"", T("ledger_schedule"), 1),
 ("snapshot: same-stream prior", C + "sim_native_schedule.py", 'if p["stream"] != n: _hold(', "if False: _hold(", T("ledger_schedule"), 1),
 ("snapshot: typed prior", C + "sim_native_schedule.py", 'if type(p) is not dict or set(p) != {"close_id", "available", "stream", "state"}: _hold(', "if False: _hold(", T("ledger_schedule"), 1),
 ("recall: decided_at <= known_at", C + "sim_native_schedule.py", 'e["decided_at"] <= k and ', "", T("ledger_schedule"), 1),
 ("recall: returned events are copies", C + "sim_native_schedule.py", "return copy.deepcopy(max(hit, key=lambda e: (e[\"decided_at\"], e[\"effective_at\"]))) if hit else None", "return max(hit, key=lambda e: (e[\"decided_at\"], e[\"effective_at\"])) if hit else None", T("ledger_schedule"), 1),
]
H.CASES = CASES
if __name__ == "__main__": H.main(sys.argv[1] if len(sys.argv) > 1 else None)
