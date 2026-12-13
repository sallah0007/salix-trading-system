"""R57 amendment 6 (B14 health and evidence): (1) a narrowed or single-segment verification can never supersede a known failed/unavailable required scope; (2) no consumer sees prototype or prior health while a source callback runs, and every failure/exception path holds; (3) one stored snapshot is enumerated, shape-checked and verified; (4) the trusted stage is derived from evidence. Isolated SIMULATION, caller-asserted evidence; no provider completeness is assumed and nothing here is a provider or authority claim."""
import json, struct, types, unittest
from stage_a.errors import Refusal
from stage_a.gateway import contracts as G
from stage_a.gateway.v038 import FinalResolutionIdentity as FI
from stage_a.composer import order_authority as OA
from stage_a.storage.byte_primitives import canonical_bytes
from stage_a.tracker import composition as CO, stored_values as SV
from stage_a.tracker.reverification import strict_load
from .fixtures import package, momentum_manifest
from .test_boundaries import T, I, R
from .test_r37_sim_publication_path import supplied
from .test_r37_stored_values import SER, H
from .test_r53_real_assembly_base import FB, code
from . import test_r57_amend5_b14 as A5

ZERO = "0000000000000000"
def bits(x): return struct.pack(">d", x).hex()

class _Cold:
    """The real B assembly (separate base source) reopened cold; helpers shared with the amendment-5 ColdRecovery class."""
    build, reopen, si, fw, ml, setUp = (A5.ColdRecovery.build, A5.ColdRecovery.reopen, A5.ColdRecovery.si, A5.ColdRecovery.fw, A5.ColdRecovery.ml, A5.ColdRecovery.setUp)
    def jr(self): return self.rig.journals.journal(self.fkB.namespace())
    def seg2(self):
        b2 = {"close": {"ref": "SRC/close2", "hash": H([x + 2 for x in self.base_series])}}
        SV.persist_stored_values(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, bindings=b2, fetch=lambda ref: [x + 2 for x in self.base_series], series_hash=H)
        return b2, SV.stored_values_key(self.rig.store.get(SV.ledger_key("x")) and "x" or self.mh(), SV.segment_id(b2))
    def mh(self): return SV.accepted_as_found(self.jr(), self.rig.store, self.fkB)[0]["materialization_hash"]
    def segs(self, extra=0): return {"SRC/close": list(self.base_series), "SRC/close2": [x + 2 + extra for x in self.base_series]}
    def corrupt(self, key, fn):
        g = self.rig.store.get(key); rec = json.loads(g[0]); fn(rec); self.assertTrue(self.rig.store.put_if_match(key, canonical_bytes(rec), g[1]))
    def pkgB(self):
        oid = OA.order_id_for("cand-2"); return package(momentum_manifest(feature_id="base7", window=5), order_id=oid, request_id="REQ-2", attempt_id="ATT-2", package_id="PKG-REQ-2")
    def republish_single(self, co, sequence=2, now=14, segs=None):
        segs = segs or self.segs()
        return co.accept_and_publish(self.pkgB(), supplied(feature_id=FB), "SIM_CUR", sequence=sequence, now=now, max_age=50, stored_inputs=dict(bindings={"close": {"ref": "SRC/close", "hash": H(self.base_series)}}, fetch=lambda ref: segs.get(ref), series_hash=H))
    def health(self, c, now): return c.recording_health(self.fkB.key(), self.fkB.feature_version, now).local_state
    def blocked(self, co, r, c, tag, now):
        fw = co.deliver
        self.assertEqual(code(fw, "f" + tag, FI("FW", "M-" + tag, "XAUUSD", "W1"), self.eB, I, I, 3, 20, r, binding=self.bB, now=now, ref=R("hl-" + tag), resolved_at=now - 1, tables=T), "NON_DELIVERY", tag)
        self.assertIs(self.ml(co, r, self.bB, self.eB, "m" + tag, FB, now=now), False, tag)          # an explicit exclusion, not a delivery and not an exception


