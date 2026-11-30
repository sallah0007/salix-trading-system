"""R55: generic Master Health V3 B0 PRODUCER over an OWNED FACT (row-maintenance outcome) through receipt -> readback -> live basis -> SUPPLIED profile -> SUPPLIED sink, on the actual row route fixture.
Profile/policy/critical-set/producer/reason mapping/times/integrity/sink are TEST values (UNADMITTED; real instances HELD). Clears no gate; Health evidence is never control."""
import copy, hashlib, unittest
from stage_a.errors import Refusal
from stage_a.health import adapters as AD, b0_producer as BP
from stage_a.tracker import row_maintenance as RM
from stage_a.tracker.atomic_publication import AtomicRecordStore
from stage_a.storage.object_store import InMemoryObjectStore
from . import test_r53_row_l2_maintenance as RLM

class Sink:
    def __init__(self): self.s = {}; self.fail_before = False; self.fail_after = False; self.commits = 0
    def commit(self, eid, payload):
        if self.fail_before: raise RuntimeError("down")
        self.s[eid] = copy.deepcopy(payload); self.commits += 1
        if self.fail_after: raise RuntimeError("landed then raised")
    def readback(self, eid): return copy.deepcopy(self.s.get(eid))
def code(f, *a, **k):
    try: f(*a, **k)
    except Refusal as e: return e.code
KNOWN = ("TEST-SCHEMA-1",)
def prof(**o):
    p = dict(health_profile=("TEST-HP", "0"), health_policy=("TEST-POL", "0"), critical_set=("TEST-CS", "0"), producer=("TEST-PRODUCER", "0"),
             reason_for=lambda facts, st: ("TEST_REASON_" + st, "0"), expectation_for=lambda obs: "EXPECTED",
             times_for=lambda obs, r: {"VALIDITY_EXPIRES_AT": 1000, "EFFECTIVE_ASOF": 10, "AVAILABLE_ASOF": 11, "EFFECTIVE_FROM": 10, "EFFECTIVE_TO": "OPEN", "EFFECTIVE_FROM_BASIS": "OBSERVED", "LAST_VERIFIED_GOOD_AT": 9},
             integrity_for=lambda env: hashlib.sha256(repr(sorted(env.items(), key=lambda kv: kv[0])).encode()).hexdigest(), event_id_for=lambda rid, seq: "HE-%s-%d" % (rid[:16], seq),
             authority_state="TEST-AUTH", instrument_id="XAUUSD", schema_version="TEST-SCHEMA-1", known_schema_versions=KNOWN,
             state_policy=lambda facts: "HEALTHY" if facts["status"].startswith("VERIFIED") else "NOT_HEALTHY"); p.update(o); return p

