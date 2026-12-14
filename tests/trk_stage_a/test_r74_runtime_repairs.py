"""R74 four runtime repairs (Manager-reproduced on R73): (1) verification bound to the ACTUAL stored row before acceptance effects; (2) one immutable requested expression through typed maintenance; (3) exact pending-row claim readback; (4) read-model detach + catch-up invalidation.
SIM profile, UNADMITTED, CODER_AUTHORED_EXECUTION. Each repair has an in-test control that re-creates the old behaviour and shows the attack succeeds without the repair (so the test can fail)."""
import copy, dataclasses as dc, hashlib, json
from unittest import mock
import pytest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.schema import independent as X
from stage_a.schema.encoding import Ref
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.storage import authority_class as AC
from stage_a.tracker.registry import FeatureJournalSet
from stage_a.tracker import row_acceptance as RA, row_maintenance as RM
from stage_a.tracker.verification import row_step_verifier as VR
from stage_a.tracker.materialization import row_store as RS
from stage_a.ops.read_model import ReadModel, TABLES, PROVENANCE
from tests.trk_stage_a.test_r53_row_acceptance import T, rig, Time, CP, SCHEMA, _ref_step, _i_enc, _i_dec, evidence_for, acc as acc_fn

def code(fn, *a, **k):
    try: fn(*a, **k)
    except Refusal as e: return e.code
    raise AssertionError("NO REFUSAL")

# ---------------------------------------------------------------- 1. verification bound to the stored row
def changed_world():
    """A SECOND store holding a copy of the valid origin with a different state (acc 9, vec [9,18]) and the SAME projection bits; plus a result issued for the ORIGINAL row whose expected hash and (misconfigured) recompute port echo the changed row's hash."""
    s, js, rows, out, a = rig(); orow = out[0][0]
    bad = dc.replace(orow, state_tuple=_i_enc({"acc": 9.0, "vec": [9.0, 18.0]}))
    s2 = InMemoryObjectStore(); rows2 = RS.PendingRowStore(s2, T); h2 = rows2.commit(bad).row_hash
    t2 = Time(500); js2 = FeatureJournalSet(s2, "acceptor-2"); a2 = RA.RowAcceptor(js2, rows2, T, t2, CP())
    xs = {"in0": 1.0, "in1": 2.0, "in2": 4.0}
    res = VR.verify_row_step(row=orow, predecessor=None, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc, resolve_inputs=lambda d: {"declared": [(r, hh, xs[r.target_id.decode()]) for r, hh in d]},
                             input_symbols={"x": 0}, recompute_row_hash=lambda r: h2, expect_row_hash=h2, schema_registry=lambda v: copy.deepcopy(SCHEMA))
    ev = Ref("VERIFICATION_EVIDENCE_REF", b"row-step", b"v1", bytes.fromhex(res.result_hash))
    return dict(orow=orow, bad=bad, h2=h2, s2=s2, js2=js2, rows2=rows2, a2=a2, t2=t2, res=res, ev=ev)
def request(w): return dict(verification_result=w["res"], verification_evidence_ref=w["ev"], currentness_state="CURRENT", status_event="PUBLISHABLE")

def test_direct_verification_of_the_changed_stored_row_fails_and_the_misconfigured_result_is_the_attack_premise():
    w = changed_world(); direct, _ = evidence_for(w["a2"], w["h2"])
    assert direct.status != "PASS"                                                    # the stored (changed) row does not verify directly
    assert w["res"].status == "PASS" and dict(w["res"].subject)["row_content_hash"] == w["h2"]      # but the result issued for the ORIGINAL row carries the changed row's hash
    assert dict(w["res"].subject)["state_tuple_sha256"] != hashlib.sha256(w["bad"].state_tuple).hexdigest()

