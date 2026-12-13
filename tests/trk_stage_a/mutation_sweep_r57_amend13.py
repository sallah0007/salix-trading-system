"""R57 amendment 13 scoped mutation sweep (run ALONE, serially, preferably in an ISOLATED CLEAN COPY of the tree: it mutates source files in place and restores them byte for byte): the unprovable-owning-acceptance hold (Core HARD request, recovery/registration/use), journal-to-store coherence at every recording route, the KNOWN announcement, the durable comparison at use, the backing-keyspace and callback-free watcher registries. SIMULATION only; synthetic."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_amend13_b14_unprovable_acceptance.py", "tests/trk_stage_a/test_r57_amend13_b14_coherence_and_interleaving.py"]
TC, RV, CO, SP, RM, SV, SS = "stage_a/core/tracker_core.py", "stage_a/tracker/reverification.py", "stage_a/tracker/composition.py", "stage_a/tracker/sim_publication_path.py", "stage_a/tracker/row_maintenance.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/stored_scope.py"
M = [
    (TC, 'st["hold"][b["key"]] = r.seq; st["hard"][b["key"]] = r.seq', 'st["hold"][b["key"]] = r.seq'),
    (TC, 'return h > 0 and st["reverify"].get(subject, 0) == h', 'return False'),
    (TC, 'return st["reverify"].get(subject, 0) > (h["seq"] if h else 0)', 'return False'),
    (TC, '"SEGMENT_SCOPE_GROWTH", "OWNING_ACCEPTANCE_UNPROVABLE")', '"SEGMENT_SCOPE_GROWTH")'),
    (CO, 'self._hold_unprovable(feature_key)          # R57 amendment 13: a REQUIRED', 'pass          # R57 amendment 13: a REQUIRED'),
    (CO, 'self._hold_unprovable(fk)          # R57 amendment 13: an unprovable owning acceptance holds at registration', 'pass          # R57 amendment 13: an unprovable owning acceptance holds at registration'),
    (CO, '        self._hold_unprovable(fk)          # R57 amendment 13\n', '        pass          # R57 amendment 13\n'),
    (CO, 'if self._owning_unprovable(fk) and not self._core.hold_is_latest(k):', 'if False:'),
    (CO, 'if self._owning_unprovable(fk) and not self._core.hold_is_latest(k):', 'if self._owning_unprovable(fk):'),
    (CO, 'if not origins: return ""', 'if False: return ""'),
    (CO, 'if self._core.awaiting(fk.key()): return\n        self._sync_scope(fk)', 'self._sync_scope(fk)'),
    (CO, '        self._sync_scope(fk)\n        if "ROWS" in self._core.required_coverage(fk.key()): self._sync_population(fk)', '        if "ROWS" in self._core.required_coverage(fk.key()): self._sync_population(fk)'),
    (CO, 'if "ROWS" in self._core.required_coverage(fk.key()): self._sync_population(fk)\n        self._hold_unprovable(fk)', 'self._hold_unprovable(fk)'),
    (CO, 'self._sync_population(fk)\n        self._hold_unprovable(fk)\n    def _published_origins', 'self._sync_population(fk)\n        pass\n    def _published_origins'),
    (CO, 'self._owning_subject(result, entry, binding); self._use_sync(fk)                   # R57 amendment 13: durable comparison at USE (R56: the EXISTING', 'self._owning_subject(result, entry, binding)                   # R57 amendment 13: durable comparison at USE (R56: the EXISTING'),
    (CO, 'self._owning_subject(result, entry, binding); self._use_sync(fk)                   # R57 amendment 13: durable comparison at USE (R56: same ordering', 'self._owning_subject(result, entry, binding)                   # R57 amendment 13: durable comparison at USE (R56: same ordering'),
    (SV, 'if fresh: announce(store, feature_key, "KNOWN")', 'pass'),
    (SV, '    ok = note_known(store, body["materialization_hash"], {k})\n    if fresh: announce(store, feature_key, "KNOWN")', '    if fresh: announce(store, feature_key, "KNOWN")\n    ok = note_known(store, body["materialization_hash"], {k})'),
    (SV, '    _require_coherent(journal, store, feature_key)          # R57 amendment 13: the journal is the feature\'s own over THIS keyspace, before any write\n', '    pass\n'),
    (SV, '    _require_coherent(journal, store, feature_key)          # R57 amendment 13\n    found = SI._as_found_full(journal, store, feature_key)\n    if found[0] is None: return dict(base,', '    found = SI._as_found_full(journal, store, feature_key)\n    if found[0] is None: return dict(base,'),
    (SV, '    _require_coherent(journal, store, feature_key)          # R57 amendment 13\n    found = SI._as_found_full(journal, store, feature_key)\n    if found[0] is None: return non(', '    found = SI._as_found_full(journal, store, feature_key)\n    if found[0] is None: return non('),
    (SV, '    _require_coherent(journal, store, feature_key)          # R57 amendment 13: the journal is THIS feature\'s own', '    pass          # R57 amendment 13: the journal is THIS feature\'s own'),
    (SV, 'if ns != want: return "STORED_JOURNAL_FOREIGN_NAMESPACE"', 'pass'),
    (SV, 'if js is None or not same_backing(js, store): return', 'if js is None: return'),
    (SV, 'if js is None or not same_backing(js, store): return', 'if js is None or js is not store: return'),
    (RV, '    cd = coherence_defect(journal, store, feature_key)', '    cd = None'),
    (RM, '    cd = SV.coherence_defect(s.journal, s.store, fk)', '    cd = None'),
    (SS, 'return store._i if type(store) is SimulationStore else store', 'return store'),
    (SS, 'reg[:] = [r for r in reg if r.alive()]; reg.append(WeakCall(fn)); return True', 'reg.append(WeakCall(fn)); return True'),
    (SS, '            try: reg.remove(r)\n            except ValueError: pass', '            pass'),
    (SS, 'def __init__(self, fn): self._o, self._f = weakref.ref(fn.__self__), fn.__func__', 'def __init__(self, fn): self._o, self._f = weakref.ref(fn.__self__, lambda _r: None), fn.__func__'),
    (SP, 'reg[:] = [r for r in reg if r.alive()]; reg.append(WeakCall(fn))', 'reg.append(WeakCall(fn))'),
    (SP, 'reg = _HOOKS.setdefault(backing(self._st), {})', 'reg = _HOOKS.setdefault(self._st, {})'),
    (SP, 'reg = _HOOKS.get(backing(self._st), {})', 'reg = _HOOKS.get(self._st, {})'),
]
def main(): return SH.sweep(M, T, label="amend13-runtime")
if __name__ == "__main__": sys.exit(main())
