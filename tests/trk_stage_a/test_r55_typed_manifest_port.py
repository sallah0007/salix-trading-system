"""R55: generic typed-QuantManifest persistence/readback + independent identity + SUPPLIED expression<->typed binding port, called from the real RowPublication. Code tables are PROVISIONAL test values (D3 open); the mapping is a TEST INSTANCE (unadmitted); the real mapping/program refs/grammar/codes/codec-conformance stay HELD. Not claimed: any acceptance, gate clearance, or that the typed manifest is the governed artifact."""
import dataclasses, json
import pytest
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.schema import objects as O
from stage_a.tracker import typed_manifest_store as TM
from stage_a.tracker.materialization import row_store as RS
from stage_a.tracker.materialization.state_rows import StateRowBuilder
from stage_a.tracker import row_acceptance as RA, row_publication as RP
from tests.trk_stage_a import test_schema_annex as SA
from tests.trk_stage_a import test_r53_row_publication as RPT
from tests.trk_stage_a.test_r37_sim_publication_path import build
from tests.trk_stage_a.test_boundaries import I as BI
from tests.trk_stage_a.test_r53_row_acceptance import T, FX, CP, Time, kw, acc, SCHEMA, enc, dec, step_fn
def code(f, *a, **k):
    with pytest.raises(Refusal) as e: f(*a, **k)
    return e.value.code
def store(): return TM.TypedManifestStore(InMemoryObjectStore(), SA.T)
def test_round_trip_is_idempotent_and_both_encoders_agree():
    s = store(); m = SA.manifest(); r = s.put(m); assert r.independent_hash_equal and r.manifest_hash == O.manifest_hash(SA.T, m).hex()
    assert s.put(m) == r; assert s.load(r.manifest_hash) == m
    m2 = SA.manifest(feature_version="f2"); assert s.put(m2).manifest_hash != r.manifest_hash
def test_tampered_bytes_tampered_sidecar_and_missing_artifact_are_refused():
    s = store(); h = s.put(SA.manifest()).manifest_hash; st = s._st
    assert code(s.load, "0" * 64) == "TYPED_MANIFEST_NOT_PERSISTED"
    raw, et = st._d[TM.key(h)]; st._d[TM.key(h)] = (bytes([raw[0] ^ 0xFF]) + raw[1:], et)
    assert code(s.load, h) == "TYPED_MANIFEST_BYTES_HASH_MISMATCH"                                  # stored bytes no longer hash to their key
    st._d[TM.key(h)] = (raw, et); assert s.load(h) == SA.manifest()                                  # restored: loads again (the control)
    side, es = st._d[TM.sidecar_key(h)]; st._d[TM.sidecar_key(h)] = (side.replace(b'"f1"', b'"f9"', 1), es)
    assert code(s.load, h) == "TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES"                          # sidecar rebuilt object does not re-encode to the stored bytes
def test_independent_disagreement_blocks_the_write(monkeypatch):
    s = store(); monkeypatch.setattr(TM.X, "manifest_hash", lambda d, e: b"\x00" * 32)
    assert code(s.put, SA.manifest()) == "TYPED_MANIFEST_INDEPENDENT_HASH_DIFFERS"; assert s._st.list_prefix("typed-manifest") == []
def test_unbound_or_absent_mapping_is_held_and_nothing_is_defaulted():
    s = store(); h = s.put(SA.manifest()).manifest_hash
    assert code(TM.TypedManifestBinding(s).typed_hash_for, "ab" * 32) == "TYPED_MANIFEST_MAPPING_PORT_UNBOUND_HELD"
    assert code(TM.TypedManifestBinding(s, lambda e: None).typed_hash_for, "ab" * 32) == "TYPED_MANIFEST_MAPPING_ABSENT_HELD"
    assert code(TM.TypedManifestBinding(s, lambda e: e).typed_hash_for, "cd" * 32) == "TYPED_MANIFEST_NOT_PERSISTED"      # no identity special case: an expression hash is not a typed hash unless that very value is a persisted typed manifest
    assert code(TM.TypedManifestBinding(s, lambda e: "1" * 64).typed_hash_for, "ab" * 32) == "TYPED_MANIFEST_NOT_PERSISTED"