class Supersession(_Cold, unittest.TestCase):
    def test_a_corrupted_or_wrong_second_segment_blocks_and_a_single_good_segment_cannot_supersede_it(self):
        for variant in ("corrupted stored bytes", "wrong second source, pristine storage"):
            with self.subTest(variant=variant):
                self.setUp(); b2, k2 = self.seg2()
                if variant.startswith("corrupted"): self.corrupt(k2, lambda rec: rec["values"].__setitem__(-1, ZERO)); segs = self.segs()
                else: segs = self.segs(extra=1)
                c2, co = self.reopen(); f = lambda ref: segs.get(ref)
                r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=f, series_hash=H)); self.assertEqual(r.recovery_verification["overall"], "FAIL"); self.assertEqual(self.health(c2, 15), "UNKNOWN"); self.blocked(co, r, c2, "a", 15)
                res = self.republish_single(co, segs=segs)          # the Manager's route: the REAL accept_and_publish with ONE good segment
                self.assertNotEqual(res.status, "PUBLISHED_SIMULATION", res.steps); self.assertNotEqual(res.stored_values["l2"], "PASS"); self.assertNotEqual(self.health(c2, 16), "HEALTHY")
                self.blocked(co, res, c2, "b", 16); c3, co3 = self.reopen(writer="wc"); r3 = co3.recover_publication(self.fkB); self.assertNotEqual(self.health(c3, 17), "HEALTHY"); self.blocked(co3, r3, c3, "c", 17)          # persists cold with NO inputs
                direct = SV.record_stored_value_maintenance(c3, journal=self.jr(), store=self.rig.store, feature_key=self.fkB, bindings={"close": {"ref": "SRC/close", "hash": H(self.base_series)}}, fetch=lambda ref: segs.get(ref), series_hash=H, now=18, max_age=50)
                self.assertNotEqual(direct["l2"], "PASS"); self.assertNotEqual(self.health(c3, 19), "HEALTHY")
    def test_a_partial_segment_list_after_a_known_failure_cannot_supersede_it_and_a_complete_valid_repair_restores_health(self):
        b2, k2 = self.seg2(); good = self.rig.store.get(k2)[0]; self.corrupt(k2, lambda rec: rec["values"].__setitem__(-1, ZERO)); segs = self.segs(); f = lambda ref: segs.get(ref)
        c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=f, series_hash=H)); self.assertEqual(r.recovery_verification["overall"], "FAIL")
        orig = self.rig.store.list_prefix; self.rig.store.list_prefix = lambda p: [k for k in orig(p) if k != k2]          # a provider list that now OMITS the failed segment (no completeness guarantee is assumed)
        try:
            c3, co3 = self.reopen(writer="wd"); m = SV.record_stored_value_maintenance_all(c3, journal=self.jr(), store=self.rig.store, feature_key=self.fkB, fetch=f, series_hash=H, now=16, max_age=50)
            self.assertNotEqual(m["l2"], "PASS", "the observed failed segment stays in the known set"); self.assertNotEqual(self.health(c3, 17), "HEALTHY")
            res = self.republish_single(co3, sequence=3, now=17, segs=segs); self.assertNotEqual(res.status, "PUBLISHED_SIMULATION"); self.assertNotEqual(self.health(c3, 18), "HEALTHY")
        finally: self.rig.store.list_prefix = orig
        self.assertTrue(self.rig.store.put_if_match(k2, good, self.rig.store.get(k2)[1]))          # the COMPLETE valid repair: the genuine bytes are back
        ok = SV.record_stored_value_maintenance_all(c3, journal=self.jr(), store=self.rig.store, feature_key=self.fkB, fetch=f, series_hash=H, now=18, max_age=50); self.assertEqual(ok["l2"], "PASS"); self.assertEqual(self.health(c3, 19), "HEALTHY")
        self.assertIsInstance(co3.deliver("fz", FI("FW", "M-z", "XAUUSD", "W1"), self.eB, I, I, 3, 20, res, binding=self.bB, now=19, ref=R("hl-z"), resolved_at=18, tables=T), G.Binding)
    def test_untouched_subjects_and_previous_final_decisions_are_preserved(self):
        fkA, coA, rA, bA, eA = self.o["A"]; before = self.coB.deliver("fpre", FI("FW", "M-pre", "XAUUSD", "W1"), self.eB, I, I, 3, 20, self.rB, binding=self.bB, now=12, ref=R("hl-pre"), resolved_at=11, tables=T); self.assertIsInstance(before, G.Binding)
        b2, k2 = self.seg2(); self.corrupt(k2, lambda rec: rec["values"].__setitem__(-1, ZERO)); segs = self.segs(); c2, co = self.reopen(); r = co.recover_publication(self.fkB, stored_inputs=dict(fetch=lambda ref: segs.get(ref), series_hash=H)); self.assertEqual(self.health(c2, 15), "UNKNOWN")
        again = co.deliver("fpre", FI("FW", "M-pre", "XAUUSD", "W1"), self.eB, I, I, 3, 20, r, binding=self.bB, now=15, ref=R("hl-pre"), resolved_at=14, tables=T)          # the IMMUTABLE earlier final decision is replayed, not re-judged
        self.assertEqual(again, before); self.assertEqual(c2.recording_health(fkA.key(), fkA.feature_version, 15).local_state, self.c.recording_health(fkA.key(), fkA.feature_version, 15).local_state)          # the unaffected feature's health is the same under the reopened Core

