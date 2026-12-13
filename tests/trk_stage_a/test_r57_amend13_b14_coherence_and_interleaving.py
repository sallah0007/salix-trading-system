"""R57 amendment 13 (findings 2-4 and the watcher lifetime): (2) journal provenance / namespace / owning store coherence at every recording route; (3) the paused-writer interleaving joined with a lost write, a lost AFTER and a row append, with a durable comparison at use; (4) another handle of the same backing store; (5) bounded, callback-free watcher lifetime. SIMULATION only; synthetic; no production atomicity is claimed."""
import gc, sys, threading, unittest, weakref
from stage_a.errors import Refusal
from stage_a.storage.authority_class import SimulationStore
from stage_a.coordination.object_store_journal import ObjectStoreJournal
from stage_a.tracker import stored_values as SV, stored_scope as SS, sim_publication_path as SP, reverification as RV, row_maintenance as RM
from . import test_r57_amend12_b14_provenance as _V
from . import test_r57_amend12_b14_scope_growth as _G
from . import test_r57_amend11_b14_owner_publication as _O
from .test_r37_stored_values import SER, H
SER_B = _G.SER_B
def _strip(cls):
    """Inherited fixture tests are not re-collected under the new class."""
    for n in dir(cls):
        if n.startswith("test_") and n not in cls.__dict__: setattr(cls, n, None)
    return cls

