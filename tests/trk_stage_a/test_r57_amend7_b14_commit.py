"""R57 amendment 7 (B14 scope and concurrency, Manager 13 Dec): the COMMON health commit/coverage invariant across every owning caller. SIMULATION only; every concurrency witness uses the existing journal compare-and-append and object-store put_if_match mechanisms. No production atomicity is claimed.
(1) a completion may PROMOTE only if its evaluation's durable request is still the latest for the subject and no Health record followed it (older, stale, repeated and overlapping completions are refused at the journal head the append lands on);
(2) no interim promotable prototype record exists during republish, direct reverify_accepted holds while a required stored scope exists, and recovery keeps the subject UNKNOWN for EVERY instance while it observes (request before callbacks, reaffirm only an unchanged earlier record after a VERIFIED observation);
(3) the REQUIRED scope is the grow-only known set (persisted, listed, requested, observed): a hidden list, a lost/raising ledger write or a requested segment omitted from the list can never narrow it, and one read decides the requested segment;
(4) row and segment routes are registered order-independently and both are always required; (5) the public as-found verification accepts no caller snapshot and the stage label needs real provenance."""
import json, threading, types, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.tracker import composition as CO, stored_values as SV, source_inputs as SI, reverification as RV
from .test_boundaries import T, I, R
from .test_r37_stored_values import SER, H
from .test_r53_real_assembly_base import FB, code
from .test_r57_amend6_b14_health import _Cold, ZERO

class Base(_Cold):
    def kw(self): return dict(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, series_hash=H)
    def fetcher(self, segs): return lambda ref: segs.get(ref)
    def good_binding(self): return {"close": {"ref": "SRC/close", "hash": H(self.base_series)}}
    def zero_last(self, key): self.corrupt(key, lambda rec: rec["values"].__setitem__(-1, ZERO))

class DurableOrdering(Base, unittest.TestCase):
    def test_an_older_completion_that_read_good_bytes_cannot_write_PASS_after_a_newer_failure(self):
        b2, k2 = self.seg2(); segs = self.segs(); entered, release = threading.Event(), threading.Event(); out = {}
        def slow(ref):
            if ref == "SRC/close2": entered.set(); self.assertTrue(release.wait(10))          # paused AFTER the second stored bytes were read
            return segs.get(ref)
        def older():
            try: out["r"] = SV.record_stored_value_maintenance_all(self.c, fetch=slow, now=14, max_age=50, **self.kw())
            except Refusal as e: out["e"] = e.code
        t = threading.Thread(target=older); t.start(); self.assertTrue(entered.wait(10))
        self.zero_last(k2)                                                                                    # the stored bits change while the older evaluation holds its snapshot
        c2, co = self.reopen(writer="wn"); newer = SV.record_stored_value_maintenance_all(c2, fetch=self.fetcher(segs), now=15, max_age=50, **self.kw())          # the all-pass procedure on ANOTHER Core over the same journal
        self.assertEqual(newer["l2"], "FAIL"); r = co.recover_publication(self.fkB); self.assertEqual(self.health(c2, 16), "NOT_HEALTHY"); self.blocked(co, r, c2, "n", 16)
        release.set(); t.join(10); self.assertFalse(t.is_alive())
        self.assertEqual(out.get("e"), "VERIFICATION_SUPERSEDED", out)          # the older, now stale, PASS was refused at the journal head
        c3, co3 = self.reopen(writer="wo"); r3 = co3.recover_publication(self.fkB); self.assertEqual(self.health(c3, 20), "NOT_HEALTHY"); self.blocked(co3, r3, c3, "o", 20)          # cold reopen, no inputs, at 20
        self.assertEqual(SV.verify_all_stored_segments(fetch=self.fetcher(segs), **self.kw())["overall"], "FAIL")          # the complete check still FAILS: health agrees with it
    def test_a_completion_is_single_use_and_a_stale_or_repeated_token_cannot_promote_while_a_non_promoting_record_is_never_held_back(self):
        tok = SV._block_during_evaluation(self.c, self.fkB.key()); ok = SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(self.segs()), now=14, max_age=50, token=tok, **self.kw()); self.assertEqual(ok["l2"], "PASS")
        with self.assertRaises(Refusal) as e: SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(self.segs()), now=15, max_age=50, token=tok, **self.kw())          # a retry of the SAME evaluation / replayed result
        self.assertEqual(e.exception.code, "VERIFICATION_SUPERSEDED"); tok2 = SV._block_during_evaluation(self.c, self.fkB.key()); tok3 = SV._block_during_evaluation(self.c, self.fkB.key())
        with self.assertRaises(Refusal) as e: SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(self.segs()), now=16, max_age=50, token=tok2, **self.kw())          # an overlapping later request supersedes tok2
        self.assertEqual(e.exception.code, "VERIFICATION_SUPERSEDED"); self.assertNotEqual(self.health(self.c, 17), "HEALTHY")
        bad = SV.record_stored_value_maintenance_all(self.c, fetch=lambda ref: None, now=16, max_age=50, token=tok2, **self.kw()); self.assertEqual(bad["l2"], "UNAVAILABLE")          # a stale NON-promoting record is still recorded (fail-closed, never held back)
        self.assertEqual(SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(self.segs()), now=17, max_age=50, token=tok3, **self.kw())["l2"], "PASS"); self.assertEqual(self.health(self.c, 18), "HEALTHY")          # the latest evaluation may promote
    def test_an_epoch_advance_between_request_and_completion_supersedes_the_completion(self):
        tok = SV._block_during_evaluation(self.c, self.fkB.key()); self.c.request_reverification(self.fkB.key(), "EPOCH_ADVANCED")
        with self.assertRaises(Refusal): SV.record_stored_value_maintenance_all(self.c, fetch=self.fetcher(self.segs()), now=14, max_age=50, token=tok, **self.kw())
    def test_prior_final_refusals_replay_and_unrelated_subjects_are_untouched(self):
        fkA, coA, rA, bA, eA = self.o["A"]; before = self.coB.deliver("fpre", FI("FW", "M-pre", "XAUUSD", "W1"), self.eB, I, I, 3, 20, self.rB, binding=self.bB, now=12, ref=R("hl-pre"), resolved_at=11, tables=T); self.assertIsInstance(before, G.Binding)
        ha = self.c.recording_health(fkA.key(), fkA.feature_version, 15).local_state; tok = SV._block_during_evaluation(self.c, self.fkB.key())
        SV.record_stored_value_maintenance_all(self.c, fetch=lambda ref: None, now=14, max_age=50, token=tok, **self.kw())
        self.assertEqual(self.coB.deliver("fpre", FI("FW", "M-pre", "XAUUSD", "W1"), self.eB, I, I, 3, 20, self.rB, binding=self.bB, now=15, ref=R("hl-pre"), resolved_at=14, tables=T), before)          # the IMMUTABLE earlier decision replays
        self.assertEqual(self.c.recording_health(fkA.key(), fkA.feature_version, 15).local_state, ha)

