"""R56 Health integration: OPTIONAL SUPPLIED pinned-profile readback in the OWNING B0 emission route (`B0Producer.produce`, reached by `Composition.register_b0_producer` -> maintenance -> `_emit_b0`). Keyed to the envelope's OWN HEALTH_PROFILE_ID/VERSION, verified BEFORE sink effects through `HealthProfileRegistry.resolve_for_envelope` (own pin). No normative field/codec/threshold/profile instance is defined: bodies are TEST values. Absence = explicitly UNADMITTED legacy candidate (never qualified). A refusal in the composition is RECORDED and never rewrites Core Health or unrelated delivery (BLOCK != CONTROL). Policy/principal/profile/sink qualification stays HELD. Clears no gate."""
import copy
from stage_a.errors import Refusal
from stage_a.storage.object_store import InMemoryObjectStore
from stage_a.health import b0_producer as BP
from stage_a.health.profile_registry import HealthProfileRegistry as R, ID, VER
from . import test_r55_b0_producer as T
from .test_r55_b0_producer import Sink, prof, code

def body(**kw): d = {ID: "TEST-HP", VER: "0", "body": {"x": ["a", 1]}}; d.update(kw); return d
def registry(rec=None, store=None):
    st = store or InMemoryObjectStore(); r = R(st, lambda i, v: (rec or body()) if (i, v) == (ID_, VER_) else None, "TEST-AUTH"); return r, st
ID_, VER_ = "TEST-HP", "0"

