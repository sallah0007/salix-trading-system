"""R115: the 25 R114 cases (unchanged, rerun in the same pass) plus the R115 item 10 guards (durable attempt-time source, cold compose through the hook, independent acceptance oracle, protocol guards). Original R114 text: guard-removal cases for the R114 guards (full-evidence validity, closure validation at every entry, settlement preflight before sibling effects, package iterator / calendar order, deterministic verifier fingerprint and independent approval, delivery identity and bound receipt port, complete typed expectation, recall scope / ties / unknown evidence / restore / provenance). Each case removes ONE guard (or the stated joint set) from an exact copy, runs the named test, and verifies byte restoration. Replacement text may use `if False` (harness only)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
C = H.C; SF = H.SF; SP = C + "sim_settled_parent.py"; SPR = C + "sim_strict_profile.py"; SN = C + "sim_native_schedule.py"; SD = C + "sim_daily_package.py"; SM = C + "sim_ml_feed.py"; SRT = C + "sim_route.py"
T = lambda n: "tests/trk_stage_a/test_r114_%s.py" % n
T5 = lambda n: "tests/trk_stage_a/test_r115_%s.py" % n
AT = "stage_a/candidate_s3a/sim_attempt_time.py"; RAC = "stage_a/tracker/row_acceptance.py"; IND = "tests/trk_stage_a/r115_independent_chain.py"
PRE = 'if getattr(getattr(self._gate_port, "__self__", None), "preflight_stored", None) is not None: self._gate_port.__self__.preflight_stored()'
CASES = [
 ("validity: current uses the full evidence (not only the hash)", SP, 'try: cur = self._fresh(side) == h; why = None if cur else "PACKAGE_HASH_DIFFERS"', 'try: cur = self._iss(self._g()).recover(self._own[side]["parent"]).package_hash == h; why = None', T("validity"), 1),
 ("closure: validated before the digest", SF, 'if closure is not None and (type(closure) is not dict or not closure or', 'if False and (type(closure) is not dict or not closure or', T("closure"), 1),
 ("restart: Feed.resume preflight", SF, PRE, 'pass', T("restart"), 1),
 ("restart: MlFeed.resume preflight", SM, PRE, 'pass', T("restart"), 1),
 ("restart: preflight durable-record existence", SP, 'if dur is None or dur.get("issue/package/" + sd["parent"]) is None: raise Refusal(', 'if False: raise Refusal(', T("restart"), 1),
 ("package: iterator materialised once", SD, 'features = tuple(features)', 'features = features', T("package"), 1),
 ("package: malformed feature container", SD, 'if isinstance(features, (str, bytes, dict)) or not hasattr(features, "__iter__"): _hold("FEATURES_MALFORMED_HELD")', 'pass', T("package"), 1),
 ("package: strict calendar order under a window", SD, '_hold("COVERAGE_WINDOW_CALENDAR_NOT_STRICTLY_ORDERED_HELD", n)', 'pass', T("package"), 1),
 ("verifier fp: closure values", SD, 'cells = tuple(_plain(x.cell_contents) for x in (fn.__closure__ or ()))', 'cells = ()', T("verifier"), 1),
 ("verifier fp: nested code by content (not address)", SD, '("code:" + _code_fp(x, depth + 1)) if hasattr(x, "co_code") else _plain(x)', 'repr(x)', T("verifier"), 1),
 ("verifier: independent approval", SD, 'if type(a) is not dict or a.get("status") != "APPROVED" or a.get("verifier") != verifier_id or a.get("fp") != b.get("verifier_fp"): _hold(', 'if False: _hold(', T("verifier"), 1),
 ("delivery: requested ids in the identity", SD, 'r["dispatch_id"], tuple(r["ids"]))      # R114 (15)', 'r["dispatch_id"])      # R114 (15)', T("delivery"), 1),
 ("delivery: bound receipt port is enforced", SD, 'if self._dv(request_id, kind, receipt_ref, dbind, ids) is not True: _hold(', 'if False: _hold(', T("delivery"), 1),
 ("delivery: V1 shown as unbound", SD, 'if dbind is not None: self._ver.add(key)\n        elif verified: self._ver1.add(key)', 'if verified: self._ver.add(key)', T("delivery"), 1),
 ("expectation: complete key set", SRT, 'if need - set(want): return "EXPECTATION_INCOMPLETE:"', 'if False: return "EXPECTATION_INCOMPLETE:"', T("expectation"), 1),
 ("expectation: unknown key", SRT, 'if set(want) - need: return "EXPECTATION_UNKNOWN_KEY:"', 'if False: return "EXPECTATION_UNKNOWN_KEY:"', T("expectation"), 1),
 ("recall: scope and legacy status in the tie identity", SN, ', e.get("instrument"), e.get("timeframe"), bool(e.get("legacy")))', ')', T("recall"), 1),
 ("recall: half scope at recall_for", SN, '_hold("RECALL_QUERY_SCOPE_INCOMPLETE_HELD", "%s/%s" % (instrument, timeframe))', 'pass', T("recall"), 1),
 ("recall: half scope at account", SN, '_hold("RECALL_QUERY_SCOPE_INCOMPLETE_HELD", "%s/%s" % (instrument, timeframe))', 'pass', T("recall"), 2),
 ("recall: unknown stage evidence is not ENDED", SN, 'elif any(ev[k] is None for k in ("acknowledged", "received", "used")): out[c] =', 'elif False: out[c] =', T("recall"), 1),
 ("recall: typed restore of a malformed export", SN, 'if type(e) is not dict or not need <= set(e) or not set(e) <= need | opt: _hold(', 'if False: _hold(', T("recall"), 1),
 ("recall: transition / provenance for a new stop", SN, 'if not prov_ok and not legacy: _hold(', 'if False: _hold(', T("recall"), 1),
 ("recall: provenance never reads as ENDED", SN, 'rc.get("provenance_status") != "OK" or ', 'False or ', T("recall"), 1),
 ("recall: late-ack scope", SN, 'self.recall_for(side, variable, a, known_at=a, instrument=instrument, timeframe=timeframe) is not None', 'self.recall_for(side, variable, a, known_at=a) is not None', T("recall"), 1),
 ("JOINT restart: both resume preflights + existence check", [(SF, PRE, 'pass', 1), (SM, PRE, 'pass', 1), (SP, 'if dur is None or dur.get("issue/package/" + sd["parent"]) is None: raise Refusal(', 'if False: raise Refusal(', 1)], "", "", T("restart"), 1),
 ("R115 time: fence is strict", AT, 'if n >= self.fence: raise Refusal(', 'if False: raise Refusal(', T5("attempt_time"), 1),
 ("R115 time: an existing durable value is never reset", AT, 'lambda cur: start if cur is None else cur)', 'lambda cur: start)', T5("attempt_time"), 1),
 ("R115 time: malformed start/fence held", AT, 'type(start) is not int or isinstance(start, bool) or start < 0 or', 'False or', T5("attempt_time"), 1),
 ("R115 time: file backend exclusive lock", AT, 'fcntl.flock(lf, fcntl.LOCK_EX)', 'pass', T5("attempt_time"), 1),
 ("R115 cold compose FW: durable source hook", SF, 'A.ATTEMPT_TIME(), A.CP()', 'A.Time(20), A.CP()', T5("restart"), 1),
 ("R115 cold compose ML: durable source hook", SM, 'A.ATTEMPT_TIME(), A.CP()', 'A.Time(20), A.CP()', T5("restart"), 1),
 ("R115 oracle: stored hash must equal the independent recomputation", IND, 'if th.hex() != b["transition_hash"]: raise Refusal(', 'if False: raise Refusal(', T5("restart"), 1),
 ("R115 oracle: exactly one winning record", IND, 'if len(hits) != 1: raise Refusal(', 'if False: raise Refusal(', T5("restart"), 1),
 ("R115 protocol: lost ack is resolved by reread (find_attempt)", RAC, 'r = AT.find_attempt(j, basis, KIND, canonical_json(body))', 'r = None', T5("acceptance_race"), 1),
 ("R115 protocol: stale writer refused before any mint", RAC, 'if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance")', 'pass', T5("acceptance_race"), 1),
 ("R115 protocol: stale writer refused before the append", RAC, 'if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance commit")', 'pass', T5("acceptance_race"), 1),
]
H.CASES = CASES
if __name__ == "__main__": H.main(sys.argv[1] if len(sys.argv) > 1 else None)