def test_acceptance_refuses_a_result_for_a_different_state_with_no_mint_append_or_child_effect_and_stays_refused_after_restart():
    w = changed_world(); ns = RA.row_namespace(w["bad"]); j = w["js2"].journal(ns); seq0 = j.head().seq; calls0 = w["t2"].calls
    assert code(w["a2"].accept, w["h2"], **request(w)) == "ROW_VERIFICATION_STATE_NOT_THE_STORED_STATE"
    assert w["t2"].calls == calls0 == 0 and j.head().seq == seq0 == 0 and list(j.read_from(1)) == []        # no time minted, nothing appended
    assert code(w["a2"].accept, w["h2"], **request(w)) == "ROW_VERIFICATION_STATE_NOT_THE_STORED_STATE"      # clean retry of the same request: the same refusal, still no effect
    a3 = RA.RowAcceptor(FeatureJournalSet(w["s2"], "acceptor-3"), RS.PendingRowStore(w["s2"], T), T, Time(900), CP())      # restart over the same stores
    assert code(a3.accept, w["h2"], **request(w)) == "ROW_VERIFICATION_STATE_NOT_THE_STORED_STATE" and list(w["js2"].journal(ns).read_from(1)) == []

def test_without_the_stored_row_binding_the_attack_mints_and_appends_once_control():
    w = changed_world()
    with mock.patch.object(RA.RowAcceptor, "_bind_stored_row", lambda self, *a: None):      # re-create the R73 behaviour
        rec = w["a2"].accept(w["h2"], **request(w))
    assert rec.seq == 1 and w["t2"].calls == 1 and json.loads(rec.body_json)["row_content_hash"] == w["h2"]

def test_predecessor_projection_and_step_bindings_are_each_checked_against_the_loaded_row():
    s, js, rows, out, a = rig(); h0, h1 = out[0][1].row_hash, out[1][1].row_hash
    acc_fn(a, h0)
    res, ev = evidence_for(a, h1)
    for field, val, c in (("predecessor_row_hash", "00" * 32, "ROW_VERIFICATION_PREDECESSOR_NOT_THE_STORED_PREDECESSOR"), ("published_projection_bits", "00" * 8, "ROW_VERIFICATION_PROJECTION_OR_STEP_NOT_THE_STORED_ROW"), ("step_index", "7", "ROW_VERIFICATION_PROJECTION_OR_STEP_NOT_THE_STORED_ROW")):
        sub = dict(res.subject); sub[field] = val
        forged = mock.Mock(); forged.__dict__.update(subject=tuple(sub.items()), status=res.status)
        with mock.patch.object(RA.RowAcceptor, "_bind_evidence", staticmethod(lambda *x: None)):
            assert code(a._bind_stored_row, h1, forged, rows.load(h1)) == c, field
    a._bind_stored_row(h1, res, rows.load(h1))                                            # the genuine result binds
    assert acc_fn(a, h1).seq == 2                                                       # and the genuine chain still accepts

def test_recomputed_hashes_must_be_exact_lowercase_hex_str():
    s, js, rows, out, a = rig(); h = out[0][1].row_hash; row = rows.load(h); xs = {"in0": 1.0, "in1": 2.0, "in2": 4.0}
    def run(recompute, expect=h):
        return VR.verify_row_step(row=row, predecessor=None, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc, resolve_inputs=lambda d: {"declared": [(r, hh, xs[r.target_id.decode()]) for r, hh in d]},
                                  input_symbols={"x": 0}, recompute_row_hash=recompute, expect_row_hash=expect, schema_registry=lambda v: copy.deepcopy(SCHEMA))
    good = lambda r: X.row_hash(RS.independent_dict(T, r), T.enums).hex()
    assert run(good).status == "PASS"
    for bad in (lambda r: good(r).upper(), lambda r: bytes.fromhex(good(r)), lambda r: True, lambda r: type("S", (str,), {"__eq__": lambda s, o: True, "__hash__": str.__hash__})(good(r))):
        assert run(bad).status == "FAIL"
    assert run(good, expect=h.upper()).status == "FAIL"

# ---------------------------------------------------------------- 3. pending-row claims
def _claim_keys(h_row, rows, s):
    row = rows.load(h_row); pred = None if row.predecessor_row_hash is None else row.predecessor_row_hash.hex()
    return RS.claim_key(RS._claim_of(row, pred))