class ReentrantAndFailurePaths(_Cold, unittest.TestCase):
    def reentrant(self, outcome, seen):
        """A source callback that tries BOTH consumers through the PRIOR valid result while the verification runs, then returns `outcome` (None / raises OSError / data)."""
        def f(ref):
            seen.append((code(self.coB.deliver, "re%d" % len(seen), FI("FW", "M-re%d" % len(seen), "XAUUSD", "W1"), self.eB, I, I, 3, 20, self.rB, binding=self.bB, now=13, ref=R("hl-re%d" % len(seen)), resolved_at=12, tables=T), self.ml(self.coB, self.rB, self.bB, self.eB, "mre%d" % len(seen), FB, now=13)))
            if outcome == "none": return None
            if outcome == "oserror": raise OSError("source offline")
            return list(self.base_series)
        return f
    def test_maintenance_with_a_reentrant_source_never_exposes_prior_health_and_failures_hold_cold(self):
        for outcome in ("none", "oserror"):
            with self.subTest(outcome=outcome):
                self.setUp(); seen = []; kw = dict(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, series_hash=H)
                self.assertEqual(self.health(self.c, 13), "HEALTHY")          # the prior valid state
                m = SV.record_stored_value_maintenance_all(self.c, fetch=self.reentrant(outcome, seen), now=13, max_age=50, **kw)          # an OSError must not escape
                self.assertTrue(seen and all(x == ("NON_DELIVERY", False) for x in seen), seen); self.assertEqual(m["l2"], "UNAVAILABLE"); self.assertNotEqual(self.health(self.c, 14), "HEALTHY")
                c2, co = self.reopen(); r = co.recover_publication(self.fkB); self.assertNotEqual(self.health(c2, 14), "HEALTHY"); self.blocked(co, r, c2, "k", 14)
    def test_the_data_returning_reentrant_source_also_sees_no_health_and_then_restores_it(self):
        seen = []; kw = dict(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, series_hash=H)
        m = SV.record_stored_value_maintenance_all(self.c, fetch=self.reentrant("data", seen), now=13, max_age=50, **kw); self.assertEqual(m["l2"], "PASS"); self.assertTrue(all(x == ("NON_DELIVERY", False) for x in seen)); self.assertEqual(self.health(self.c, 14), "HEALTHY")
    def test_the_single_segment_and_accept_and_publish_paths_hold_the_same_way(self):
        seen = []; c2, co = self.reopen(); r0 = co.recover_publication(self.fkB, stored_inputs=self.si(self.base_series)); self.assertEqual(r0.recovery_verification["overall"], "VERIFIED_STORED_EQUALS_RECOMPUTED")
        def f(ref):
            seen.append(code(co.deliver, "rs%d" % len(seen), FI("FW", "M-rs%d" % len(seen), "XAUUSD", "W1"), self.eB, I, I, 3, 20, r0, binding=self.bB, now=14, ref=R("hl-rs%d" % len(seen)), resolved_at=13, tables=T)); raise OSError("down")
        res = co.accept_and_publish(self.pkgB(), supplied(feature_id=FB), "SIM_CUR", sequence=2, now=14, max_age=50, stored_inputs=dict(bindings={"close": {"ref": "SRC/close", "hash": H(self.base_series)}}, fetch=f, series_hash=H))
        self.assertTrue(seen and set(seen) == {"NON_DELIVERY"}); self.assertNotEqual(res.status, "PUBLISHED_SIMULATION"); self.assertNotEqual(self.health(c2, 15), "HEALTHY")
    def test_recovery_verifies_before_it_publishes_and_no_consumer_runs_through_an_earlier_result_meanwhile(self):
        seen = []
        def f(ref): seen.append(code(self.coB.deliver, "rv%d" % len(seen), FI("FW", "M-rv%d" % len(seen), "XAUUSD", "W1"), self.eB, I, I, 3, 20, self.rB, binding=self.bB, now=13, ref=R("hl-rv%d" % len(seen)), resolved_at=12, tables=T)); return None
        n = len(list(self.jr().read_from(1))); self.coB.recover_publication(self.fkB, stored_inputs=dict(fetch=f, series_hash=H))          # the SAME Composition recovers again: its old result is still held by the caller
        self.assertTrue(seen and set(seen) == {"COMPOSITION_RECOVERY_IN_PROGRESS"}, seen)
    def test_supplied_but_incomplete_or_malformed_recovery_inputs_are_refused_while_deliberately_absent_inputs_are_not(self):
        c2, co = self.reopen(); h0 = c2._j.head()
        for bad in ({}, {"fetch": lambda r: None}, {"series_hash": H}, {"fetch": 1, "series_hash": H}, [], "x"):
            with self.subTest(bad=repr(bad)[:30]):
                with self.assertRaises(Refusal) as e: co.recover_publication(self.fkB, stored_inputs=bad)
                self.assertEqual(e.exception.code, "COMPOSITION_RECOVERY_STORED_INPUTS_MALFORMED"); self.assertEqual(c2._j.head(), h0)
        self.assertIsNone(co.recover_publication(self.fkB).recovery_verification)

