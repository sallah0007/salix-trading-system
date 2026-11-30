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