GENUINE_TIMES = prof()["times_for"](None, None)
class B0Route(RLM.RowL2):
    def fx(self, tag="B"):
        fk = self.o[tag][0]; b = self.reg(tag=tag)
        return fk, (lambda: AD.from_row_maintenance(RM.verify_stored_rows(b), fk, "row_maintenance:" + fk.key())), AD._subject(fk)
    def producer(self, sink=None, **o): return BP.B0Producer(prof(**o), sink or Sink(), journals=self.a.rig.journals)

    def test_genuine_owned_fact_produces_one_candidate_envelope_with_the_receipt_as_evidence_and_nothing_else_changes(self):
        fk, rr, sub = self.fx(); sink = Sink(); p = self.producer(sink); heads = self.heads(); self.delivered("B", "c0", 0, 12)
        r = p.produce(rr, expected_subject=sub); e = r["envelope"]
        self.assertEqual((r["label"], r["committed"], r["policy_label"]), ("B0_CANDIDATE_UNADMITTED", "COMMITTED", "CALLER_POLICY_UNADMITTED")); self.assertEqual(e["PRODUCER_REPORTED_LOCAL_STATE"], "HEALTHY"); self.assertEqual(e["EVIDENCE_REF"], r["receipt"].receipt_id()); self.assertNotIn("DERIVED_OPERATIONAL_STATE", e)
        self.assertEqual(sink.readback(e["HEALTH_EVENT_ID"]), e); self.assertEqual(e["SUBJECT_IDENTITY"]["INSTRUMENT_ID"], "XAUUSD"); self.assertEqual(e["PRODUCER_SEQUENCE"], 0)
        self.assertEqual(p.produce(rr, expected_subject=sub)["committed"], "ALREADY_PRODUCED_SAME_RECEIPT"); self.assertEqual(sink.commits, 1)                                   # same fact: one envelope, no second sequence
        self.assertEqual(self.heads(), heads); self.delivered("B", "c1", 0, 12); self.denied("A", "a0", 0, 14)                                                                  # evidence is not control: deliveries unchanged (A stays denied for its own ancestry)
        fka, rra, suba = self.fx("A"); ra = p.produce(rra, expected_subject=suba); self.assertEqual((ra["envelope"]["PRODUCER_SEQUENCE"], sink.commits), (0, 2)); self.assertNotEqual(ra["envelope"]["HEALTH_EVENT_ID"], e["HEALTH_EVENT_ID"])   # unrelated subject: own sequence/event
    def test_a_failing_owned_fact_is_reported_as_the_local_state_and_never_promoted_to_operational_state(self):
        fk, rr, sub = self.fx(); self.src["in1"] = 99.0; sink = Sink(); r = self.producer(sink).produce(rr, expected_subject=sub)
        self.assertEqual(r["envelope"]["PRODUCER_REPORTED_LOCAL_STATE"], "NOT_HEALTHY"); self.assertNotIn("DERIVED_OPERATIONAL_STATE", r["envelope"]); self.assertEqual(r["envelope"]["REASON_CODE"], "TEST_REASON_NOT_HEALTHY")
    def test_every_unsupplied_profile_slot_is_HELD_and_nothing_is_committed(self):
        fk, rr, sub = self.fx()
        for s in BP.SLOTS:
            sink = Sink(); self.assertEqual(code(self.producer(sink, **{s: None}).produce, rr, expected_subject=sub), "B0_PROFILE_SLOT_HELD", s); self.assertEqual(sink.s, {}, s)
        self.assertEqual(code(BP.B0Producer, prof(), lambda e, p: None, journals=self.a.rig.journals), "B0_SINK_NOT_IDEMPOTENT_INTERFACE"); self.assertEqual(code(BP.B0Producer, prof(), Sink(), journals=None), "B0_JOURNALS_PORT_MISSING")
    def test_missing_unbound_foreign_or_global_facts_refuse_before_any_effect(self):
        fk, rr, sub = self.fx(); fka, rra, suba = self.fx("A"); sink = Sink(); p = self.producer(sink)
        self.assertEqual(code(p.produce, rr, expected_subject=suba), "B0_FACT_SUBJECT_NOT_THE_REQUESTED")                                                                      # A's fact presented for B (and the converse)
        self.assertEqual(code(p.produce, rra, expected_subject=sub), "B0_FACT_SUBJECT_NOT_THE_REQUESTED")
        self.assertEqual(code(p.produce, lambda: AD.HealthObservation("MATERIALIZATION_ROW", None, "x"), expected_subject=sub), "B0_OWNED_FACT_UNREADABLE_HELD")
        self.assertEqual(code(p.produce, lambda: AD.HealthObservation("MATERIALIZATION_ROW", {"a": 1}, "x"), expected_subject=sub), "B0_FACT_NOT_SUBJECT_SCOPED")                  # unscoped/global never attributed
        self.assertEqual(code(p.produce, lambda: AD.HealthObservation("MATERIALIZATION_ROW", {"a": 1}, "x", subject=sub, scope="SUBJECT"), expected_subject=sub), "B0_OWNED_FACT_BASIS_ABSENT_HELD")      # no owning-journal basis
        self.assertEqual(code(p.produce, lambda: "not an observation", expected_subject=sub), "B0_NOT_AN_OWNED_FACT"); self.assertEqual(sink.s, {})
        self.assertEqual(self.producer(sink).produce(rr, expected_subject=sub)["committed"], "COMMITTED")                                                                         # restoration: the genuine fact still produces, sequence 0
    def test_a_readback_that_differs_or_a_stale_basis_is_refused_and_a_moved_head_is_caught_live(self):
        fk, rr, sub = self.fx(); sink = Sink(); p = self.producer(sink); calls = [0]
        def flip():
            calls[0] += 1
            if calls[0] == 2: self.src["in1"] = 77.0                                                                          # the owned fact changes between the two reads
            return rr()
        self.assertEqual(code(p.produce, flip, expected_subject=sub), "B0_OWNED_FACT_READBACK_DIFFERS"); self.src["in1"] = 2.0
        def stale():
            o = rr(); f = dict(o.facts); f["pinned_heads"] = tuple((ns, seq + 1, hh) for ns, seq, hh in f["pinned_heads"]); return AD.HealthObservation(o.kind, f, o.source_ref, subject=o.subject, scope=o.scope)
        self.assertEqual(code(p.produce, stale, expected_subject=sub), "B0_OWNED_FACT_BASIS_STALE")                                  # a basis that is not the live owning head
        self.assertEqual(sink.s, {}); self.assertEqual(p.produce(rr, expected_subject=sub)["committed"], "COMMITTED")
    def test_the_time_port_cannot_rewrite_producer_owned_identity_or_add_master_only_state_and_callbacks_cannot_mutate_the_bound_fact(self):
        fk, rr, sub = self.fx()
        for name, extra in (("evidence", {"EVIDENCE_REF": "FOREIGN"}), ("subject", {"SUBJECT_IDENTITY": {"AUTHORITY_STATE": "OTHER", "INSTRUMENT_ID": "EURUSD", "SUBJECT": [["expect_scope_key", "FOREIGN"]]}}), ("operational state", {"DERIVED_OPERATIONAL_STATE": "HEALTHY"}),
                            ("event id", {"HEALTH_EVENT_ID": "X"}), ("sequence", {"PRODUCER_SEQUENCE": 9}), ("local state", {"PRODUCER_REPORTED_LOCAL_STATE": "HEALTHY"})):
            sink = Sink(); p = self.producer(sink, times_for=lambda o, r, e=extra: dict(GENUINE_TIMES, **e)); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_TIME_PORT_OUTPUT_NOT_THE_TIME_SLOTS", name); self.assertEqual(sink.s, {}, name)
        sink = Sink(); self.assertEqual(code(self.producer(sink, times_for=lambda o, r: [1]).produce, rr, expected_subject=sub), "B0_TIME_PORT_OUTPUT_NOT_THE_TIME_SLOTS")
        def evil_reason(facts, st): facts["status"] = "TAMPERED"; facts["pinned_heads"] = (); return ("R", "0")                                          # callbacks receive COPIES
        def evil_times(o, r): o.facts["status"] = "TAMPERED"; return dict(GENUINE_TIMES)
        for o in (dict(reason_for=evil_reason), dict(times_for=evil_times), dict(expectation_for=lambda ob: (ob.facts.update(status="TAMPERED") or "EXPECTED"))):
            sink = Sink(); r = self.producer(sink, **o).produce(rr, expected_subject=sub); self.assertEqual(r["envelope"]["EVIDENCE_REF"], r["receipt"].receipt_id()); self.assertEqual(r["envelope"]["PRODUCER_REPORTED_LOCAL_STATE"], "HEALTHY")      # the bound fact is unchanged
            self.assertEqual(r["receipt"], rr and BP.receipt_of(rr(), expected_subject=sub))
        sink = Sink(); self.assertEqual(self.producer(sink, times_for=lambda o, r: dict(GENUINE_TIMES)).produce(rr, expected_subject=sub)["committed"], "COMMITTED")        # genuine control
    def test_the_returned_result_is_detached_and_a_duplicate_answer_is_rederived_from_the_sink(self):
        fk, rr, sub = self.fx(); sink = Sink(); p = self.producer(sink); r = p.produce(rr, expected_subject=sub); eid = r["envelope"]["HEALTH_EVENT_ID"]; orig = copy.deepcopy(sink.s[eid]); rid = r["receipt"].receipt_id()
        r["envelope"]["EVIDENCE_REF"] = "FOREIGN"; r["envelope"]["SUBJECT_IDENTITY"]["SUBJECT"][0][1] = "FOREIGN"; r["label"] = "X"; r["policy_label"] = "X"                                    # mutate every public returned field, nested values included
        self.assertEqual(sink.s[eid], orig)                                                                                                                                         # the sink content is not the returned object
        r2 = p.produce(rr, expected_subject=sub); self.assertEqual((r2["committed"], r2["envelope"], r2["label"], r2["policy_label"]), ("ALREADY_PRODUCED_SAME_RECEIPT", orig, "B0_CANDIDATE_UNADMITTED", "CALLER_POLICY_UNADMITTED")); self.assertEqual(r2["receipt"].receipt_id(), rid)
        r2["envelope"]["SUBJECT_IDENTITY"]["SUBJECT"][0][1] = "FOREIGN2"; self.assertEqual(p.produce(rr, expected_subject=sub)["envelope"], orig); self.assertEqual(sink.commits, 1)                  # exact retry: still the genuine retained content, one commit
        sink.s[eid]["EVIDENCE_REF"] = "TAMPERED"; self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_DUPLICATE_ENVELOPE_NOT_THE_COMMITTED_ENVELOPE")                                    # a duplicate is validated against the sink, not trusted from a cache
        del sink.s[eid]; self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_DUPLICATE_ENVELOPE_NOT_IN_SINK")
    def test_a_duplicate_is_compared_with_the_WHOLE_retained_original_envelope_and_profile_drift_never_rewrites_it(self):
        fk, rr, sub = self.fx()
        for name, mut in (("subject", lambda e: e.update(SUBJECT_IDENTITY={"AUTHORITY_STATE": "OTHER", "INSTRUMENT_ID": "EURUSD", "SUBJECT": [["expect_scope_key", "FOREIGN"]]})), ("local state", lambda e: e.update(PRODUCER_REPORTED_LOCAL_STATE="NOT_HEALTHY")),
                          ("master-only state", lambda e: e.update(DERIVED_OPERATIONAL_STATE="HEALTHY")), ("reason", lambda e: e.update(REASON_CODE="X")), ("expiry", lambda e: e.update(VALIDITY_EXPIRES_AT=1)), ("extra field", lambda e: e.update(EXTRA=1)), ("removed field", lambda e: e.pop("CRITICAL_SET_ID"))):
            sink = Sink(); p = self.producer(sink); r = p.produce(rr, expected_subject=sub); eid = r["envelope"]["HEALTH_EVENT_ID"]; orig = copy.deepcopy(sink.s[eid])
            self.assertEqual(p.produce(rr, expected_subject=sub)["committed"], "ALREADY_PRODUCED_SAME_RECEIPT")                                                       # genuine control
            mut(sink.s[eid]); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_DUPLICATE_ENVELOPE_NOT_THE_COMMITTED_ENVELOPE", name); sink.s[eid] = copy.deepcopy(orig); self.assertEqual(p.produce(rr, expected_subject=sub)["envelope"], orig, name)   # restoring the genuine content passes again
        sink = Sink(); drift = {"v": 1000}; p = self.producer(sink, times_for=lambda o, r: dict(GENUINE_TIMES, VALIDITY_EXPIRES_AT=drift["v"])); r = p.produce(rr, expected_subject=sub); drift["v"] = 5000
        r2 = p.produce(rr, expected_subject=sub); self.assertEqual((r2["committed"], r2["envelope"]["VALIDITY_EXPIRES_AT"], sink.commits), ("ALREADY_PRODUCED_SAME_RECEIPT", 1000, 1))                                  # the old envelope is retained, not silently rewritten by the drifted callback
    def test_a_sink_that_returns_its_own_stored_object_cannot_be_mutated_through_the_returned_result(self):
        class RefSink(Sink):
            def commit(self, eid, payload): self.s[eid] = payload; self.commits += 1           # stores the very object it is given
            def readback(self, eid): return self.s.get(eid)                                       # returns the very object it holds
        fk, rr, sub = self.fx(); sink = RefSink(); p = self.producer(sink); r = p.produce(rr, expected_subject=sub); eid = r["envelope"]["HEALTH_EVENT_ID"]; orig = copy.deepcopy(sink.s[eid])
        r["envelope"]["EVIDENCE_REF"] = "FOREIGN"; self.assertEqual(sink.s[eid], orig); r2 = p.produce(rr, expected_subject=sub); r2["envelope"]["SUBJECT_IDENTITY"]["SUBJECT"][0][1] = "FOREIGN"; self.assertEqual(sink.s[eid], orig)
        self.assertEqual(p.produce(rr, expected_subject=sub)["envelope"], orig)
    def test_envelope_field_schema_and_integrity_failures_refuse_and_a_retry_is_not_a_second_sequence(self):
        fk, rr, sub = self.fx()
        for name, o, c in (("no reason", dict(reason_for=lambda f, s: (None, "0")), "HEALTH_ENVELOPE_FIELD_MISSING"), ("unknown schema", dict(schema_version="NOPE"), "UNKNOWN_ENVELOPE_SCHEMA_VERSION"), ("bad expectation", dict(expectation_for=lambda o_: "MAYBE"), "BAD_EXPECTATION_STATE"),
                           ("missing time field", dict(times_for=lambda o_, r: {"EFFECTIVE_ASOF": 1}), "B0_TIME_PORT_OUTPUT_NOT_THE_TIME_SLOTS"), ("bad policy result", dict(state_policy=lambda f: "FINE"), "HEALTH_POLICY_RESULT_INVALID")):
            sink = Sink(); self.assertEqual(code(self.producer(sink, **o).produce, rr, expected_subject=sub), c, name); self.assertEqual(sink.s, {}, name)
        sink = Sink(); p = self.producer(sink); sink.fail_before = True; self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_SINK_OUTCOME_UNKNOWN"); sink.fail_before = False
        r = p.produce(rr, expected_subject=sub); self.assertEqual((r["committed"], r["envelope"]["PRODUCER_SEQUENCE"]), ("COMMITTED", 0))                                    # failed attempt consumed no sequence
        sink2 = Sink(); sink2.fail_after = True; r = self.producer(sink2).produce(rr, expected_subject=sub); self.assertEqual(r["committed"], "COMMITTED_AFTER_UNKNOWN"); self.assertEqual(sink2.commits, 1)
        sink3 = Sink(); p3 = self.producer(sink3); r = p3.produce(rr, expected_subject=sub); sink3.s[r["envelope"]["HEALTH_EVENT_ID"]]["REASON_CODE"] = "TAMPER"
        p4 = self.producer(sink3); self.assertEqual(code(p4.produce, rr, expected_subject=sub), "B0_SINK_DIFFERENT_PAYLOAD")                                                    # a different payload under the same event id is refused