@_strip
class MixAndMatch(_V.DirectRecordingBoundaries):
    def calls(self, journal, store, o):
        return (("single", lambda: SV.record_stored_value_maintenance(self.c, journal=journal, store=store, feature_key=self.fk, bindings=o.si["bindings"], fetch=o.si["fetch"], series_hash=H, now=14, max_age=50)),
                ("all", lambda: SV.record_stored_value_maintenance_all(self.c, journal=journal, store=store, feature_key=self.fk, fetch=o.si["fetch"], series_hash=H, now=14, max_age=50)))
    def test_the_owner_core_and_store_with_a_clean_OTHER_accepted_journal_and_fetch_never_record_on_either_direct_route(self):
        self.owner_unavailable(); o = self.other(); e0 = self.c._j.head().seq
        for name, call in self.calls(o.j, self.rig.store, o):
            with self.subTest(name):
                with self.assertRaises(Refusal) as e: call()
                self.assertEqual(e.exception.code, "STORED_JOURNAL_NOT_OVER_THE_STORE"); self.assertEqual(self.c._j.head().seq, e0)          # before ANY request or record
        self.assertNotEqual(self.maint(15), ["VERIFIED"]); self.assertNotEqual(self.deliver(self.co, self.r, 16), "DELIVERED")          # the owner's own verifier is still UNAVAILABLE; fresh FW delivery denies
        c2, co2 = self.reopen(); r2 = co2.recover_publication(self.fk); self.assertNotEqual(self.deliver(co2, r2, 17), "DELIVERED")
    def test_a_journal_of_another_namespace_over_the_owner_store_is_refused(self):
        self.owner_unavailable(); o = self.other(); foreign = ObjectStoreJournal(self.rig.store, "SIMPUB-elsewhere", "w1"); e0 = self.c._j.head().seq
        for name, call in self.calls(foreign, self.rig.store, o):
            with self.subTest(name):
                with self.assertRaises(Refusal) as e: call()
                self.assertEqual(e.exception.code, "STORED_JOURNAL_FOREIGN_NAMESPACE"); self.assertEqual(self.c._j.head().seq, e0)
    def test_the_prototype_verifiers_and_the_producer_refuse_the_same_mix(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); o = self.other(); b = self.si["bindings"]; store = self.rig.store
        for name, call in (("verify_one", lambda: SV.verify_stored_values(journal=o.j, store=store, feature_key=self.fk, bindings=b, fetch=self.si["fetch"], series_hash=H)),
                           ("verify_all", lambda: SV.verify_all_stored_segments(journal=o.j, store=store, feature_key=self.fk, fetch=self.si["fetch"], series_hash=H)),
                           ("persist", lambda: SV.persist_stored_values(journal=o.j, store=store, feature_key=self.fk, bindings=b, fetch=self.si["fetch"], series_hash=H)),
                           ("reverify_accepted", lambda: RV.reverify_accepted(self.c, journal=o.j, store=store, feature_key=self.fk, now=14, max_age=50))):
            with self.subTest(name):
                with self.assertRaises(Refusal) as e: call()
                self.assertEqual(e.exception.code, "STORED_JOURNAL_NOT_OVER_THE_STORE")
    def test_the_combined_route_refuses_a_stored_binding_whose_journal_is_over_another_store_before_any_effect(self):
        self.owner_unavailable(); o = self.other(); e0 = self.c._j.head().seq; fk = self.fk
        sb = SV.StoredBinding(o.j, self.rig.store, fk, o.si["fetch"], H)
        self.assertEqual(RM.binding_defect(sb, self.key, self.c), "BINDING_SEGMENTS_STORED_JOURNAL_NOT_OVER_THE_STORE")
        out = SV.run_stored_value_pass(self.c, {self.key: sb}, [self.key], [(self.key, "SCHEDULED")], now=14, max_age=50, max_items=4)
        self.assertEqual(out[0][2], "REFUSED"); self.assertEqual(self.c._j.head().seq, e0)
        rb = RM.RowBinding(self.co._js, None, self.rig.store, fk, None, sb, lambda: set(), lambda: [])
        self.assertEqual(RM.binding_defect(rb, self.key, self.c), "BINDING_SEGMENTS_STORED_JOURNAL_NOT_OVER_THE_STORE")
    def test_controls_the_owners_own_pair_a_reopened_pair_and_another_handle_pair_of_the_same_backing_store_still_record(self):
        self.owner_unavailable(); self.res["SRC/close"] = SER
        W2 = SimulationStore(self.rig.store._i); j2 = ObjectStoreJournal(W2, self.j._ns, "w9")
        self.assertIsNone(SV.coherence_defect(self.j, self.rig.store, self.fk)); self.assertIsNone(SV.coherence_defect(j2, W2, self.fk)); self.assertIsNone(SV.coherence_defect(j2, self.rig.store, self.fk))
        r = SV.record_stored_value_maintenance_all(self.c, journal=j2, store=W2, feature_key=self.fk, fetch=self.si["fetch"], series_hash=H, now=14, max_age=50); self.assertEqual(r["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")
        self.assertEqual(self.deliver(self.co, self.r, 15), "DELIVERED")

class Probe:
    """A watcher appended AFTER the owner: it can PAUSE the writer after the owner has already invalidated."""
    def __init__(s, phase): s.phase, s.entered, s.release, s.seen = phase, threading.Event(), threading.Event(), []
    def on(s, phase, fk):
        s.seen.append(phase)
        if phase == s.phase and not s.entered.is_set(): s.entered.set(); s.release.wait(10)

@_strip
class Joined(_G.Growth):
    def requests(self, trig): return sum(1 for r in self.c._j.read_from(1) if r.kind == "REVERIFY_REQUESTED" and '"trigger":"%s"' % trig in r.body_json.replace(" ", ""))
    def inject(self):
        store = self.rig.store; real = store.put_if_absent; sid = SV.segment_id({"close": {"ref": "SRC/b", "hash": H(SER_B)}})
        def boom(k, d, *a, **kw):
            if "stored-values/" in k and "observed" not in k and k.endswith("%s.json" % sid): raise OSError("lost write")
            return real(k, d, *a, **kw)
        store.put_if_absent = boom; return lambda: setattr(store, "put_if_absent", real)
    def paused_write(self, phase, mid, lost_write=True, drop_watchers=False):
        probe = Probe(phase); self.assertTrue(SS.watch(self.rig.store, probe.on)); self.probe = probe; out = {}; undo = self.inject() if lost_write else (lambda: None)
        def run():
            try: self.persist_b()
            except BaseException as e: out["e"] = e
        t = threading.Thread(target=run); t.start(); self.assertTrue(probe.entered.wait(10))
        mid()
        if drop_watchers: SS._WATCH.clear()
        probe.release.set(); t.join(10); self.assertFalse(t.is_alive()); undo(); return out
    def test_a_pass_recorded_while_the_writer_is_paused_after_BEFORE_is_superseded_by_the_KNOWN_scope_even_when_the_write_is_lost_and_AFTER_never_fires(self):
        self.assertEqual(self.maint(12), ["VERIFIED"])
        out = self.paused_write("BEFORE", lambda: self.assertEqual(self.maint(13), ["VERIFIED"]))          # the t13 pass VERIFIED the OLD population after the BEFORE invalidation
        self.assertIsInstance(out.get("e"), OSError); self.assertNotIn("AFTER", self.probe.seen); self.assertIn("KNOWN", self.probe.seen)
        self.assertEqual(self.verify_all(), "UNAVAILABLE"); self.assertNotEqual(self.deliver(self.co, self.r, 15), "DELIVERED")          # two keys known: the Core is no longer HEALTHY for one
        c2, co2 = self.reopen(); r2 = co2.recover_publication(self.fk); self.assertNotEqual(self.deliver(co2, r2, 16), "DELIVERED")          # cold, no inputs
        self.persist_b(); self.assertEqual(self.maint(17), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 18), "DELIVERED")          # retry + owner pass repairs
    def test_the_KNOWN_announcement_follows_the_durable_scope_write_so_a_pass_in_the_window_cannot_outlive_a_lost_write(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.co._use_sync = lambda fk: None          # the use comparison is switched off so the ANNOUNCEMENT layer is tested alone
        out = self.paused_write("KNOWN", lambda: self.assertNotEqual(self.maint(13), ["VERIFIED"]), lost_write=True)          # the pass in the window already sees the key KNOWN (but absent): held
        self.assertIsInstance(out.get("e"), OSError); self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED")
    def test_either_interruption_alone_and_an_intervening_pass_with_a_successful_write_still_deny(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.paused_write("BEFORE", lambda: None, lost_write=True); self.assertNotEqual(self.deliver(self.co, self.r, 13), "DELIVERED")          # lost write alone
        self.persist_b(); self.assertEqual(self.maint(14), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 15), "DELIVERED")
        self.setUp(); self.assertEqual(self.maint(12), ["VERIFIED"]); self.paused_write("BEFORE", lambda: self.assertEqual(self.maint(13), ["VERIFIED"]), lost_write=False); self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED")          # pause + pass + SUCCESSFUL write
    def test_a_lost_AFTER_and_a_lost_KNOWN_announcement_are_caught_by_the_durable_comparison_AT_USE_warm_and_cold(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 12), "DELIVERED")
        self.paused_write("BEFORE", lambda: self.assertEqual(self.maint(13), ["VERIFIED"]), lost_write=False, drop_watchers=True)          # no later announcement reaches the owner
        self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED")          # warm: the ledger holds a key the Core never observed
        c2, co2 = self.reopen(); SS._WATCH.clear(); r2 = co2.recover_publication(self.fk); self.assertNotEqual(self.deliver(co2, r2, 15), "DELIVERED")
    def test_an_unheard_writer_is_caught_at_the_next_delivery_of_a_standing_subject(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 13), "DELIVERED"); SS._WATCH.clear(); self.persist_b()
        self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED"); n = self.requests("SEGMENT_SCOPE_GROWTH"); self.assertNotEqual(self.deliver(self.co, self.r, 15), "DELIVERED"); self.assertEqual(self.requests("SEGMENT_SCOPE_GROWTH"), n)          # no further durable request per delivery
        self.assertEqual(self.maint(16), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 17), "DELIVERED")