class Seam(T.B0Wired):
    def pproducer(self, reg, sink=None, **o): return BP.B0Producer(prof(**o), sink or self.sink, journals=self.a.rig.journals, profile_resolver=reg.resolve_for_envelope)
    def test_no_resolver_is_an_explicit_unadmitted_legacy_candidate_not_qualified(self):
        fk, rr, sub = self.fx(); r = self.producer(self.sink).produce(rr, expected_subject=sub)
        self.assertEqual((r["profile_check"], r["label"]), ("PROFILE_UNADMITTED_LEGACY_CANDIDATE", "B0_CANDIDATE_UNADMITTED")); self.assertEqual(code(BP.B0Producer, prof(), Sink(), journals=self.a.rig.journals, profile_resolver="x"), "B0_PROFILE_RESOLVER_INVALID")
    def test_own_pinned_profile_commits_missing_foreign_and_drifted_refuse_before_the_sink_and_restoration_retries(self):
        fk, rr, sub = self.fx(); reg, st = registry()
        p = self.pproducer(reg); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_PROFILE_NOT_PINNED_ADMITTED:HEALTH_PROFILE_PIN_REQUIRED_HELD"); self.assertEqual(self.sink.s, {})       # missing: nothing admitted
        reg_foreign, _ = registry(body(**{ID: "OTHER"})); reg_foreign2 = R(InMemoryObjectStore(), lambda i, v: body(**{ID: "OTHER", VER: "0"}) if i == "OTHER" else None, "T"); reg_foreign2.admit(body(**{ID: "OTHER"}))
        pf = self.pproducer(reg_foreign2); self.assertEqual(code(pf.produce, rr, expected_subject=sub), "B0_PROFILE_NOT_PINNED_ADMITTED:HEALTH_PROFILE_PIN_REQUIRED_HELD"); self.assertEqual(self.sink.s, {})  # genuine admitted record, but for ANOTHER id: the envelope's own id is not admitted
        self.assertEqual(reg.admit(body()).status, "ADMITTED_AGAINST_SUPPLIED_AUTHORITY")
        k = [k for k in st._d if k.startswith("health-profile/")][0]; raw, et = st.get(k); self.assertTrue(st.put_if_match(k, raw.replace(b'"a"', b'"b"'), et))                                   # same id/version, different body
        self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_PROFILE_NOT_PINNED_ADMITTED:HEALTH_PROFILE_HASH_MISMATCH"); self.assertEqual(self.sink.s, {})
        self.assertTrue(st.put_if_match(k, raw, st.get(k)[1]))                                                                                                                               # restoration of the admitted body
        r = p.produce(rr, expected_subject=sub); self.assertEqual((r["committed"], r["profile_check"]), ("COMMITTED", "PROFILE_PINNED_BODY_VERIFIED")); self.assertEqual(len(self.sink.s), 1)             # the retry is the FIRST sequence, not a second
        self.assertEqual(r["envelope"]["PRODUCER_SEQUENCE"], 0)
    def test_malformed_or_foreign_resolver_answers_refuse_and_a_raising_resolver_refuses(self):
        fk, rr, sub = self.fx(); good = "a" * 64
        for ans in (None, "x", (body(), 5), (body(), "short"), ({ID: "OTHER", VER: "0"}, good), ({ID: "TEST-HP", VER: "9"}, good), [body(), good]):
            p = BP.B0Producer(prof(), self.sink, journals=self.a.rig.journals, profile_resolver=lambda e, a=ans: a); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE", ans)
        p = BP.B0Producer(prof(), self.sink, journals=self.a.rig.journals, profile_resolver=lambda e: (_ for _ in ()).throw(RuntimeError())); self.assertEqual(code(p.produce, rr, expected_subject=sub), "B0_PROFILE_RESOLVER_RAISED"); self.assertEqual(self.sink.s, {})
    def test_the_resolver_receives_a_detached_envelope_and_the_original_envelope_is_unchanged(self):
        fk, rr, sub = self.fx(); reg, st = registry(); adm = reg.admit(body()); seen = []
        def res(e): seen.append(copy.deepcopy(e)); e["HEALTH_PROFILE_ID"] = "TAMPERED"; e["PRODUCER_SEQUENCE"] = 99; return reg.resolve_for_envelope(seen[-1])
        r = BP.B0Producer(prof(), self.sink, journals=self.a.rig.journals, profile_resolver=res, profile_pin_of=lambda i, v: adm.record_hash).produce(rr, expected_subject=sub)
        self.assertEqual((r["envelope"]["HEALTH_PROFILE_ID"], r["envelope"]["PRODUCER_SEQUENCE"]), ("TEST-HP", 0)); self.assertEqual(self.sink.readback(r["envelope"]["HEALTH_EVENT_ID"]), r["envelope"])
    def test_a_duplicate_returns_the_original_retained_envelope_and_later_profile_drift_never_rewrites_it(self):
        fk, rr, sub = self.fx(); reg, st = registry(); reg.admit(body()); p = self.pproducer(reg); r0 = p.produce(rr, expected_subject=sub)
        k = [k for k in st._d if k.startswith("health-profile/")][0]; raw, et = st.get(k); st.put_if_match(k, raw.replace(b'"a"', b'"b"'), et)
        r1 = p.produce(rr, expected_subject=sub); self.assertEqual((r1["committed"], r1["profile_check"], r1["envelope"]), ("ALREADY_PRODUCED_SAME_RECEIPT", "NOT_RECHECKED_ORIGINAL_ENVELOPE_RETAINED", r0["envelope"])); self.assertEqual(len(self.sink.s), 1)
    def test_composition_records_the_refusal_without_changing_core_health_or_unrelated_delivery_then_restores(self):
        reg, st = registry(); p = self.pproducer(reg); self.wire(p); k = self.o["B"][0].key(); ka = self.o["A"][0].key()
        self.delivered("B", "s0", 0, 12); self.denied("A", "sa0", 0, 12)
        self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[k][:2], ("REFUSED", "B0_PROFILE_NOT_PINNED_ADMITTED:HEALTH_PROFILE_PIN_REQUIRED_HELD")); self.assertEqual(self.sink.s, {})
        self.delivered("B", "s1", 0, 14); self.denied("A", "sa1", 0, 14)                                                                                                 # BLOCK != CONTROL: no delivery moved
        reg.admit(body()); self.assertEqual([x[2] for x in self.maint(20)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[k][:2], ("PRODUCED", "COMMITTED")); self.delivered("B", "s2", 0, 21); self.denied("A", "sa2", 0, 21)
        self.assertEqual([x[2] for x in self.maint(22, "A")], ["VERIFIED"]); self.assertEqual(self.o["A"][1].b0_results[ka][:2], ("PRODUCED", "COMMITTED"))                  # the unrelated subject's own envelope, same healthy admitted profile
    def test_custom_resolver_body_digest_and_admitted_pin_are_all_bound_before_the_sink(self):
        fk, rr, sub = self.fx(); reg, st = registry(); adm = reg.admit(body()); orig = adm.record_hash
        drifted = copy.deepcopy(body()); drifted["body"]["x"][0] = "CHANGED"
        from stage_a.storage.byte_primitives import canonical_bytes, domain_hash
        from stage_a.health.profile_registry import DOMAIN
        self_hash = domain_hash(DOMAIN, canonical_bytes(drifted))
        mk = lambda res, pin=None: BP.B0Producer(prof(), self.sink, journals=self.a.rig.journals, profile_resolver=res, profile_pin_of=pin)
        # drifted body with the ORIGINAL admitted pin (Root's counterexample) -> digest mismatch
        self.assertEqual(code(mk(lambda e: (drifted, orig), lambda i, v: orig).produce, rr, expected_subject=sub), "B0_PROFILE_BODY_DIGEST_MISMATCH")
        # self-consistent replacement body+digest, but not the admitted pin
        self.assertEqual(code(mk(lambda e: (drifted, self_hash), lambda i, v: orig).produce, rr, expected_subject=sub), "B0_PROFILE_NOT_THE_ADMITTED_PIN")
        # same id, 'z'*64 (not hex), malformed uppercase
        for bad in ("z" * 64, orig.upper()): self.assertEqual(code(mk(lambda e, b=bad: (body(), b), lambda i, v: orig).produce, rr, expected_subject=sub), "B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE")
        # arbitrary resolver with NO pin authority cannot be VERIFIED
        self.assertEqual(code(mk(lambda e: (drifted, self_hash)).produce, rr, expected_subject=sub), "B0_PROFILE_PIN_AUTHORITY_NOT_BOUND_HELD")
        self.assertEqual(code(mk(lambda e: (body(), orig)).produce, rr, expected_subject=sub), "B0_PROFILE_PIN_AUTHORITY_NOT_BOUND_HELD")      # even the genuine body through a custom wrapper w/o a pin port
        # malformed / raising pin authority
        self.assertEqual(code(mk(lambda e: (body(), orig), lambda i, v: "short").produce, rr, expected_subject=sub), "B0_PROFILE_PIN_AUTHORITY_ANSWER_MALFORMED")
        self.assertEqual(code(mk(lambda e: (body(), orig), lambda i, v: 1 / 0).produce, rr, expected_subject=sub), "B0_PROFILE_PIN_AUTHORITY_RAISED")
        self.assertEqual(code(BP.B0Producer, prof(), self.sink, journals=self.a.rig.journals, profile_resolver=lambda e: 0, profile_pin_of="x"), "B0_PROFILE_PIN_PORT_INVALID")
        self.assertEqual((self.sink.s, ), ({},))                                                                    # every refusal before the sink, no sequence consumed
        # restoration: genuine checked registry and a checked custom wrapper both commit as the FIRST sequence
        p = mk(lambda e: reg.resolve_for_envelope(e), lambda i, v: orig); r = p.produce(rr, expected_subject=sub); self.assertEqual((r["committed"], r["profile_check"], r["envelope"]["PRODUCER_SEQUENCE"]), ("COMMITTED", "PROFILE_PINNED_BODY_VERIFIED", 0))
        k = [k for k in st._d if k.startswith("health-profile/")][0]; raw, et = st.get(k); st.put_if_match(k, raw.replace(b'"a"', b'"b"'), et)
        r2 = p.produce(rr, expected_subject=sub)      # later drift; duplicate ORIGINAL receipt: not rechecked, original envelope unchanged
        self.assertEqual((r2["committed"], r2["envelope"]), ("ALREADY_PRODUCED_SAME_RECEIPT", r["envelope"])); self.assertEqual(len(self.sink.s), 1)

    def test_composition_custom_resolver_refusals_are_recorded_for_both_routes_without_changing_core_health_or_either_consumer_then_restore(self):
        reg, st = registry(); adm = reg.admit(body()); orig = adm.record_hash
        from stage_a.storage.byte_primitives import canonical_bytes, domain_hash
        from stage_a.health.profile_registry import DOMAIN
        drifted = copy.deepcopy(body()); drifted["body"]["x"][0] = "CHANGED"; own = domain_hash(DOMAIN, canonical_bytes(drifted))
        mk = lambda res, pin=None: BP.B0Producer(prof(), self.sink, journals=self.a.rig.journals, profile_resolver=res, profile_pin_of=pin)
        kB, kA = self.o["B"][0].key(), self.o["A"][0].key(); self.delivered("B", "s0", 0, 12); self.denied("A", "sa0", 0, 12); heads = self.heads()
        for n_, (res, pin, c) in enumerate(((lambda e: (drifted, orig), lambda i, v: orig, "B0_PROFILE_BODY_DIGEST_MISMATCH"), (lambda e: (drifted, own), lambda i, v: orig, "B0_PROFILE_NOT_THE_ADMITTED_PIN"), (lambda e: (body(), orig), None, "B0_PROFILE_PIN_AUTHORITY_NOT_BOUND_HELD"))):
            self.wire(mk(res, pin)); now = 13 + 2 * n_
            self.assertEqual([x[2] for x in self.maint(now)], ["VERIFIED"]); self.assertEqual([x[2] for x in self.maint(now, "A")], ["VERIFIED"])      # Core maintenance verdict is the Core's own, unchanged by the B0 refusal
            self.assertEqual((self.o["B"][1].b0_results[kB][:2], self.o["A"][1].b0_results[kA][:2]), (("REFUSED", c), ("REFUSED", c))); self.assertEqual(self.sink.s, {}); self.assertEqual(self.heads(), heads)
            self.delivered("B", "x%d" % now, 0, now + 1); self.denied("A", "y%d" % now, 0, now + 1)                                                   # BASE feature delivered on FW AND ML; affected feature still denied for its OWN ancestry (not by the refusal)
        self.wire(mk(lambda e: reg.resolve_for_envelope(e), lambda i, v: orig)); self.assertEqual([x[2] for x in self.maint(20)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[kB][:2], ("PRODUCED", "COMMITTED")); self.assertEqual(len(self.sink.s), 1)
        self.delivered("B", "z", 0, 21); self.denied("A", "w", 0, 21)                                                                                      # exact restoration

for _n in [n for n in dir(T.B0Wired) if n.startswith("test_") and n not in Seam.__dict__]: setattr(Seam, _n, None)      # inherited route tests are not re-run here
