"""R45 scoped mutation sweep: stage_a/ml/shadow_ledger.py (R57: honest accounting through mutation_sweep_common; the R57 attempt-scoping mutants are killed by the stale-provisional recovery tests).
Usage: python tests/trk_stage_a/mutation_sweep_r45_shadow.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from mutation_sweep_common import sweep
T = ['tests/trk_stage_a/test_r57_shadow_read_before_effect_handoff.py', 'tests/trk_stage_a/test_r57_shadow_published_recovery_concurrency.py', 'tests/trk_stage_a/test_r57_shadow_concurrent_boundary.py', "tests/trk_stage_a/test_r45_shadow_ledger.py", "tests/trk_stage_a/test_r57_shadow_stale_provisional_recovery.py", "tests/trk_stage_a/test_r56_shadow_ledger_exact_types.py"]
M = [
 ('stage_a/ml/shadow_ledger.py', 'raise Refusal(trigger_id, code="SHADOW_EVENT_ID_CONFLICT" if cur[0] != prediction_event_id else "SHADOW_TERMINAL_IMMUTABLE")', 'return "RECORDED"', 'terminal reopened'),
 ('stage_a/ml/shadow_ledger.py', 'if logical_key in self._sealed: raise Refusal(logical_key, code="SHADOW_RETROACTIVE_BACKFILL_PROHIBITED")\n        prov =', 'prov =', 'seal ignored on record'),
 ('stage_a/ml/shadow_ledger.py', 'if logical_key in self._sealed and (logical_key, trigger_id) not in self._expected:', 'if False:', 'seal ignored on expect'),
 ('stage_a/ml/shadow_ledger.py', 'self._expected.setdefault((logical_key, trigger_id), None)', 'self._expected[(logical_key, trigger_id)] = None', 'expect resets a disposition (equivalent only before disposition; killed by idempotence)'),
 ('stage_a/ml/shadow_ledger.py', 'return None if c["EXPECTED"] == 0 else (c["PUBLISHED"], c["EXPECTED"])', 'return None if c["EXPECTED"] == 0 else (c["PUBLISHED"], c["EXPECTED"] - c["MISSING_OR_IN_PROGRESS"])', 'missing leaves denominator'),
 ('stage_a/ml/shadow_ledger.py', 'return None if c["EXPECTED"] == 0 else (c["PUBLISHED"], c["EXPECTED"])', 'return (0, 0) if c["EXPECTED"] == 0 else (c["PUBLISHED"], c["EXPECTED"])', 'empty -> (0,0)'),
 ('stage_a/ml/shadow_ledger.py', 'if (logical_key, trigger_id) not in self._expected: raise', 'if False: raise', 'unexpected trigger accepted'),
 ('stage_a/ml/shadow_ledger.py', 'if prov is not None and outcome == "PUBLISHED": raise', 'if False: raise', 'published after provisional'),
 ('stage_a/ml/shadow_ledger.py', 'and outcome != "LIFECYCLE_FENCED": raise', 'and False: raise', 'fence cannot supersede different provisional id'),
 ('stage_a/ml/shadow_ledger.py', '        if prev is not None and prev[:2] != slot: raise Refusal(prediction_event_id, code="SHADOW_EVENT_ID_CONFLICT")\n        if logical_key in self._sealed', '        if logical_key in self._sealed', 'id reused across triggers (record)'),
 ('stage_a/ml/shadow_ledger.py', 'if type(outcome) is not str or outcome not in OUTCOMES:', 'if False:', 'outcome unchecked'),
 ('stage_a/ml/shadow_ledger.py', 'if self._expected[(logical_key, trigger_id)] is not None: raise Refusal(trigger_id, code="SHADOW_TERMINAL_ALREADY_RECORDED")', 'pass', 'provisional after terminal'),
 ('stage_a/ml/shadow_ledger.py', '        if prev is not None and prev[:2] != slot: raise Refusal(prediction_event_id, code="SHADOW_EVENT_ID_CONFLICT")\n        old = self._provisional.get(slot)', '        old = self._provisional.get(slot)', 'R47 provisional ignores global id binding'),
 ('stage_a/ml/shadow_ledger.py', 'if k != logical_key: continue', 'pass', 'counters cross keys'),
 ('stage_a/ml/shadow_ledger.py', 'or self._prov_attempt.get(slot) != attempt: return False', ': return False', 'R57 cleanup ignores the attempt'),
 ('stage_a/ml/shadow_ledger.py', 'return slot in self._provisional and mark is not None and attempt is not None and (attempt is ADOPT or attempt != mark)', 'return False', 'R57 marker never stale'),
 ('stage_a/ml/shadow_ledger.py', 'return slot in self._provisional and mark is not None and attempt is not None and (attempt is ADOPT or attempt != mark)', 'return slot in self._provisional', 'R57 marker always stale'),
 ('stage_a/ml/shadow_ledger.py', 'if stale: self._drop_provisional(slot)\n', 'pass\n', 'R57 stale marker not replaced'),
 ('stage_a/ml/shadow_ledger.py', "        eid = self._provisional.pop(slot, None); self._prov_attempt.pop(slot, None)\n        if eid is not None and eid != final_eid", "        eid = self._provisional.pop(slot, None)\n        if eid is not None and eid != final_eid", 'R57 terminal leaves attempt residue'),
 ('stage_a/ml/shadow_ledger.py', '        with self._lk: return fn(self, *a, **k)', '        return fn(self, *a, **k)', 'R57 ledger lock removed (all operations)'),
 ('stage_a/ml/shadow_ledger.py', '    @_locked\n    def discard_provisional', '    def discard_provisional', 'R57 discard_provisional not in the critical section'),
 ('stage_a/ml/shadow_ledger.py', '    @_locked\n    def provisional_abstain', '    def provisional_abstain', 'R57 provisional_abstain not in the critical section'),
 ('stage_a/ml/shadow_ledger.py', '    @_locked\n    def record(', '    def record(', 'R57 record not in the critical section'),
 ('stage_a/ml/shadow_ledger.py', '    @_locked\n    def slot_state', '    def slot_state', 'R57 slot_state not in the critical section'),
 ('stage_a/ml/shadow_ledger.py', 'if slot not in self._expected: return ("ABSENT", None)', 'if slot not in self._expected: return ("PENDING", None)', 'R57 slot_state conflates ABSENT with PENDING'),
 ('stage_a/ml/shadow_ledger.py', 'self._ids[eid] = (slot[0], slot[1], "SUPERSEDED")', 'del self._ids[eid]', 'R57 superseded abstention id is freed for reuse'),
 ('stage_a/ml/shadow_ledger.py', 'self._ids[eid] = (slot[0], slot[1], "SUPERSEDED")', 'pass', 'R57 superseded abstention id stays PROVISIONAL without a marker'),
 ('stage_a/ml/shadow_ledger.py', 'self._supersede_provisional(slot, prediction_event_id); self._ids', 'self._provisional.pop(slot, None); self._prov_attempt.pop(slot, None); self._ids', 'R57 record pops the marker but not its index entry'),
 ('stage_a/ml/shadow_ledger.py', '    @_locked\n    def provisional_abstain', '    def provisional_abstain', 'R57 provisional_abstain unlocked (structural)')
]
sys.exit(sweep(M, T))