@_strip
class Handles(_G.Growth):
    def alt(self):
        W2 = SimulationStore(self.rig.store._i); return W2, ObjectStoreJournal(W2, self.j._ns, "wA")
    def persist_via(self, W2, j2):
        self.res["SRC/b"] = SER_B; b = {"close": {"ref": "SRC/b", "hash": H(SER_B)}}; srcB = {"SRC/b": SER_B}
        return SV.persist_stored_values(journal=j2, store=W2, feature_key=self.fk, bindings=b, fetch=lambda ref: srcB.get(ref), series_hash=H)
    def test_a_normal_persist_through_ANOTHER_HANDLE_of_the_same_backing_store_invalidates_and_every_consumer_denies_warm_and_cold(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); self.assertEqual(self.deliver(self.co, self.r, 12), "DELIVERED"); W2, j2 = self.alt()
        self.persist_via(W2, j2); del self.res["SRC/b"]          # B exists but the original's registered source cannot serve it
        self.assertEqual(self.verify_all(), "UNAVAILABLE"); self.assertNotEqual(self.deliver(self.co, self.r, 14), "DELIVERED")
        c2, co2 = self.reopen(); r2 = co2.recover_publication(self.fk); self.assertNotEqual(self.deliver(co2, r2, 15), "DELIVERED")
        self.res["SRC/b"] = SER_B; r2 = co2.recover_publication(self.fk, stored_inputs=self.si); co2.register_stored_maintenance(r2, self.si); self.assertEqual([x[2] for x in co2.run_maintenance([(self.key, "SCHEDULED")], now=16, max_age=50, max_items=4)], ["VERIFIED"]); self.assertEqual(self.deliver(co2, r2, 17), "DELIVERED")
    def test_the_owner_is_announced_to_by_every_handle_even_with_the_use_comparison_unable_to_help(self):
        self.assertEqual(self.maint(12), ["VERIFIED"]); W2, j2 = self.alt(); seen = []
        class P:
            def on(s, ph, fk): seen.append(ph)
        p = P(); SS.watch(W2, p.on); self.assertEqual(SS.watcher_count(W2), SS.watcher_count(self.rig.store)); self.persist_via(W2, j2); self.assertEqual(seen, ["BEFORE", "KNOWN", "AFTER"])
        self.assertTrue(self.c.awaiting(self.key))          # the owner's invalidation ran on the BEFORE announcement, before the use comparison could
    def test_the_publication_hook_registry_is_one_registry_per_backing_keyspace(self):
        W2, _j = self.alt(); self.assertIs(SS.backing(W2), SS.backing(self.rig.store)); self.assertIs(SS.backing(self.rig.store), self.rig.store._i)
        ents = [e for reg in SP._HOOKS.values() for ns in reg.values() for e in ns]; self.assertTrue(ents); self.assertTrue(all(type(e) is SS.WeakCall and e._o.__callback__ is None for e in ents))          # the publication hook registry holds callback-free entries too