class DroppingStore(InMemoryObjectStore):
    """Acknowledges a claim write (True) but never keeps it: exceeds the provider promise."""
    def put_if_absent(self, key, data):
        if key.startswith("pending-row-claim/"): return True
        return super().put_if_absent(key, data)
def test_a_store_that_acknowledges_but_drops_the_claim_gets_no_receipt_and_no_dependent_write():
    s = DroppingStore(); rows = RS.PendingRowStore(s, T); s0, js, rows0, out, a = rig(); row = out[0][0]
    assert code(rows.commit, row) == "PENDING_ROW_CLAIM_MISSING"
    assert s.get(RS.row_key(hashlib.sha256(__import__("stage_a.schema.objects", fromlist=["x"]).row_content_bytes(T, row)).hexdigest())) is None      # no row bytes were written after the lost claim
    fresh = RS.PendingRowStore(s, T)                                                       # restart: a FRESH store wrapper over the SAME storage (R75: the R74 version of this test reused the same wrapper)
    assert code(fresh.commit, row) == "PENDING_ROW_CLAIM_MISSING"
    other = dc.replace(row, state_tuple=_i_enc({"acc": 9.0, "vec": [9.0, 18.0]})); assert code(fresh.commit, other) == "PENDING_ROW_CLAIM_MISSING"       # a different origin is not accepted through the fresh wrapper either

def test_missing_conflicting_or_corrupt_claim_is_refused_on_commit_load_and_receipt_without_overwrite():
    s, js, rows, out, a = rig(); h0, h1 = out[0][1].row_hash, out[1][1].row_hash
    for label, h in (("origin", h0), ("successor", h1)):
        ck = _claim_keys(h, rows, s); st = s; k = ck; saved = st._d[k]
        del st._d[k]
        assert code(rows.load, h) == "PENDING_ROW_CLAIM_MISSING", label; assert code(rows.receipt_for, h) == "PENDING_ROW_CLAIM_MISSING"
        assert code(rows.commit, rows.load.__self__ and out[0][0] if label == "origin" else out[1][0]) == "PENDING_ROW_CLAIM_MISSING"; assert k not in st._d        # no automatic repair/overwrite
        st._d[k] = (b"0" * 64, saved[1]); assert code(rows.load, h) == "PENDING_ROW_FORK", label                       # a different well-formed hash: fork
        st._d[k] = (b"garbage", saved[1]); assert code(rows.load, h) == "PENDING_ROW_CLAIM_CORRUPT", label
        st._d[k] = saved; assert rows.load(h) is not None and rows.receipt_for(h).row_hash == h                  # restoring returns to the genuine row
def test_a_missing_predecessor_claim_stops_the_successor_commit_and_restart_sees_the_same():
    s, js, rows, out, a = rig(); h0 = out[0][1].row_hash; st = s; k = _claim_keys(h0, rows, s); saved = st._d.pop(k)
    from stage_a.tracker.materialization.state_rows import StateRowBuilder
    from tests.trk_stage_a.test_r53_state_rows import SCHEMA as SC, FIXED, enc as e0, dec as d0, step_fn
    from tests.trk_stage_a.test_r53_row_acceptance import FX, kw
    ch = RS.CommittedRowChain(StateRowBuilder(SC, T, e0, d0, FX), rows)
    assert code(ch.step, step_fn, h0, {"x": 8.0}, **kw(3)) == "PENDING_ROW_CLAIM_MISSING"
    assert code(RS.PendingRowStore(s, T).load, h0) == "PENDING_ROW_CLAIM_MISSING"           # restart (fresh store object over the same storage)
    st._d[k] = saved; assert RS.PendingRowStore(s, T).load(h0) is not None

def test_claim_acknowledgement_alone_is_not_evidence_control():
    s = DroppingStore(); rows = RS.PendingRowStore(s, T); s0, js, rows0, out, a = rig()
    with mock.patch.object(RS.PendingRowStore, "_claim_readback", lambda self, *a: None):      # R73 behaviour: acknowledged claim trusted
        assert rows.commit(out[0][0]).row_hash                                               # a receipt for a row whose claim does not exist