class PrototypeWindow(Base, unittest.TestCase):
    def hook_after_first_record(self, core, action):
        real = core.record_verification; n = {"k": 0}
        def wrapped(*a, **k):
            real(*a, **k); n["k"] += 1
            if n["k"] == 1: action()
        core.record_verification = wrapped; return n
    def test_no_interim_promotable_record_exists_after_the_first_commit_of_a_republish_and_nothing_replays_cold(self):
        b2, k2 = self.seg2(); self.zero_last(k2); segs = self.segs(); c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=self.fetcher(segs), series_hash=H)); self.assertEqual(self.health(c2, 14), "UNKNOWN")
        seen = []; n = self.hook_after_first_record(c2, lambda: seen.append((code(co.deliver, "ip", FI("FW", "M-ip", "XAUUSD", "W1"), self.eB, I, I, 3, 20, r, binding=self.bB, now=14, ref=R("hl-ip"), resolved_at=13, tables=T), self.ml(co, r, self.bB, self.eB, "mip", FB, now=14))))
        res = self.republish_single(co, segs=segs); self.assertEqual(n["k"], 1, "ONE record: no prototype record precedes the final one"); self.assertEqual(seen, [("NON_DELIVERY", False)], seen); self.assertNotEqual(res.status, "PUBLISHED_SIMULATION")
        self.assertEqual(self.health(c2, 15), "NOT_HEALTHY"); c3, co3 = self.reopen(writer="wp"); r3 = co3.recover_publication(self.fkB); self.assertNotEqual(self.health(c3, 16), "HEALTHY"); self.blocked(co3, r3, c3, "ip", 16)
    def test_an_interrupt_right_after_the_first_commit_leaves_the_subject_blocked_cold(self):
        b2, k2 = self.seg2(); self.zero_last(k2); segs = self.segs(); c2, co = self.reopen(); co.recover_publication(self.fkB, stored_inputs=dict(fetch=self.fetcher(segs), series_hash=H))
        def crash(): raise RuntimeError("simulated crash after the first Core commit")
        self.hook_after_first_record(c2, crash)
        with self.assertRaises(RuntimeError): self.republish_single(co, segs=segs)
        c3, co3 = self.reopen(writer="wq"); r3 = co3.recover_publication(self.fkB); self.assertNotEqual(self.health(c3, 15), "HEALTHY"); self.blocked(co3, r3, c3, "cr", 15)
    def test_a_crash_after_the_request_and_before_any_record_is_blocked_cold_too(self):
        c2, co = self.reopen(); real = c2.record_verification
        def boom(*a, **k): raise RuntimeError("crash before the record")
        c2.record_verification = boom
        with self.assertRaises(RuntimeError): self.republish_single(co)
        c3, co3 = self.reopen(writer="wr"); r3 = co3.recover_publication(self.fkB); self.assertEqual(self.health(c3, 15), "UNKNOWN"); self.blocked(co3, r3, c3, "cb", 15)
    def test_direct_reverify_accepted_while_a_required_segment_fails_never_promotes_and_holds_cold(self):
        b2, k2 = self.seg2(); self.zero_last(k2); c2, co = self.reopen()
        res, state = RV.reverify_accepted(c2, journal=self.jr(), store=self.rig.store, feature_key=self.fkB, now=14, max_age=50); self.assertEqual(res.status, "PASS")          # the prototype recomputation itself passes ...
        self.assertNotEqual(self.health(c2, 15), "HEALTHY"); c3, co3 = self.reopen(writer="ws"); r3 = co3.recover_publication(self.fkB); self.assertNotEqual(self.health(c3, 15), "HEALTHY"); self.blocked(co3, r3, c3, "dr", 15)          # ... and is not health for a subject with a required stored scope
    def test_an_admitted_not_required_scope_publishes_through_ONE_final_record_and_stays_healthy(self):
        from stage_a.tracker import l2_scope as L2S
        from . import test_r38_composition as R38
        h = R38.Scope("test_a_bare_not_required_flag_with_foreign_or_unresolved_or_candidate_stale_revoked_scope_never_delivers_but_an_exact_admitted_scope_is_separate")
        mk = lambda **o: (lambda sc, c, k, v: L2S.ResolvedL2Scope(**dict(dict(scope_ref=sc, contract_ref=c, feature_key=k, feature_version=v, required=False, admitted=True, current=True, revoked=False), **o)))
        r, d = h._run(mk(), CO.L2Applicability("FOREIGN-SCOPE", "arbitrary-unresolved-contract", False))
        self.assertEqual((r.status, d), ("PUBLISHED_SIMULATION", "DELIVERED"), r.steps)          # the prototype result IS the evidence here, recorded once, by the latest evaluation (no second, refused record)
    def test_a_newer_evaluation_that_lands_inside_accept_and_publish_supersedes_it_instead_of_being_overwritten(self):
        from .test_r37_sim_publication_path import supplied
        from stage_a.core.tracker_core import TrackerCore
        c2, co = self.reopen(); c3 = TrackerCore(self.c._j, simulation=True); segs = self.segs(); fired = []
        def f(ref):
            if not fired: fired.append(1); SV.record_stored_value_maintenance_all(c3, fetch=lambda r: None, now=14, max_age=50, **self.kw())          # another Core's newer evaluation, committed while this one is reading its source
            return segs.get(ref)
        res = co.accept_and_publish(self.pkgB(), supplied(feature_id=FB), "SIM_CUR", sequence=2, now=14, max_age=50, stored_inputs=dict(bindings=self.good_binding(), fetch=f, series_hash=H))
        self.assertEqual((res.stored_values["reason"], res.stored_values["l2"]), ("VERIFICATION_SUPERSEDED", "UNAVAILABLE")); self.assertNotEqual(res.status, "PUBLISHED_SIMULATION"); self.assertNotEqual(self.health(c2, 15), "HEALTHY")
    def test_a_subject_published_with_MISSING_applicability_is_a_durable_requirement_the_direct_prototype_path_cannot_complete(self):
        # R57 amendment 8 CORRECTION of the amendment-7 expectation (which wrongly kept the direct prototype path for this subject): missing applicability is an unresolved, HELD L2. The standalone and admitted-not-required controls are in test_r57_amend8_b14_writers.py.
        from .test_r38_composition import comp
        from .test_r37_sim_publication_path import supplied
        rig, pkg, fk, c, co, path = comp(); co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=None)
        self.assertEqual(c.required_coverage(fk.key()), frozenset({"L2"}))
        res, st = RV.reverify_accepted(c, journal=rig.journals.journal(fk.namespace()), store=rig.store, feature_key=fk, now=12, max_age=50)
        self.assertEqual(res.status, "PASS"); self.assertNotEqual(c.recording_health(fk.key(), fk.feature_version, 13).local_state, "HEALTHY")