def test_row_publication_uses_the_typed_binding_and_refuses_each_wrong_identity():
    r, fk, fj, path, body = build(); fid = bytes(range(16, 32)); s = store(); typed = SA.manifest(feature_id=fid, feature_version=fk.feature_version); th = s.put(typed).manifest_hash
    fixed = dict(FX, feature_id=fid, feature_version=fk.feature_version, quant_manifest_hash=bytes.fromhex(th), instrument_id=BI, timeframe_id=BI, materialization_version="m1")
    rows = RS.PendingRowStore(r.store, T); ch = RS.CommittedRowChain(StateRowBuilder(SCHEMA, T, enc, dec, fixed), rows); row, rc = ch.step(step_fn, None, {"x": 1.0}, **kw(0, origin=True)); a = RA.RowAcceptor(r.journals, rows, T, Time(), CP()); acc(a, rc.row_hash)
    mapping = {body["manifest_hash"]: th}
    ok = RP.RowPublication(path, r.journals, rows, T, r.store, TM.TypedManifestBinding(s, mapping.get)); side = RPT.pub(ok, fk, rc.row_hash); assert json.loads(side.body_json)["origin"]["row_content_hash"] == rc.row_hash   # genuine: mapped, persisted, re-verified
    assert code(RPT.pub, RP.RowPublication(path, r.journals, rows, T, r.store, TM.TypedManifestBinding(s)), fk, rc.row_hash) == "TYPED_MANIFEST_MAPPING_PORT_UNBOUND_HELD"
    other = s.put(SA.manifest(feature_id=fid, feature_version=fk.feature_version, model_profile_id="other")).manifest_hash
    assert code(RPT.pub, RP.RowPublication(path, r.journals, rows, T, r.store, TM.TypedManifestBinding(s, {body["manifest_hash"]: other}.get)), fk, rc.row_hash) == "ROW_QUANT_MANIFEST_HASH_NOT_THE_MAPPED_TYPED_MANIFEST"
    wrongid = s.put(SA.manifest(feature_id=bytes(range(32, 48)), feature_version=fk.feature_version)).manifest_hash
    rowx = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(wrongid)); b = TM.TypedManifestBinding(s, {body["manifest_hash"]: wrongid}.get)
    assert code(b.check_row, rowx, body["manifest_hash"]) == "ROW_FEATURE_IDENTITY_NOT_THE_TYPED_MANIFESTS"

def test_put_never_returns_a_receipt_over_a_corrupt_existing_sidecar_and_never_overwrites_it():
    s = store(); m = SA.manifest(); h = s.put(m).manifest_hash; st = s._st
    side, es = st._d[TM.sidecar_key(h)]; bad = side.replace(b'"f1"', b'"f9"', 1); st._d[TM.sidecar_key(h)] = (bad, es)
    assert code(s.put, m) == "TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES"; assert st._d[TM.sidecar_key(h)][0] == bad       # refused, and the corruption is preserved as evidence (no silent repair)
    assert code(s.load, h) == "TYPED_MANIFEST_SIDECAR_DISAGREES_WITH_BYTES"
def test_missing_sidecar_is_recovered_by_a_retry_and_conflicting_key_bytes_are_refused():
    s = store(); m = SA.manifest(); h = s.put(m).manifest_hash; st = s._st; del st._d[TM.sidecar_key(h)]
    assert code(s.load, h) == "TYPED_MANIFEST_NOT_PERSISTED"; assert s.put(m).manifest_hash == h and s.load(h) == m              # control: the retry lands the missing sidecar then reads back
    raw, et = st._d[TM.key(h)]; st._d[TM.key(h)] = (raw + b"x", et); assert code(s.put, m) == "TYPED_MANIFEST_KEY_CONFLICT"
def test_unknown_commit_landed_is_found_and_absent_is_retried_and_a_write_that_never_lands_refuses():
    s = store(); s._st.lose_ack_on_next_write = True; r = s.put(SA.manifest()); assert s.load(r.manifest_hash) == SA.manifest()     # landed, ack lost: found by readback
    s2 = store(); s2._st.drop_next_write = True; r2 = s2.put(SA.manifest()); assert s2.load(r2.manifest_hash) == SA.manifest()       # dropped: re-attempted
    s3 = store()
    class Never(type(s3._st)):
        def put_if_absent(self, k, d): raise TM.UnknownCommit("x")
    s3._st.__class__ = Never; assert code(s3.put, SA.manifest()) == "TYPED_MANIFEST_WRITE_NOT_LANDED"
def test_caller_mutation_of_the_supplied_code_tables_cannot_reinterpret_stored_or_new_operations():
    import copy
    T2 = copy.deepcopy(SA.T); s = TM.TypedManifestStore(InMemoryObjectStore(), T2); m = SA.manifest(); r = s.put(m); assert s.load(r.manifest_hash) == m
    T2.ref_types["RULE"] = 99; T2.enums["REFIT_MODE"]["NONE"] = 7                                                                  # the caller mutates ITS tables (nested maps)
    assert s.load(r.manifest_hash) == m and s.put(m).manifest_hash == r.manifest_hash                                              # existing artifact still loads, the same put still returns the same hash

