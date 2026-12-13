"""R25 mutants for the code changed in R25 B1-B5 only. Author-run; a surviving mutant is a finding. Older sweeps are not re-run."""
import subprocess, sys, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parents[2]
TC = "stage_a/core/tracker_core.py"; RV = "stage_a/tracker/reverification.py"; TF = "stage_a/core/time_family.py"; VR = "stage_a/tracker/verification/verification_result.py"
SV = "stage_a/tracker/verification/stateful_verifier.py"; IH = "stage_a/tracker/verification/independent_hashing.py"; EN = "stage_a/health/envelope.py"
M = [
 (SV, '    chk("materialization_hash_recomputed", materialization_digest(record, enc_bytes) == record["materialization_hash"])', '    chk("materialization_hash_recomputed", True)'),
 (IH, 'if k != "materialization_hash"}', 'if k not in ("materialization_hash", "probe_batch")}'),
 (IH, '_D_MATERIALIZATION = "SALIX_MATERIALIZATION_V1"', '_D_MATERIALIZATION = "SALIX_MATERIALIZATION_V2"'),
 (RV, '    if got != want: raise Refusal', '    if False: raise Refusal'),
 (RV, 'want = SIMULATION if core.simulation else QUALIFIED', 'want = got'),
 (RV, 'evidence_class=COMPOSED_RECOMPUTATION, result=res, token=token, **({} if ex is None', 'evidence_class=COMPOSED_RECOMPUTATION, result=None, token=token, **({} if ex is None'),          # R57 amendment 8: reverify_manifest and reverify_pinned share ONE prototype writer (_record_prototype), so their two earlier mutants are this one
 (TC, 'if result is None: raise Refusal("composed evidence needs the verifier result"', 'if False: raise Refusal("composed evidence needs the verifier result"'),
 (TC, 'if not result_is_self_consistent(result): raise', 'if False: raise'),
 (TC, 'result.scope != SCOPE_MATERIALIZATION or ', ''),
 (TC, 'verifier_id != COMPOSED_VERIFIER_ID or ', ''),
 (TC, ' or result_digest != result.result_hash', ''),
 (TC, 'dict(result.subject).get("expect_scope_key") != subject or ', ''),
 (TC, 'l2_requirement != "REQUIRED" or (l1, l2_status) != split_levels(result)', 'l2_requirement != "REQUIRED"'),
 (TC, 'elif result is not None: raise Refusal', 'elif False: raise Refusal'),
 (VR, 'return make_result(result.status, result.scope, dict(result.subject), result.checks, result.reasons).result_hash == result.result_hash', 'return True'),
 (TF, 'if pid in seen and seen[pid][0] != asof: raise', 'if False: raise'),
 (TF, 'if len(tied) > 1: return', 'if False: return'),
 (TF, 'if c is True and parent_visible_asof(a, query_asof)', 'if parent_visible_asof(a, query_asof)'),
 (TF, 'top = max(vis.values())', 'top = min(vis.values())'),
 (EN, 'key = (e["PRODUCER_ID"], subject, e.get("SUBJECT_VERSION_OR_HASH"))', 'key = (e["PRODUCER_ID"], si["AUTHORITY_STATE"], si["INSTRUMENT_ID"], e.get("SUBJECT_VERSION_OR_HASH"))'),
 (EN, 'json.dumps(si, sort_keys=True, allow_nan=False)', 'json.dumps(si, allow_nan=False)'),
 (EN, 'json.dumps(si, sort_keys=True, allow_nan=False)', 'json.dumps(si, sort_keys=True)'),
 (EN, 'e.get("SUBJECT_VERSION_OR_HASH"))\n', '0)\n'),
 (TC, 'if t is None: raise Refusal(c["task_origin"], code="REVIEW_TASK_NOT_BOUND")', 'pass'),
 (TC, 'if c["framing_hash"] != t["framing_hash"] or c["context_hash"] != t["context_hash"]: raise', 'if c["framing_hash"] != t["framing_hash"]: raise'),
 (TC, 'if sorted(c["forbidden_inputs"]) != sorted(t["forbidden_inputs"]): raise', 'if False: raise'),
 (TC, 'if used: raise Refusal(",".join(sorted(used)), code="REVIEW_FORBIDDEN_INPUT_USED")', 'pass'),
 (TC, 'raise Refusal(c["finding_id"], code="FINDING_ID_REUSED")', 'return None, ("FINDING", dict(c))'),
 (TC, 'raise Refusal(finding["finding_id"], code="FINDING_ID_REUSED")', 'break'),
 (TC, 'raise Refusal(task["task_origin"], code="REVIEW_TASK_REBOUND")', 'return None, ("REVIEW_TASK", dict(task))'),
 (TC, 'or not c["evidence_refs"]:', ':'),
 ("stage_a/tracker/reverify_scheduler.py", 'if b is None: out.append(PassItem(subject, trigger, "UNBOUND")); continue', 'if b is None: continue'),
 ("stage_a/tracker/reverify_scheduler.py", '.key() != subject:', '.key() == subject:'),
 ("stage_a/tracker/reverify_scheduler.py", 'if n >= max_items:', 'if n > max_items:'),
 ("stage_a/tracker/reverify_scheduler.py", '        token = core.request_reverification(subject, trigger)\n        res, pin', '        token = None\n        res, pin'),
 ("stage_a/tracker/reverify_scheduler.py", 'enumerate(core.due_for_reverification(list(subjects), now, {k: b[0].feature_version for k, b in bindings.items()}))', 'enumerate([(s, "ABSENT") for s in subjects])'),
 ("stage_a/tracker/reverify_scheduler.py", 'or max_items < 1: raise', ': pass; raise'),
 ("stage_a/tracker/reverify_scheduler.py", 'except Refusal as e:', 'except KeyError as e:'),
 ("stage_a/gateway/contracts.py", 'if (b.feature_id, b.feature_version, instrument_id, timeframe_id)', 'if False and (b.feature_id, b.feature_version, instrument_id, timeframe_id)') if False else ("stage_a/gateway/contracts.py", '!= (entry.feature_id, entry.feature_version, instrument_id, timeframe_id): return nd("HEALTH_BINDING_MISMATCH")', '!= (b.feature_id, b.feature_version, b.instrument_id, b.timeframe_id): return nd("HEALTH_BINDING_MISMATCH")'),
 (TC, 'if binding is not None and getattr(binding, "feature_version", None) != version: raise', 'if False: raise'),
 (TC, ' or (l1, l2_status) != split_levels(result)', ''),
 (VR, 'if result.status == FAIL and (l1, l2) == ("PASS", "PASS"): return "FAIL", "FAIL"', 'pass'),
 (VR, 'if result.status == PASS and not PASS_PROFILE <= set(names): return "FAIL", "UNAVAILABLE"', 'pass'),
 (VR, 'or result.status not in (PASS, FAIL): return', ': return') if False else (VR, ' or result.status not in (PASS, FAIL): return "FAIL", "UNAVAILABLE"', ': return "FAIL", "UNAVAILABLE"'),
 (TC, '.rsplit("/", 1)[-1] != version):', '.rsplit("/", 1)[-1] == version):'),
 (TC, 'and h["version"] != versions[s]', 'and False'),
 ("stage_a/tracker/reverify_scheduler.py", '{k: b[0].feature_version for k, b in bindings.items()}', 'None'),
 (TF, 'if pid in seen and seen[pid][1] != complete: raise', 'if False: raise'),
 ("stage_a/tracker/evidence_truth.py", 'if not claim.evidence_refs: return Verdict(INVALID, ("NO_EVIDENCE_REFERENCED",))', 'pass'),
 ("stage_a/tracker/evidence_truth.py", 'if e.revoked: bad.append', 'if False: bad.append'),
 ("stage_a/tracker/evidence_truth.py", 'if not e.current: bad.append', 'if False: bad.append'),
 ("stage_a/tracker/evidence_truth.py", 'if e.available_at > now or now - e.available_at > e.max_age or e.max_age <= 0: bad.append', 'if now - e.available_at > e.max_age: bad.append'),
 ("stage_a/tracker/evidence_truth.py", '("BATTERY", e.battery, claim.battery), ', ''),
 ("stage_a/tracker/evidence_truth.py", '("DEPENDENCIES", tuple(e.dependencies), tuple(claim.dependencies)), ', ''),
 ("stage_a/tracker/evidence_truth.py", '("APPROVAL", e.approval_state, claim.required_approval)', '("APPROVAL", claim.required_approval, claim.required_approval)'),
 ("stage_a/tracker/evidence_truth.py", 'if e.ref != ref: bad.append("EVIDENCE_REF_MISMATCH:" + ref); continue', 'pass'),
 ("stage_a/tracker/evidence_truth.py", 'if spec.direction != "CAUSAL": r.append', 'if False: r.append'),
 ("stage_a/tracker/evidence_truth.py", 'if spec.fit_window_end > spec.fit_permitted_until: r.append', 'if False: r.append'),
 ("stage_a/tracker/evidence_truth.py", 'if spec.fit_window_end >= spec.asof: r.append', 'if spec.fit_window_end > spec.asof: r.append'),
 ("stage_a/tracker/evidence_truth.py", 'if spec.missingness_observable is not True or not', 'if not'),
 ("stage_a/tracker/reverification.py", 'store.put_if_absent(k, canonical_bytes(rec)); got = store.get(k)', 'store.put_if_match(k, canonical_bytes(rec), 0) if False else None; got = (canonical_bytes(rec),)'),
 ("stage_a/tracker/reverification.py", 'got = store.get(k); state = "PINNED_EXISTING"\n    if got is None:', 'got = None; state = "PINNED_EXISTING"\n    if got is None:'),
 ("stage_a/tracker/reverification.py", 'except (ValueError, UnicodeDecodeError): rec = {}', 'except (ValueError, UnicodeDecodeError): rec = rec'),
 ("stage_a/tracker/reverification.py", 'rec = rec if isinstance(rec, dict) else {}', 'pass'),
 ("stage_a/tracker/reverification.py", '    _require_class(core, store)\n    fk = FeatureKey(Scope(manifest.instrument, manifest.timeframe), manifest.feature_id, manifest.feature_version); k = pinned_key(fk)', '    fk = FeatureKey(Scope(manifest.instrument, manifest.timeframe), manifest.feature_id, manifest.feature_version); k = pinned_key(fk)'),
 ("stage_a/core/time_family.py", 'if not isinstance(v, StreamView): raise Refusal(tf, code="SNAPSHOT_STREAM_NOT_PER_TIMEFRAME")', 'pass'),
 ("stage_a/core/time_family.py", 'if not (isinstance(v.vintage, str) and v.vintage): why.append("VINTAGE_NOT_RESOLVED")', 'pass'),
 ("stage_a/core/time_family.py", 'if not _int(v.watermark) or v.watermark < 0: why.append("WATERMARK_NOT_RESOLVED")', 'pass'),
 ("stage_a/core/time_family.py", 'if sel.state == MULTIPLE_CANDIDATES: why.append("AMBIGUOUS_PARENT")', 'pass'),
 ("stage_a/core/time_family.py", 'RESOLVED if all(e.state == RESOLVED for e in out) else UNRESOLVED)', 'RESOLVED if any(e.state == RESOLVED for e in out) else UNRESOLVED)'),
 (TC, 'if self._timeframes is None: raise Refusal("registry", code="TIMEFRAME_REGISTRY_UNBOUND")', 'pass'),
 ("stage_a/gateway/contracts.py", 'if type(health) is CoreHealthSnapshot:', 'if False:'),
 ("stage_a/gateway/contracts.py", 'if self.health_source is None or not self.health_source.confirm_snapshot(health): return nd(', 'if False: return nd('),
 ("stage_a/gateway/contracts.py", 'elif not self.allow_shape_only_health: return nd(', 'elif False: return nd('),
 (TC, 'if binding is not None and self._bhex(binding) not in st["assoc"].get(subject, []): ok = False; held = ', 'if False: ok = False; held = '),
 (TC, 'return snap.snapshot_id in self._replay()["snapiss"]', 'return True'),
 (TC, 'if type(snap) is not CoreHealthSnapshot or snap.binding is None: return False', 'if False: return False'),
 (TC, ' and not self._proof_blocks(st, subject, version, now, require_authority_evidence, require_transform_proof)', ''),
 (TC, '"|".join((b["subject"], b["version"], b["instrument"], b["timeframe"], b["battery"], b["vintage"], ",".join(b["dependencies"])))', 'b["subject"]'),
 (TC, 'if b["subject"] == subject and b["version"] == version]; x =', 'if b["subject"] == subject]; x ='),
 (TC, 'x = [b for b in st["xform"].values() if b["subject"] == subject and b["version"] == version]', 'x = [b for b in st["xform"].values() if b["subject"] == subject]'),
 (TC, 'elif b["valid_until"] is None or now > b["valid_until"] or now < b["at"]: ', 'elif False: '),
 (TC, 'if b["status"] != "VALID": out.append("AUTHORITY_TRANSITION_EVIDENCE_NOT_VALID")', 'if False: out.append("AUTHORITY_TRANSITION_EVIDENCE_NOT_VALID")'),
 (TC, 'if b["status"] != "VALID": out.append("TRANSFORM_NOT_CAUSAL_OR_UNPROVEN")', 'if False: out.append("TRANSFORM_NOT_CAUSAL_OR_UNPROVEN")'),
 (TC, 'if require_authority and not any(', 'if False and not any('),
 (TC, 'if require_transform and not any(', 'if False and not any('),
 (TC, '"|".join((b["subject"], b["version"], b["kind"], b["transform_version"], b["lineage_ref"]))', 'b["subject"]'),
 (TC, 'if h in st["assoc"].get(subject, []) else', 'if False else') if False else (TC, 'self._bhex(binding) not in st["assoc"].get(subject, [])', 'self._bhex(binding) not in sum(st["assoc"].values(), [])'),
 ("stage_a/tracker/evidence_truth.py", ' or not isinstance(e.revoked, bool) or not isinstance(e.current, bool) or not (isinstance(e.approval_state, str) and e.approval_state)):', '):'),
 ("stage_a/tracker/evidence_truth.py", 'return Verdict(UNPROVABLE, ("CLAIM_MALFORMED",))', 'pass'),
]
T = ["tests/trk_stage_a/test_r25_defects.py", "tests/trk_stage_a/test_r24_composed.py", "tests/trk_stage_a/test_verifier_independence.py", "tests/trk_stage_a/test_health_envelope.py", "tests/trk_stage_a/test_r24_core.py", "tests/trk_stage_a/test_r25_scheduler.py", "tests/trk_stage_a/test_r26_evidence_truth.py", "tests/trk_stage_a/test_r26_snapshot.py"]
def run():
    try: return subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-x", *[str(ROOT / t) for t in T]], cwd=ROOT, capture_output=True, text=True, timeout=90, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")).returncode
    except subprocess.TimeoutExpired: return 99
def main():
    assert run() == 0; bad = []
    for rel, old, new in M:
        p = ROOT / rel; s = p.read_text()
        if s.count(old) != 1: print("NOT APPLICABLE", old[:60].replace("\n", " ")); bad.append(old); continue
        try: p.write_text(s.replace(old, new)); k = run() != 0
        finally: p.write_text(s)
        print("killed  " if k else "SURVIVED", old[:70].replace("\n", " ")); k or bad.append(old)
    print("mutants: %d, survived/unapplied: %d" % (len(M), len(bad))); assert run() == 0; return 1 if bad else 0
if __name__ == "__main__": sys.exit(main())
