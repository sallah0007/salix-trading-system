"""R66: `PendingRowStore.commit` reads the caller's row ONCE (same defect class as the typed manifest store, found by following the Manager's TR-04 pattern into the sibling store). Reproduced on R65: a tuple subclass on `input_refs_and_hashes` that answers the original on the first two iterations and a different input afterwards wrote the claim, the row key and the sidecar and then refused; later reads committed a sidecar for different content."""
import dataclasses
import pytest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.schema import objects as O
from stage_a.schema.encoding import Ref
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.tracker.materialization import row_store as RS
from tests.trk_stage_a.test_r53_row_store import rig, chain_of, T
class Drift(tuple):
    def __new__(cls, v, n, alt): o = tuple.__new__(cls, v); o.n, o.reads, o.alt = n, 0, alt; return o
    def __iter__(self):
        self.reads += 1; return tuple.__iter__(self) if self.reads <= self.n else iter(self.alt)
class SB(bytes): pass
class SS(str): pass
class SRef(Ref): pass
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
    assert False, "no refusal was raised"          # R66: an AssertionError (not pytest's DID NOT RAISE `Failed`), so a missing protection is an exact assertion failure
def row0():
    s, b, rows, _ = rig(); return chain_of(s, b, rows, [1.0])[0][0]
def fresh(): s = InMemoryObjectStore(); return s, RS.PendingRowStore(s, T)
def test_reproducer_drifting_tuple_subclass_writes_nothing_for_every_read_count():
    row = row0(); a0 = row.input_refs_and_hashes[0][0]; alt = ((Ref(a0.ref_type, b"zz"), b"\x01" * 32),)
    for n in range(1, 8):
        s, st = fresh(); m = dataclasses.replace(row, input_refs_and_hashes=Drift(row.input_refs_and_hashes, n, alt))
        assert code(st.commit, m) == "PENDING_ROW_INPUT_NOT_PLAIN", n; assert s._d == {}, n
    s, st = fresh(); rc = st.commit(row); assert st.load(rc.row_hash) == row              # the valid retry on the same store is not a fork or a conflict
def test_nonplain_leaves_and_containers_are_refused_before_any_write():
    row = row0(); ref = row.input_refs_and_hashes[0]
    bad = {"bytes_sub": dict(feature_id=SB(row.feature_id)), "str_sub": dict(feature_version=SS(row.feature_version)), "bool_step": dict(step_index=True), "float_time": dict(event_time=1.0),
           "pair_sub": dict(input_refs_and_hashes=(SRef(ref[0].ref_type, ref[0].target_id), ref[1])), "hash_sub": dict(input_refs_and_hashes=((ref[0], SB(ref[1])),)), "list_pairs": dict(input_refs_and_hashes=[list(ref)]), "pred_str": dict(predecessor_row_hash="ab" * 32)}
    bad["pair_sub"] = dict(input_refs_and_hashes=((SRef(ref[0].ref_type, ref[0].target_id), ref[1]),))
    for tag, kw in bad.items():
        s, st = fresh(); assert code(st.commit, dataclasses.replace(row, **kw)) == "PENDING_ROW_INPUT_NOT_PLAIN", tag; assert s._d == {}, tag
    s, st = fresh(); assert code(st.commit, "row") == "PENDING_ROW_INPUT_NOT_PLAIN"
def test_plain_list_is_equivalent_and_a_callback_mutating_the_callers_list_cannot_change_what_is_stored():
    row = row0(); lst = list(row.input_refs_and_hashes); m = dataclasses.replace(row, input_refs_and_hashes=lst); s, st = fresh(); real = s.put_if_absent
    def mut(k, v): lst.append((Ref(row.input_refs_and_hashes[0][0].ref_type, b"late"), b"\x02" * 32)); return real(k, v)
    s.put_if_absent = mut; rc = st.commit(m); s.put_if_absent = real
    assert rc.row_hash == O.row_content_hash(T, row).hex() and st.load(rc.row_hash) == row and st.receipt_for(rc.row_hash) == rc
def test_conflicts_forks_restart_and_exact_hash_str_are_unchanged():
    s, b, rows, _ = rig(); out = chain_of(s, b, rows, [1.0, 2.0]); r0, rc0 = out[0]; r1, rc1 = out[1]
    s2, st = fresh(); assert st.commit(r0) == st.commit(r0); st2 = RS.PendingRowStore(s2, T); assert st2.load(rc0.row_hash) == r0                    # idempotent; a new instance after restart
    for bad in (SS(rc0.row_hash), rc0.row_hash[:-1], None): assert code(st2.load, bad) == "BAD_ROW_HASH"
    other = dataclasses.replace(r0, state_tuple=r0.state_tuple[:-1] + bytes([r0.state_tuple[-1] ^ 1])); assert code(st2.commit, other) == "PENDING_ROW_FORK"          # a different row on the same origin claim is a fork
def test_dropped_write_and_wrong_sidecar_are_not_receipts():
    row = row0(); s, st = fresh(); h = O.row_content_hash(T, row).hex(); s.put_if_absent(RS.fields_key(h), b"{}")
    try: st.commit(row); raised = False
    except IntegrityFailure: raised = True
    assert raised, "a corrupt existing sidecar must not produce a receipt"                              # judged by the exact readback, never overwritten
    assert s.get(RS.fields_key(h))[0] == b"{}"
def test_a_sidecar_that_does_not_re_encode_to_the_bytes_blocks_every_write(monkeypatch):
    row = row0(); s, st = fresh(); monkeypatch.setattr(RS, "_to_json", lambda r: b"{}")
    try: st.commit(row); raised = False
    except IntegrityFailure: raised = True
    assert raised and s._d == {}                                                                                    # the claim, the row and the sidecar were all NOT written
def test_a_callback_between_the_snapshot_and_the_sidecar_cannot_change_what_is_stored(monkeypatch):
    row = row0(); lst = list(row.input_refs_and_hashes); m = dataclasses.replace(row, input_refs_and_hashes=lst); s, st = fresh(); real = RS.X.row_hash
    def hook(d, e): lst.append((Ref(row.input_refs_and_hashes[0][0].ref_type, b"late"), b"\x02" * 32)); return real(d, e)
    monkeypatch.setattr(RS.X, "row_hash", hook)
    try: rc = st.commit(m)
    except (Refusal, IntegrityFailure) as e: rc = None
    assert rc is not None, "the commit refused because a later step read the caller's mutated row"
    monkeypatch.undo(); assert st.load(rc.row_hash) == row