def test_row_step_verifier_requires_the_typed_binding_when_supplied_and_the_legacy_route_is_unchanged():
    from tests.trk_stage_a import test_r53_row_step_verifier as RV
    from tests.trk_stage_a.test_r53_row_acceptance import T as RT
    from stage_a.tracker.verification.verification_result import PASS, FAIL
    rows = RV.chain(); row = rows[0]; s = store(); typed = SA.manifest(feature_id=row.feature_id, feature_version=row.feature_version); th = s.put(typed).manifest_hash; expr = "ab" * 32
    legacy = RV.verify(row, None); assert legacy.status == PASS and "typed_manifest_bound" not in {n for n, _ in legacy.checks}             # legacy SIM route: unchanged, explicitly not typed-bound
    row_t = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(th))
    def v(r, binding): return RV.V.verify_row_step(**dict(row=r, predecessor=None, schema=RV.SCHEMA, reference_step=RV.ref_step, decode=RV.i_dec, encode=RV.i_enc, resolve_inputs=RV.resolver, input_symbols={"x": 0}, recompute_row_hash=lambda x: RV.X.row_hash(RV.RS.independent_dict(RT, x), RT.enums).hex(), expect_row_hash=RV.O.row_content_hash(RT, r).hex(), schema_registry=lambda ver: __import__("copy").deepcopy(RV.SCHEMA), typed_manifest_check=binding, invariant_resolver=_inv))
    ok = v(row_t, _chk(TM.TypedManifestBinding(s, {expr: th}.get), expr)); assert ok.status == PASS and ("typed_manifest_bound", True) in ok.checks      # genuine mapped + persisted + re-verified
    for why, r, b in (("unbound", row_t, TM.TypedManifestBinding(s)), ("absent", row_t, TM.TypedManifestBinding(s, lambda e: None)), ("wrong hash", row, TM.TypedManifestBinding(s, {expr: th}.get)),
                      ("not persisted", row_t, TM.TypedManifestBinding(s, {expr: "1" * 64}.get))):
        res = v(r, _chk(b, expr)); assert res.status == FAIL and ("typed_manifest_bound", False) in res.checks, why
    st = s._st; raw, et = st._d[TM.key(th)]; st._d[TM.key(th)] = (bytes([raw[0] ^ 0xFF]) + raw[1:], et)                                      # changed artifact after mapping
    assert v(row_t, _chk(TM.TypedManifestBinding(s, {expr: th}.get), expr)).status == FAIL


def _chk(b, expr):
    f = lambda x: b.check_row(x, expr); f.declared_invariants = lambda x: b.check_row_declared(x, expr); return f
def _inv(ref): return (b"\x11" * 32, (lambda st, prior, inputs: True), ref)


@pytest.mark.parametrize("field", ["state_schema_version", "logical_encoding_version", "arithmetic_contract_version"])
def test_a_genuinely_persisted_typed_manifest_with_a_foreign_common_version_field_is_not_bound_to_the_row(field):
    """R55 (Root 208): the typed manifest's OWN state/encoding/arithmetic identity must be the row's. A self-consistent, honestly persisted manifest (same feature id/version, real hash, supplied mapping) naming a DIFFERENT contract is refused by the shared
    TypedManifestBinding (both callers inherit it); the matching genuine control passes. No program/grammar/opcode instance is involved (HELD)."""
    from tests.trk_stage_a import test_r53_row_step_verifier as RV
    from tests.trk_stage_a.test_r53_row_acceptance import T as RT
    from stage_a.tracker.verification.verification_result import PASS, FAIL
    row = RV.chain()[0]; s = store(); expr = "ab" * 32
    good = s.put(SA.manifest(feature_id=row.feature_id, feature_version=row.feature_version)).manifest_hash
    bad = s.put(SA.manifest(feature_id=row.feature_id, feature_version=row.feature_version, **{field: "FOREIGN-VERSION"})).manifest_hash; assert bad != good
    def v(r, th):
        b = TM.TypedManifestBinding(s, {expr: th}.get)
        return RV.V.verify_row_step(**dict(row=r, predecessor=None, schema=RV.SCHEMA, reference_step=RV.ref_step, decode=RV.i_dec, encode=RV.i_enc, resolve_inputs=RV.resolver, input_symbols={"x": 0}, recompute_row_hash=lambda x: RV.X.row_hash(RV.RS.independent_dict(RT, x), RT.enums).hex(),
                                           expect_row_hash=RV.O.row_content_hash(RT, r).hex(), schema_registry=lambda ver: __import__("copy").deepcopy(RV.SCHEMA), typed_manifest_check=_chk(b, expr), invariant_resolver=_inv))
    assert getattr(row, field) != "FOREIGN-VERSION"
    r_good = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(good)); r_bad = dataclasses.replace(row, quant_manifest_hash=bytes.fromhex(bad))
    ok = v(r_good, good); assert ok.status == PASS and ("typed_manifest_bound", True) in ok.checks                                                 # genuine control through the actual verifier
    bv = v(r_bad, bad); assert bv.status == FAIL and ("typed_manifest_bound", False) in bv.checks                                                  # self-consistent hash, foreign common version: verifier FAILS
    with pytest.raises(Refusal) as e: TM.TypedManifestBinding(s, {expr: bad}.get).check_row(r_bad, expr)
    assert e.value.code == "ROW_" + field.upper() + "_NOT_THE_TYPED_MANIFESTS"
    assert TM.TypedManifestBinding(s, {expr: good}.get).check_row(r_good, expr) == good                                                       # the refusal changed nothing
