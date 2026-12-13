"""R57 amendment 12 (item 1): the stored-segment POPULATION may grow before, during or after a verification, through any caller. SIMULATION only; synthetic; no production atomicity is claimed: a write landing after the last re-enumeration and before the Core record is closed only by the owner announcement (same store) or the durable ledger-versus-Core comparison at recovery/registration, never by an invented lock."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from stage_a.gateway import contracts as G
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker import composition as CO, stored_values as SV, stored_scope as SS, sim_publication_path as SP
from . import test_r38_composition as T38
from .test_r38_composition import comp, supplied, F, W, T, R, _entry, I
from .test_r37_sim_publication_path import SPEC
from .test_r37_stored_values import SER, H
SER_B = [x + 1 for x in SER]

class Pausing(dict):
    """The registered source: optionally PAUSES inside a fetch of SRC/close (after the verifier's enumeration)."""
    armed = False
    def __init__(s, *a): super().__init__(*a); s.entered, s.release = threading.Event(), threading.Event()
    def get(s, k, d=None):
        if s.armed and k == "SRC/close" and not s.entered.is_set(): s.entered.set(); s.release.wait(10)
        return super().get(k, d)

class Growth(unittest.TestCase):
    use_sync = True
    def setUp(self):
        rig, pkg, fk, c, co, path = comp(); self.rig, self.fk, self.c, self.co, self.key = rig, fk, c, co, fk.key(); self.res = Pausing({"SRC/close": SER}); res = self.res
        self.si = dict(bindings={"close": {"ref": "SRC/close", "hash": H(SER)}}, fetch=lambda ref: res.get(ref), series_hash=H)
        self.r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, stored_inputs=self.si); c.declare_ancestry_complete(self.key, "src")
        self.b1 = G.HealthBinding(F, fk.feature_version, I, I); c.associate_subject(self.key, self.b1, "assoc"); self.e = _entry(fid=F, ver=fk.feature_version); co.register_stored_maintenance(self.r, self.si); self.n = 0
        self.j = rig.journals.journal(fk.namespace())
        if not self.use_sync: co._use_sync = lambda fk: None          # amendment 13 layered control: the announcement/recovery/registration layers are tested WITHOUT the later durable comparison at use
    def deliver(self, co, r, now, c=None):
        self.n += 1; n = str(self.n)
        try: co.deliver("fw" + n, W("W" + n), self.e, I, I, 3, 20, r, binding=self.b1, now=now, ref=R("hl" + n), resolved_at=11, tables=T); return "DELIVERED"
        except Refusal as x: return x.code
    def persist_b(self):
        self.res["SRC/b"] = SER_B; return SV.persist_stored_values(journal=self.j, store=self.rig.store, feature_key=self.fk, bindings={"close": {"ref": "SRC/b", "hash": H(SER_B)}}, fetch=self.si["fetch"], series_hash=H)
    def maint(self, now): return [x[2] for x in self.co.run_maintenance([(self.key, "SCHEDULED")], now=now, max_age=50, max_items=4)]
    def verify_all(self): return SV.verify_all_stored_segments(journal=self.j, store=self.rig.store, feature_key=self.fk, fetch=self.si["fetch"], series_hash=H)["overall"]
    def reopen(self):
        rig = self.rig; c2 = TrackerCore(self.c._j, simulation=True); sj = ObjectStoreJournal(rig.store, "SIMPUB-" + self.fk.scope.instrument, "w%d" % id(object())); sj.acquire_epoch()
        co2 = CO.Composition(pipeline=rig.pipe, journals=rig.journals, store=rig.store, core=c2, path=SP.SimulationPublicationPath(rig.store, self.j, sj, SPEC), gateway_factory=self.co._gf, l2_scope_resolver=T38.RES)
        if not self.use_sync: co2._use_sync = lambda fk: None
        return c2, co2
    def test_control_an_unchanged_population_verifies_and_delivers(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 13), "DELIVERED")
    def test_a_segment_persisted_DURING_the_pass_is_never_covered_by_its_VERIFIED_and_every_consumer_denies_warm_and_cold(self):
        self.res.armed = True; out = {}; t = threading.Thread(target=lambda: out.setdefault("m", self.maint(12))); t.start(); self.assertTrue(self.res.entered.wait(10))
        self.persist_b(); del self.res["SRC/b"]          # B exists now but the registered source cannot serve it
        self.res.release.set(); t.join(10); self.assertFalse(t.is_alive())
        self.assertNotEqual(out["m"], ["VERIFIED"]); self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED"); self.assertIn(self.verify_all(), ("UNAVAILABLE", "FAIL"))
        c2, co2 = self.reopen(); r2 = co2.recover_publication(self.fk, stored_inputs=self.si); self.assertFalse(r2.recovery_health_reaffirmed); self.assertNotEqual(self.deliver(co2, r2, 16), "DELIVERED")
        self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED")
        self.res["SRC/b"] = SER_B; co2.register_stored_maintenance(r2, self.si)          # genuine repair: the source serves B again
        self.assertEqual([x[2] for x in co2.run_maintenance([(self.key, "SCHEDULED")], now=17, max_age=50, max_items=4)], ["VERIFIED"]); self.assertEqual(self.deliver(co2, r2, 18), "DELIVERED")
    def test_a_segment_persisted_BEFORE_the_pass_enumerates_denies_and_the_next_pass_with_the_source_repairs(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.persist_b(); del self.res["SRC/b"]
        self.assertNotEqual(self.maint(13), ["VERIFIED"]); self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED"); self.res["SRC/b"] = SER_B; self.assertEqual(self.maint(15), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 16), "DELIVERED")
    def test_a_segment_persisted_AFTER_a_completed_pass_invalidates_before_the_write_and_the_next_pass_covers_it(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 13), "DELIVERED"); self.persist_b()
        self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED")          # the t12 PASS is no proof for the grown population (B is servable here, but no pass has covered it)
        self.assertEqual(self.maint(15), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 16), "DELIVERED")
    def test_an_exact_replay_of_a_persisted_segment_is_no_growth_and_causes_no_health_churn(self):
        self.persist_b(); self.assertEqual(self.maint(12), ["VERIFIED"]); e0 = self.c._j.head().seq; self.persist_b(); self.assertEqual(self.c._j.head().seq, e0); self.assertEqual(self.deliver(self.co, self.r, 13), "DELIVERED")
    def test_a_persist_interrupted_after_the_scope_is_durably_known_leaves_a_known_absent_key_that_holds_until_a_genuine_retry(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); store = self.rig.store; real = store.put_if_absent; res = self.res; res["SRC/b"] = SER_B
        def boom(k, d, *a, **kw):
            if "stored-values/" in k and "observed" not in k and k.endswith("%s.json" % SV.segment_id({"close": {"ref": "SRC/b", "hash": H(SER_B)}})): raise OSError("lost write")
            return real(k, d, *a, **kw)
        store.put_if_absent = boom
        try:
            with self.assertRaises(OSError): self.persist_b()
        finally: store.put_if_absent = real
        self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED"); self.assertEqual(self.verify_all(), "UNAVAILABLE")          # known but absent: held, never a narrower scope
        self.assertNotEqual(self.maint(14), ["VERIFIED"]); self.persist_b(); self.assertEqual(self.maint(15), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 16), "DELIVERED")
    def test_a_writer_this_process_never_heard_is_caught_at_recovery_by_the_durable_ledger_versus_Core_comparison(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 13), "DELIVERED")
        SS._WATCH.clear(); self.persist_b()          # (simulates another process: nobody in THIS process was announced to)
        c2, co2 = self.reopen(); SS._WATCH.clear(); r2 = co2.recover_publication(self.fk); self.assertNotEqual(self.deliver(co2, r2, 14), "DELIVERED")
    def test_a_segment_persisted_during_the_cold_recovery_observation_is_not_reaffirmed(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); c2, co2 = self.reopen(); self.res.armed = True; out = {}
        t = threading.Thread(target=lambda: out.setdefault("r", co2.recover_publication(self.fk, stored_inputs=self.si))); t.start(); self.assertTrue(self.res.entered.wait(10))
        self.persist_b(); del self.res["SRC/b"]; self.res.release.set(); t.join(10); self.assertFalse(t.is_alive()); r2 = out["r"]
        self.assertFalse(r2.recovery_health_reaffirmed); self.assertNotEqual(self.deliver(co2, r2, 16), "DELIVERED")
    def test_a_known_scope_subset_success_is_not_full_coverage(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.persist_b(); self.assertTrue(set(SS.read_ledger(self.rig.store, SV.accepted_as_found(self.j, self.rig.store, self.fk)[0]["materialization_hash"])[0]) - set(self.c.known_scope_keys(self.key)))
        self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED")
class Unannounced(Growth):
    """The writer is NOT heard by this process (another process): only the verifier's own second enumeration and the durable ledger protect."""
    def during(self, write):
        self.res.armed = True; out = {}; t = threading.Thread(target=lambda: out.setdefault("m", self.maint(12))); t.start(); self.assertTrue(self.res.entered.wait(10))
        SS._WATCH.clear(); write(); self.res.release.set(); t.join(10); self.assertFalse(t.is_alive()); return out["m"]
    def mh(self): return SV.accepted_as_found(self.j, self.rig.store, self.fk)[0]["materialization_hash"]
    def test_a_segment_persisted_during_the_pass_by_an_unheard_writer_is_still_not_covered_by_the_VERIFIED(self):
        m = self.during(lambda: (self.persist_b(), self.res.pop("SRC/b"))); self.assertNotEqual(m, ["VERIFIED"]); self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED")
        self.res["SRC/b"] = SER_B; self.assertEqual(self.maint(14), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 15), "DELIVERED")
    def test_the_grown_key_is_made_durably_known_by_the_pass_that_found_it_even_when_the_writer_never_recorded_it(self):
        mh = self.mh(); k = SV.stored_values_key(mh, "f" * 16)
        m = self.during(lambda: self.rig.store.put_if_absent(k, b"{}")); self.assertNotEqual(m, ["VERIFIED"])
        self.assertIn(k, SS.read_ledger(self.rig.store, mh)[0])
    def test_an_unreadable_second_enumeration_holds_the_verdict(self):
        real = SV._population; SV._population = lambda *a: None
        try: self.assertNotEqual(self.maint(12), ["VERIFIED"]); self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED")
        finally: SV._population = real
        self.assertEqual(self.maint(14), ["VERIFIED"])
    def test_a_pass_that_completes_between_the_before_announcement_and_the_write_is_invalidated_by_the_after_announcement(self):
        co = self.co; inner = {}
        class Probe:
            def on(s, ph, fk):
                if ph == "BEFORE": inner["m"] = self.maint(13)          # a complete pass over the OLD population, after the owner's BEFORE invalidation
        pr = Probe(); SS.watch(self.rig.store, pr.on); self.persist_b()
        self.assertEqual(inner["m"], ["VERIFIED"]); self.assertNotEqual(self.deliver(co, self.r, 14), "DELIVERED"); self.assertEqual(self.maint(15), ["VERIFIED"]); self.assertEqual(self.deliver(co, self.r, 16), "DELIVERED")
    def test_registering_stored_maintenance_catches_an_unheard_segment_write_and_the_scope_witness_does_not_churn(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); SS._WATCH.clear(); self.persist_b(); e0 = self.c._j.head().seq; self.co._sync_scope(self.fk); self.assertGreater(self.c._j.head().seq, e0)
        self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED"); self.assertEqual(self.maint(14), ["VERIFIED"]); e1 = self.c._j.head().seq; self.co._sync_scope(self.fk); self.assertEqual(self.c._j.head().seq, e1)
        self.persist_b(); SS._WATCH.clear(); self.assertEqual(self.c._j.head().seq, e1)
    def test_register_stored_maintenance_itself_supersedes_after_an_unheard_write(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); SS._WATCH.clear(); self.persist_b(); self.co._use_sync = lambda fk: None          # (amendment 13 added a comparison at USE; it is switched off here so the REGISTRATION comparison is tested alone)
        self.assertEqual(self.deliver(self.co, self.r, 13), "DELIVERED")          # nothing heard and no use comparison: the stale verdict still stands until a durable comparison runs
        self.co.register_stored_maintenance(self.r, self.si); self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED")
def _strip(cls, base):
    for n in dir(base):
        if n.startswith("test") and n not in cls.__dict__: setattr(cls, n, None)
_strip(Unannounced, Growth)
class GrowthLayered(Growth):
    """R57 amendment 13 layered control: the WHOLE growth suite again with the durable comparison AT USE switched off, so the announcement, recovery and registration layers each still carry their own tests."""
    use_sync = False
class UnannouncedLayered(Unannounced):
    use_sync = False
if __name__ == "__main__": unittest.main()
