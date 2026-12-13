"""R57 amendment 12 scoped mutation sweep (run ALONE, serially; it mutates source files in place and restores them byte for byte): stored-segment growth (second enumeration, owner announcements, durable ledger-versus-Core witness), direct recording-boundary owner provenance, the store-keyed publication hook registry with the durable population witness, and the issued/evaluation-bound adjudication. AMENDMENT 13 NOTE: the mutant that removes the segment AFTER announcement is an EQUIVALENT survivor since the KNOWN announcement (after the durable scope write): a pass whose token predates KNOWN is superseded by it, and a pass whose token follows it enumerates a key that is already known (held, or covered by its second enumeration). The AFTER announcement is kept as a harmless second invalidation. Layered controls (`GrowthLayered`, `UnannouncedLayered`, `SecondPathLayered`) rerun the announcement, recovery and registration tests with the comparison at use switched off."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r57_amend12_b14_scope_growth.py", "tests/trk_stage_a/test_r57_amend12_b14_provenance.py"]
TC, RV, CO, SP, L2, SV, SS = "stage_a/core/tracker_core.py", "stage_a/tracker/reverification.py", "stage_a/tracker/composition.py", "stage_a/tracker/sim_publication_path.py", "stage_a/tracker/l2_scope.py", "stage_a/tracker/stored_values.py", "stage_a/tracker/stored_scope.py"
M = [
    (SV, 'again = _population(store, mh, pre)', 'again = set(keys)'),
    (SV, 'grown = set() if again is None else again - set(keys)', 'grown = set()'),
    (SV, 'recorded = note_known(store, mh, known | grown)', 'recorded = note_known(store, mh, known)'),
    (SV, 'if overall.startswith("VERIFIED") and grown: overall, reason', 'if False: overall, reason'),
    (SV, 'if overall.startswith("VERIFIED") and again is None: overall, reason', 'if False: overall, reason'),
    (SV, 'fresh = store.get(k) is None', 'fresh = True'),
    (SV, 'if fresh: announce(store, feature_key, "BEFORE")', 'pass'),
    (SV, 'if fresh: announce(store, feature_key, "AFTER")', 'pass'),
    (SV, 'od = owner_defect(core, feature_key.key(), store)\n    if od: raise Refusal(feature_key.key(), code=od)', 'od = None\n    if od: raise Refusal(feature_key.key(), code=od)'),
    (SV, 'if not (callable(getattr(feature_key, "key", None)) and callable(fetch) and callable(series_hash)): raise', 'if False: raise'),
    (SV, '    _boundary(core, journal, store, feature_key, fetch, series_hash)          # R57 amendment 12: owner provenance', '    pass          # R57 amendment 12: owner provenance'),
    (SV, '    _boundary(core, journal, store, feature_key, fetch, series_hash)\n    if token is None', '    pass\n    if token is None'),
    (SS, 'if not r(phase, feature_key): \n', 'if False: \n'),
    (CO, 'if "SEGMENTS" in self._core.required_coverage(k): self._core.request_reverification(k, "SEGMENT_SCOPE_GROWTH")\n    def _sync_scope', 'pass\n    def _sync_scope'),
    (CO, 'if led is None or led - set(self._core.known_scope_keys(k)): self._core.request_reverification', 'if False: self._core.request_reverification'),
    (CO, 'self._sync_scope(feature_key); self._sync_population(feature_key)', 'pass'),
    (CO, 'self._sync_scope(feature_key); self._sync_population(feature_key)', 'self._sync_population(feature_key)'),
    (CO, 'self._sync_scope(feature_key); self._sync_population(feature_key)', 'self._sync_scope(feature_key)'),
    (CO, 'if request and "ROWS" in self._core.required_coverage(k) and cur is not None: self._core.request_reverification', 'if False: self._core.request_reverification'),
    (CO, 'if ph != "UNREADABLE": self._core.note_population(k, ph)', 'pass'),
    (CO, 'if phase == "AFTER": self._sync_population(feature_key, request=False)', 'pass'),
    (CO, '        self._sync_population(fk)\n        prev = self._sv.get(fk.key())', '        prev = self._sv.get(fk.key())'),
    (CO, '        self._sync_scope(fk)          # R57 amendment 12: a segment written', '        pass          # R57 amendment 12: a segment written'),
    (CO, '_SS.watch(store, self._on_segment_scope)', 'pass'),
    (SP, 'self._announce("BEFORE", feature_key)', 'pass'),
    (SP, 'self._announce("AFTER", feature_key)', 'pass'),
    (SP, 'reg = _HOOKS.get(backing(self._st), {}).get(self._sj._ns, [])', 'reg = []'),
    (SP, 'reg = _HOOKS.get(backing(self._st), {}).get(self._sj._ns, [])', 'reg = [r for ns, rs in _HOOKS.get(backing(self._st), {}).items() for r in rs if False]'),
    (SP, 'try: reg = _HOOKS.setdefault(backing(self._st), {}).setdefault(self._sj._ns, [])', 'try: reg = _HOOKS.setdefault(backing(self._st), {}).setdefault(id(self), [])'),
    (RV, 'od = owner_defect(core, fk.key(), store)\n    if od: raise Refusal(fk.key(), code=od)\n    if token is None: token = core.request_reverification(fk.key(), "SCHEDULED")          # R57 amendment 8', 'if token is None: token = core.request_reverification(fk.key(), "SCHEDULED")          # R57 amendment 8'),
    (RV, 'od = owner_defect(core, fk.key(), store)\n    if od: raise Refusal(fk.key(), code=od)          # R57 amendment 12: direct', 'pass          # R57 amendment 12: direct'),
    (L2, 'return e is not None and e[0]() is p and e[1] == _fields(p)', 'return e is not None'),
    (L2, 'e[0]() is p and e[1] == _fields(p)', 'e[0]() is p'),
    (L2, '_ISSUED[k] = (weakref.ref(p, lambda _r, k=k: _ISSUED.pop(k, None)), _fields(p)); return state, why, p', 'return state, why, p'),
    (TC, 'issued(proof) and proof.evaluation == digest and', 'proof.evaluation == digest and'),
    (TC, 'issued(proof) and proof.evaluation == digest and', 'issued(proof) and'),
    (TC, 'st["pop"].get(subject) == fingerprint else', 'False else'),
    (TC, '"ROW_PUBLISHED", "SEGMENT_SCOPE_GROWTH", "OWNING_ACCEPTANCE_UNPROVABLE")', '"ROW_PUBLISHED", "OWNING_ACCEPTANCE_UNPROVABLE")'),
]
def main(): return SH.sweep(M, T, label="amend12-runtime")
if __name__ == "__main__": sys.exit(main())
