"""R115: the 25 R114 cases (unchanged, rerun in the same pass) plus the R115 item 10 guards (durable attempt-time source, cold compose through the hook, independent acceptance oracle, protocol guards). Original R114 text: guard-removal cases for the R114 guards (full-evidence validity, closure validation at every entry, settlement preflight before sibling effects, package iterator / calendar order, deterministic verifier fingerprint and independent approval, delivery identity and bound receipt port, complete typed expectation, recall scope / ties / unknown evidence / restore / provenance). Each case removes ONE guard (or the stated joint set) from an exact copy, runs the named test, and verifies byte restoration. Replacement text may use `if False` (harness only)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r107_guard_removal as H
C = H.C; SF = H.SF; SP = C + "sim_settled_parent.py"; SPR = C + "sim_strict_profile.py"; SN = C + "sim_native_schedule.py"; SD = C + "sim_daily_package.py"; SM = C + "sim_ml_feed.py"; SRT = C + "sim_route.py"
T = lambda n: "tests/trk_stage_a/test_r114_%s.py" % n
T5 = lambda n: "tests/trk_stage_a/test_r115_%s.py" % n
AT = "stage_a/candidate_s3a/sim_attempt_time.py"; RAC = "stage_a/tracker/row_acceptance.py"; IND = "tests/trk_stage_a/r115_independent_chain.py"; OAU = "stage_a/composer/order_authority.py"; CLM = "tracker_component/claims.py"; DP = "stage_a/candidate_s3a/sim_daily_package.py"; INTERP = "tests/trk_stage_a/r115_interp.py"; ROWS = "tools/r115_row_reconcile.py"
PRE = 'if getattr(getattr(self._gate_port, "__self__", None), "preflight_stored", None) is not None: self._gate_port.__self__.preflight_stored(plan_recorded=True)'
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
 ("delivery: requested ids in the identity", SD, 'r["dispatch_id"], tuple(r["ids"]), tuple(sorted(r["extra"].items())))      # R114 (15)', 'r["dispatch_id"], tuple(sorted(r["extra"].items())))      # R114 (15)', T5("ledger"), 1),
 ("delivery: bound receipt port is enforced", SD, 'if ok_dv is not True: _hold(', 'if False: _hold(', T("delivery"), 1),
 ("delivery: V1 shown as unbound", SD, 'elif verified: self._ver1.add(key)', 'elif verified: self._ver.add(key)', T("delivery"), 1),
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
 ("R115 time: an existing durable value is never reset", AT, 'if cur is not None: return cur', 'if cur is not None: return self._new()', T5("attempt_time"), 1),
 ("R115 time: malformed start/fence held", AT, 'type(start) is not int or isinstance(start, bool) or start < 0 or', 'False or', T5("attempt_time"), 1),
 ("R115 time: file backend exclusive lock", AT, 'fcntl.flock(lf, fcntl.LOCK_EX)', 'pass', T5("attempt_time"), 1),
 ("R115 cold compose FW: durable source hook", SF, 'A.attempt_time(True, required=_plan_profile(images) == "SIM_STRICT_CONNECTED_V6"), A.CP()', 'A.Time(20), A.CP()', T5("restart"), 1),
 ("R115 cold compose ML: durable source hook", SM, 'A.attempt_time(True, required=F._plan_profile(images) == "SIM_STRICT_CONNECTED_V6"), A.CP()', 'A.Time(20), A.CP()', T5("restart"), 1),
 ("R115 oracle: stored hash must equal the independent recomputation", IND, 'if th.hex() != b["transition_hash"]: raise Refusal(', 'if False: raise Refusal(', T5("restart"), 1),
 ("R115 oracle: exactly one winning record", IND, 'if len(hits) != 1: raise Refusal(', 'if False: raise Refusal(', T5("restart"), 1),
 ("R115 protocol: lost ack is resolved by reread (find_attempt)", RAC, 'rec = AT.find_attempt(j, basis, KIND, canonical_json(body))', 'rec = None', T5("acceptance_race"), 1),
 ("R115 protocol: stale writer refused before any mint", RAC, 'if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance")', 'pass', T5("acceptance_race"), 1),
 ("R115 protocol: stale writer refused before the append", RAC, 'if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance commit")', 'pass', T5("acceptance_race"), 1),
 ("R115 declared: registry compared with the recorded request", SP, 'if got is not None and got[0] != self._declared(g): raise Refusal("declared", code=', 'if False: raise Refusal("declared", code=', T5("declared"), 1),
 ("R115 declared: write-once record compared on write", SP, 'if got is None or got[0] != data: raise Refusal("declared", code=', 'if False: raise Refusal("declared", code=', T5("declared"), 1),
 ("R115 declared: the run declares before any effect", SF, 'self._declare_request(); self._plan_begin(); self._ev_seen', 'self._plan_begin(); self._ev_seen', T5("declared"), 1),
 ("R115 declared: durable parents structurally validated at preflight", SP, 'self._check_membership_map(g, sd); self._iss(g).validate_stored(sd["parent"])', 'pass', T5("declared"), 1),
 ("R115 authority: reuse under another authority is reviewed", OAU, 'if adiff: return {"status": "REVIEW_REQUIRED"', 'if False: return {"status": "REVIEW_REQUIRED"', T5("authority"), 1),
 ("R115 authority: use-time association must carry the order authority", CLM, 'type(p.get("intent")) is dict and p.get("authority") == auth and type(p["authority"].get("valid_until_seq")) is type(auth["valid_until_seq"]) and _coherent(p, order.constraints)', 'type(p.get("intent")) is dict and _coherent(p, order.constraints)', T5("authority"), 1),
 ("R115 ledger: delivery verifier requires strict", DP, 'if delivery_verify is not None and not strict: _hold(', 'if False: _hold(', T5("ledger"), 1),
 ("R115 ledger: replay may not add or substitute a delivery verifier", DP, 'if b.get("delivery_verifier") != delivery_verifier_id or b.get("delivery_verifier_version") != delivery_verifier_version or b.get("delivery_verifier_fp") != (None if delivery_verify is None else _dv_identity(delivery_verify)): _hold(', 'if False: _hold(', T5("ledger"), 1),
 ("R115 ledger: dispatch id canonical", DP, 'if dispatch_id is not None and not _plain_id(dispatch_id): _hold(', 'if False: _hold(', T5("ledger"), 1),
 ("R115 ledger: dispatch id unique", DP, 'if dispatch_id is not None and dispatch_id in self._dids: _hold(', 'if False: _hold(', T5("ledger"), 1),
 ("R115 ledger: grant canonical string", DP, 'or any(type(k) is not str or not _plain_id(v) for k, v in ae.items())', 'or any(type(k) is not str or type(v) is not str or not v for k, v in ae.items())', T5("ledger"), 1),
 ("R115 ledger: the exact grants are in the delivery binding", DP, 'authorised_extra=tuple(sorted(r["extra"].items())), values=vals', 'values=vals', T5("ledger"), 1),
 ("R115 ledger: recorded delivery digest recomputed at replay", DP, 'if recorded_delivery is not None and recorded_delivery != _h("DBIND", dbind): _hold(', 'if False: _hold(', T5("ledger"), 1),
 ("R115 ledger: grants in the delivery identity", DP, 'tuple(r["ids"]), tuple(sorted(r["extra"].items())))      # R114 (15); R115', 'tuple(r["ids"]))      # R114 (15); R115', T5("ledger"), 1),
 ("R115 schedule: independent due schedule compared", DP, 'if tuple(full[-w:]) != want[-w:]: _hold("COVERAGE_WINDOW_DUE_SCHEDULE_DIFFERS_HELD", n)', 'pass', T5("schedule"), 1),
 ("R115 schedule: window content in the package identity", DP, ' + ([("COVERAGE", tuple(sorted(cov.items())))] if cov else [])', '', T5("schedule"), 1),
 ("R115 verifier: every exit code judged", INTERP, 'if r["rc"] != 0: bad.append(', 'if False: bad.append(', T5("verifier"), 1),
 ("R115 verifier: same-version stability judged", INTERP, 'if len(set(ds)) != 1: bad.append(', 'if False: bad.append(', T5("verifier"), 1),
 ("R115 verifier: cross-version control judged", INTERP, 'if len(by) >= 2 and len({ds[0] for ds in by.values()}) != len(by): bad.append(', 'if False: bad.append(', T5("verifier"), 1),
 ("R115 rows: broken pointer detected", ROWS, 'if miss_c or miss_t: disp = "BROKEN_POINTER"', 'if False: disp = "BROKEN_POINTER"', T5("rows") + "::Pure", 1),
]

T6 = "tests/trk_stage_a/test_r116_time_source.py"; T8 = "tests/trk_stage_a/test_r116_removals.py"; ATT = "stage_a/candidate_s3a/sim_attempt_time.py"; SAS = "stage_a/candidate_s3a/sim_assembly.py"; RAC2 = "stage_a/tracker/row_acceptance.py"; SPR = "stage_a/candidate_s3a/sim_settled_parent.py"
CASES += [
 ("R116 time: witness required", ATT, 'if witness is None or not all(callable(getattr(witness, m, None)) for m in ("put_if_absent", "get", "list_prefix")): raise', 'if False: raise', T5("attempt_time"), 1),
 ("R116 time: recovery needs the state and the witness", ATT, 'if have is None or cur is None: raise Refusal("the state or the witness is missing"', 'if False: raise Refusal("the state or the witness is missing"', T6, 1),
 ("R116 time: creation refuses when the witness remembers", ATT, 'if not self._w.put_if_absent(self.CREATED, self._bj): raise Refusal("the witness exists but the state is gone", code="ATTEMPT_TIME_SOURCE_CONTINUITY_HELD")', 'self._w.put_if_absent(self.CREATED, self._bj)', T6, 1),
 ("R116 time: binding compared with the witness", ATT, 'if have != self._bj: raise', 'if False: raise', T6, 1),
 ("R116 time: typed state validation", ATT, 'or not all(_int(st[k]) for k in ("start", "fence", "last"))', 'or False', T6, 1),
 ("R116 time: state behind the witness high-water", ATT, 'if hw is not None and last < hw: raise', 'if False: raise', T6, 1),
 ("R116 time: independent chain floor", ATT, 'if fl is not None and (not _int(fl) or last < fl): raise', 'if False: raise', T6, 1),
 ("R116 time: the shipped default is no source", SAS, 'ATTEMPT_TIME = _no_attempt_time_source ', 'ATTEMPT_TIME = (lambda recover=False: Time(20)) ', T6, 1),
 ("R116 time: strict reopen needs the durable source", SAS, 'if required and getattr(type(p), "SIM_DURABLE", False) is not True: _no_attempt_time_source(recover)', 'if False: _no_attempt_time_source(recover)', T6, 1),
 ("R116 time: strict run needs the durable source", "stage_a/candidate_s3a/sim_feed.py", 'getattr(type(getattr(self.w.acc, "_time", None)), "SIM_DURABLE", False) is not True: raise', 'False: raise', T6, 1),
 ("R116 time: journal high-water at accept", RAC2, 'if hw is not None and t <= hw and getattr(type(self._time), "SIM_DURABLE", False) is True: raise', 'if False: raise', T6, 1),
 ("R116 time: reopened chain floor FW", "stage_a/candidate_s3a/sim_feed.py", '        n.acc.check_time_continuity(hs)', '        pass', T6, 1),
 ("R116 time: reopened chain floor ML", "stage_a/candidate_s3a/sim_ml_feed.py", '        n.acc.check_time_continuity(hs)', '        pass', T6, 1),
 ("R116 removal: find_attempt resolves a lost ack", RAC2, 'rec = AT.find_attempt(j, basis, KIND, canonical_json(body))', 'rec = None', T8, 1),
 ("R116 removal: first epoch guard", RAC2, 'if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance")', 'pass', T8, 1),
 ("R116 removal: pre-append epoch guard", RAC2, 'if not j.epoch_is_current(): raise StaleFence("fence lost before row acceptance commit")', 'pass', T8, 1),
 ("R116 removal: compare on write of the declaration", SPR, 'if got is None or got[0] != data: raise Refusal("declared"', 'if False: raise Refusal("declared"', T8, 1),
]
T9 = "tests/trk_stage_a/test_r116_population.py"; T10 = "tests/trk_stage_a/test_r116_ledger.py"; T11 = "tests/trk_stage_a/test_r116_route_typed.py"; T12 = "tests/trk_stage_a/test_r116_purpose.py"; T13 = "tests/trk_stage_a/test_r116_profiles.py"; RI = "stage_a/gateway/response_issue.py"; SRN = "stage_a/candidate_s3a/sim_route.py"; STR = "stage_a/tracker/strict_return.py"
CASES += [
 ("R116 item 9: outcome-bind population exact", RI, 'if not ok or sorted(x[0] for x in ob) != sorted(repr(k) for k in subs): raise', 'if False: raise', T9, 1),
 ("R116 item 9: stored membership map exact", SP, 'if recmap != {tuple(k): sub for k, sub in zip(sd["keys"], sd["subs"])} or len(ids) != len(sd["subs"]): raise', 'if False: raise', T9, 1),
 ("R116 item 9: a deleted declaration after a recorded plan", SP, 'if dur is not None and got is None and plan_recorded: raise', 'if False: raise', T9, 1),
 ("R116 item 9: pre-effect validation runs before the effects", RI, 'with self._guard(): return self._recover(request_id, effects=False, partial=True)', 'return None', T9, 1),
 ("R116 item 12: typed binding compare (strict)", SD, 'if not _exact(binding, want) or r["dispatch_id"] is None:', 'if binding != want or r["dispatch_id"] is None:', T10, 1),
 ("R116 item 12: replayed entry carries the delivery digest", SD, 'if _replaying and type(recorded_delivery) is not str: _hold(', 'if False: _hold(', T10, 1),
 ("R116 item 12: replay entry shape", SD, '_hold("CONSUMER_REPLAY_LOG_ENTRY_MALFORMED_HELD", "evidence")', 'pass', T10, 1),
 ("R116 item 12: digest present exactly when a delivery verifier proved it", SD, 'if strict and (e[6] is None) != (delivery_verify is None or e[2] == "dispatched"): _hold(', 'if False: _hold(', T10, 1),
 ("R116 item 12: approval at the original use (construction)", SD, 'if delivery_verify is not None and not callable(delivery_verifier_authority): _hold(', 'if False: _hold(', T10, 1),
 ("R116 item 12: verifier code fixed at construction", SD, 'if _dv_identity(self._dv) != self._dvfp: _hold("CONSUMER_DELIVERY_VERIFIER_CHANGED_AFTER_CONSTRUCTION_HELD")', 'if False: _hold("CONSUMER_DELIVERY_VERIFIER_CHANGED_AFTER_CONSTRUCTION_HELD")', T10, 1),
 ("R116 item 12: approval re-checked before each verification", SD, 'dbind = self._dbind(request_id, want, ids); snap0 = self._authorise_dv()', 'dbind = self._dbind(request_id, want, ids); snap0 = None', T10 + ' tests/trk_stage_a/test_r124_approval_order.py', 1),
 ("R116 item 12: export equals the live state", SD, 'if not _exact(e[3], tuple(self._ev[k])) or not _exact(e[5], self._ev.get(("ref",) + k)) or not _exact(e[6], ddig) or e[7] != ("INDEPENDENT" if k in self._ver else ("NOSNAP" if k in self._nosnap else ("V1" if k in self._ver1 else "CLAIMED"))) or (self.strict and not _exact(e[4], want)): _hold(', 'if False: _hold(', T10, 1),
 ("R116 item 12: claimed vs verified counted separately", SD, 'c["INDEPENDENTLY_VERIFIED" if (request_id, k) in cur else', 'c["INDEPENDENTLY_VERIFIED" if True else', T10, 1),
 ("R116 item 10: typed attribute expectation", SRN, 'elif not _typed_same(getattr(o, f, _MISSING), v): return f', 'elif getattr(o, f, _MISSING) != v: return f', T11, 1),
 ("R116 item 10: typed bindings expectation", SRN, 'if not _typed_same(tuple([DF.encode(b) for b in bs]), tuple(v)): return "bindings"', 'if tuple(DF.encode(b) for b in bs) != tuple(v): return "bindings"', T11, 1),
 ("R116 item 10: the duty callback sees copies", STR, 'ev = orig(copy.deepcopy(pkg), copy.deepcopy(adm))', 'ev = orig(pkg, adm)', T12, 1),
 ("R116 item 13: due schedule mandatory on the six", SD, '_hold("PROFILE_DUE_SCHEDULE_REQUIRED_HELD", profile)', 'pass', T13, 1),
 ("R116 item 13: coverage window mandatory on the six", SD, '_hold("PROFILE_COVERAGE_WINDOW_REQUIRED_HELD", profile)', 'pass', T13, 1),
 ("R116 item 13: the default three accepts only its three", SD, 'ivs = INTERVALS if profile is None else PROFILES[profile]', 'ivs = INTERVALS', T13, 1),
 ("R116 item 13: unknown profile held", SD, 'if profile is not None and profile not in PROFILES: _hold(', 'if False: _hold(', T13, 1),
]
CASES += [
 # R117 (items 4, 7, 8, 9): guards added or re-anchored; every case names the test that must break
 ("R117 item 4: the guard registry is trusted, not the attribute", "stage_a/tracker/strict_return.py", 'if orig is not None and not _own(orig):', 'if orig is not None and not hasattr(orig, "_strict_return_guard"):', "tests/trk_stage_a/test_r117_purpose.py", 1),
 ("R117 item 4: calls over one pipeline are serialised", "stage_a/tracker/strict_return.py", 'with _lock_of(self._p): return self._run(pkg)', 'return self._run(pkg)', "tests/trk_stage_a/test_r117_purpose.py", 1),
 ("R117 item 8: mapping key SET, not key order", SD, 'return set(a) == set(b) and all(_exact(a[k], b[k]) for k in a)', 'return list(a) == list(b) and all(_exact(a[k], b[k]) for k in a)', "tests/trk_stage_a/test_r117_ledger.py", 1),
 ("R117 item 9: export audits the log against the live state", SD, 'import copy; self._authorise_dv(); self._audit()', 'import copy; self._authorise_dv()', "tests/trk_stage_a/test_r117_ledger.py", 1),
 ("R117 item 9: replay audits the rebuilt log", SD, '        l._audit()\n', '        pass\n', "tests/trk_stage_a/test_r117_ledger.py", 1),
 ("R117 item 7: cold final check at preflight", SP, 'self._cold_final_check(g, side, sd)      # R117', 'pass      # R117', "tests/trk_stage_a/test_r117_cold_final.py", 1),
 ("R117 item 7: delivered value compared with the stored final", SP, 'if have != [[*key, out.delivered_feature_hash.hex()]]: raise', 'if False: raise', "tests/trk_stage_a/test_r117_cold_final.py", 1),
 ("R117 item 7: outcome-bind pair compared with the stored final", SP, 'if ob is not None and [repr(key), it._h({"k": RI._canon(key), "o": RI._canon(out)})] not in ob: raise', 'if False: raise', "tests/trk_stage_a/test_r117_cold_final.py", 1),
 ("R117 item 7: sub-request map compared with the stored final", SP, 'if [*key, sub] not in sub_ids: raise', 'if False: raise', "tests/trk_stage_a/test_r117_cold_final.py", 1),
 ("R117 item 7 (re-anchor of 39): structural validation at preflight on the population test", SP, 'self._iss(g).validate_stored(sd["parent"])      # R116', 'pass      # R116', "tests/trk_stage_a/test_r116_population.py", 1),
 ("R117 item 7 (re-anchor of 2/3): the recorded-plan declaration check on the population test", SP, 'if dur is not None and got is None and plan_recorded: raise', 'if False: raise', "tests/trk_stage_a/test_r116_population.py", 1),
 ("R117 item 6: the durable witness is the one the child opens", "tests/trk_stage_a/r115_restart_child.py", 'time_witness=ATM.FileWitness(os.path.join(d, "witness"))', 'time_witness=type("W", (), {"_d": {}, "put_if_absent": lambda s, k, v: s._d.setdefault(k, v) is v, "get": lambda s, k: (s._d[k], 1) if k in s._d else None, "list_prefix": lambda s, p: sorted(x for x in s._d if x.startswith(p))})()', "tests/trk_stage_a/test_r117_time_witness.py", 1),
]
CASES += [
 # R118 (item 10): re-anchors and necessity proofs for the cases that STILL PASSED in R117
 ("R118 pair: preflight durable-record existence (both checks removed together)", [(SP, 'is not None and (dur is None or dur.get("issue/package/" + sd["parent"]) is None): raise Refusal(side, code="SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD")', 'is not None and False: raise Refusal(side, code="SIM_SETTLED_PARENT_STORED_FINAL_WITHOUT_AN_ISSUED_PARENT_HELD")', 1), (SP, 'if dur is None or dur.get("issue/package/" + sd["parent"]) is None: raise Refusal(', 'if False: raise Refusal(', 1)], "", "", T("restart"), 1),
 ("R118 direct: write-once declared record compared on write (`_record_declared` called over a different stored record)", SP, 'if got is None or got[0] != data: raise Refusal("declared", code=', 'if False: raise Refusal("declared", code=', "tests/trk_stage_a/test_r118_record_declared.py", 1),
]
CASES += [
 # R119 (item 2): conflicting same-intent association history is reviewed before any mutation
 ("R119 item 2 pair: conflict review (the pre-read classification AND the append-head guard removed together)", [(OAU, 'if st == "CONFLICT": return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_ASSOCIATION_HISTORY_CONFLICT"], "order_id": oid}', 'if False: return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_ASSOCIATION_HISTORY_CONFLICT"], "order_id": oid}', 1), (CLM, 'if st == "CONFLICT": raise Refusal("ORDER_ASSOCIATION_HISTORY_CONFLICT", order_id)', 'if False: raise Refusal("ORDER_ASSOCIATION_HISTORY_CONFLICT", order_id)', 1)], "", "", "tests/trk_stage_a/test_r119_assoc_history.py", 1),
 ("R119 item 2: conflict refused AT the append head (a conflicting entry landing between the read and the commit)", CLM, 'if st == "CONFLICT": raise Refusal("ORDER_ASSOCIATION_HISTORY_CONFLICT", order_id)', 'if False: raise Refusal("ORDER_ASSOCIATION_HISTORY_CONFLICT", order_id)', "tests/trk_stage_a/test_r119_assoc_history.py", 1),
 ("R119 item 2: optional legacy fields are not a mismatch (exact needs the FULL key set)", CLM, 'if any(k not in q for k in _ASSOC_REQUIRED) or any(k not in ctx for k in q): return False', 'if set(q) != set(ctx): return False', "tests/trk_stage_a/test_r119_assoc_history.py", 1),
 ("R119 item 2: unrelated sharing is not blocked (only entries about this intent or requester are compared)", CLM, 'if not (same_intent or same_req): continue', 'if False: continue', "tests/trk_stage_a/test_r119_assoc_history.py", 1),
 ("R119 item 2: the pre-read classification alone", OAU, 'if st == "CONFLICT": return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_ASSOCIATION_HISTORY_CONFLICT"], "order_id": oid}', 'if False: return {"status": "REVIEW_REQUIRED", "reasons": ["ORDER_ASSOCIATION_HISTORY_CONFLICT"], "order_id": oid}', "tests/trk_stage_a/test_r119_assoc_history.py", 1),
]
CASES += [
 ("R119 item 1: the durable source is re-proven immediately before the acceptance commit (after the mint)", RAC, 'if getattr(type(self._time), "SIM_DURABLE", False) is True and not atomic: self._time.verify()', 'pass', "tests/trk_stage_a/test_r119_clock_commit.py", 1),
]
CASES += [
 ("R119 item 3: worker-level typed stored identity (FW+ML publish-aug --joint / publish-conn --profile)", "stage_a/candidate_s3a/sim_ml_composition.py", 'if not _tsame(rec["identity"], want_body): P.append("identity")', 'if rec["identity"] != want_body: P.append("identity")', "tests/trk_stage_a/test_r119_worker_identity.py", 1),
]
CASES += [
 ("R119 item 7: evidence receipt must be a member of the independent approved snapshot (decided before the callback)", SD, 'if snap0 is not None and receipt_ref not in snap0 and bound_entry not in snap0: _hold(', 'if False: _hold(', "tests/trk_stage_a/test_r119_ledger_snapshot.py", 1),
 ("R119 item 7: the approved snapshot must be unchanged after the callback", SD, 'if snap1 != snap0: _hold(', 'if False: _hold(', "tests/trk_stage_a/test_r119_ledger_snapshot.py", 1),
]
CASES += [
 ('R119 item 8: returned UTC between creation and availability', "stage_a/candidate_s3a/sim_local_reports.py", 'if created and avail and ret and not (created <= ret <= avail): P.append(', 'if False: P.append(', "tests/trk_stage_a/test_r119_local_reports.py", 1),
 ('R119 item 8: calculation / order / return distinct', "stage_a/candidate_s3a/sim_local_reports.py", 'if len({a, b, c3}) != 3: P.append(', 'if False: P.append(', "tests/trk_stage_a/test_r119_local_reports.py tests/trk_stage_a/test_r124_reports.py", 1),
 ('R119 item 8: independent order/return evidence compared', "stage_a/candidate_s3a/sim_local_reports.py", 'if evidence[k] != row[col]: P.append(', 'if False: P.append(', "tests/trk_stage_a/test_r119_local_reports.py", 1),
 ('R119 item 8: the 21 common fields compared', "stage_a/candidate_s3a/sim_local_reports.py", 'if k not in destination or destination[k] != row[k]: P.append(', 'if False: P.append(', "tests/trk_stage_a/test_r119_local_reports.py", 1),
 ('R119 item 8: Stream A aligned to the series interval', "stage_a/candidate_s3a/sim_local_reports.py", '(t < x["anchor"] or (t - x["anchor"]) % (x["interval_minutes"] * 60))', '(t < x["anchor"])', "tests/trk_stage_a/test_r119_local_reports.py", 1),
 ('R119 item 8: cancellation ends demand', "stage_a/candidate_s3a/sim_local_reports.py", 'return dict(x, included=False) if x.get("cancelled_from") is not None and t >= x["cancelled_from"] else x', 'return x', "tests/trk_stage_a/test_r119_local_reports.py", 1),
 ('R119 item 8: use needs a receipt to be proven', "stage_a/candidate_s3a/sim_local_reports.py", 'if e.get("use_confirmed") is True and _rec(e): return "proven-use"', 'if e.get("use_confirmed") is True: return "proven-use"', "tests/trk_stage_a/test_r119_local_reports.py", 1),
 ('R119 item 8: a future check is never missing', "stage_a/candidate_s3a/sim_local_reports.py", 'if st == "missing" and c["check"] > now: st = "due"', 'pass', "tests/trk_stage_a/test_r119_local_reports.py", 1),
 ('R119 item 8: a conflict in an MR10 link is withheld', "stage_a/candidate_s3a/sim_local_reports.py", 'if isinstance(v, (set, frozenset)) and len(v) > 1: conflicts.append(n)', 'if False: conflicts.append(n)', "tests/trk_stage_a/test_r119_local_reports.py", 1),
]
def _joint_six():
    """R119 (item 10): ALL SIX REDUNDANT_NO_CREDIT guards removed together (their single edits), run against every test file that covers any of them: if nothing fails jointly, the six are not protected by ANY test in combination"""
    six = ["restart: preflight durable-record existence", "R115 protocol: lost ack is resolved by reread (find_attempt)", "R115 protocol: stale writer refused before the append", "R115 declared: write-once record compared on write", "R117 item 9: replay audits the rebuilt log", "R117 item 7: sub-request map compared with the stored final"]
    edits = []; tests = []
    for c in CASES:
        if c[0] in six:
            edits.append((c[1], c[2], c[3], c[5])); tests.append(c[4])
    assert len(edits) == 6, len(edits)
    return ("R119 item 10 joint: the six NO_CREDIT guards removed together", edits, "", "", " ".join(sorted(set(tests))), 1)
CASES += [_joint_six()]
CASES += [
 ("R119 item 5: the auxiliary P4 observation is compared with its independent receipt when the receipts table names it", "stage_a/candidate_s3a/sim_feed.py", 'if p4 is not None and "P4" in self._receipts and upto >= 1:', 'if False:', "tests/trk_stage_a/test_r119_p4_receipt.py", 1),
]
# a case whose removal still passes, because ANOTHER guard on every reachable path makes it defence in depth, is labelled so and earns NO credit as an independently necessary guard (R118 item 10)
NO_CREDIT = {
 "R119 item 3: worker-level typed stored identity (FW+ML publish-aug --joint / publish-conn --profile)": "the worker detects an edited stored identity through another binding of the stored bytes; the test also passes on 76d12096 and with the whole `_validate_prepared` identity check disabled; the guard is proven at cold-read level by `test_r118_typed_record`; NOT claimed as an independently necessary guard at worker level",
 "R119 item 2: the pre-read classification alone": "the append-head guard in `attach_provenance(guard=True)` makes the same classification on the same history and returns the same REVIEW_REQUIRED; each alone is covered by the other; the PAIR is proven by `R119 item 2 pair`",
 "R118 item 7: conflict decided before callbacks": "NOT A CASE: the conflict hold still happens after the callbacks in the pre-R118 order and the same hold code results; only the callback ORDER differs and R118 item 7 proves the ORDER for the missing predecessor (a conflict with a present predecessor is not claimed as a separately proven guard)",
 "R115 declared: write-once record compared on write": "`_check_declared` makes the same comparison first on every path the R115 test drives; the write-time comparison is proven directly by `R118 direct`",
 "restart: preflight durable-record existence": "the same existence test is made twice in `preflight_stored` (first loop and after `_bound`); each alone is covered by the other; the PAIR is proven by `R118 pair`",
 "R115 protocol: lost ack is resolved by reread (find_attempt)": "covered by the loop-head idempotent replay in `RowAcceptor.accept` (`row_hash in acc` reread of the authoritative chain before any new mint) and by the journal's own head/CAS check",
 "R115 protocol: stale writer refused before the append": "covered by the loop-head `epoch_is_current()` check before any mint and by the journal append raising StaleFence on a lost epoch",
 "R117 item 9: replay audits the rebuilt log": "the rebuilt log and live state are produced by the same `request`/`evidence` calls (bijection by construction) and the strict path then requires byte-equality of the rebuilt and imported logs",
 "R117 item 7: sub-request map compared with the stored final": "`_check_membership_map` (run first in the same preflight) already requires the stored sub-request map to equal the declared one, which implies `[*key, sub] in sub_ids`",
}
CASES += [
 # R118 (S1-S2 repairs): each removes ONLY its repair on the isolated copy; the named permanent test must fail by ASSERTION and pass again on restoration
 ("R118 item 1: accept re-proves the durable time source before any effect", RAC, 'vf()      # R118 (item 1)', 'pass      # R118 (item 1)', "tests/trk_stage_a/test_r118_time_marker.py", 1),
 ("R118 item 1: mint re-proves the source (marker + continuity)", AT, '    def mint(self):\n        self.verify()\n', '    def mint(self):\n        pass\n', "tests/trk_stage_a/test_r118_time_marker.py", 1),
 ("R118 item 2: unhashable guard forwarder (id registry, not set membership)", "stage_a/tracker/strict_return.py", 'if orig is not None and not _own(orig):', 'if orig is not None and orig not in _OWN:', "tests/trk_stage_a/test_r118_guard_identity.py", 1),
 ("R118 item 2 (re-anchored in R119): exact typed association equality (typed `_teq` replaced by untyped ==)", "tracker_component/claims.py", 'try: return all(_teq(q[k], ctx[k]) for k in q)', 'try: return all(q[k] == ctx[k] for k in q)', "tests/trk_stage_a/test_r118_assoc_authority.py tests/trk_stage_a/test_r119_assoc_history.py tests/trk_stage_a/test_r124_assoc_typed.py", 1),
 ("R118 item 2: contradicted association is not in the verified view", CLM, 'and _coherent(p, order.constraints)', '', "tests/trk_stage_a/test_r118_assoc_authority.py", 1),
 ("R118 item 2: IDEA_ORIGIN / IDEA_BASIS value is exact", OAU, 'elif not same(rr[k], oc[k]): fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:" + k)', 'elif False: fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:" + k)', "tests/trk_stage_a/test_r118_idea_origin.py", 1),
 ("R118 item 2: IDEA_ORIGIN / IDEA_BASIS presence is required in the package record", OAU, 'if require: fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:" + k)', 'if False: fail("REQUEST_RECORD", "ORDER_PINNED_FIELD_DIFFERS:" + k)', "tests/trk_stage_a/test_r118_idea_origin.py", 1),
 ("R118 item 3: typed consumer H1 pin (60 vs 60.0)", "stage_a/candidate_s3a/sim_ml_composition.py", 'not _tsame(dict(consumer_h1), dict(self.h1ml))', 'dict(consumer_h1) != dict(self.h1ml)', "tests/trk_stage_a/test_r118_typed_pin.py", 1),
 ("R118 item 3: typed stored identity (FW+ML)", "stage_a/candidate_s3a/sim_ml_composition.py", 'if not _tsame(rec["identity"], want_body): P.append("identity")', 'if rec["identity"] != want_body: P.append("identity")', "tests/trk_stage_a/test_r118_typed_record.py", 1),
 ("R118 item 3: typed stored identity (standalone ML)", "stage_a/candidate_s3a/sim_ml_standalone.py", '_dump(rec.get("identity")) == _dump(body) and', 'rec.get("identity") == body and', "tests/trk_stage_a/test_r118_typed_record.py", 1),
 ("R118 item 5: stored plan shape validated before membership", SP, 'if type(ids) is not list or not all(', 'if False and not all(', "tests/trk_stage_a/test_r118_plan_shape.py", 1),
 ("R118 item 7: a missing predecessor is out of order (decided before callbacks)", SD, '((request_id, prev) not in self._ev or not set(ids) <= set(self._ev[(request_id, prev)]))', 'not set(ids) <= set(self._ev.get((request_id, prev), ()))', "tests/trk_stage_a/test_r118_ledger_order.py", 1),
  ("R118 item 7: verifier identity (code + declared settings) re-checked after the callback", SD, "ok_dv = self._dv(request_id, kind, receipt_ref, dbind, ids); self._authorise_dv_unchanged()", "ok_dv = self._dv(request_id, kind, receipt_ref, dbind, ids)", "tests/trk_stage_a/test_r118_ledger_order.py", 1),
 ("R118 item 7: typed replay of cutoff", SD, 'not _exact(b.get("cutoff"), probe.pkg["cutoff"])', 'b.get("cutoff") != probe.pkg["cutoff"]', "tests/trk_stage_a/test_r118_ledger_order.py", 1),
]
class _Lines:
    """streams the harness output line by line (a 3 h run must show progress) and relabels the NO_CREDIT cases"""
    def __init__(self, out): self.out, self.buf = out, ""
    def write(self, t):
        self.buf += t
        while "\n" in self.buf: line, self.buf = self.buf.split("\n", 1); self._emit(line)
        return len(t)
    def flush(self): self.out.flush()
    def _emit(self, line):
        f = line.split("\t")
        if len(f) > 2 and f[1] == "STILL_PASSES" and f[0] in NO_CREDIT: f[1] = "REDUNDANT_NO_CREDIT"; f[2] = NO_CREDIT[f[0]]
        self.out.write("\t".join(f) + "\n"); self.out.flush()
CASES += [
 ("R120 item 2: contested intent history makes the older matching row unusable (view)", CLM, 'ints = [copy.deepcopy(p["intent"]) for p in entries if valid(p) and not contested(p)]', 'ints = [copy.deepcopy(p["intent"]) for p in entries if valid(p)]', "tests/trk_stage_a/test_r120_mixed_history.py", 1),
 ("R120 item 2: activity check before the original-intent acknowledgement", OAU, 'if intent_matches(intent, orig): return _inactive(claims, oid) or {', 'if intent_matches(intent, orig): return {', "tests/trk_stage_a/test_r120_mixed_history.py", 1),
 ("R120 item 2: activity check before the EXACT acknowledgement", OAU, 'if st == "EXACT": return _inactive(claims, oid) or {', 'if st == "EXACT": return {', "tests/trk_stage_a/test_r120_mixed_history.py", 1),
 ("R120 item 2: activity check before the write-less (stale writer) acknowledgement", OAU, 'if wrote is None or au == "OBSERVED": return _inactive(claims, oid) or {', 'if wrote is None or au == "OBSERVED": return {', "tests/trk_stage_a/test_r120_mixed_history.py", 1),
 ("R120 item 11: typed association equality (typed `_teq` replaced by untyped ==; the R119 survivor)", "tracker_component/claims.py", 'try: return all(_teq(q[k], ctx[k]) for k in q)', 'try: return all(q[k] == ctx[k] for k in q)', "tests/trk_stage_a/test_r120_mixed_history.py", 1),
]
CASES += [
 ('R120 item 3: historical issuance snapshot compared (manifest_hash)', "stage_a/candidate_s3a/sim_ml_composition.py", ', "manifest_hash": gm.manifest_hash, "generation_id"', ', "generation_id"', "tests/trk_stage_a/test_r120_worker_prepared.py", 1),
 ('R120 item 3: historical issuance snapshot compared (generation_id)', "stage_a/candidate_s3a/sim_ml_composition.py", ', "generation_id": gm.generation_id, "epoch_at_snapshot"', ', "epoch_at_snapshot"', "tests/trk_stage_a/test_r120_worker_prepared.py", 1),
 ('R120 item 3: historical issuance snapshot compared (epoch_at_snapshot)', "stage_a/candidate_s3a/sim_ml_composition.py", ', "epoch_at_snapshot": reg.epoch, "request_start_ts": ft}]}', ', "request_start_ts": ft}]}', "tests/trk_stage_a/test_r120_worker_prepared.py", 1),
 ('R120 item 3: historical issuance snapshot compared (request_start_ts)', "stage_a/candidate_s3a/sim_ml_composition.py", ', "request_start_ts": ft}]}', '}]}', "tests/trk_stage_a/test_r120_worker_prepared.py", 1),
 ("R120 item 3: current eligibility carries the stored record's own validity", "stage_a/candidate_s3a/sim_integrated.py", 'cur["record"] = "ELIGIBLE" if h["status"] != "INCONSISTENT" else', 'cur["record"] = "ELIGIBLE" if True else', "tests/trk_stage_a/test_r120_worker_prepared.py", 1),
 ("R120 item 1/4: the durable proof is repeated after the conditional publication", "stage_a/tracker/row_acceptance.py", 'if getattr(type(self._time), "SIM_DURABLE", False) is True:      # R120 (items 1/4)', 'if False:      # R120 (items 1/4)', "tests/trk_stage_a/test_r120_cas_window.py", 1),
 ('R120 item 7: an independent credit needs a bound approved snapshot entry', "stage_a/candidate_s3a/sim_daily_package.py", 'if dbind is not None and bound_entry is not None and bound_entry in snap0: self._ver.add(key)', 'if dbind is not None: self._ver.add(key)', 'tests/trk_stage_a/test_r120_ledger_snapshot.py', 1),
 ('R120 item 7: the evidence must be in the approved snapshot (a bound entry or the legacy ref)', "stage_a/candidate_s3a/sim_daily_package.py", 'if snap0 is not None and receipt_ref not in snap0 and bound_entry not in snap0: _hold(', 'if False: _hold(', 'tests/trk_stage_a/test_r120_ledger_snapshot.py', 1),
 ('R120 item 7: the entry binds the delivery digest', "stage_a/candidate_s3a/sim_daily_package.py", '"delivery_digest": _h("DBIND", dbind)}.items()))      # R120', '"delivery_digest": "0" * 64}.items()))      # R120', 'tests/trk_stage_a/test_r120_ledger_snapshot.py', 1),
 ('R120 S3: the 14 + 41 history split', "stage_a/candidate_s3a/sim_local_reports.py", 'VARIABLE_HISTORY_COLUMNS = HISTORY_LEAD_COLUMNS + DESTINATION_COLUMNS[26:]', 'VARIABLE_HISTORY_COLUMNS = HISTORY_LEAD_COLUMNS + DESTINATION_COLUMNS[12:]', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: the space form of exact seconds', "stage_a/candidate_s3a/sim_local_reports.py", 'elif len(v) == 19 and v[10] == " ": f = "%Y-%m-%d %H:%M:%S"', 'elif False: f = "%Y-%m-%d %H:%M:%S"', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: a Stream B demand before the setting is effective is not due', "stage_a/candidate_s3a/sim_local_reports.py", 'if x is None or x["revision"] != rv: continue', 'if x is None: x = hist[0]', "tests/trk_stage_a/test_r120_local_reports.py", 1),
 ('R120 S3: a longer cadence is counted from its explicit anchor', "stage_a/candidate_s3a/sim_local_reports.py", '(t < x["anchor"] or (t - x["anchor"]) % (x["interval_minutes"] * 60))', '(t % (x["interval_minutes"] * 60))', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: two settings at one effective time with different content are a conflict', "stage_a/candidate_s3a/sim_local_reports.py", 'if {k: v for k, v in uniq[-1].items() if k != "demands"} != {k: v for k, v in x.items() if k != "demands"}: _hold("SETTING_CONFLICT"', 'if False: _hold("SETTING_CONFLICT"', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ("R120 S3: typed flags (a string such as 'False' is malformed)", "stage_a/candidate_s3a/sim_local_reports.py", 'if type(e) is not dict or _typed(e): return "held"\n    if e.get("produced") is False', 'if type(e) is not dict: return "held"\n    if e.get("produced") is False', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: an active blocker is not current proof', "stage_a/candidate_s3a/sim_local_reports.py", 'bl = [k.upper() for k in BLOCKERS if e.get(k) is True]', 'bl = []', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: verified use needs a real destination row', "stage_a/candidate_s3a/sim_local_reports.py", 'if type(destination_row) is not dict or any(not _s(destination_row.get(k)) or destination_row[k].strip().lower() in PLACEHOLDERS for k in DEST_KEYS): why.append(', 'if False: why.append(', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: an exchanged identity field between FW and ML is reported as SWAPPED', "stage_a/candidate_s3a/sim_local_reports.py", 'if fw[k] == expected["ML"][k] and ml[k] == expected["FW"][k] and expected["FW"][k] != expected["ML"][k]: f = "SWAPPED:" + k', 'if False: f = "SWAPPED:" + k', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: an MR10 link needs its linked evidence', "stage_a/candidate_s3a/sim_local_reports.py", 'if links[n] is not None and not _s(ev.get(n)): withheld.append("EVIDENCE:" + n)', 'if links[n] is not None and False: withheld.append("EVIDENCE:" + n)', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: an ill-typed MR10 link is invalid and withheld', "stage_a/candidate_s3a/sim_local_reports.py", 'if not _link_ok(n, v): invalid.append(n); withheld.append(n); links[n] = None', 'if False: invalid.append(n); withheld.append(n); links[n] = None', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 S3: MR13 withholds both sides of a same-scope overlapping conflict', "stage_a/candidate_s3a/sim_local_reports.py", 'if live(entries[i]) and live(entries[j]): bad.setdefault(i, []).append(j); bad.setdefault(j, []).append(i)', 'pass', 'tests/trk_stage_a/test_r120_local_reports.py', 1),
 ('R120 item 5: a declared P4 needs its independent receipt', "stage_a/candidate_s3a/sim_feed.py", 'if p4 is not None and "P4" not in self._receipts: raise Refusal(', 'if False: raise Refusal(', 'tests/trk_stage_a/test_r120_p4_receipt.py', 1),
 ('R120 item 5: a P4 receipt for an undeclared observation is held', "stage_a/candidate_s3a/sim_feed.py", 'if "P4" in self._receipts: raise Refusal("P4", code="SIM_FEED_P4_RECEIPT_FOR_AN_UNDECLARED', 'if False: raise Refusal("P4", code="SIM_FEED_P4_RECEIPT_FOR_AN_UNDECLARED', 'tests/trk_stage_a/test_r120_p4_receipt.py', 1),
 ('R120 item 5: a P4 admitted without a declaration is held (absence read from the stored observations)', "stage_a/candidate_s3a/sim_feed.py", 'if self._obs_extra.get("P4"): raise Refusal("P4", code="SIM_FEED_P4_ADMITTED', 'if False: raise Refusal("P4", code="SIM_FEED_P4_ADMITTED', 'tests/trk_stage_a/test_r120_p4_receipt.py', 1),
 ('R121 item 6: unresolvable arithmetic is a problem', "stage_a/candidate_s3a/sim_local_reports.py", 'if m is None: P.append("ARITHMETIC_NOT_RESOLVABLE")', 'if False: P.append("ARITHMETIC_NOT_RESOLVABLE")', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 6: the destination must be the expected delivery', "stage_a/candidate_s3a/sim_local_reports.py", 'why.append("DESTINATION_NOT_THE_EXPECTED_DELIVERY")', 'pass', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 6: only current proven-use proof verifies', "stage_a/candidate_s3a/sim_local_reports.py", 'elif proof.get("status") != "proven-use" or proof.get("current") != "CURRENT_PROOF": why.append(', 'elif False: why.append(', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 6: MR10 evidence must resolve to an independent record for the link and value', "stage_a/candidate_s3a/sim_local_reports.py", 'if type(rec) is not dict or rec.get("link") != n or type(rec.get("value")) is not type(links[n]) or rec.get("value") != links[n]: withheld.append(', 'if False: withheld.append(', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 7: evidence is looked up by the full revision+cutoff key only', "stage_a/candidate_s3a/sim_local_reports.py", 'ev = dict(evidence_by_check.get(k) or {}); st = classify(c, ev)', 'ev = dict(evidence_by_check.get(k[:3]) or evidence_by_check.get(k) or {}); st = classify(c, ev)', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 7: a B demand of a superseded revision is not borrowed', "stage_a/candidate_s3a/sim_local_reports.py", 'if x is None or x["revision"] != rv: continue', 'if x is None: continue', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 7: a generator of settings is consumed once', "stage_a/candidate_s3a/sim_local_reports.py", 'settings = list(settings)', 'pass', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 7: a drilldown matches stream, revision and cutoff', "stage_a/candidate_s3a/sim_local_reports.py", 'and h.get("stream") == row["stream"] and h.get("revision") == row["revision"] and h.get("cutoff") == row["cutoff"]', '', "tests/trk_stage_a/test_r121_local_reports.py", 1),
 ('R121 item 3: a store without a transaction holds the atomic append', "stage_a/coordination/object_store_journal.py", 'code="STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD"', 'code="WRONG_CODE"', "tests/trk_stage_a/test_r121_atomic_commit.py", 1),
 ('R121 item 3: the time-proof state is compared inside the transaction', "stage_a/coordination/object_store_journal.py", 'checks = [(hk, etag), (proof.key, pcur[1]), (jk, None)] + ex_etags', 'checks = [(hk, etag), (jk, None)] + ex_etags', "tests/trk_stage_a/test_r121_atomic_commit.py", 1),
]

CASES += [
 ('R122 L3: a transaction write value must be bytes', 'stage_a/storage/txn_contract.py', 'if type(k) is not str or not k or type(d) not in (bytes, bytearray): raise Refusal(repr(k), code="TXN_WRITE_VALUE_NOT_BYTES_HELD")', 'if type(k) is not str or not k or type(d) not in (bytes, bytearray, int): raise Refusal(repr(k), code="TXN_WRITE_VALUE_NOT_BYTES_HELD")', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L3: a duplicate write key is held', 'stage_a/storage/txn_contract.py', 'if k in seen: raise Refusal(k, code="TXN_DUPLICATE_WRITE_KEY_HELD")', 'if False: raise Refusal(k, code="TXN_DUPLICATE_WRITE_KEY_HELD")', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L3: the new generation must differ from the prior', 'stage_a/storage/txn_contract.py', 'if type(b) is not bytes or b == self.prior: raise Refusal(self.key, code="TXN_PROOF_NEW_GENERATION_NOT_DISTINCT_BYTES_HELD")', 'if type(b) is not bytes: raise Refusal(self.key, code="TXN_PROOF_NEW_GENERATION_NOT_DISTINCT_BYTES_HELD")', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L4: the prior generation is re-proved at entry', 'stage_a/coordination/object_store_journal.py', 'if pcur[0] != proof.prior: raise Refusal(proof.key, code="TIME_PROOF_GENERATION_MOVED_RETRY")', 'if False: raise Refusal(proof.key, code="TIME_PROOF_GENERATION_MOVED_RETRY")', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L4: a journal or head key is never a proof key', 'stage_a/coordination/object_store_journal.py', 'if k == hk or k.startswith("head/") or k.startswith("journal/"): raise Refusal(k, code="TXN_PROOF_KEY_IS_A_JOURNAL_KEY_HELD")', 'if False: raise Refusal(k, code="TXN_PROOF_KEY_IS_A_JOURNAL_KEY_HELD")', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L4: the proof state etag is compared inside the transaction', 'stage_a/coordination/object_store_journal.py', 'checks = [(hk, etag), (proof.key, pcur[1]), (jk, None)] + ex_etags', 'checks = [(hk, etag), (jk, None)] + ex_etags', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L4: the continuity marker is etag-compared inside the transaction', 'stage_a/coordination/object_store_journal.py', 'ex_etags.append((k, cur[1]))', 'pass', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L4: an unknown commit is read back from the chain', 'stage_a/coordination/object_store_journal.py', 'if self._landed(rec, proof, new_gen): return rec, "OBSERVED"\n            raise', 'raise', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L3: a store without a transaction holds the strict atomic append', 'stage_a/storage/authority_class.py', 'if not callable(t) or getattr(self._i, "TRANSACTIONAL", False) is not True: raise Refusal("store", code="STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD")', 'if not callable(t): raise Refusal("store", code="STRICT_ATOMIC_COMMIT_STORE_HAS_NO_TRANSACTION_HELD")', 'tests/trk_stage_a/test_r122_atomic_store.py', 1),
 ('R122 L3: the SIM prefix carries the checks', 'stage_a/storage/authority_class.py', 'return t([(_PREFIX + k, e) for k, e in c], [(_PREFIX + k, d) for k, d in w])', 'return t([(k, e) for k, e in c], [(_PREFIX + k, d) for k, d in w])', 'tests/trk_stage_a/test_r124_prefix.py', 1),
 ('R122 L3: the strict acceptance holds for the split time source', 'stage_a/tracker/row_acceptance.py', 'if not atomic and not AT.legacy_scope_active(getattr(self._time, "legacy_scope", None)): raise Refusal(row_hash, code="STRICT_ROW_ACCEPTANCE_REQUIRES_THE_ATOMIC_TIME_PROOF_HELD")', 'if False: raise Refusal(row_hash, code="STRICT_ROW_ACCEPTANCE_REQUIRES_THE_ATOMIC_TIME_PROOF_HELD")', 'tests/trk_stage_a/test_r122_row_acceptance.py', 1),
 ('R122 L6: the full P4 declaration is compared before derivation', 'stage_a/candidate_s3a/sim_feed.py', 'if raw != ("x=%r;y=%r;%s" % (float(p4[0]), float(p4[1]), tag)).encode() or av != int(p4[2]): raise Refusal("P4", code=bad)', 'if False: raise Refusal("P4", code=bad)', 'tests/trk_stage_a/test_r122_p4_declaration.py', 1),
 ('R122 L6: the declared timeframe label is compared', 'stage_a/candidate_s3a/sim_feed.py', 'if len(p4) > 3 and ft.get("timeframe") != p4[3]: raise Refusal("P4", code=bad)', 'pass', 'tests/trk_stage_a/test_r122_p4_declaration.py', 1),
 ('R122 L9: a later stage revalidates the earlier credited stages', 'stage_a/candidate_s3a/sim_daily_package.py', 'if snap0 is not None: self._predecessors_current(request_id, kind, want, snap0)', 'pass', 'tests/trk_stage_a/test_r122_ledger_current.py', 1),
 ('R122 L9: credit is counted only while the entry is still approved', 'stage_a/candidate_s3a/sim_daily_package.py', 'return {k for k in keys if self._bound_now(request_id, k[1]) in snap}', 'return keys', 'tests/trk_stage_a/test_r122_ledger_current.py', 1),
 ('R122 L9: a saved claim is not promoted by a later replay', 'stage_a/candidate_s3a/sim_daily_package.py', 'if key in self._ver and _recorded not in (None, "INDEPENDENT"): self._ver.discard(key); self._nosnap.add(key)', 'pass', 'tests/trk_stage_a/test_r122_ledger_current.py', 1),
 ('R122 L9: the entry binds the ordered actual stage ids', 'stage_a/candidate_s3a/sim_daily_package.py', 'sid = tuple(r["ids"] if ids is None else ids)', 'sid = tuple(r["ids"])', 'tests/trk_stage_a/test_r122_ledger_current.py', 1),
 ('R122 L8: the recipient observes only the stored outcome', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if ent is None or stored is None or DF.encode(stored) != DF.encode(ent):', 'if ent is None:', 'tests/trk_stage_a/test_r122_consumer_evidence.py', 1),
 ('R122 L8: FW use is withheld, never inferred from the receive', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'stages = ["dispatched", "acknowledged", "received"] + (["used"] if use else [])', 'stages = ["dispatched", "acknowledged", "received", "used"]', 'tests/trk_stage_a/test_r122_consumer_evidence.py', 1),
 ('R122 L8: the receipt verifier compares the recipient record', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'return r is not None and r["ref"] == ref and tuple(ids) == tuple(r["ids"])', 'return True', 'tests/trk_stage_a/test_r122_consumer_evidence.py', 1),
 ('R122 L11: the authorised parents are compared in order', 'stage_a/candidate_s3a/sim_local_reports.py', 'if row["Raw parent IDs"].split(",") != rq["parents"]:', 'if False:', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L11: a candle close after creation is refused', 'stage_a/candidate_s3a/sim_local_reports.py', 'elif created is not None and cc > created:', 'elif False:', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L11: a proof must be for this delivery', 'stage_a/candidate_s3a/sim_local_reports.py', 'if type(proof.get(k)) is not type(identity[k]) or proof.get(k) != identity[k] or (k in', 'if False or (k in', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L11: MR10 evidence equality is typed', 'stage_a/candidate_s3a/sim_local_reports.py', 'or type(rec.get("value")) is not type(links[n]) or rec.get("value") != links[n]', 'or rec.get("value") != links[n]', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L12: not produced contradicts a use or receipt', 'stage_a/candidate_s3a/sim_local_reports.py', 'if e.get("produced") is False and (e.get("use_confirmed") is True or e.get("display_confirmed") is True or _rec(e)): return "held"', 'pass', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L12: evidence for a future check is no proof', 'stage_a/candidate_s3a/sim_local_reports.py', 'if c["check"] > now and (_rec(ev)', 'if False and (_rec(ev)', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L12: a punctuation-only receipt is not a receipt', 'stage_a/candidate_s3a/sim_local_reports.py', 'any(ch.isalnum() for ch in v) and ', '', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L12: an exclusion at the query start is the first excluded check', 'stage_a/candidate_s3a/sim_local_reports.py', 'if pre is not None and pre["included"]: last_incl = start - 900', 'pass', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L12: a revision never borrows another revision exclusion', 'stage_a/candidate_s3a/sim_local_reports.py', 'if rv == row["revision"]]', 'if True]', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L12: a B demand keeps its recorded cutoff', 'stage_a/candidate_s3a/sim_local_reports.py', '"revision": x["revision"], "cutoff": co, "interval_minutes": None})', '"revision": x["revision"], "cutoff": x["cutoff"], "interval_minutes": None})', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
 ('R122 L12: one leading BOM is removed on import', 'stage_a/candidate_s3a/sim_local_reports.py', 'if type(text) is str and text.startswith("\\ufeff"): text = text[1:]', 'pass', 'tests/trk_stage_a/test_r122_local_reports.py', 1),
]
CASES += [
 ('R123 S1: the burned attempt times make the retry strictly later', 'stage_a/candidate_s3a/sim_attempt_time.py', 'n = max([st["last"]] + [b for b in burned if _int(b)]) + 1', 'n = st["last"] + 1', 'tests/trk_stage_a/test_r123_atomic_retry.py', 1),
 ('R123 S1: the state must equal the witnessed high water', 'stage_a/candidate_s3a/sim_attempt_time.py', 'if last != (self.start if hw is None else hw): raise Refusal(', 'if False: raise Refusal(', 'tests/trk_stage_a/test_r123_atomic_continuity.py', 1),
 ('R123 S1: the generation must equal the witness count', 'stage_a/candidate_s3a/sim_attempt_time.py', 'if st["generation"] != n: raise Refusal(', 'if False: raise Refusal(', 'tests/trk_stage_a/test_r123_atomic_continuity.py', 1),
 ('R123 S1: the abandoned candidate is burned before the commit', 'stage_a/tracker/row_acceptance.py', 'seen.add(t)      # R123', 'pass      # R123', 'tests/trk_stage_a/test_r123_atomic_retry.py', 1),
 ('R123 S2: the owning result must carry the frozen value', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if repr(struct.unpack(">d", bits)[0]) != req["values"][i]: return', 'if False: return', 'tests/trk_stage_a/test_r123_consumer_value.py', 1),
 ('R123 S2: the frozen request must be for this side', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if req is None or req["side"] != kind: self._miss(kind, request_id, MISSING_FROZEN); return ()', 'if req is None: self._miss(kind, request_id, MISSING_FROZEN); return ()', 'tests/trk_stage_a/test_r123_consumer_value.py', 1),
 ('R123 S3: the whole authorised identity is compared', 'stage_a/candidate_s3a/sim_local_reports.py', 'if row[col] != rq[k]: out.append(code + "_NOT_THE_AUTHORISED_" + code)', 'if False: out.append(code)', 'tests/trk_stage_a/test_r123_local_reports.py', 1),
 ('R123 S3: the delivered Sample value is the proven sample', 'stage_a/candidate_s3a/sim_local_reports.py', '("Sample value", identity["sample"])', '("Sample value", destination_row.get("Sample value"))', 'tests/trk_stage_a/test_r123_local_reports.py', 1),
 ('R123 S3: the delivered Status is proven use', 'stage_a/candidate_s3a/sim_local_reports.py', '("Status", "proven-use")', '("Status", destination_row.get("Status"))', 'tests/trk_stage_a/test_r123_local_reports.py', 1),
 ('R123 S3: MR10 record of another requester', 'stage_a/candidate_s3a/sim_local_reports.py', 'elif rec.get("requester") is not None and rq0 is not None and rec.get("requester") != rq0: withheld.append(', 'elif False: withheld.append(', 'tests/trk_stage_a/test_r123_local_reports.py', 1),
 ('R123 S3: MR10 record of another request id', 'stage_a/candidate_s3a/sim_local_reports.py', 'elif rec.get("request_id") is not None and rid0 is not None and rec.get("request_id") != rid0: withheld.append(', 'elif False: withheld.append(', 'tests/trk_stage_a/test_r123_local_reports.py', 1),
 ('R123 S3: MR10 strict scope needs order, requester, request id', 'stage_a/candidate_s3a/sim_local_reports.py', 'elif strict_scope and any(rec.get(k) is None for k in ("order", "requester", "request_id")): withheld.append(', 'elif False: withheld.append(', 'tests/trk_stage_a/test_r123_local_reports.py', 1),
]
CASES += [      # R124: each removes ONLY its guard on the isolated copy; the named permanent test must fail by ASSERTION and pass again on restoration
 ("R124 S1-1: Stream B is not requested by ML", "stage_a/composer/request_record.py", 'if rec["REQUESTER_TYPE"] == "MACHINE_LEARNING": raise Refusal(', 'if False: raise Refusal(', "tests/trk_stage_a/test_r124_intent_authority.py", 1),
 ("R124 S1-1: Stream B target is Forward Walk", "stage_a/composer/request_record.py", 'if rec["TARGET_CONSUMER"] != "FORWARD_WALK": raise Refusal(', 'if False: raise Refusal(', "tests/trk_stage_a/test_r124_intent_authority.py", 1),
 ("R124 S1-2: the owning result identity equals the frozen request identity", "stage_a/candidate_s3a/sim_consumer_evidence.py", 'if entry_identity_of(ent) != req.get("entry_identity"): return', 'if False: return', "tests/trk_stage_a/test_r124_consumer_binding.py", 1),
 ("R124 S1-2: a frozen request without an entry identity is held", "stage_a/candidate_s3a/sim_consumer_evidence.py", 'or any(type(entry_identity[k]) is not str or not entry_identity[k] for k in ENTRY_IDENTITY_KEYS): _hold(', 'or False: _hold(', "tests/trk_stage_a/test_r124_replay_commit.py", 1),
 ("R124 S1-2: standalone observation needs an issued request", "stage_a/candidate_s3a/sim_consumer_evidence.py", 'if self.issued(request_id) is None: self._miss(kind, request_id, MISSING_ISSUED); return ()', 'pass', "tests/trk_stage_a/test_r124_consumer_binding.py", 1),
 ("R124 S1-3: the recipient derives stages only from the route's committed leg (idempotent replay call)", "stage_a/candidate_s3a/sim_route.py", 'if callable(lc): lc(k, leg["receipt"], stored)', 'pass', "tests/trk_stage_a/test_r124_replay_commit.py", 1),
 ("R124 S1-3: the recipient commit follows the committed leg (fresh call)", "stage_a/candidate_s3a/sim_route.py", 'if callable(lc): lc(k, old["legs"][k]["receipt"], stored)', 'pass', "tests/trk_stage_a/test_r124_consumer_binding.py", 1),
 ("R124 S1-4: demand is the effective manifest", "stage_a/candidate_s3a/sim_daily_package.py", '!= want or set(demand) != set(want)): _hold("DEMAND_NOT_THE_EFFECTIVE_MANIFEST_HELD")', '!= want and False): _hold("DEMAND_NOT_THE_EFFECTIVE_MANIFEST_HELD")', "tests/trk_stage_a/test_r124_obligations.py", 1),
 ("R124 S1-4: required is the effective manifest", "stage_a/candidate_s3a/sim_daily_package.py", 'for k, m in manifest.items()}): _hold("REQUIRED_NOT_THE_EFFECTIVE_MANIFEST_HELD")', 'for k, m in manifest.items()} and False): _hold("REQUIRED_NOT_THE_EFFECTIVE_MANIFEST_HELD")', "tests/trk_stage_a/test_r124_obligations.py", 1),
 ("R124 S1-4: optional HELD_FEATURE needs an approved exclusion", "stage_a/candidate_s3a/sim_daily_package.py", 'if r_["variable_definition_id"] in m["optional"] and r_["status"] == "HELD_FEATURE": _hold(', 'if False: _hold(', "tests/trk_stage_a/test_r124_obligations.py", 1),
 ("R124 S1-4: a request never omits a required obligation", "stage_a/candidate_s3a/sim_daily_package.py", 'if ob is not None and any(i not in ids for i in ob): _hold(', 'if False: _hold(', "tests/trk_stage_a/test_r124_obligations.py", 1),
 ("R124 S3: the delivered row must carry and match Route", "stage_a/candidate_s3a/sim_local_reports.py", '("Route", identity["route"]), ("Dispatch cadence", identity["cadence"]), ("Selection revision", identity["revision"])):', '("Dispatch cadence", identity["cadence"]), ("Selection revision", identity["revision"])):', "tests/trk_stage_a/test_r124_reports.py", 1),
 ("R124 S3: the delivered row must carry and match Status and Sample value", "stage_a/candidate_s3a/sim_local_reports.py", 'for col, want in (("Status", "proven-use"), ("Sample value", identity["sample"]), ', 'for col, want in (', "tests/trk_stage_a/test_r124_reports.py", 1),
 ("R124 S3: one receipt is not current proof for several checks", "stage_a/candidate_s3a/sim_local_reports.py", 'len(users.get(ev["receipt"], ())) > 1 and cur == "CURRENT_PROOF"', 'False and cur == "CURRENT_PROOF"', "tests/trk_stage_a/test_r124_reports.py", 1),
 ("R124 S3: Stream B settings are Forward Walk only", "stage_a/candidate_s3a/sim_local_reports.py", 'if x["stream"] == "B" and x.get("recipient") != "FW": return False', 'pass', "tests/trk_stage_a/test_r124_reports.py", 1),
 ("R124 S3: a demand time is an int", "stage_a/candidate_s3a/sim_local_reports.py", 'if any(type(t) is not int for t in x.get("demands", ())): return False', 'pass', "tests/trk_stage_a/test_r124_reports.py", 1),
]
CASES += [      # R125: each removes ONLY its guard on the isolated copy; the named permanent test must fail by ASSERTION and pass again on restoration
 ('R125 S1-4: a stage is re-proved from the current chain before it is credited', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if not self.chain_ok(request_id, "received"):', 'if False:', 'tests/trk_stage_a/test_r125_evidence_chain.py', 1),
 ('R125 S1-4: several raw outcomes are never silently resolved to the first', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if len({x["outcome"] for x in raws}) != 1 or self.raw_coherent(request_id) is None:', 'if False:', 'tests/trk_stage_a/test_r125_evidence_chain.py', 1),
 ('R125 S1-4: commit(stored=None) selects nothing', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if stored is None: self._miss(', 'if False: self._miss(', 'tests/trk_stage_a/test_r125_evidence_chain.py', 1),
 ('R125 S1-4: a conflicting put_if_absent is a hold', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if have != rec: self._miss(kind, request_id, "CONFLICTING_STAGE_RECORD:" + st); return ()', 'pass', 'tests/trk_stage_a/test_r125_evidence_chain.py', 1),
 ('R125 S1-5: the approved wire mapping must resolve the entry identity', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if len(ids) == 1 and self._wires(ids[0]) != entry_identity: _hold(', 'if False: _hold(', 'tests/trk_stage_a/test_r125_wire_binding.py', 1),
 ('R125 S1-3: the solo ML feed must prove use from the standalone record', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'use = raws[0]["use"] and not (kind == "ML" and self.standalone_must_prove_use)', 'use = raws[0]["use"]', 'tests/trk_stage_a/test_r125_settlement_effects.py', 1),
 ('R125 S1-1: the Core state is re-read before every effect', 'stage_a/candidate_s3a/sim_feed.py', 'self._recheck_receipts(len(self.steps), where); self._recheck_blocked(where)', 'self._recheck_receipts(len(self.steps), where)', 'tests/trk_stage_a/test_r125_settlement_effects.py', 1),
 ('R125 S1-1: the Core state is re-read before every dependent effect (each kind)', 'stage_a/candidate_s3a/sim_feed.py', 'self._recheck_blocked(where + "_" + kind)', 'None', 'tests/trk_stage_a/test_r125_settlement_effects.py', 1),
 ('R125 S2: a Stream B requester is resolved before the order is issued', 'stage_a/composer/order_authority.py', 'if why: return {"status": "REVIEW_REQUIRED", "reasons": why, "order_id": None}', 'pass', 'tests/trk_stage_a/test_r125_requester_authority.py', 1),
 ('R125 S2: the strict recipient serves only manifest-built packages', 'stage_a/candidate_s3a/sim_consumer_evidence.py', '_hold("PACKAGE_NOT_BUILT_FROM_THE_EFFECTIVE_MANIFEST_HELD", str(request_id))', 'None', 'tests/trk_stage_a/test_r125_manifest.py', 1),
 ('R125 S2: a non-list obligation is a typed per-side hold', 'stage_a/candidate_s3a/sim_daily_package.py', ' or any(type(m[k]) not in (list, tuple) or any(type(i) is not str or not i for i in m[k]) for k in m): _hold("MANIFEST_MALFORMED_HELD")      # R125', ': _hold("MANIFEST_MALFORMED_HELD")      # R125', 'tests/trk_stage_a/test_r125_manifest.py', 1),
 ('R125 S3: the identity columns are compared with the expected record', 'stage_a/candidate_s3a/sim_local_reports.py', 'for col in IDENTITY_COLUMNS:', 'for col in ():', 'tests/trk_stage_a/test_r125_reports.py', 1),
 ('R125 S3: the report lists a one-shot iterator once', 'stage_a/candidate_s3a/sim_local_reports.py', 'try: checks = list(checks)', 'try: pass', 'tests/trk_stage_a/test_r125_reports.py', 1),
 ('R125 S3: receipt reuse counts all supplied evidence', 'stage_a/candidate_s3a/sim_local_reports.py', 'for k_, e_ in (evidence_by_check.items() if type(evidence_by_check) is dict else ()):', 'for k_, e_ in ():', 'tests/trk_stage_a/test_r125_reports.py', 1),
 ('R125 S3: the report row carries the route', 'stage_a/candidate_s3a/sim_local_reports.py', '"route": c["stream"], "cadence"', '"cadence"', 'tests/trk_stage_a/test_r125_reports.py', 1),
]

CASES += [      # R126: each removes ONLY its guard on the isolated copy; the named permanent test must fail by ASSERTION and pass again on restoration
 ('R126 S1: a clock earlier than the availability is a held decision, never fresh', 'stage_a/candidate_s3a/sim_feed.py', 'if now < int(av): self._quarantine_clock(bar, "DECISION_CLOCK_BEFORE_AVAILABILITY")', 'if False: self._quarantine_clock(bar, "DECISION_CLOCK_BEFORE_AVAILABILITY")', 'tests/trk_stage_a/test_r126_decision_clock.py', 1),
 ('R126 S1: a malformed decision clock is held', 'stage_a/candidate_s3a/sim_feed.py', 'if type(now) is not int or now < 0: self._quarantine_clock(bar, "DECISION_CLOCK_MALFORMED"); raise Refusal(bar, code="SIM_FEED_DECISION_CLOCK_MALFORMED_HELD")', 'now = int(now) if type(now) in (str, bool) else now', 'tests/trk_stage_a/test_r126_decision_clock.py', 1),
 ('R126 S1: a missing decision clock is held', 'stage_a/candidate_s3a/sim_feed.py', 'if not callable(ck): self._quarantine_clock(bar, "DECISION_CLOCK_MISSING")', 'if False: self._quarantine_clock(bar, "DECISION_CLOCK_MISSING")', 'tests/trk_stage_a/test_r126_decision_clock.py', 1),
 ('R126 S3: contradictory raw observations remove current credit', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'return None if any(len(v) != 1 for v in g.values()) else {k: next(iter(v)) for k, v in g.items()}', 'return {k: sorted(v)[0] for k, v in g.items()}', 'tests/trk_stage_a/test_r126_replay_conflicts.py', 1),
 ('R126 S3: a used stage needs the raw use proof', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if st == "used" and g[1] is not True: return False', 'if False: return False', 'tests/trk_stage_a/test_r126_replay_conflicts.py', 1),
 ('R126 S3: the standalone owner claim must still exist', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if not solo or solo[0].get("request_id") != request_id or solo[0].get("outcome") != rec.get("outcome"): return False', 'pass', 'tests/trk_stage_a/test_r126_replay_conflicts.py', 1),
 ('R126 S3: a conflicting solo record is a hold', 'stage_a/candidate_s3a/sim_consumer_evidence.py', 'if prev and prev[0].get("outcome") != dig: self._miss("ML", request_id, "CONFLICTING_SOLO_RECORD"); return ()', 'pass', 'tests/trk_stage_a/test_r126_replay_conflicts.py', 1),
 ('R126 S4: an omitted identity column is a hold', 'stage_a/candidate_s3a/sim_local_reports.py', 'if not _s(v) or v.strip().lower() in PLACEHOLDERS: why.append(tag + "_MISSING"); continue', 'if not _s(v) or v.strip().lower() in PLACEHOLDERS: continue', 'tests/trk_stage_a/test_r126_reports.py', 1),
 ('R126 S4: the delivered clock must be the proven clock', 'stage_a/candidate_s3a/sim_local_reports.py', 'and (_utc_text(idn[CLOCK_COLUMNS[col]]) is None or v != _utc_text(idn[CLOCK_COLUMNS[col]])): why.append(tag + "_NOT_THE_PROVEN_CLOCK")', 'and False: why.append(tag + "_NOT_THE_PROVEN_CLOCK")', 'tests/trk_stage_a/test_r126_reports.py', 1),
 ('R126 S4: the delivered series must be the proven series', 'stage_a/candidate_s3a/sim_local_reports.py', 'and v != ser[SERIES_COLUMNS[col]]: why.append(tag + "_NOT_THE_PROVEN_SERIES")', 'and False: why.append(tag + "_NOT_THE_PROVEN_SERIES")', 'tests/trk_stage_a/test_r126_reports.py', 1),
 ('R126 S4: the destination must be the proven recipient', 'stage_a/candidate_s3a/sim_local_reports.py', 'if type(ser) is tuple and len(ser) == 4 and destination_row.get("Destination") != ser[0]: why.append("DESTINATION_NOT_THE_PROVEN_RECIPIENT")', 'pass', 'tests/trk_stage_a/test_r126_reports.py', 1),
 ('R126 S2: a conflicting tick under one source sequence is recorded, not stored', 'stage_a/candidate_s3a/sim_tick_journal.py', 'c.execute("INSERT INTO conflicts(instrument, src_seq, kept, offered) VALUES(?,?,?,?)", (instrument, src_seq, row[0], eid)); self._bump(c, "conflicts"); c.execute("COMMIT"); return "CONFLICT"', 'self._bump(c, "retries"); c.execute("COMMIT"); return "RETRY"', 'tests/trk_stage_a/test_r126_tick_journal.py', 1),
 ('R126 S2: a full journal is an explicit hold', 'stage_a/candidate_s3a/sim_tick_journal.py', 'if self.capacity is not None and c.execute("SELECT COUNT(*) FROM ticks").fetchone()[0] >= self.capacity:', 'if False:', 'tests/trk_stage_a/test_r126_tick_journal.py', 1),
]

CASES += [      # R127: each removes ONLY its guard on the isolated copy; the named permanent test must fail by ASSERTION and pass again on restoration
 ('R127 S1: receipt recheck reads the Core current selection (admitted bars)', 'stage_a/candidate_s3a/sim_feed.py', 'raw, cav = self._current_selection(bar, m[0][0], av)', 'raw, cav = m[0][0], av', 'tests/trk_stage_a/test_r127_selected_version.py', 1),
 ('R127 S1: receipt recheck reads the Core current selection (P4)', 'stage_a/candidate_s3a/sim_feed.py', 'raw4, av4 = self._current_selection("P4", m[0][0], int(p4[2]))', 'raw4, av4 = m[0][0], int(p4[2])', 'tests/trk_stage_a/test_r127_selected_version.py', 1),
 ('R127 S2: receipt/clock reason history requires an independent reproof', 'stage_a/core/tracker_core.py', 'if not any(r.startswith(self.REPROOF_PREFIXES) for r in hist): return', 'return', 'tests/trk_stage_a/test_r127_reactivation.py', 1),
 ('R127 S2: the reproof must match the current payload digest and contract', 'stage_a/core/tracker_core.py', 'if not ok: raise Refusal(subject, code=code)', 'pass', 'tests/trk_stage_a/test_r127_reactivation.py', 1),
 ('R127 S3: stored tick fields are re-derived before a retry is credited', 'stage_a/candidate_s3a/sim_tick_journal.py', 'if _eid_of(instrument, src_seq, *row[1:7]) != row[0]: self._bump(c, "quarantined"); c.execute("COMMIT"); _hold("ROW_DIGEST_MISMATCH", instrument)', 'pass', 'tests/trk_stage_a/test_r127_tick_recovery.py', 1),
 ('R127 S3: every read re-derives the row digest before use', 'stage_a/candidate_s3a/sim_tick_journal.py', 'if _eid_of(instrument, r[0], *r[1:7]) != r[8]: _hold("ROW_DIGEST_MISMATCH", "%s:%d" % (instrument, r[0]))', 'pass', 'tests/trk_stage_a/test_r127_tick_recovery.py', 1),
 ('R127 S3: non-finite numbers are typed holds', 'stage_a/candidate_s3a/sim_tick_journal.py', 'or (type(v) is float and not math.isfinite(v))', '', 'tests/trk_stage_a/test_r127_tick_recovery.py', 1),
 ('R127 S3: times beyond the representable bound are typed holds', 'stage_a/candidate_s3a/sim_tick_journal.py', 'or not 0 <= time_msc < MAX_MSC', '', 'tests/trk_stage_a/test_r127_tick_recovery.py', 1),
 ('R127 S7: the expected record must equal the proven identity', 'stage_a/candidate_s3a/sim_local_reports.py', 'if type(expected) is dict and expected.get(col) != want: why.append("DESTINATION_" + col.upper().replace(" ", "_") + "_EXPECTED_NOT_THE_PROVEN_ONE")', 'pass', 'tests/trk_stage_a/test_r127_reports.py', 1),
 ('R127 S7: an unrepresentable instant is a typed hold', 'stage_a/candidate_s3a/sim_local_reports.py', 'except (OverflowError, OSError, ValueError): return None', 'except (OverflowError, OSError, ValueError): return "1970-01-01T00:00:00Z"', 'tests/trk_stage_a/test_r127_reports.py', 1),
]

def _main(only=None):
    import contextlib
    with contextlib.redirect_stdout(_Lines(sys.stdout)): H.main(only)
H.CASES = CASES
if __name__ == "__main__": _main(sys.argv[1] if len(sys.argv) > 1 else None)

