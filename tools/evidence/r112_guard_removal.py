"""R112: guard-removal cases for the R112 guards (strict profile V6: SettledParent port, declared operation principals, adoption, no silent re-issue), run with the R107 harness machinery (same classification; disposable copy; restoration verified). Replacement text may use `if False` / `or True` HERE (harness text only, never in a test)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
SF = H.SF; C = H.C; ML = C + "sim_ml_feed.py"; SP = C + "sim_settled_parent.py"; CO = "stage_a/tracker/composition.py"
T = lambda n: "tests/trk_stage_a/test_r112_%s.py" % n
SN = C + "sim_native_schedule.py"; SD = C + "sim_daily_package.py"
SETTLE = "if parent_settlement is not None: parent_settlement.settle(request_id, identity, d, instrument_id, timeframe_id, step_index, event_time)"
CASES = [
 ("gate: the parent is freshly recovered and identical (real removal)", SP, 'try: return self._iss(self._g()).recover(sd["parent"]).package_hash == h', 'try: return (self._iss(self._g()).recover(sd["parent"]).package_hash == h) or True', T("settlement"), 1),
 ("settle: readback against the actual outcome", SP, 'j.readback(request_id, side, pkg, dict(sd["context"]), d)', "pass", T("settlement"), 1),
 ("settle: FW Composition.deliver calls the settlement port", CO, SETTLE, "pass", T("settlement"), 1),
 ("settle: ML Composition.deliver_ml calls the settlement port", CO, SETTLE, "pass", T("settlement"), 2),
 ("exact union proof of the declared operation", SF, "if have != sorted((pr,) + ch): raise", "if False: raise", T("settlement"), 1),
 ("no silent re-issue of a stored final's parent", SP, "if self._pre.get(side, True): raise Refusal", "if False: raise Refusal", T("recovery"), 1),
 ("paired feed adopts earlier finals before the gate", SF, "if self._gate_port is not None: self._adopt_finals()", "if False: self._adopt_finals()", T("recovery"), 1),
 ("solo feed adopts the earlier final before the gate", ML, "if self._gate_port is not None and r.ledger.op_get(self.op) is not None: self._adopt_final()", "if False: self._adopt_final()", T("recovery"), 1),
 ("plan records the declared principals (reopen compares)", "stage_a/candidate_s3a/sim_strict_profile.py", 'raise Refusal("principals", code="SIM_STRICT_PROFILE_V6_PRINCIPALS_DIFFER_FROM_THE_PLAN_HELD")', "pass", T("recovery"), 1),
 ("recall: same-instant disagreement is a conflict", SN, 'if any(same(e) != same(tied[0]) for e in tied): _hold(', "if False: _hold(", T("recall"), 1),
 ("recall: a future cycle is withheld", SN, "if c > cutoff:      # R112", "if False:      # R112", T("recall"), 1),
 ("recall: supersession must be valid", SN, 'or f["decided_at"] < old[0]["decided_at"]: _hold("RECALL_SUPERSESSION_INVALID_HELD", rid)', ": pass", T("recall"), 1),
 ("ledger: export seal covers package, log and verifier", SD, 'if b.get("seal") != _h("SEAL",', 'if False and b.get("seal") != _h("SEAL",', T("ledger"), 1),
 ("ledger: verifier code fingerprint replayed", SD, 'if b.get("verifier_fp") != _fp(receipt_verify): _hold(', "if False: _hold(", T("ledger"), 1),
 ("JOINT: union proof + readback + gate recover", [(SF, "if have != sorted((pr,) + ch): raise", "if False: raise", 1), (SP, 'j.readback(request_id, side, pkg, dict(sd["context"]), d)', "pass", 1), (SP, 'try: return self._iss(self._g()).recover(sd["parent"]).package_hash == h', 'try: return (self._iss(self._g()).recover(sd["parent"]).package_hash == h) or True', 1)], "", "", T("settlement"), 1),
]
H.CASES = CASES
if __name__ == "__main__": H.main(sys.argv[1] if len(sys.argv) > 1 else None)