class WatcherLifetime(unittest.TestCase):
    class Owner:
        def __init__(s): s.n = 0
        def on(s, ph, fk): s.n += 1
    def test_no_unraisable_error_when_registrations_and_their_owners_die_in_one_collection(self):
        seen = []; old = sys.unraisablehook; sys.unraisablehook = lambda u: seen.append(u)
        try:
            for _ in range(40):
                store = SimulationStore(__import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore()); owners = [self.Owner() for _ in range(5)]
                for o in owners: SS.watch(store, o.on)
                cyc = [store, owners]; cyc.append(cyc); del store, owners, cyc
                gc.collect()
        finally: sys.unraisablehook = old
        self.assertEqual(seen, [])
    def test_dead_owners_are_pruned_so_the_registry_is_bounded_without_any_announcement(self):
        store = SimulationStore(__import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore())
        for _ in range(60): SS.watch(store, self.Owner().on)          # each owner dies at once
        gc.collect(); SS.watch(store, self.Owner().on); self.assertLessEqual(SS.watcher_count(store), 2)
    def test_a_live_owner_keeps_receiving_and_a_dead_owner_is_dropped_on_announce(self):
        store = SimulationStore(__import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore()); a, b = self.Owner(), self.Owner(); SS.watch(store, a.on); SS.watch(store, b.on); del b; gc.collect()
        SS.announce(store, None, "BEFORE"); self.assertEqual(a.n, 1); self.assertEqual(SS.watcher_count(store), 1)
    def test_the_publication_hook_registry_is_pruned_of_dead_owners_too(self):
        r = _G.Growth("test_control_an_unchanged_population_verifies_and_delivers"); r.setUp(); path = r.co._path
        for _ in range(40): path.set_publication_hook(self.Owner().on)
        gc.collect(); path.set_publication_hook(self.Owner().on); reg = SP._HOOKS[SS.backing(path._st)][path._sj._ns]; self.assertLessEqual(len(reg), 4)
    def test_no_registry_entry_carries_a_weakref_callback_or_is_a_WeakMethod(self):
        store = SimulationStore(__import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore()); o = self.Owner(); SS.watch(store, o.on)
        self.assertTrue(all(type(e) is SS.WeakCall and e._o.__callback__ is None for e in SS._WATCH[SS.backing(store)]))
    def test_a_non_method_is_not_watchable(self):
        store = SimulationStore(__import__("stage_a.storage.object_store", fromlist=["x"]).InMemoryObjectStore()); self.assertFalse(SS.watch(store, lambda ph, fk: None))