class Snapshot(_Cold, unittest.TestCase):
    def key1(self): return [k for k in self.rig.store.list_prefix(SV.STORED_PREFIX + self.mh() + "/")][0]
    def flipping(self, key, first, later):
        orig = self.rig.store.get; n = {"k": 0}
        def get(k):
            g = orig(k)
            if k == key: n["k"] += 1; return (first if n["k"] == 1 else later, g[1])
            return g
        self.rig.store.get = get; return n, orig
    def run_both(self):
        kw = dict(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, series_hash=H); b = {"close": {"ref": "SRC/close", "hash": H(self.base_series)}}
        return SV.verify_all_stored_segments(fetch=lambda ref: list(self.base_series), **kw), SV.verify_stored_values(bindings=b, fetch=lambda ref: list(self.base_series), **kw)
    def test_the_enumerated_snapshot_is_the_verified_snapshot_in_both_orders(self):
        k = self.key1(); good = self.rig.store.get(k)[0]; rec = json.loads(good); rec["values"][-1] = ZERO; wrong = canonical_bytes(rec)
        for name, first, later, want in (("wrong first, clean later", wrong, good, "FAIL"), ("clean first, wrong later", good, wrong, "VERIFIED_STORED_EQUALS_RECOMPUTED")):
            with self.subTest(order=name):
                n, orig = self.flipping(k, first, later)
                try: allv = SV.verify_all_stored_segments(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, fetch=lambda ref: list(self.base_series), series_hash=H)
                finally: self.rig.store.get = orig
                self.assertEqual((allv["overall"], n["k"]), (want, 1), name)          # ONE read of the key decides
        for name, first, later, want in (("single: wrong first", wrong, good, "FAIL"), ("single: clean first", good, wrong, "VERIFIED_STORED_EQUALS_RECOMPUTED")):
            with self.subTest(order=name):
                n, orig = self.flipping(k, first, later)
                try: v = SV.verify_stored_values(journal=self.jr(), store=self.rig.store, feature_key=self.fkB, bindings={"close": {"ref": "SRC/close", "hash": H(self.base_series)}}, fetch=lambda ref: list(self.base_series), series_hash=H)
                finally: self.rig.store.get = orig
                self.assertEqual((v["overall"], n["k"]), (want, 1), name)
    def test_the_exact_writer_shape_is_required(self):
        k = self.key1(); good = self.rig.store.get(k)[0]
        muts = {"extra foreign field": lambda r: r.__setitem__("note", "x"), "missing field": lambda r: r.pop("segment_id"), "values not a list": lambda r: r.__setitem__("values", "x"), "value not 16 hex": lambda r: r["values"].__setitem__(-1, "zz"),
                "value wrong type": lambda r: r["values"].__setitem__(-1, 1.5), "feature_version int": lambda r: r.__setitem__("feature_version", 1)}
        for name, fn in muts.items():
            with self.subTest(mut=name):
                g = self.rig.store.get(k); rec = json.loads(good); fn(rec); self.assertTrue(self.rig.store.put_if_match(k, canonical_bytes(rec) if name != "value wrong type" else json.dumps(rec, sort_keys=True, separators=(",", ":")).encode(), g[1]))
                a, s = self.run_both(); self.assertEqual(a["overall"], "FAIL", name); self.assertEqual(s["overall"], "FAIL", name)
                g = self.rig.store.get(k); self.assertTrue(self.rig.store.put_if_match(k, good, g[1]))
        a, s = self.run_both(); self.assertEqual((a["overall"], s["overall"]), ("VERIFIED_STORED_EQUALS_RECOMPUTED",) * 2)