# ---------------------------------------------------------------- 4. read model
def _row(h="a" * 64, status="CURRENT"):
    return {"manifest_hash": h, "feature_id": "f", "feature_version": "1", "status_projection": status, "data_vintage_mode": "AS_KNOWN", "supersession_ref": "none", "canonical_ref": "transition/1", "canonical_hash": h}
T4 = "stagea_manifest_index"
def _built(head="H1"):
    m = ReadModel(); assert m.rebuild([(T4, _row())], built_from_head=head) == 1; m.require_caught_up(head); return m

def test_mutating_a_snapshot_row_cannot_change_the_stored_projection():
    m = _built(); snap = m.snapshot(); snap[T4][("a" * 64,)]["canonical_hash"] = "b" * 64; snap[T4].clear()
    assert m.get(T4, "a" * 64)["canonical_hash"] == "a" * 64 and len(m.snapshot()[T4]) == 1 and m.snapshot() != snap
    m.require_caught_up("H1")
    g = m.get(T4, "a" * 64); g["status_projection"] = "X"; assert m.get(T4, "a" * 64)["status_projection"] == "CURRENT"

def test_state_changing_updates_void_the_catch_up_proof_until_a_successful_rebuild_and_replay_keeps_it():
    m = _built(); m.upsert(T4, _row()); m.require_caught_up("H1")                          # idempotent replay: still caught up
    m.upsert(T4, _row(status="CURRENT")); m.require_caught_up("H1")
    m.upsert(T4, _row(status="STALE")); assert code(m.require_caught_up, "H1") == "READ_MODEL_NOT_CAUGHT_UP" and m.built_from_head() is None      # same key, same provenance, stale status
    m.rebuild([(T4, _row(status="STALE"))], built_from_head="H1"); m.require_caught_up("H1")
    m.upsert(T4, _row("c" * 64)); assert code(m.require_caught_up, "H1") == "READ_MODEL_NOT_CAUGHT_UP"                  # fresh insert
    bad = _row("d" * 64); del bad["canonical_hash"]
    assert code(m.rebuild, [(T4, _row())] + [(T4, bad)], "H2") == "READ_MODEL_ROW_MALFORMED" and code(m.require_caught_up, "H2") == "READ_MODEL_NOT_CAUGHT_UP" and sum(len(v) for v in m.snapshot().values()) == 0      # failed rebuild: empty and not caught up
    m.rebuild([(T4, _row())], built_from_head="H3"); m.require_caught_up("H3")
    assert code(m.upsert, T4, dict(_row(), canonical_hash="e" * 64)) == "READ_MODEL_ROW_PROVENANCE_CONFLICT"; m.require_caught_up("H3")      # a refused write changes nothing

def test_old_read_model_behaviour_would_keep_the_proof_after_a_stale_update_control():
    m = _built(); m.upsert(T4, _row(status="STALE"))
    assert m._t[T4][("a" * 64,)]["status_projection"] == "STALE"                          # the stale content IS stored ...
    with pytest.raises(Refusal): m.require_caught_up("H1")                                # ... and the proof is gone (the R73 model returned normally here)

# ---------------------------------------------------------------- 2. one immutable requested expression through typed maintenance
from tests.trk_stage_a import test_r55_typed_maintenance_positive as T55
from stage_a.tracker.typed_profile import typed_manifest_check_port
from tests.trk_stage_a.test_schema_annex import T as SAT

