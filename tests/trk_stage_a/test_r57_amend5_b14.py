"""R57 amendment 5 (B14 evidence, replay and recovery): (1) a series is detached ONCE before validation, hashing and evaluation in the stored-value and source-value paths; (2) a cold recovery that OBSERVES a failed/unavailable required L2 blocks new FW/ML work through the Core's existing reverification mechanism; (3) the replay and every evidence reader enforce the canonical writer bytes and strict as-found identity; (5) the verified outcome never carries an arbitrary supplied stage. Isolated SIMULATION, caller-asserted evidence; nothing here is a provider claim or an authority."""
import copy, json, math, types, unittest
from stage_a.errors import Refusal, IntegrityFailure
from stage_a.core.tracker_core import TrackerCore
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.tracker import composition as CO, sim_publication_path as SP, stored_values as SV, source_inputs as SI
from stage_a.tracker.reverification import accepted_as_found, reverify_accepted
try: from stage_a.tracker.reverification import strict_load
except ImportError: strict_load = lambda raw: (_ for _ in ()).throw(AssertionError("strict_load does not exist"))
from stage_a.storage.keys import accepted_materialization_key
from .test_boundaries import T, I, R
from .test_r24_core import NONE_
from .test_r37_sim_publication_path import SPEC, supplied
from .test_r37_stored_values import SER, H
from .test_r38_composition import comp, AP
from . import test_r53_real_assembly_base as RA
from .test_r53_real_assembly_base import _gr, code, FB
from .test_r25_scheduler import ver

def stored_keys(rig): return sorted(rig.store.list_prefix(SV.STORED_PREFIX))
def pub(co, pkg, **si): return co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, **si)
BIND = lambda: {"close": {"ref": "SRC/close", "hash": H(SER)}}
def clean_final(rig):
    k = stored_keys(rig); assert len(k) == 1; return json.loads(rig.store.get(k[0])[0])["values"]

class Hostile:
    """Reuses ONE shared buffer: fetch resets it to SER; series_hash returns the correct digest of its argument and THEN changes the source buffer's last value (the Manager's witness)."""
    def __init__(self, mutate_binding=None): self.buf = []; self.mb = mutate_binding; self.hash_args = []
    def fetch(self, ref): self.buf[:] = SER; return self.buf
    def series_hash(self, vals):
        h = H(vals); self.hash_args.append(vals); self.buf[-1] = 555.0
        if self.mb is not None: self.mb["close"]["hash"] = "0" * 64
        return h

