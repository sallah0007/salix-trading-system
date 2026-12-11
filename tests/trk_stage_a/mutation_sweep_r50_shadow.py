"""R50 scoped mutation sweep: stage_a/ml/shadow_publication.py (R57: honest accounting through mutation_sweep_common: baseline first, missing patterns are NOT executed mutants, errors are not kills).
Usage: python tests/trk_stage_a/mutation_sweep_r50_shadow.py"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from mutation_sweep_common import sweep
T = ['tests/trk_stage_a/test_r57_shadow_read_before_effect_handoff.py', 'tests/trk_stage_a/test_r57_shadow_published_recovery_concurrency.py', 'tests/trk_stage_a/test_r57_shadow_concurrent_boundary.py', "tests/trk_stage_a/test_r50_shadow_publication.py", "tests/trk_stage_a/test_r57_shadow_stale_provisional_recovery.py", "tests/trk_stage_a/test_r57_d10_shadow_cold_restart.py"]
M = [
 ('stage_a/ml/shadow_publication.py', 'if kind == "TERMINAL": return cur[1]', 'if False: return cur[1]', 'r50-0'),
 ('stage_a/ml/shadow_publication.py', 'if type(v) is not bool: raise', 'if False: raise', 'r50-1'),
 ('stage_a/ml/shadow_publication.py', '        if self._fenced(logical_key, trigger_id): return self._finalize(logical_key, trigger_id, eid, "LIFECYCLE_FENCED", "", tok, ctx)          # genuine fence BEFORE', '        if False: pass          # genuine fence BEFORE', 'r50-2'),
 ('stage_a/ml/shadow_publication.py', '        if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # an unresolved', '        if False: pass           # an unresolved', 'r50-3'),
 ('stage_a/ml/shadow_publication.py', '        if self._fenced(logical_key, trigger_id): return self._finalize(logical_key, trigger_id, eid, "LIFECYCLE_FENCED", "", tok, ctx)          # fence after compute', '        if False: pass          # fence after compute', 'r50-4'),
 ('stage_a/ml/shadow_publication.py', 'out = "LIFECYCLE_FENCED" if self._fenced(logical_key, trigger_id) else "MODEL_ABSTAINED"', 'out = "MODEL_ABSTAINED"', 'r50-5'),
 ('stage_a/ml/shadow_publication.py', 'try: self._sink.commit(eid, verdict[1])  ', 'try: pass  ', 'r50-6'),
 ('stage_a/ml/shadow_publication.py', 'for k, t in items: self._l.expect(k, t)', 'pass', 'r50-7'),
 ('stage_a/ml/shadow_publication.py', 'if kind == "ABSENT": raise', 'if False: raise', 'r50-8'),
 ('stage_a/ml/shadow_publication.py', 'verdict[0] in ("PUBLISH", "ABSTAIN")', 'True', 'r50-9'),
 ('stage_a/ml/shadow_publication.py', 'if f is None: raise Refusal(n, code="SHADOW_%s_HELD" % n.upper())', 'pass', 'r50-10'),
 ('stage_a/ml/shadow_publication.py', '        st, got = self._readback(eid)                                                                      # R52', '        if self._fenced(logical_key, trigger_id): self._l.record(logical_key, trigger_id, eid, "LIFECYCLE_FENCED"); return "LIFECYCLE_FENCED"\n        st, got = self._readback(eid)                                                                      # R52', 'r50-11'),
 ('stage_a/ml/shadow_publication.py', '        self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", tok)                           # R51', '        pass                           # R51', 'r50-12'),
 ('stage_a/ml/shadow_publication.py', '        if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # an unresolved receipt is neither "published" nor "never published": it cannot be FENCED either\n        if got is not None:', '        if False: pass\n        if got is not None:', 'r50-13'),
 ('stage_a/ml/shadow_publication.py', '            if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # slot', '            if False: pass           # slot', 'r50-14'),
 ('stage_a/ml/shadow_publication.py', '            if got is None: raise                                                                              # absent NOW', '            if False: raise                                                                              # absent NOW', 'r50-15'),
 ('stage_a/ml/shadow_publication.py', '            if _h(got) != h: raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")', '            if False: raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")', 'r50-16'),
 ('stage_a/ml/shadow_publication.py', 'if pend is not None and pend[1] != _h(got): raise', 'if False: raise', 'r50-17'),
 ('stage_a/ml/shadow_publication.py', '        if got is not None:\n            self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", ADOPT)', '        if False:\n            self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", ADOPT)', 'r50-18'),
 ('stage_a/ml/shadow_publication.py', 'callable(getattr(sink, "readback", None))', 'True', 'r50-19'),
 ('stage_a/ml/shadow_publication.py', 'if self._release(gid, tok) and ctx.get("prov"): self._l.discard_provisional', 'if ctx.get("prov"): self._l.discard_provisional', 'R57 discard only after a SUCCESSFUL release'),
 ('stage_a/ml/shadow_publication.py', 'self._l.discard_provisional(slot[0], slot[1], ctx["prov"], tok)', 'self._l.discard_provisional(slot[0], slot[1], ctx["prov"], None)', 'R57 cleanup not attempt-scoped'),
 ('stage_a/ml/shadow_publication.py', 'self._l.provisional_abstain(logical_key, trigger_id, eid, tok)', 'self._l.provisional_abstain(logical_key, trigger_id, eid)', 'R57 marker written without attempt'),
 ('stage_a/ml/shadow_publication.py', 'self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", tok)                           # R51', 'self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED")                           # R51', 'R57 publish pre-check without attempt'),
 ('stage_a/ml/shadow_publication.py', 'self._l.record(logical_key, trigger_id, eid, "PUBLISHED", "", ADOPT); self._pending.pop', 'self._l.record(logical_key, trigger_id, eid, "PUBLISHED"); self._pending.pop', 'R57 adoption record without ADOPT'),
 ('stage_a/ml/shadow_publication.py', 'prior[0], prior[1], ADOPT)\n            if not bound', 'prior[0], "", ADOPT)\n            if not bound', 'R57 recovery pre-check (1st) uses empty detail'),
 ('stage_a/ml/shadow_publication.py', 'prior[0], prior[1], ADOPT); self._adopt', 'prior[0], "", ADOPT); self._adopt', 'R57 recovery pre-check (2nd) uses empty detail'),
 ('stage_a/ml/shadow_publication.py', 'self._l.record(logical_key, trigger_id, eid, prior[0], prior[1], ADOPT); return prior[0]', 'self._l.record(logical_key, trigger_id, eid, prior[0], "", ADOPT); return prior[0]', 'R57 recovery record uses empty detail'),
 ('stage_a/ml/shadow_publication.py', 'if pend is not None and pend[1] != _h(got): raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")', 'if False: raise Refusal(eid, code="SHADOW_SINK_DIFFERENT_PAYLOAD")', 'R57 published adoption ignores a different pending payload'),
 ('stage_a/ml/shadow_publication.py', 'if self._recover_terminal(logical_key, trigger_id, eid) is not None: raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")', 'if False: raise Refusal(eid, code="SHADOW_TERMINAL_CONFLICT")', 'R57 published adoption ignores a durable different terminal'),
 ('stage_a/ml/shadow_publication.py', '            self._check_bound(_gid(logical_key, trigger_id), eid)\n            if self._recover_terminal(logical_key, trigger_id, eid) is not None', '            if self._recover_terminal(logical_key, trigger_id, eid) is not None', 'R57 published adoption skips the shared id binding check'),
 ('stage_a/ml/shadow_publication.py', 'if not bound: raise Refusal(eid, code="SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD")                 # landed', 'pass                 # landed', 'R57 published adoption adopts unbound evidence'),
 ('stage_a/ml/shadow_publication.py', 'self._l.check_record(logical_key, trigger_id, eid, "PUBLISHED", "", ADOPT)                                # read-only', 'pass                                # read-only', 'R57 published adoption skips the early ledger pre-check'),
 ('stage_a/ml/shadow_publication.py', 'if st == "UNREADABLE": raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # an unresolved', 'if False: raise Refusal(eid, code="SHADOW_PUBLICATION_OUTCOME_UNKNOWN")           # an unresolved', 'R57 unreadable evidence treated as absent'),
 ('stage_a/ml/shadow_publication.py', 'if e.code != "SHADOW_EVENT_DECISION_NOT_EVIDENCED": raise', 'if True: raise', 'R57 no re-evidence after a late-visible decision'),
 ('stage_a/ml/shadow_publication.py', '            if out is None: raise                                                                               # decided but', '            pass                                                                               # decided but', 'R57 re-evidence trusts the decision string when evidence is absent'),
 ('stage_a/ml/shadow_publication.py', '            out, _, _ = self._recover(logical_key, trigger_id)', '            out, _, _ = ("PUBLISHED", None, None)', 'R57 re-evidence skipped and a decision assumed')
]
sys.exit(sweep(M, T))
