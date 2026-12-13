"""R57 Segment E mutation sweep (Coder-derived local check, not independent validation): every mutant of the rejection-evidence plumbing must fail the sink tests.
Usage: python tests/trk_stage_a/mutation_sweep_r57_rejection_evidence.py"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; C = ROOT / "tracker_component" / "claims.py"; L = ROOT / "tracker_component" / "lifecycle.py"
T = ["tests/trk_stage_a/test_r57_lifecycle_rejection_evidence.py", "tests/trk_stage_a/test_r56_claims_rejected_transition_sink.py"]
M = [
 (C, "outer = self._rdepth == 0", "outer = True"),
 (C, "self._p.apply(rec); self._writes += 1\n            return rec", "self._p.apply(rec)\n            return rec"),
 (C, "                    if getattr(e, \"_rej_via\", None) is None:\n                        try: e._rej_via = op\n                        except Exception: pass\n", "                    pass\n"),
 (C, "if isinstance(v, str) and len(v) > _MAX_REF:\n        return None", "if False:\n        return None"),
 (C, "if isinstance(v, bool) or v is None or not isinstance(v, (str, int)):", "if v is None:"),
 (C, '"journal_writes": self._writes, "AUTHORITATIVE": False}', '"journal_writes": self._writes, "AUTHORITATIVE": True}'),
 (C, "self._pinned = None; self._writes = 0", "self._writes = 0"),
 (C, "raise r from sink_err", "pass"),
 (C, "if not isinstance(e, (Refusal, JournalWriteRejected)):\n                    raise", "if False:\n                    raise"),
 (C, "            raise err\n        return wrapper", "            return None\n        return wrapper"),
 (C, "if outer:\n                self._pinned", "if True:\n                self._pinned"),
] + [(L, '    @_recorded("%s")\n' % op, "") for op in ("REVOKE_GRANT", "SETTLE", "REPLACE_CREATION", "ADMIT_ATTEMPT", "REJECT_ATTEMPT", "RECORD_REVIEW", "DISPOSE", "LEASE_ADMIT_ATTEMPT")]
bad = []
for i, (f, a, b) in enumerate(M, 1):
    src = f.read_text()
    if src.count(a) != 1: print("mutant", i, "PATTERN NOT UNIQUE/PRESENT"); bad.append(i); continue
    try:
        f.write_text(src.replace(a, b, 1))
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x"] + T, cwd=ROOT, capture_output=True, text=True)
        killed = r.returncode != 0
    finally:
        f.write_text(src)
    print("mutant", i, "KILLED" if killed else "SURVIVED")
    if not killed: bad.append(i)
print("survivors/missing:", len(bad), bad)
sys.exit(1 if bad else 0)