class CrossInstanceRecovery(Base, unittest.TestCase):
    def paused_recovery(self, outcome):
        """Another Composition recovers with a fetch that PAUSES mid-verification; returns (thread, entered, release, result_holder, co2, c2)."""
        c2, co2 = self.reopen(writer="wa"); entered, release, hold = threading.Event(), threading.Event(), {}
        def f(ref):
            entered.set(); release.wait(10); return None if outcome == "none" else list(self.base_series)
        def run(): hold["r"] = co2.recover_publication(self.fkB, stored_inputs=dict(fetch=f, series_hash=H))
        t = threading.Thread(target=run); t.start(); self.assertTrue(entered.wait(10)); return t, release, hold, co2, c2
    def test_while_another_Composition_recovers_with_a_paused_fetch_the_original_assembly_cannot_bind_new_FW_or_ML(self):
        for outcome in ("none", "data"):
            with self.subTest(outcome=outcome):
                self.setUp(); self.assertEqual(self.health(self.c, 13), "HEALTHY"); t, release, hold, co2, c2 = self.paused_recovery(outcome)
                try:
                    self.assertEqual(self.health(self.c, 13), "UNKNOWN"); self.blocked(self.coB, self.rB, self.c, "x" + outcome, 13)          # the ORIGINAL coB/rB are blocked by the durable request, not by an in-process flag
                finally: release.set(); t.join(10)
                if outcome == "none":
                    self.assertNotEqual(self.health(self.c, 14), "HEALTHY"); self.blocked(self.coB, self.rB, self.c, "y", 14); c3, co3 = self.reopen(writer="wb"); r3 = co3.recover_publication(self.fkB); self.assertNotEqual(self.health(c3, 14), "HEALTHY"); self.blocked(co3, r3, c3, "z", 14)
                else:
                    self.assertEqual(self.health(self.c, 14), "HEALTHY"); self.assertTrue(hold["r"].recovery_health_reaffirmed)          # a VERIFIED observation re-asserts the unchanged earlier evidence: legitimate recovery is preserved
                    self.assertIsInstance(self.coB.deliver("fok", FI("FW", "M-ok", "XAUUSD", "W1"), self.eB, I, I, 3, 20, self.rB, binding=self.bB, now=14, ref=R("hl-ok"), resolved_at=13, tables=T), G.Binding)
    def test_a_recovery_ledger_write_that_raises_leaves_the_prior_healthy_subject_blocked_cold(self):
        b2, k2 = self.seg2(); [self.rig.store._i._d.pop(k) for k in [k for k in self.rig.store._i._d if SV.LEDGER_PREFIX in k]]          # the scope proof must be re-recorded by this observation
        real = self.rig.store.put_if_absent
        def put(k, d):
            if SV.LEDGER_PREFIX in k: raise OSError("ledger store down")
            return real(k, d)
        self.rig.store.put_if_absent = put
        try: c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=self.fetcher(self.segs()), series_hash=H))
        finally: self.rig.store.put_if_absent = real
        self.assertEqual((r.recovery_verification["overall"], r.recovery_verification["reason"]), ("UNAVAILABLE", "STORED_VALUES_SCOPE_NOT_RECORDED")); self.assertNotEqual(self.health(c2, 14), "HEALTHY"); self.blocked(co, r, c2, "lw", 14)
        c3, co3 = self.reopen(writer="wl"); r3 = co3.recover_publication(self.fkB); self.assertNotEqual(self.health(c3, 14), "HEALTHY"); self.blocked(co3, r3, c3, "lc", 14)
    def test_a_nested_recovery_of_the_same_key_on_one_instance_is_refused_and_the_outer_verdict_decides(self):
        for outer_ok in (True, False):
            with self.subTest(outer_ok=outer_ok):
                self.setUp(); c2, co = self.reopen(); good = lambda ref: list(self.base_series); seen = []
                def outer_fetch(ref):
                    if not seen:
                        try: co.recover_publication(self.fkB, stored_inputs=dict(fetch=good, series_hash=H)); seen.append("ran")
                        except Refusal as e: seen.append(e.code)
                    return good(ref) if outer_ok else None
                r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=outer_fetch, series_hash=H))
                self.assertEqual(seen, ["COMPOSITION_RECOVERY_IN_PROGRESS"], seen); self.assertEqual(self.health(c2, 14) == "HEALTHY", outer_ok)
                if not outer_ok: self.blocked(co, r, c2, "nr", 14)
    def test_a_nested_recovery_on_ANOTHER_instance_cannot_restore_health_for_an_outer_observation_that_fails(self):
        for outer_ok in (True, False):
            with self.subTest(outer_ok=outer_ok):
                self.setUp(); c2, co = self.reopen(writer="wo"); c3, co3 = self.reopen(writer="wi"); good = lambda ref: list(self.base_series); seen = []
                def outer_fetch(ref):
                    if not seen: seen.append(co3.recover_publication(self.fkB, stored_inputs=dict(fetch=good, series_hash=H)))          # the inner, newer observation verifies and reaffirms ...
                    return good(ref) if outer_ok else None
                r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=outer_fetch, series_hash=H))
                self.assertTrue(seen[0].recovery_health_reaffirmed)
                self.assertEqual(self.health(c2, 14) == "HEALTHY", outer_ok, "... but the OUTER observation still decides last: a failed outer observation requests reverification again")
                if not outer_ok: self.blocked(co, r, c2, "no", 14)
    def test_a_late_non_promoting_record_of_an_OLDER_evaluation_neither_blocks_nor_replaces_the_restored_evidence(self):
        from stage_a.core.tracker_core import TrackerCore
        self.setUp(); c2, co = self.reopen(); other = TrackerCore(self.c._j, simulation=True); t_old = SV._block_during_evaluation(other, self.fkB.key()); good = lambda ref: list(self.base_series); fired = []
        def f(ref):
            if not fired: fired.append(1); SV.record_stored_value_maintenance_all(other, fetch=lambda r: None, now=14, max_age=50, token=t_old, **self.kw())          # the OLDER evaluation finishes late with a non-promoting result (UNAVAILABLE)
            return good(ref)
        r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=f, series_hash=H))
        self.assertTrue(r.recovery_health_reaffirmed, "the late record of an older evaluation says nothing about this observation"); self.assertEqual(self.health(c2, 14), "HEALTHY"); self.assertEqual(self.health(c2, 14), self.health(other, 14))
    def test_two_overlapping_Compositions_only_the_latest_observation_can_restore_health(self):
        self.setUp(); a_in, a_rel, b_in, b_rel = (threading.Event() for _ in range(4)); res = {}
        c_a, co_a = self.reopen(writer="wa"); c_b, co_b = self.reopen(writer="wb")
        def fa(ref): a_in.set(); a_rel.wait(10); return list(self.base_series)
        def fb(ref): b_in.set(); b_rel.wait(10); return list(self.base_series)
        ta = threading.Thread(target=lambda: res.__setitem__("a", co_a.recover_publication(self.fkB, stored_inputs=dict(fetch=fa, series_hash=H)))); ta.start(); self.assertTrue(a_in.wait(10))
        tb = threading.Thread(target=lambda: res.__setitem__("b", co_b.recover_publication(self.fkB, stored_inputs=dict(fetch=fb, series_hash=H)))); tb.start(); self.assertTrue(b_in.wait(10))
        a_rel.set(); ta.join(10)                                                                              # the OLDER observation finishes first: it is superseded and restores nothing
        self.assertFalse(res["a"].recovery_health_reaffirmed); self.assertNotEqual(self.health(c_a, 14), "HEALTHY")
        b_rel.set(); tb.join(10); self.assertTrue(res["b"].recovery_health_reaffirmed); self.assertEqual(self.health(c_b, 14), "HEALTHY")