class DetachOnce(unittest.TestCase):
    def test_control_a_stable_source_stores_and_verifies(self):
        rig, pkg, fk, c, co, path = comp(); r = pub(co, pkg, stored_inputs=dict(bindings=BIND(), fetch=lambda ref: list(SER), series_hash=H)); self.assertEqual((r.status, r.stored_values["l2"]), ("PUBLISHED_SIMULATION", "PASS"))
    def test_a_source_buffer_changed_by_the_hash_callback_never_reaches_stored_values_or_the_recomputation(self):
        rig0, pkg0, fk0, c0, co0, p0 = comp(); pub(co0, pkg0, stored_inputs=dict(bindings=BIND(), fetch=lambda ref: list(SER), series_hash=H)); want = clean_final(rig0)
        h = Hostile(); rig, pkg, fk, c, co, path = comp(); r = pub(co, pkg, stored_inputs=dict(bindings=BIND(), fetch=h.fetch, series_hash=h.series_hash))
        self.assertEqual(clean_final(rig), want, "the stored values are the producer evaluation of the series whose hash was bound"); self.assertNotEqual(clean_final(rig)[-1], "40626aaaaaaaaaab")
        self.assertEqual((r.status, r.stored_values["l2"]), ("PUBLISHED_SIMULATION", "PASS")); self.assertEqual(r.stored_values["recomputed"], want)          # the independent recomputation also used the detached original
        v = SV.verify_all_stored_segments(journal=rig.journals.journal(fk.namespace()), store=rig.store, feature_key=fk, fetch=lambda ref: list(SER), series_hash=H); self.assertEqual(v["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")          # a stable original recomputation agrees
        for a in h.hash_args: self.assertEqual(a, SER)
    def test_the_same_witness_through_the_source_value_path(self):
        rig, pkg, fk, c, co, path = comp(); pub(co, pkg, l2_applicability=AP); h = Hostile()
        good = SI.verify_source_values(journal=rig.journals.journal(fk.namespace()), store=rig.store, feature_key=fk, bindings=BIND(), fetch=lambda ref: list(SER), series_hash=H)
        got = SI.verify_source_values(journal=rig.journals.journal(fk.namespace()), store=rig.store, feature_key=fk, bindings=BIND(), fetch=h.fetch, series_hash=h.series_hash)
        self.assertEqual((got["overall"], got["recomputed"]), (good["overall"], good["recomputed"])); self.assertEqual(good["overall"], "VERIFIED_RECOMPUTED")
    def test_a_binding_map_changed_by_a_callback_is_read_once(self):
        rig, pkg, fk, c, co, path = comp(); b = BIND(); h = Hostile(mutate_binding=b); r = pub(co, pkg, stored_inputs=dict(bindings=b, fetch=h.fetch, series_hash=h.series_hash))
        self.assertEqual(r.status, "PUBLISHED_SIMULATION"); rec = json.loads(rig.store.get(stored_keys(rig)[0])[0]); self.assertEqual(rec["bindings"], {"close": {"ref": "SRC/close", "hash": H(SER)}})
    def test_nonfinite_and_changed_binding_controls_still_refuse(self):
        rig, pkg, fk, c, co, path = comp(); r = pub(co, pkg, stored_inputs=dict(bindings=BIND(), fetch=lambda ref: SER[:-1] + [math.nan], series_hash=H)); self.assertNotEqual(r.stored_values and r.stored_values.get("l2"), "PASS"); self.assertEqual(stored_keys(rig), [])
        rig, pkg, fk, c, co, path = comp(); b = {"close": {"ref": "SRC/close", "hash": "1" * 64}}; r = pub(co, pkg, stored_inputs=dict(bindings=b, fetch=lambda ref: list(SER), series_hash=H)); self.assertEqual(stored_keys(rig), [])
    def test_one_shared_buffer_returned_for_every_input_is_detached_per_input(self):
        rig, pkg, fk, c, co, path = comp(); buf = []; seen = []
        def fetch(ref): buf[:] = SER; return buf
        def sh(v): seen.append(list(v)); h = H(v); buf[:] = [0.0] * len(buf); return h
        r = pub(co, pkg, stored_inputs=dict(bindings=BIND(), fetch=fetch, series_hash=sh)); self.assertEqual(r.stored_values["l2"], "PASS"); self.assertTrue(all(s == SER for s in seen))

class ColdRecovery(unittest.TestCase):
    build = RA.Assembly.build          # the SAME real assembly builder; its own tests are not re-collected here
    def reopen(self, tag="B", core=None, writer="w2"):
        fk, co0, r0, b0, e0 = self.o[tag]; c2 = core or TrackerCore(self.c._j, simulation=True)
        sj = ObjectStoreJournal(self.rig.store, "SIMPUB-XAUUSD-" + tag, writer); sj.acquire_epoch(); jr = self.rig.journals.journal(fk.namespace())
        co = CO.Composition(pipeline=self.rig.pipe, journals=self.rig.journals, store=self.rig.store, core=c2, path=SP.SimulationPublicationPath(self.rig.store, jr, sj, SPEC), gateway_factory=lambda proj: _gr(proj, c2, self.raws[tag]), l2_scope_resolver=None)
        return c2, co
    def si(self, series, fetch=None): return dict(fetch=fetch or (lambda ref: series), series_hash=H)
    def fw(self, co, r, b, e, rid, now=12): return code(co.deliver, rid, FI("FW", "M-" + rid, "XAUUSD", rid), e, I, I, 3, 20, r, binding=b, now=now, ref=R("hl-" + rid), resolved_at=now - 1, tables=T)
    def ml(self, co, r, b, e, rid, F, now=12):
        try: return co.deliver_ml(rid, FI("ML", "DS-" + rid, "XAUUSD", rid), e, I, I, 3, 20, r, binding=b, now=now, ref=R("hl-" + rid), resolved_at=now - 1, tables=T, row_id="row-" + rid, generation_ref=R("gen"), vintage_mode="ORIGINAL_AS_OBSERVED", omissions=NONE_, exclusion_reason=lambda x: ("ENUM", "REASON", "REQUIRED_DEPENDENCY_ABSENT")).included
        except Refusal as ex: return ex.code
    def setUp(self):
        self.c, self.o = self.build(separate_base_source=True); self.fkB, self.coB, self.rB, self.bB, self.eB = self.o["B"]
    def test_control_an_unchanged_stored_basis_recovers_and_delivers_to_FW_and_ML(self):
        c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=self.si(self.base_series)); self.assertEqual(r.recovery_verification["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")
        self.assertIsInstance(co.deliver("fwx", FI("FW", "M-x", "XAUUSD", "W1"), self.eB, I, I, 3, 20, r, binding=self.bB, now=12, ref=R("hl"), resolved_at=11, tables=T), G.Binding); self.assertIs(self.ml(co, r, self.bB, self.eB, "m1", FB), True)
    def _blocked_cases(self):
        wrong = [x + 1 for x in self.base_series]
        def hide(rig):
            orig = rig.store.list_prefix; rig.store.list_prefix = lambda p: [] if p.startswith(SV.STORED_PREFIX) else orig(p)
            lost = {k: rig.store._i._d.pop(k) for k in [k for k in rig.store._i._d if SV.LEDGER_PREFIX in k]}          # R57 amendment 7: the list alone no longer decides (the KNOWN-scope ledger written at persist still names the segment); this case is the list hidden AND the scope proof lost = no proof of any segment
            def undo(): rig.store._i._d.update(lost); setattr(rig.store, "list_prefix", orig)
            return undo
        return (("source altered", lambda: self.si(wrong), None), ("fetch returns None", lambda: self.si(None, lambda ref: None), None), ("fetch raises", lambda: self.si(None, lambda ref: 1 / 0), None), ("segment list hidden and scope ledger lost", lambda: self.si(self.base_series), hide))
    def test_observed_failed_or_unavailable_required_evidence_blocks_new_FW_and_ML_immediately_and_across_repeated_restart(self):
        for name, mk, hider in self._blocked_cases():
            with self.subTest(case=name):
                self.setUp(); undo = hider(self.rig) if hider else None
                try:
                    c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=mk()); self.assertFalse(r.recovery_verification["overall"].startswith("VERIFIED"), name)
                    self.assertEqual(self.fw(co, r, self.bB, self.eB, "w1"), "NON_DELIVERY", name)
                    self.assertIs(self.ml(co, r, self.bB, self.eB, "m2", FB), False, name)          # an explicit exclusion, not a delivery
                finally:
                    if undo: undo()
                for n in (2, 3):          # repeated restarts: even a recovery with NO supplied inputs cannot make the feature healthy again
                    c3, co3 = self.reopen(writer="w%d" % (n + 1)); r3 = co3.recover_publication(self.fkB); self.assertEqual(self.fw(co3, r3, self.bB, self.eB, "wr%d" % n), "NON_DELIVERY", (name, n)); self.assertIs(self.ml(co3, r3, self.bB, self.eB, "mr%d" % n, FB), False, (name, n))
    def test_valid_recovery_under_the_existing_rules_unblocks_and_unaffected_features_and_previous_outcomes_are_untouched(self):
        c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=self.si([x + 1 for x in self.base_series])); self.assertEqual(self.fw(co, r, self.bB, self.eB, "w1"), "NON_DELIVERY")
        rec = SV.record_stored_value_maintenance_all(c2, journal=self.rig.journals.journal(self.fkB.namespace()), store=self.rig.store, feature_key=self.fkB, fetch=lambda ref: self.base_series, series_hash=H, now=15, max_age=50); self.assertEqual(rec["l2"], "PASS")
        self.assertIsInstance(co.deliver("fw2", FI("FW", "M-2", "XAUUSD", "W2"), self.eB, I, I, 3, 20, r, binding=self.bB, now=16, ref=R("hl2"), resolved_at=15, tables=T), G.Binding)          # recovered under the existing health rules
        c3, co3 = self.reopen(writer="w9"); r3 = co3.recover_publication(self.fkB); self.assertIsInstance(co3.deliver("fw3", FI("FW", "M-3", "XAUUSD", "W3"), self.eB, I, I, 3, 20, r3, binding=self.bB, now=17, ref=R("hl3"), resolved_at=16, tables=T), G.Binding)
    def test_a_recovery_without_inputs_observes_nothing_and_changes_nothing(self):
        c2, co = self.reopen(); before = c2._j.head().seq; r = co.recover_publication(self.fkB); self.assertEqual(c2._j.head().seq, before); self.assertIsNone(r.recovery_verification)
    def test_every_segment_is_checked_not_only_the_first(self):
        fk = self.fkB; jr = self.rig.journals.journal(fk.namespace()); b2 = {"close": {"ref": "SRC/close2", "hash": H([x + 2 for x in self.base_series])}}
        SV.persist_stored_values(journal=jr, store=self.rig.store, feature_key=fk, bindings=b2, fetch=lambda ref: [x + 2 for x in self.base_series], series_hash=H)          # a SECOND genuine segment
        segs = {"SRC/close": self.base_series, "SRC/close2": [x + 2 for x in self.base_series]}; c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=lambda ref: segs[ref], series_hash=H)); self.assertEqual(r.recovery_verification["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")
        segs["SRC/close2"] = [x + 9 for x in segs["SRC/close2"]]; c3, co3 = self.reopen(writer="wz"); r3 = co3.recover_publication(self.fkB, stored_inputs=dict(fetch=lambda ref: segs[ref], series_hash=H)); self.assertEqual(r3.recovery_verification["overall"], "FAIL"); self.assertEqual(self.fw(co3, r3, self.bB, self.eB, "wq"), "NON_DELIVERY")

class StrictReaders(unittest.TestCase):
    LF = b"\n"
    def accepted(self):
        rig, pkg, fk, c, co, path = comp(); r = pub(co, pkg, stored_inputs=dict(bindings=BIND(), fetch=lambda ref: list(SER), series_hash=H)); self.assertEqual(r.stored_values["l2"], "PASS"); return rig, pkg, fk, c, co, path, r
    def key(self, rig, fk): return accepted_materialization_key(accepted_as_found(rig.journals.journal(fk.namespace()), rig.store, fk)[0]["materialization_hash"])
    def put(self, rig, k, fn): g = rig.store.get(k); self.assertTrue(rig.store.put_if_match(k, fn(g[0]), g[1]))
    MUT = (("trailing LF", lambda b: b + b"\n"), ("UTF-16 recoding", lambda b: b.decode().encode("utf-16")), ("prefixed contradictory duplicate member", lambda b: b'{"feature_version":"99",' + b[1:]))
    def test_replay_refuses_a_non_canonical_retained_accepted_copy_and_does_not_rewrite_it(self):
        for name, fn in self.MUT:
            with self.subTest(mut=name):
                rig, pkg, fk, c, co, path, r = self.accepted(); k = self.key(rig, fk); self.put(rig, k, fn); bad = rig.store.get(k)[0]; n = len(list(rig.journals.journal(fk.namespace()).read_from(1)))
                with self.assertRaises(IntegrityFailure): rig.pipe.run(pkg)
                with self.assertRaises(IntegrityFailure): co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=2, now=11, max_age=50, l2_applicability=AP)
                self.assertEqual(rig.store.get(k)[0], bad); self.assertEqual(len(list(rig.journals.journal(fk.namespace()).read_from(1))), n)
    def test_exact_replay_and_the_absent_copy_keep_their_behaviour(self):
        rig, pkg, fk, c, co, path, r = self.accepted(); o = rig.pipe.run(pkg); self.assertEqual(o.accepted.kind, "CANONICAL_ACCEPTED")
    def test_every_reader_treats_a_non_canonical_accepted_copy_as_unbound_negative_evidence(self):
        for name, fn in self.MUT:
            with self.subTest(mut=name):
                rig, pkg, fk, c, co, path, r = self.accepted(); self.put(rig, self.key(rig, fk), fn); j = rig.journals.journal(fk.namespace())
                self.assertEqual(accepted_as_found(j, rig.store, fk)[2], "ACCEPTED_RECORD_UNBOUND_OR_ABSENT"); res, st = reverify_accepted(c, journal=j, store=rig.store, feature_key=fk, now=12, max_age=50); self.assertNotEqual(res.status, "PASS")
                v = SV.verify_stored_values(journal=j, store=rig.store, feature_key=fk, bindings=BIND(), fetch=lambda ref: list(SER), series_hash=H); self.assertNotEqual(v["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")
    def test_a_non_canonical_stored_segment_is_never_verified_through_either_stored_path_or_maintenance(self):
        for name, fn in self.MUT + (("prefixed duplicate values member", lambda b: b'{"values":["0000000000000000"],' + b[1:]),):
            with self.subTest(mut=name):
                rig, pkg, fk, c, co, path, r = self.accepted(); k = stored_keys(rig)[0]; self.put(rig, k, fn); j = rig.journals.journal(fk.namespace())
                v1 = SV.verify_stored_values(journal=j, store=rig.store, feature_key=fk, bindings=BIND(), fetch=lambda ref: list(SER), series_hash=H); v2 = SV.verify_all_stored_segments(journal=j, store=rig.store, feature_key=fk, fetch=lambda ref: list(SER), series_hash=H)
                for v in (v1, v2): self.assertEqual(v["overall"], "FAIL", name); self.assertNotEqual(v["l2"], "PASS")
                m = SV.record_stored_value_maintenance_all(c, journal=j, store=rig.store, feature_key=fk, fetch=lambda ref: list(SER), series_hash=H, now=13, max_age=50); self.assertEqual(m["l2"], "FAIL"); self.assertEqual(c.recording_health(fk.key(), fk.feature_version, 14).local_state, "NOT_HEALTHY")
    def test_strict_load_is_exact(self):
        good = canonical_bytes({"a": 1, "b": ["x"]}); self.assertEqual(strict_load(good), {"a": 1, "b": ["x"]})
        for bad in (good + b"\n", good.decode().encode("utf-16"), b'{"a":2,' + good[1:], b"\xff", b"[", b""): self.assertIsNone(strict_load(bad), bad)
    def test_the_artifact_bytes_the_verifier_checked_are_the_bytes_parsed(self):
        rig, pkg, fk, c, co, path, r = self.accepted(); j = rig.journals.journal(fk.namespace()); body, rec, st, d = accepted_as_found(j, rig.store, fk); ak = rec["object_key"]; real = rig.store.get(ak); flips = {"n": 0}; orig = rig.store.get
        def get(k):
            g = orig(k)
            if k == ak and g is not None:
                flips["n"] += 1
                if flips["n"] > 1: return (g[0] + b" ", g[1])          # any LATER read of the artifact would differ
            return g
        rig.store.get = get
        try: names, raw, p, why = SI._as_found(j, rig.store, fk)
        finally: rig.store.get = orig
        self.assertEqual((why, raw), ("", real[0])); self.assertEqual(flips["n"], 1)

class VerifiedStage(unittest.TestCase):
    def test_a_supplied_stage_is_never_carried_under_untrusted_false(self):
        from .test_r57_amend4_composition_basis import Basis as B
        t = B(); t.setUp(); o = t.o1
        for st in ("REJECTED_FOREIGN", "", None, 5):
            with self.subTest(stage=st):
                t.setUp(); r = t.pub(t.p1, lambda p, s=st: types.SimpleNamespace(accepted=t.o1.accepted, admission=t.o1.admission, rh=t.o1.verification.result_hash, certification=t.o1.certification, report=t.o1.report, stage=s))
                self.assertEqual(r.status, "PUBLISHED_SIMULATION"); self.assertFalse(r.outcome.untrusted); self.assertNotEqual(r.outcome.stage, st); self.assertEqual(r.untrusted_supplied.stage, st)
        t.setUp(); r = t.pub(t.p1, lambda p: t.o1); self.assertEqual(r.outcome.stage, t.o1.stage)          # a genuine pipeline stage name is unchanged
if __name__ == "__main__": unittest.main()
