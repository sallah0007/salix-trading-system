"""R50 scoped mutation sweep: the emitter integration in stage_a/tracker/composition.py."""
import os, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT)); T = "tests/trk_stage_a/test_r50_composition_emitter.py"; F = "stage_a/tracker/composition.py"
def _nth(o, n):          # R57 amendment 8: BOTH `fs.recover()` sites are targeted explicitly (0 = publish_accepted_row, 1 = recover_publication)
    from tests.trk_stage_a.sweep_harness import source_calls          # R57 amendment 9: an AST check of the two NAMED methods, not a source-string count
    assert source_calls(F, 'Composition.publish_accepted_row', 'fs.recover') == 1 and source_calls(F, 'Composition.recover_publication', 'fs.recover') == 1
    parts = o.split('fs.recover()'); assert len(parts) == 3, len(parts)          # (the split still locates the two sites; the AST check above is the guard that exactly those methods hold them)
    return parts[0] + ('pass' if n == 0 else 'fs.recover()') + parts[1] + ('fs.recover()' if n == 0 else 'pass') + parts[2]
M = [('getattr(status_emitter, "_path", None) is not self._path or ', ''), (' or status_token is not None', ''), (' or not isinstance(emit, dict):', ' or False:'),
     ('r.status_event, r.audit = em["status_event"], em["audit"];', 'pass;'), ('em = status_emitter.emit(fk, supplied, sequence=sequence, **emit)', 'em = {"status_event": None, "audit": None, "replay": False}; self._path.commit(fk, supplied, "SIM_CUR", sequence=sequence)'),
     ('r.status = "HELD_STATUS_EMIT_" + e.code; return', 'r.status = "X"; pass; return'), ('else: self._path.commit(fk, supplied, status_token, sequence=sequence)', 'else: pass'),
     # R52/R53 maintenance connection (owning registration basis)
     ('if basis is None or basis[0] is not result:', 'if basis is None:'),
     ('stored_inputs.get("fetch") is fetch and ', 'True and '), ('and stored_inputs.get("series_hash") is sh): raise', 'and True): raise'), ('SV._require_same_class(self._core, j, self._st)\n        from . import row_maintenance as RM\n        sb = SV.StoredBinding(j, self._st, fk, fetch, sh)', 'from . import row_maintenance as RM\n        sb = SV.StoredBinding(j, self._st, fk, fetch, sh)'),
     ('self._sv[fk.key()] = b; return b', 'return b'), ('self._pub[key] = (r, r.status, ', 'self._pub[key + "x"] = (r, r.status, '),
     ('SV.run_stored_value_pass(self._core, dict(self._sv), sorted(self._sv) if subjects is None else list(subjects), events,', 'SV.run_stored_value_pass(self._core, {}, sorted(self._sv) if subjects is None else list(subjects), events,'),
     ('SV.run_stored_value_pass(self._core, dict(self._sv), sorted(self._sv) if subjects is None else list(subjects), events,', 'SV.run_stored_value_pass(self._core, dict(self._sv), [], (),'),
     # R54 owning-subject correlation and cold recovery
     ('if self._published.get(fk.key()) is not result: raise', 'if False: raise'), ('getattr(binding, "feature_id", None) != getattr(entry, "feature_id", object()) or ', ''), ('or getattr(binding, "feature_version", None) != fk.feature_version', ''), ('or getattr(entry, "feature_version", None) != fk.feature_version: raise', ': raise'),
     ('if not any(b.get("feature_key") == key for b in self._path.records()): raise', 'if False: raise'), ('if not self._path.source_current(): raise', 'if False: raise'), ('fs.recover()', lambda o: _nth(o, 0)), ('fs.recover()', lambda o: _nth(o, 1)), ('r.published_rows = self._path.feed(gw);', 'r.published_rows = 1;'),
     ('r.log("recovered_committed_status_and_rows", "OK", "rows=%d" % r.published_rows); self._published[key] = r', 'r.log("recovered_committed_status_and_rows", "OK", "rows=%d" % r.published_rows)'),
     ('if v["segments"]:', 'if True:'),
     # R57 amendment 7: merged registration, one token / one final record, reaffirm only after a VERIFIED observation, one recovery per key
     ('if isinstance(prev, RM.RowBinding): b = dataclasses.replace(prev, segments=sb)', 'if False: b = dataclasses.replace(prev, segments=sb)'),
     ('now=now, max_age=max_age, record=False, token=token)', 'now=now, max_age=max_age, record=True, token=token)'),
     ('now=now, max_age=max_age, token=token, **stored_inputs)', 'now=now, max_age=max_age, token=token, mark=False, **stored_inputs)'),
     ('if key in self._recovering: raise Refusal(key, code="COMPOSITION_RECOVERY_IN_PROGRESS")', 'if False: raise Refusal(key, code="COMPOSITION_RECOVERY_IN_PROGRESS")'),
     ('                    try: restored = self._core.reaffirm_health(key, token, covers=("SEGMENTS",))', '                    try: restored = self._core.reaffirm_health(key, 1, covers=("SEGMENTS",))'),
     ('token = SV._block_during_evaluation(self._core, key, "RECOVERY_OBSERVATION")          # R57 amendment 7: the durable request comes BEFORE', 'token = 1          # R57 amendment 7: the durable request comes BEFORE'),
     ('        try: read_accepted_manifest(j, self._st, feature_key)\n        except Refusal as e: raise Refusal(key, code="COMPOSITION_RECOVERY_NO_ACCEPTED_RECORD:" + e.code)', '        pass')]

TESTS = [T, "tests/trk_stage_a/test_r57_amend8_b14_writers.py", "tests/trk_stage_a/test_r57_amend7_b14_commit.py", "tests/trk_stage_a/test_r38_composition.py", "tests/trk_stage_a/test_r53_real_assembly_base.py"]
from tests.trk_stage_a import sweep_harness as SH          # R57 amendment 8: clean nonempty baseline AND final; no timeout/collection/import credit
def main(): return SH.sweep([(F, a, b) for a, b in M], TESTS, label="r50")
if __name__ == "__main__": sys.exit(main())
