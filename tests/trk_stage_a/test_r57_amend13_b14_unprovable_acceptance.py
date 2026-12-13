"""R57 amendment 13 (finding 1): a REQUIRED owning row acceptance that cannot be PROVEN (an unreadable referenced, first or internal record behind an intact HEAD) holds before any new use: cold recovery without inputs, registration, a prior open instance, a repeated recovery and an interrupted observation. SIMULATION only; synthetic; no production atomicity or cadence is claimed."""
import json, unittest
from stage_a.errors import Refusal
from stage_a.core.tracker_core import TrackerCore
from . import test_r57_amend11_b14_owner_publication as _O
from . import test_r57_amend9_b14_population as _P

class Unprovable(_O._Base):
    def origin(self, n):
        fk = self.h.o["B"][0]; return self.h.o["B"][1]._published_origins(fk)()[n - 1]
    def rec_key(self, n):
        o = self.origin(n); return next(k for k in self.st()._d if k.startswith("SIMULATION/journal/rowtx/") and k.endswith("%020d/%s" % (n, o["row_accepted_hash"])))
    def corrupt(self, mode, n=1):
        """Leaves the owning journal HEAD intact. Returns a restore callable."""
        d = self.st()._d; k = self.rec_key(n); saved = d[k]
        if mode == "remove": del d[k]
        elif mode == "empty_body":          # the record keeps its stored hash but its body no longer proves anything
            doc = json.loads(saved[0]); doc["body_json"] = "{}"; d[k] = (json.dumps(doc, sort_keys=True, separators=(",", ":")).encode(), saved[1])
        else: raise AssertionError(mode)
        def restore(): d[k] = saved
        return restore
    def row(self, name, i, now, tag="B"): return self.h.denied(tag, name, i, now)
    def modes(self): return (("remove", 1), ("empty_body", 1), ("remove", 2), ("empty_body", 2))
    def test_control_an_unbroken_owning_journal_recovers_registers_and_delivers(self):
        h = self.h; segs, S0 = self.both(); c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0]); self.assertFalse(co2._core.hold_is_latest(self.key()))
        h.delivered("B", "c1", 1, 16)
    def test_cold_recovery_WITHOUT_inputs_holds_both_consumers_twice_registration_and_maintenance_stay_unavailable_restored_bytes_alone_still_deny_a_real_verification_repairs(self):
        for mode, n in self.modes():
            with self.subTest(mode=mode, n=n):
                self.setUp(); h = self.h; segs, S0 = self.both(); restore = self.corrupt(mode, n)
                for i in range(2):          # two successive cold recoveries
                    c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0]); h.denied("B", "r%d" % i, 1, 16 + i); h.denied("B", "m%d" % i, 0, 16 + i)
                self.assertTrue(co2._core.hold_is_latest(self.key()))          # one durable hold, not one per call
                h.reg(); self.assertNotEqual([x[2] for x in h.maint(17)], ["VERIFIED"]); h.denied("B", "g1", 1, 18)          # registration + maintenance: UNAVAILABLE, never delivered
                restore(); c3, co3 = self.reopen(); h.res["B"] = co3.recover_publication(h.o["B"][0]); h.denied("B", "g2", 1, 19)          # restored bytes alone are not a verification
                h.reg(); self.assertEqual([x[2] for x in h.maint(20)], ["VERIFIED"]); h.delivered("B", "g3", 1, 21)          # a REAL verification repairs
    def test_a_prior_OPEN_instance_denies_at_its_next_delivery_without_any_recovery(self):
        for mode, n in self.modes():
            with self.subTest(mode=mode, n=n):
                self.setUp(); h = self.h; self.both(); h.delivered("B", "p0", 1, 14); restore = self.corrupt(mode, n)
                h.denied("B", "p1", 1, 15); h.denied("B", "p2", 0, 15)          # the SAME open instance, the SAME Core: no new recovery or registration
                restore(); h.denied("B", "p3", 1, 16); self.assertEqual([x[2] for x in h.maint(17)], ["VERIFIED"]); h.delivered("B", "p4", 1, 18)
    def test_with_stored_inputs_a_bare_observation_never_lifts_the_hold_even_after_the_bytes_are_restored(self):
        for mode, n in self.modes():
            with self.subTest(mode=mode, n=n):
                self.setUp(); h = self.h; segs, S0 = self.both(); restore = self.corrupt(mode, n); si = self.segs_inputs(segs)
                c2, co2 = self.reopen(); r = h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=si); self.assertFalse(r.recovery_health_reaffirmed); h.denied("B", "s1", 1, 16); h.denied("B", "s2", 0, 16)
                restore(); c3, co3 = self.reopen(); r = h.res["B"] = co3.recover_publication(h.o["B"][0], stored_inputs=si); self.assertFalse(r.recovery_health_reaffirmed); h.denied("B", "s3", 1, 17)          # VERIFIED observation + restored bytes: still no re-assertion across the hold
                h.reg(); self.assertEqual([x[2] for x in h.maint(18)], ["VERIFIED"]); h.delivered("B", "s4", 1, 19)
    def test_an_interrupted_observation_leaves_the_hold_in_place_and_a_later_good_observation_over_restored_bytes_does_not_lift_it(self):
        h = self.h; segs, S0 = self.both(); restore = self.corrupt("remove", 1); good = self.segs_inputs(segs)
        def boom(ref): raise OSError("interrupted")
        c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(h.o["B"][0], stored_inputs=dict(good, fetch=boom)); h.denied("B", "i1", 1, 16)          # the observation could not complete
        restore(); c3, co3 = self.reopen(); r = h.res["B"] = co3.recover_publication(h.o["B"][0], stored_inputs=good); self.assertFalse(r.recovery_health_reaffirmed); h.denied("B", "i2", 1, 17)          # a LATER complete observation over restored bytes is still only an observation
        h.reg(); self.assertEqual([x[2] for x in h.maint(19)], ["VERIFIED"]); h.delivered("B", "i4", 1, 20)
    def test_registration_alone_holds_and_another_Core_instance_over_the_same_journal_sees_the_hold(self):
        h = self.h; self.both(); self.corrupt("remove", 1); c2, co2 = self.reopen(); r = h.res["B"] = co2.recover_publication(h.o["B"][0])
        c4 = TrackerCore(c2._j, simulation=True); self.assertEqual(c4.recording_health(self.key(), h.o["B"][0].feature_version, 20).local_state, "UNKNOWN")          # ANOTHER Core instance sees the durable hold
        co2.register_row_maintenance(r, h.prof(h.src)); self.assertTrue(c2.hold_is_latest(self.key())); h.denied("B", "j1", 1, 21)
    def holds(self, c): return sum(1 for r in c._j.read_from(1) if r.kind == "REVERIFY_REQUESTED" and "OWNING_ACCEPTANCE_UNPROVABLE" in r.body_json)
    def test_each_registration_alone_requests_the_hold_without_any_delivery_or_recovery(self):
        h = self.h; segs, S0 = self.both(); fk = h.o["B"][0]; co = h.o["B"][1]; self.corrupt("remove", 1); co._use_sync = lambda f: None
        self.assertEqual(self.holds(h.c), 0); co.register_stored_maintenance(h.res["B"]); self.assertTrue(h.c.hold_is_latest(self.key())); self.assertEqual(self.holds(h.c), 1)          # the stored route alone
        self.setUp(); h = self.h; self.both(); co = h.o["B"][1]; self.corrupt("remove", 1); co._use_sync = lambda f: None
        self.assertEqual(self.holds(h.c), 0); co.register_row_maintenance(h.res["B"], h.prof(h.src)); self.assertTrue(h.c.hold_is_latest(self.key())); self.assertEqual(self.holds(h.c), 1)          # the row route alone
    def test_one_durable_hold_not_one_per_call_across_use_registration_and_repeated_cold_recovery(self):
        h = self.h; segs, S0 = self.both(); self.corrupt("remove", 1); co = h.o["B"][1]; fk = h.o["B"][0]
        for _ in range(3): co._hold_unprovable(fk); co._use_sync(fk)
        co.register_stored_maintenance(h.res["B"]); co.register_row_maintenance(h.res["B"], h.prof(h.src)); self.assertEqual(self.holds(h.c), 1)
        for i in range(2): c2, co2 = self.reopen(); h.res["B"] = co2.recover_publication(fk); co2._use_sync(fk)
        self.assertEqual(self.holds(h.c), 1)
    def test_both_FW_and_ML_deliveries_run_the_durable_comparison_at_use(self):
        h = self.h; self.both(); co = h.o["B"][1]; calls = []; real = co._use_sync; co._use_sync = lambda fk: (calls.append(1), real(fk))[1]
        h.deliver("B", "u1", 1, 14); self.assertEqual(len(calls), 2)          # one FW and one ML delivery
    def test_a_feature_with_no_published_rows_is_not_held_by_the_hold_check(self):
        h = self.h; self.both(); co = h.o["B"][1]; fk = h.o["B"][0]; self.corrupt("remove", 1)
        self.assertNotEqual(co._owning_unprovable(fk), "")          # B publishes rows: unprovable now
        orig = co._published_origins; co._published_origins = lambda f: (lambda: [])          # a feature that published nothing has no owning acceptance to prove
        try: self.assertEqual(co._owning_unprovable(fk), "")
        finally: co._published_origins = orig