class Moved:
    """A journals port whose live heads are NOT the heads the fact was read at (stale basis)."""
    def __init__(self, j): self._j = j
    def journal(self, ns):
        h = self._j.journal(ns).head(); return type("J", (), {"head": lambda self_: type("H", (), {"seq": h.seq + 1, "hash": h.hash})()})()
class B0Wired(B0Route):
    def setUp(self):
        super().setUp(); self.sink = Sink(); self.reg(); self.reg(tag="A")
    def wire(self, p=None):
        p = p or self.producer(self.sink)
        for t in "AB": self.o[t][1].register_b0_producer(p)
        return p
    def test_absent_port_is_HELD_maintenance_runs_exactly_as_before_and_nothing_is_emitted(self):
        self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.assertEqual((self.o["B"][1].b0_results, self.sink.s), ({}, {})); self.delivered("B", "h", 0, 14); self.denied("A", "ha", 0, 14)
        self.assertEqual(code(self.o["B"][1].register_b0_producer, object()), "COMPOSITION_B0_PRODUCER_INVALID")
    def test_the_owning_maintenance_route_offers_its_own_row_fact_to_the_supplied_producer_and_deliveries_are_unchanged_before_and_after(self):
        self.wire(); heads = self.heads(); self.delivered("B", "b0", 0, 12); self.denied("A", "a0", 0, 12)
        self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); k = self.o["B"][0].key(); st, how, eid = self.o["B"][1].b0_results[k]; self.assertEqual((st, how), ("PRODUCED", "COMMITTED")); e = self.sink.s[eid]
        self.assertEqual((e["PRODUCER_REPORTED_LOCAL_STATE"], e["SUBJECT_IDENTITY"]["SUBJECT"][0][1]), ("HEALTHY", k)); self.assertNotIn("DERIVED_OPERATIONAL_STATE", e)
        self.assertEqual(self.heads(), heads); self.delivered("B", "b1", 0, 14); self.delivered("B", "b2", 1, 14); self.denied("A", "a1", 0, 14)                      # evidence is not control: same deliveries after
        self.assertEqual([x[2] for x in self.maint(14, "A")], ["VERIFIED"]); ka = self.o["A"][0].key(); self.assertEqual(self.o["A"][1].b0_results[ka][:2], ("PRODUCED", "COMMITTED")); self.assertNotEqual(self.o["A"][1].b0_results[ka][2], eid); self.denied("A", "a2", 0, 15)   # unrelated subject: own envelope, A still denied by ITS ancestry
    def test_a_failing_fact_is_offered_as_NOT_HEALTHY_and_the_denial_comes_only_from_the_Core_record(self):
        self.wire(); self.src["in1"] = 99.0; self.assertEqual([x[2] for x in self.maint(13)], ["RECORDED_NOT_PASS"]); k = self.o["B"][0].key(); e = self.sink.s[self.o["B"][1].b0_results[k][2]]
        self.assertEqual(e["PRODUCER_REPORTED_LOCAL_STATE"], "NOT_HEALTHY"); self.denied("B", "n0", 0, 14)
        self.src["in1"] = 2.0; self.assertEqual([x[2] for x in self.maint(17)], ["VERIFIED"]); self.delivered("B", "back", 0, 18); self.assertEqual(self.sink.s[self.o["B"][1].b0_results[k][2]]["PRODUCER_REPORTED_LOCAL_STATE"], "HEALTHY")
    def test_missing_stale_or_held_profile_refusals_are_recorded_and_never_change_the_maintenance_outcome_or_deliveries(self):
        k = self.o["B"][0].key()
        self.wire(self.producer(self.sink, health_policy=None)); self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[k], ("REFUSED", "B0_PROFILE_SLOT_HELD", None)); self.delivered("B", "r0", 0, 14)                      # held profile slot
        self.wire(B0Producer_moved(self)); self.assertEqual([x[2] for x in self.maint(20)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[k][:2], ("REFUSED", "B0_OWNED_FACT_BASIS_STALE")); self.delivered("B", "r1", 0, 21)       # stale owning basis
        self.reg(dict(tables=None)); self.wire(); self.maint(30); self.assertIn(self.o["B"][1].b0_results[k][1], ("B0_OWNED_FACT_BASIS_ABSENT_HELD", "B0_OWNED_FACT_UNREADABLE_HELD", "B0_PROFILE_SLOT_HELD")); self.assertEqual(self.sink.s, {})  # unbound owning profile: no basis, nothing committed
        self.reg(); self.wire(); self.assertEqual([x[2] for x in self.maint(40)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[k][:2], ("PRODUCED", "COMMITTED")); self.delivered("B", "r2", 0, 41)           # restoration
def B0Producer_moved(t): return BP.B0Producer(prof(), t.sink, journals=Moved(t.a.rig.journals))

for _n in [n for n in dir(RLM.RowL2) if n.startswith("test_")]: setattr(B0Route, _n, None); setattr(B0Wired, _n, None)