M2 = lambda: {"schema": "SALIX_EXPR_MANIFEST_V1", "feature_id": "twoin", "feature_version": "1", "instrument": "XAUUSD", "timeframe": "H4", "inputs": ["close", "open"],
              "nodes": [{"id": "a", "op": "input", "name": "close"}, {"id": "o", "op": "input", "name": "open"}, {"id": "l", "op": "lag", "args": ["o"], "n": 1}, {"id": "s", "op": "sub", "args": ["a", "l"]}, {"id": "m", "op": "rolling_mean", "args": ["s"], "n": 3}],
              "output": "m", "fit_refs": [], "declared_opcodes": ["input", "lag", "rolling_mean", "sub"], "declared_capabilities": ["ARITH_BINARY64", "INPUT_SERIES", "WINDOW_LAG", "WINDOW_ROLLING"]}
CLOSE = [2.0 * i + 7.0 for i in range(10)]; OPEN = [float(i) for i in range(10)]
EXPECT = [None] * 3 + [bits(float(i + 7)) for i in range(3, 10)]
class TwoInputs(unittest.TestCase):
    def comp2(self):
        from stage_a.tracker.quant_intake_adapter import admit
        from .fixtures import Rig, SIM_CONF
        from .test_r29_intake_order import issue, br
        from .test_r38_composition import comp as _c
        import sys; R38 = sys.modules[_c.__module__]          # the module object `comp` actually runs in (package-qualified name differs by import route)
        orig = R38.package
        R38.package = lambda *a, **k: package(M2(), **k)
        try: return _c()
        finally: R38.package = orig
    def binds(self, close=None, open_=None): return {"close": {"ref": "SRC/close", "hash": H(CLOSE if close is None else close)}, "open": {"ref": "SRC/open", "hash": H(OPEN if open_ is None else open_)}}
    def test_two_inputs_with_a_shared_mutated_buffer_store_and_verify_the_expected_values(self):
        rig, pkg, fk, c, co, path = self.comp2(); buf = []; data = {"SRC/close": CLOSE, "SRC/open": OPEN}; seen = []
        def fetch(ref): buf[:] = data[ref]; return buf
        def sh(v): seen.append(list(v)); h = H(v); buf[-1] = 555.0; return h          # ONE buffer is returned for BOTH inputs and changed after every hash
        r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, stored_inputs=dict(bindings=self.binds(), fetch=fetch, series_hash=sh))
        self.assertEqual((r.status, r.stored_values["l2"], r.stored_values["reason"]), ("PUBLISHED_SIMULATION", "PASS", "")); k = sorted(rig.store.list_prefix(SV.STORED_PREFIX))[0]; self.assertEqual(json.loads(rig.store.get(k)[0])["values"], EXPECT); self.assertEqual(r.stored_values["recomputed"], EXPECT)
        self.assertTrue(seen and all(s in (CLOSE, OPEN) for s in seen))
    def test_a_wrong_hash_for_either_input_is_refused(self):
        for which in ("close", "open"):
            with self.subTest(which=which):
                rig, pkg, fk, c, co, path = self.comp2(); b = self.binds(); b[which]["hash"] = "1" * 64
                r = co.accept_and_publish(pkg, supplied(), "SIM_CUR", sequence=1, now=10, max_age=50, stored_inputs=dict(bindings=b, fetch=lambda ref: list({"SRC/close": CLOSE, "SRC/open": OPEN}[ref]), series_hash=H)); self.assertNotEqual(r.status, "PUBLISHED_SIMULATION"); self.assertEqual(list(rig.store.list_prefix(SV.STORED_PREFIX)), [])

class Stage(unittest.TestCase):
    def test_a_supplied_stage_never_decides_the_trusted_label_even_when_it_compares_equal_to_anything(self):
        from .test_r57_amend4_composition_basis import Basis as B
        class Always(str):
            __hash__ = str.__hash__
            def __eq__(self, o): return True
            def __ne__(self, o): return False
        t = B(); 
        for name, st in (("canonical-looking SEPARATED_ACCEPTED", "SEPARATED_ACCEPTED"), ("always-equal str subclass", Always("REJECTED_FOREIGN")), ("CANONICAL_ACCEPTANCE", "CANONICAL_ACCEPTANCE")):
            with self.subTest(stage=name):
                t.setUp(); r = t.pub(t.p1, lambda p, s=st: types.SimpleNamespace(accepted=t.o1.accepted, admission=t.o1.admission, rh=t.o1.verification.result_hash, certification=t.o1.certification, report=t.o1.report, stage=s))
                self.assertEqual(r.status, "PUBLISHED_SIMULATION"); self.assertIs(type(r.outcome.stage), str); self.assertEqual(str.__str__(r.outcome.stage), "CANONICAL_ACCEPTANCE")          # a canonical in-process acceptance has no separated staged input
if __name__ == "__main__": unittest.main()