class HoldInCore(unittest.TestCase):
    def setUp(self):
        from .test_r24_composed import core
        self.c = core(); self.k = "S/1"; self.c.record_verification(self.k, "1", "REQUIRED", "PASS", "PASS", 5, 50, "v", "p0")
    def test_control_an_ordinary_request_followed_by_an_observation_may_reaffirm_the_unchanged_prior_PASS(self):
        self.c.request_reverification(self.k, "ABSENT"); t = self.c.request_reverification(self.k, "RECOVERY_OBSERVATION"); self.assertTrue(self.c.reaffirm_health(self.k, t))
    def test_an_unprovable_owning_acceptance_hold_can_never_be_reaffirmed_across_only_a_genuine_verification_records_past_it(self):
        code = None
        try: self.c.request_reverification(self.k, "OWNING_ACCEPTANCE_UNPROVABLE")
        except Refusal as e: code = e.code
        self.assertIsNone(code, "the hold trigger must be in the Core vocabulary")
        self.assertTrue(self.c.hold_is_latest(self.k)); self.assertTrue(self.c.awaiting(self.k))
        t = self.c.request_reverification(self.k, "RECOVERY_OBSERVATION"); self.assertFalse(self.c.hold_is_latest(self.k)); self.assertFalse(self.c.reaffirm_health(self.k, t))
        self.assertEqual(self.c.recording_health(self.k, "1", 6).local_state, "UNKNOWN")
        t2 = self.c.request_reverification(self.k, "SCHEDULED"); self.c.record_verification(self.k, "1", "REQUIRED", "PASS", "PASS", 7, 50, "v", "p1", token=t2)          # a genuine, tokened verification
        self.assertEqual(self.c.recording_health(self.k, "1", 8).local_state, "HEALTHY"); self.assertFalse(self.c.awaiting(self.k))
    def test_the_hold_trigger_is_vocabulary_not_a_free_label(self):
        with self.assertRaises(Refusal) as e: self.c.request_reverification(self.k, "OWNING_ACCEPTANCE_UNPROVABLE_X")
        self.assertEqual(e.exception.code, "UNKNOWN_REVERIFY_TRIGGER")
