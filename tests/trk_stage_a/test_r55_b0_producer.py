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
    def test_envelope_field_schema_and_integrity_failures_refuse_and_a_retry_is_not_a_second_sequence(self):
        fk, rr, sub = self.fx()
        for name, o, c in (("no reason", dict(reason_for=lambda f, s: (None, "0")), "HEALTH_ENVELOPE_FIELD_MISSING"), ("unknown schema", dict(schema_version="NOPE"), "UNKNOWN_ENVELOPE_SCHEMA_VERSION"), ("bad expectation", dict(expectation_for=lambda o_: "MAYBE"), "BAD_EXPECTATION_STATE"),
                           ("missing time field", dict(times_for=lambda o_, r: {"EFFECTIVE_ASOF": 1}), "HEALTH_ENVELOPE_FIELD_MISSING"), ("bad policy result", dict(state_policy=lambda f: "FINE"), "HEALTH_POLICY_RESULT_INVALID")):
            sink = Sink(); self.assertEqual(code(self.producer(sink, **o).produce, rr, expected_subject=sub), c, name); self.assertEqual(sink.s, {}, name)
        sink = Sink(); p = self.producer(sink); sink.fail_before = True; self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_SINK_OUTCOME_UNKNOWN"); sink.fail_before = False
        r = p.produce(rr, expected_subject=sub); self.assertEqual((r["committed"], r["envelope"]["PRODUCER_SEQUENCE"]), ("COMMITTED", 0))                                    # failed attempt consumed no sequence
        sink2 = Sink(); sink2.fail_after = True; r = self.producer(sink2).produce(rr, expected_subject=sub); self.assertEqual(r["committed"], "COMMITTED_AFTER_UNKNOWN"); self.assertEqual(sink2.commits, 1)
        sink3 = Sink(); p3 = self.producer(sink3); r = p3.produce(rr, expected_subject=sub); sink3.s[r["envelope"]["HEALTH_EVENT_ID"]]["REASON_CODE"] = "TAMPER"
        p4 = self.producer(sink3); self.assertEqual(code(p4.produce, rr, expected_subject=sub), "B0_SINK_DIFFERENT_PAYLOAD")                                                    # a different payload under the same event id is refused

for _n in [n for n in dir(RLM.RowL2) if n.startswith("test_")]: setattr(B0Route, _n, None)