class ScopeRetention(Base, unittest.TestCase):
    def ledger_objects(self): return [k for k in self.rig.store._i._d if SV.LEDGER_PREFIX in k]
    def hide_from_list(self, key):
        orig = self.rig.store.list_prefix; self.rig.store.list_prefix = lambda p: [k for k in orig(p) if k != key]; return lambda: setattr(self.rig.store, "list_prefix", orig)
    def test_four_lost_ledger_writes_cannot_let_a_hidden_failed_segment_promote_later(self):
        b2, k2 = self.seg2(); self.zero_last(k2); real_a, real_m = self.rig.store.put_if_absent, self.rig.store.put_if_match
        lose = lambda real: (lambda k, *a: False if SV.LEDGER_PREFIX in k else real(k, *a))
        self.rig.store.put_if_absent, self.rig.store.put_if_match = lose(real_a), lose(real_m)
        try: c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=self.fetcher(self.segs()), series_hash=H))          # FAIL observed, ledger write lost
        finally: self.rig.store.put_if_absent, self.rig.store.put_if_match = real_a, real_m
        self.assertEqual(r.recovery_verification["overall"], "FAIL")
        undo = self.hide_from_list(k2)
        try:
            c3, co3 = self.reopen(writer="wh"); m = SV.record_stored_value_maintenance_all(c3, fetch=self.fetcher(self.segs()), now=16, max_age=50, **self.kw())
            self.assertNotEqual(m["l2"], "PASS", "k2 was persisted (known) and stays in scope although the list omits it"); self.assertNotEqual(self.health(c3, 17), "HEALTHY"); self.blocked(co3, co3.recover_publication(self.fkB), c3, "hh", 17)
        finally: undo()
        self.assertEqual(SV.verify_all_stored_segments(fetch=self.fetcher(self.segs()), **self.kw())["overall"], "FAIL")          # the full list agrees
    def test_named_limit_a_legacy_segment_first_seen_while_every_ledger_write_is_lost_is_blocked_now_but_not_remembered(self):
        b2, k2 = self.seg2(); self.zero_last(k2); [self.rig.store._i._d.pop(k) for k in self.ledger_objects()]          # data that predates the persist-time scope record
        real_a, real_m = self.rig.store.put_if_absent, self.rig.store.put_if_match; lose = lambda real: (lambda k, *a: False if SV.LEDGER_PREFIX in k else real(k, *a)); self.rig.store.put_if_absent, self.rig.store.put_if_match = lose(real_a), lose(real_m)
        try: v = SV.verify_all_stored_segments(fetch=self.fetcher(self.segs()), **self.kw())
        finally: self.rig.store.put_if_absent, self.rig.store.put_if_match = real_a, real_m
        self.assertEqual((v["overall"], v["scope_recorded"]), ("FAIL", False))          # the observation itself is never promotable; what is NOT claimed: a later list that omits a segment that no ledger or persist ever recorded
    def test_an_observation_whose_scope_cannot_be_made_durable_is_never_a_PASS(self):
        b2, k2 = self.seg2(); [self.rig.store._i._d.pop(k) for k in self.ledger_objects()]; real = self.rig.store.put_if_absent; self.rig.store.put_if_absent = lambda k, d: False if SV.LEDGER_PREFIX in k else real(k, d)
        try: v = SV.verify_all_stored_segments(fetch=self.fetcher(self.segs()), **self.kw())
        finally: self.rig.store.put_if_absent = real
        self.assertEqual((v["overall"], v["reason"]), ("UNAVAILABLE", "STORED_VALUES_SCOPE_NOT_RECORDED"))
        self.assertEqual(SV.verify_all_stored_segments(fetch=self.fetcher(self.segs()), **self.kw())["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")          # negative control: with a writable ledger the same evidence verifies
    def test_a_persist_that_cannot_record_its_scope_refuses_before_writing_the_segment(self):
        real = self.rig.store.put_if_absent; self.rig.store.put_if_absent = lambda k, d: False if SV.LEDGER_PREFIX in k else real(k, d); self.rig.store.put_if_match = lambda *a: False
        b2 = {"close": {"ref": "SRC/close2", "hash": H([x + 2 for x in self.base_series])}}
        try:
            with self.assertRaises(Refusal) as e: SV.persist_stored_values(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, bindings=b2, fetch=lambda ref: [x + 2 for x in self.base_series], series_hash=H)
        finally: self.rig.store.put_if_absent = real; del self.rig.store.put_if_match
        self.assertEqual(e.exception.code, "STORED_VALUES_SCOPE_NOT_RECORDABLE"); self.assertEqual(len(self.rig.store.list_prefix(SV.STORED_PREFIX + self.mh() + "/")), 1)
    def test_a_malformed_or_foreign_ledger_is_unknown_scope_never_empty_scope(self):
        k = [x for x in self.ledger_objects() if x.endswith(SV.ledger_key(self.mh()))][0]; d, e = self.rig.store._i._d[k]
        for name, junk in (("not json", b"x"), ("foreign key", canonical_bytes({"keys": ["candidate/other/x"]})), ("extra field", canonical_bytes({"keys": [], "more": 1}))):
            with self.subTest(junk=name):
                self.rig.store._i._d[k] = (junk, e); v = SV.verify_all_stored_segments(fetch=self.fetcher(self.segs()), **self.kw()); self.assertEqual((v["overall"], v["reason"]), ("UNAVAILABLE", "STORED_VALUES_LEDGER_MALFORMED"))
                res, st = RV.reverify_accepted(self.c, journal=self.jr(), store=self.rig.store, feature_key=self.fkB, now=14, max_age=50); self.assertNotEqual(self.health(self.c, 15), "HEALTHY")          # a scope that cannot be read holds the direct prototype path too
        self.rig.store._i._d[k] = (d, e)
    def test_a_direct_single_recording_with_a_corrupt_requested_segment_omitted_by_the_list_records_it_in_scope(self):
        b2, k2 = self.seg2(); self.zero_last(k2); [self.rig.store._i._d.pop(k) for k in self.ledger_objects()]; undo = self.hide_from_list(k2)
        try:
            c2, co = self.reopen(); m = SV.record_stored_value_maintenance(c2, bindings=b2, fetch=self.fetcher(self.segs()), now=14, max_age=50, **self.kw())
            self.assertEqual(m["l2"], "FAIL"); self.assertIn(k2, m["unverified_keys"])
            later = SV.record_stored_value_maintenance_all(c2, fetch=self.fetcher(self.segs()), now=16, max_age=50, **self.kw()); self.assertNotEqual(later["l2"], "PASS"); self.assertNotEqual(self.health(c2, 17), "HEALTHY")          # the requested segment is part of the known scope now
        finally: undo()
    def test_a_requested_segment_whose_stored_bindings_differ_from_the_supplied_ones_is_a_FAIL_with_its_own_reason(self):
        b2, k2 = self.seg2(); self.corrupt(k2, lambda rec: rec["bindings"]["close"].__setitem__("hash", "0" * 64))
        v = SV.verify_all_stored_segments(requested=b2, fetch=self.fetcher(self.segs()), **self.kw()); self.assertEqual((v["overall"], v["by_key"][k2]["reason"]), ("FAIL", "STORED_INPUT_BINDINGS_DIFFER_FROM_SUPPLIED"))
    def test_a_ledger_that_cannot_be_READ_is_unknown_scope_not_empty_scope(self):
        orig = self.rig.store.get
        def get(k):
            if SV.LEDGER_PREFIX in k: raise OSError("ledger store down")
            return orig(k)
        self.rig.store.get = get
        try: v = SV.verify_all_stored_segments(fetch=self.fetcher(self.segs()), **self.kw())
        finally: self.rig.store.get = orig
        self.assertEqual((v["overall"], v["reason"]), ("UNAVAILABLE", "STORED_VALUES_LEDGER_MALFORMED"))
    def test_a_single_recording_reads_the_requested_key_once_first_bad_then_good_and_first_good_then_bad(self):
        b2, k2 = self.seg2(); good = self.rig.store.get(k2)[0]; rec = json.loads(good); rec["values"][-1] = ZERO; bad = canonical_bytes(rec)
        for name, first, later, want in (("bad then good", bad, good, "FAIL"), ("good then bad", good, bad, "PASS")):
            with self.subTest(order=name):
                self.setUp(); b2, k2 = self.seg2(); orig = self.rig.store.get; n = {"k": 0}
                def get(k, orig=orig, n=n, k2=k2, first=first, later=later):
                    g = orig(k)
                    if k == k2: n["k"] += 1; return (first if n["k"] == 1 else later, g[1])
                    return g
                self.rig.store.get = get
                try: m = SV.record_stored_value_maintenance(self.c, bindings=b2, fetch=self.fetcher(self.segs()), now=14, max_age=50, **self.kw())
                finally: self.rig.store.get = orig
                self.assertEqual((m["l2"], n["k"]), (want, 1), name)          # ONE read of the requested key decides, and a failed segment is in the recorded scope
                if want == "FAIL": self.assertIn(k2, m["unverified_keys"]); self.assertTrue(k2 in SV.read_ledger(self.rig.store, self.mh())[0])

class MixedRoutes(unittest.TestCase):
    def setUp(self):
        from . import test_r53_row_l2_maintenance as RL
        self.h = RL.RowL2("test_genuine_actual_inputs_verify_every_accepted_stored_row_pending_rows_are_listed_not_counted_and_both_consumers_still_deliver"); self.h.setUp(); self.RL = RL
    def tearDown(self): self.h.tearDown() if hasattr(self.h, "tearDown") else None
    def key(self): return self.h.o["B"][0].key()
    def test_a_repeated_or_reordered_segment_registration_never_drops_the_row_route(self):
        from stage_a.tracker import row_maintenance as RM
        h = self.h; segs, SER_ = h._both_routes(); self.assertEqual([x[2] for x in h.maint(13)], ["VERIFIED"]); h.delivered("B", "w0", 0, 14)
        h.src["in1"] = 7.0; self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); h.denied("B", "w1", 0, 16)
        co = h.o["B"][1]; co.register_stored_maintenance(h.res["B"])          # the repeat that used to REPLACE the combined binding with a segments-only one
        b = co._sv[self.key()]; self.assertIsInstance(b, RM.RowBinding); self.assertIsNotNone(b.segments)
        self.assertEqual([x[2] for x in h.maint(17)], ["RECORDED_NOT_PASS"]); self.assertEqual(RM.verify_feature(b)["l2"], "FAIL"); h.denied("B", "w2", 0, 18)
        h.src["in1"] = 2.0; self.assertEqual([x[2] for x in h.maint(19)], ["VERIFIED"]); h.delivered("B", "w3", 0, 20)          # negative control: the genuine restoration verifies
    def test_a_known_failed_second_segment_cannot_be_hidden_from_a_combined_row_and_segment_pass(self):
        from stage_a.tracker import row_maintenance as RM, stored_values as SVv
        from stage_a.tracker.reverification import accepted_as_found
        h = self.h; segs, SER_ = h._both_routes(); co = h.o["B"][1]; fk = h.o["B"][0]; j = h.a.rig.journals.journal(fk.namespace()); store = h.a.rig.store
        s2 = [x + 2 for x in SER_]; b2 = {"close": {"ref": "SRC/close2", "hash": self.RL.SH(s2) if hasattr(self.RL, "SH") else __import__("tests.trk_stage_a.test_r37_stored_values", fromlist=["H"]).H(s2)}}
        segs["SRC/close2"] = list(s2); SVv.persist_stored_values(journal=j, store=store, feature_key=fk, bindings=b2, fetch=lambda ref: segs.get(ref), series_hash=co._sv[fk.key()].segments.series_hash)
        self.assertEqual([x[2] for x in h.maint(13)], ["VERIFIED"]); segs["SRC/close2"] = s2[:-1] + [-5.0]          # the second segment's SOURCE changes
        self.assertEqual([x[2] for x in h.maint(15)], ["RECORDED_NOT_PASS"]); k2 = SVv.stored_values_key(accepted_as_found(j, store, fk)[0]["materialization_hash"], SVv.segment_id(b2))
        orig = store.list_prefix; store.list_prefix = lambda p: [k for k in orig(p) if k != k2]
        try: self.assertEqual([x[2] for x in h.maint(17)], ["RECORDED_NOT_PASS"]); h.denied("B", "hid", 0, 18)          # the list omits k2: the known scope still holds it
        finally: store.list_prefix = orig