class RowAppend(_O._Base):
    def run_paused(self, mid, drop_hooks=False, fail_append=False):
        h = self.h; co = h.o["B"][1]; probe = Probe("BEFORE"); co._path.set_publication_hook(probe.on); out = {}; sj = co._path._sj; real = sj.append
        if fail_append:
            def boom(*a, **kw): raise OSError("lost append")
            sj.append = boom
        def run():
            try: self.publish_owner()
            except BaseException as e: out["e"] = e
        t = threading.Thread(target=run); t.start(); self.assertTrue(probe.entered.wait(10)); mid()
        if drop_hooks: SP._HOOKS.clear()
        probe.release.set(); t.join(10); self.assertFalse(t.is_alive()); sj.append = real; self.probe = probe; return out
    def test_a_pass_recorded_while_the_row_append_is_paused_after_BEFORE_is_superseded_even_when_AFTER_is_lost_warm_and_cold(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; res = {}
        out = self.run_paused(lambda: res.setdefault("m", [x[2] for x in h.maint(15)]), drop_hooks=True); self.assertNotIn("e", out); self.assertEqual(res["m"], ["VERIFIED"])          # the t15 pass VERIFIED the OLD published population
        h.denied("B", "a1", 2, 16); h.denied("B", "a2", 0, 16)          # warm: the durable fingerprint comparison at use catches the row that nobody announced
        c2, co2 = self.reopen(); SP._HOOKS.clear(); h.res["B"] = co2.recover_publication(h.o["B"][0]); h.denied("B", "a3", 2, 17)          # cold, no inputs
        h.reg(); self.assertEqual([x[2] for x in h.maint(18)], ["VERIFIED"]); h.delivered("B", "a4", 2, 19)          # a pass over the NEW population repairs
    def test_a_lost_row_append_changes_no_population_and_over_denies_nothing(self):
        h = self.h; self.both(); h.src["in2"] = 4.0; res = {}; s0 = self.side_len()
        out = self.run_paused(lambda: res.setdefault("m", [x[2] for x in h.maint(15)]), fail_append=True); self.assertIsInstance(out.get("e"), OSError); self.assertEqual(res["m"], ["VERIFIED"])
        self.assertEqual(self.side_len(), s0); h.denied("B", "n1", 2, 16)          # step 2 was never published: pending, denied
        h.delivered("B", "n2", 0, 16)          # step 0 (published before) still delivers: the pass over the unchanged population stands