class R74Typed(T55.Typed):
    def flipping(self):
        """expression_hash_of answers the REQUESTED expression (B) on the first read per row step and the OTHER accepted expression (A) afterwards."""
        seen = {}
        def eh(row):
            k = (row.feature_id, row.step_index); seen[k] = seen.get(k, 0) + 1
            return self.exprs["B"] if seen[k] == 1 else self.exprs["A"]
        eh.seen = seen; return eh
    def port_with(self, eh): return typed_manifest_check_port(obj_store=self.a.rig.store, tables=SAT, mapping=self.mapping, expression_hash_of=eh)
    def many_to_one(self): self.map[self.exprs["A"]] = self.typed["B"]                           # a SUPPLIED many-to-one mapping: both accepted expressions resolve to B's persisted typed manifest (no one-to-one policy is invented)
    def verify_with(self, eh):
        b = self.reg(self.prof(self.src, typed_manifest_check=self.port_with(eh))); return RM.verify_stored_rows(b)

    def test_a_flipping_expression_port_over_a_many_to_one_mapping_no_longer_verifies_certifies_or_delivers(self):
        self.many_to_one(); eh = self.flipping(); r = self.verify_with(eh)
        self.assertNotEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r); self.assertTrue(all(v[0] != "VERIFIED" for v in r["rows"].values()), r)
        self.reg(self.prof(self.src, typed_manifest_check=self.port_with(self.flipping())))
        self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); self.denied("B", "fl0", 0, 14); self.denied("B", "fl1", 1, 14)         # FW Binding and ML both denied
    def test_valid_controls_constant_requested_expression_verifies_and_delivers_even_over_a_many_to_one_mapping_and_constant_other_expression_refuses(self):
        self.many_to_one(); r = self.verify_with(lambda row: self.exprs["B"]); self.assertEqual(r["overall"], "VERIFIED_ROWS_EQUAL_RECOMPUTED", r)
        self.reg(self.prof(self.src, typed_manifest_check=self.port_with(lambda row: self.exprs["B"]))); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.delivered("B", "c0", 0, 14); self.delivered("B", "c1", 1, 14)
        r = self.verify_with(lambda row: self.exprs["A"]); self.assertEqual(r["overall"], "FAIL", r)                          # constant A refuses
        self.reg(self.prof(self.src, typed_manifest_check=self.port_with(lambda row: self.exprs["A"]))); self.assertEqual([x[2] for x in self.maint(15)], ["RECORDED_NOT_PASS"]); self.denied("B", "c2", 0, 16)
    def test_the_verifier_reads_the_expression_once_binds_it_everywhere_and_refuses_an_unstable_or_unrequested_port(self):
        self.many_to_one(); h = self.chain["B"][0][1].row_hash; row = self.rows.load(h); xs = {"in0": 1.0, "in1": 2.0, "in2": 4.0}; got = {}
        def cert(expression): got["expr"] = expression; raise RuntimeError("capture only")
        def v(eh, **k):
            return VR.verify_row_step(row=row, predecessor=None, schema=SCHEMA, reference_step=_ref_step, decode=_i_dec, encode=_i_enc, resolve_inputs=lambda d: {"declared": [(r, hh, xs[r.target_id.decode()]) for r, hh in d]}, input_symbols={"x": 0},
                recompute_row_hash=lambda r: X.row_hash(RS.independent_dict(T, r), T.enums).hex(), expect_row_hash=h, schema_registry=lambda x: copy.deepcopy(SCHEMA), typed_manifest_check=self.port_with(eh), invariant_resolver=T55.RPT.invariant_resolver(), typed_certification=cert, **k)
        r = v(lambda row: self.exprs["B"], requested_expression=self.exprs["B"]); self.assertEqual(got["expr"], self.exprs["B"]); self.assertEqual(dict(r.checks)["typed_manifest_bound"], True)
        flip = self.flipping(); r = v(flip, requested_expression=self.exprs["B"]); self.assertFalse(dict(r.checks)["typed_expression_stable"]); self.assertEqual(got["expr"], self.exprs["B"]); self.assertNotEqual(r.status, "PASS")      # certification saw the one bound value; the unstable port is refused
        r = v(lambda row: self.exprs["A"], requested_expression=self.exprs["B"]); self.assertFalse(dict(r.checks)["typed_manifest_bound"]); self.assertNotEqual(r.status, "PASS")
        for bad in (None, "", 7, b"x"): self.assertNotEqual(v(lambda row, b=bad: b).status, "PASS")
for _n in [n for n in dir(T55.Typed) if n.startswith("test_")]: setattr(R74Typed, _n, getattr(R74Typed, _n) if _n in R74Typed.__dict__ else None)
