"""R59 scoped mutation sweep (run ALONE, serially, in an isolated clean copy; it mutates source files in place and restores them byte for byte). SIMULATION; synthetic fixtures; no provider, no governed byte codec (D13 HELD).
Each mutant removes ONE R59 seam (the in-replay pin comparison, the wrapped-representation round trip, the association evidence check, an exact key/type compare); the R59 tests must kill it by an exact assertion."""
import pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from tests.trk_stage_a import sweep_harness as SH
T = ["tests/trk_stage_a/test_r59_replay_race.py"]
C, V, DS, X, AD, RI, OD, TM = "stage_a/gateway/contracts.py", "stage_a/gateway/v038.py", "stage_a/gateway/durable_final_store.py", "stage_a/gateway/exact_content.py", "stage_a/ml/augmented_desk.py", "stage_a/gateway/response_issue.py", "stage_a/fw/outcome_desk.py", "stage_a/ml/tracker_ml_contract.py"
M = [
    (V, 'if replay_check is not None and identity in self._by_identity: replay_check(self.pin_of(identity))', 'if False: pass'),
    (C, 'out = self.final_store.resolve(request_id, identity, evaluate, _replay_check)', 'out = self.final_store.resolve(request_id, identity, evaluate)'),
    (DS, 'out = super().resolve(request_id, identity, evaluate, replay_check)', 'out = super().resolve(request_id, identity, evaluate)'),
    (C, '            if pin is None or not V._ne(pin, gov): return True', '            return True'),
    (C, '            try: _wrapped(gov)\n            except Refusal: raise Refusal(request_id, code="CONTEXT_PIN_CONTENT_NOT_REPRESENTABLE")', '            pass'),
    (X, '    if not exact_equal(back, s): raise Refusal("roundtrip", code="CONTENT_VALUE_UNSUPPORTED")', '    pass'),
    (X, '        back = json.loads(json.dumps(s, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False))', '        back = s'),
    (AD, '        self._owning_evidence(h1, identity, fs)      # R59', '        pass      # R59'),
    (AD, 'if not ok: raise Refusal(h1.fields["REQUEST_ID"], code="ASSOCIATION_H1_NOT_THE_RESOLVED_ONE")', 'pass'),
    (AD, '            try: reg.check(h1.thaw())', '            try: pass'),
    (AD, 'if not exact_equal(old, ret): raise', 'if old != ret: raise'),
    (RI, ' or not _exact_subs(keys, sub_ids): raise', ': raise'),
    (RI, 'not exact_equal(done[0].query_asof, query_asof)', 'done[0].query_asof != query_asof'),
    (RI, 'or not exact_equal(_decl_enc(mixed_declaration), self._mixed.get(request_id)): raise', 'or _decl_enc(mixed_declaration) != self._mixed.get(request_id): raise'),
    (RI, 'if not exact_equal(enc["lineage"], want): raise', 'if enc["lineage"] != want: raise'),
    # R60: the `exact_equal(old, rec)` mutant of `register_consumer_binding` was REMOVED from this list as an EQUIVALENT mutant: the record's fields are now exact `str` at ingress (CONSUMER_BINDING_RECORD_MALFORMED, killed by the R60 sweep), so plain `!=` on exact strings is the same compare.
    (TM, '\n        if old is not None and not exact_equal(old, m): raise Refusal(m.manifest_id, code="FEATURE_VIEW_MANIFEST_IMMUTABLE")', '\n        if old is not None and old != m: raise Refusal(m.manifest_id, code="FEATURE_VIEW_MANIFEST_IMMUTABLE")'),
]
def main(): return SH.sweep(M, T, label="r59-replay-and-exact")
if __name__ == "__main__": sys.exit(main())