class Boundaries(unittest.TestCase):
    def test_the_public_as_found_verification_accepts_no_caller_snapshot_and_stays_authoritative(self):
        from .test_r38_composition import comp
        from .test_r37_sim_publication_path import supplied
        rig, pkg, fk, c, co, path = comp(); co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, l2_applicability=None); j = rig.journals.journal(fk.namespace()); b = {"close": {"ref": "SRC/close", "hash": H(SER)}}
        kw = dict(journal=j, store=rig.store, feature_key=fk, bindings=b, fetch=lambda ref: list(SER), series_hash=H)
        stale = SI._as_found(j, rig.store, fk); self.assertEqual(SI.verify_source_values(**kw)["overall"], "VERIFIED_RECOMPUTED")
        with self.assertRaises(TypeError): SI.verify_source_values(_found=stale, **kw)          # no public entry point takes a caller-held snapshot
        from stage_a.tracker.reverification import accepted_materialization_key
        body = RV.accepted_as_found(j, rig.store, fk)[0]; key = [k for k in rig.store._i._d if k.endswith(accepted_materialization_key(body["materialization_hash"]))][0]; d, e = rig.store._i._d[key]; rig.store._i._d[key] = (b"{}", e)
        self.assertNotEqual(SI.verify_source_values(**kw)["overall"], "VERIFIED_RECOMPUTED")          # the as-found read sees the replaced accepted copy, stale snapshot or not
    def test_the_stage_label_needs_real_provenance_and_a_seeded_key_is_neutral(self):
        from .test_r57_amend4_composition_basis import Basis as B
        from stage_a.ops.separated_handlers import operation_id
        t = B(); t.setUp(); mh = t.o1.admission.manifest_hash if hasattr(t.o1.admission, "manifest_hash") else None
        raw = lambda p: types.SimpleNamespace(accepted=t.o1.accepted, admission=t.o1.admission, rh=t.o1.verification.result_hash, certification=t.o1.certification, report=t.o1.report, stage="SEPARATED_ACCEPTED")
        from stage_a.tracker.accepted_manifest import read_accepted_manifest
        mh = read_accepted_manifest(t.rig.journals.journal(t.o1.admission.feature_key.namespace()), t.rig.store, t.o1.admission.feature_key).manifest_hash; opid = operation_id(t.p1.request_id, t.p1.attempt_id, mh); key = "sep/acceptin/" + opid
        self.assertEqual(t.pub(t.p1, raw).outcome.stage, "CANONICAL_ACCEPTANCE")          # no staged input at all
        for name, seed in (("empty object", b"{}"), ("arbitrary bytes", b"x"), ("right keys, wrong values", canonical_bytes({k: "x" for k in ("manifest_hash", "operation", "request_id", "attempt_id", "instrument", "timeframe", "feature_id", "feature_version", "cert_hash", "report_hash")}))):
            with self.subTest(seed=name):
                t.setUp(); t.rig.store.put_if_absent(key, seed); r = t.pub(t.p1, raw)
                self.assertEqual((r.status, r.outcome.stage), ("PUBLISHED_SIMULATION", "ACCEPTED_STAGE_PROVENANCE_UNPROVEN"), name)          # a neutral verified label: never SEPARATED_ACCEPTED on a seeded key
if __name__ == "__main__": unittest.main()
