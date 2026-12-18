"""R66 (Health): `B0Producer._profile_check` binds the resolver answer ONCE as an exact plain (body, digest) pair. Reproducer (R65 head): an admitted test body is changed at x[0], its digest recomputed; a resolver returning a TUPLE SUBCLASS that answers the drift digest on the first four index-1 reads and the original pin on the fifth (profile_pin_of stays original) was PROFILE_PINNED_BODY_VERIFIED and wrote one B0_CANDIDATE_UNADMITTED sink record, while a plain drift tuple was refused."""
import copy
from stage_a.storage.byte_primitives import canonical_bytes, domain_hash
from stage_a.health import b0_producer as BP
from stage_a.health.profile_registry import DOMAIN
from . import test_r55_b0_producer as T
from .test_r55_b0_producer import prof, code
from .test_r56_b0_profile_seam import body, registry
class Drift(tuple):
    """answers `drift` on the first `n` index-1 reads and `orig` afterwards."""
    def __new__(cls, b, drift, orig, n=4): o = tuple.__new__(cls, (b, drift)); o.drift, o.orig, o.n, o.reads = drift, orig, n, 0; return o
    def __getitem__(self, i):
        if i == 1: self.reads += 1; return self.drift if self.reads <= self.n else self.orig
        return tuple.__getitem__(self, i)
class DictSub(dict): pass
class StrSub(str): pass
class R66(T.B0Wired):
    def mk(self, res, pin=None): return BP.B0Producer(prof(), self.sink, journals=self.a.rig.journals, profile_resolver=res, profile_pin_of=pin)
    def setup_(self):
        reg, st = registry(); adm = reg.admit(body()); orig = adm.record_hash; drifted = copy.deepcopy(body()); drifted["body"]["x"][0] = "CHANGED"
        return reg, orig, drifted, domain_hash(DOMAIN, canonical_bytes(drifted))
    def answers(self, orig, drifted, own):
        """the controlled non-genuine answers; each is refused before the sink."""
        return {"tuple_subclass_drift_reproducer": lambda e: Drift(drifted, own, orig), "tuple_subclass_genuine_body": lambda e: Drift(body(), orig, orig, n=0),
                "plain_drift": lambda e: (drifted, own), "dict_subclass_body": lambda e: (DictSub(body()), orig), "str_subclass_digest": lambda e: (body(), StrSub(orig)),
                "list_answer": lambda e: [body(), orig], "tuple_len3": lambda e: (body(), orig, 1), "nan_body": lambda e: ({**body(), "n": float("nan")}, orig), "tuple_inside_body": lambda e: ({**body(), "body": {"x": ("a", 1)}}, orig)}
    def test_direct_produce_refuses_every_nonplain_or_drifted_answer_before_the_sink_and_the_clean_retry_is_the_first_sequence(self):
        fk, rr, sub = self.fx(); reg, orig, drifted, own = self.setup_()
        for tag, res in self.answers(orig, drifted, own).items():
            c = code(self.mk(res, lambda i, v: orig).produce, rr, expected_subject=sub); self.assertIn(c, ("B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE", "B0_PROFILE_NOT_THE_ADMITTED_PIN", "B0_PROFILE_BODY_DIGEST_MISMATCH"), tag); self.assertEqual(self.sink.s, {}, tag)
        self.assertEqual(code(self.mk(self.answers(orig, drifted, own)["tuple_subclass_drift_reproducer"], lambda i, v: orig).produce, rr, expected_subject=sub), "B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE")
        r = self.mk(lambda e: reg.resolve_for_envelope(e), lambda i, v: orig).produce(rr, expected_subject=sub); self.assertEqual((r["committed"], r["profile_check"], r["envelope"]["PRODUCER_SEQUENCE"]), ("COMMITTED", "PROFILE_PINNED_BODY_VERIFIED", 0)); self.assertEqual(len(self.sink.s), 1)
    def test_the_resolver_reads_exactly_once_and_a_pin_callback_cannot_change_the_bound_body(self):
        fk, rr, sub = self.fx(); reg, orig, drifted, own = self.setup_(); holder = {}
        def res(e): holder["b"] = body(); return (holder["b"], orig)
        def pin_mut(i, v): holder["b"]["body"]["x"][0] = "CHANGED"; return orig                          # the pin authority edits the resolver's returned body AFTER it was bound
        r = self.mk(res, pin_mut).produce(rr, expected_subject=sub); self.assertEqual((r["committed"], r["profile_check"]), ("COMMITTED", "PROFILE_PINNED_BODY_VERIFIED"))      # the verified body is the one bound before the callback
        self.setUp(); fk, rr, sub = self.fx()
        def res2(e): holder["b"] = copy.deepcopy(drifted); return (holder["b"], orig)
        def pin_heal(i, v): holder["b"]["body"]["x"][0] = "a"; return orig                              # healing the body after binding must not turn a drifted answer into a verified one
        self.assertEqual(code(self.mk(res2, pin_heal).produce, rr, expected_subject=sub), "B0_PROFILE_BODY_DIGEST_MISMATCH"); self.assertEqual(self.sink.s, {})
    def test_foreign_unavailable_stale_and_revoked_answers_still_refuse_and_unaffected_paths_are_clean(self):
        fk, rr, sub = self.fx(); reg, orig, drifted, own = self.setup_()
        foreign = {**body(), "HEALTH_PROFILE_ID": "OTHER"}
        for tag, (res, pin, c) in {"foreign": (lambda e: (foreign, orig), lambda i, v: orig, "B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE"), "unavailable_none": (lambda e: None, lambda i, v: orig, "B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE"),
                                   "raises": (lambda e: 1 / 0, lambda i, v: orig, "B0_PROFILE_RESOLVER_RAISED"), "stale_pin": (lambda e: (body(), orig), lambda i, v: "0" * 64, "B0_PROFILE_NOT_THE_ADMITTED_PIN"),
                                   "revoked_pin_authority_raises": (lambda e: (body(), orig), lambda i, v: 1 / 0, "B0_PROFILE_PIN_AUTHORITY_RAISED"), "pin_str_subclass": (lambda e: (body(), orig), lambda i, v: StrSub(orig), "B0_PROFILE_PIN_AUTHORITY_ANSWER_MALFORMED")}.items():
            self.assertEqual(code(self.mk(res, pin).produce, rr, expected_subject=sub), c, tag); self.assertEqual(self.sink.s, {}, tag)
        ok = self.mk(lambda e: (body(), orig), lambda i, v: orig); r = ok.produce(rr, expected_subject=sub); self.assertEqual(r["committed"], "COMMITTED")                                      # clean valid control
        self.assertEqual(ok.produce(rr, expected_subject=sub)["committed"], "ALREADY_PRODUCED_SAME_RECEIPT"); self.assertEqual(len(self.sink.s), 1)
    def test_both_composition_routes_record_the_tuple_subclass_refusal_without_sink_or_health_change_then_restore(self):
        reg, orig, drifted, own = self.setup_(); kB, kA = self.o["B"][0].key(), self.o["A"][0].key(); self.delivered("B", "s0", 0, 12); self.denied("A", "sa0", 0, 12); heads = self.heads()
        self.wire(self.mk(self.answers(orig, drifted, own)["tuple_subclass_drift_reproducer"], lambda i, v: orig))
        self.assertEqual([x[2] for x in self.maint(13)], ["VERIFIED"]); self.assertEqual([x[2] for x in self.maint(13, "A")], ["VERIFIED"])
        c = "B0_PROFILE_RESOLVER_ANSWER_NOT_THE_ENVELOPE_PROFILE"; self.assertEqual((self.o["B"][1].b0_results[kB][:2], self.o["A"][1].b0_results[kA][:2]), (("REFUSED", c), ("REFUSED", c))); self.assertEqual(self.sink.s, {}); self.assertEqual(self.heads(), heads)
        self.delivered("B", "x", 0, 14); self.denied("A", "y", 0, 14)                                         # FW and ML for the unaffected base feature still deliver; the affected feature is still denied only for its own ancestry
        self.wire(self.mk(lambda e: reg.resolve_for_envelope(e), lambda i, v: orig)); self.assertEqual([x[2] for x in self.maint(20)], ["VERIFIED"]); self.assertEqual(self.o["B"][1].b0_results[kB][:2], ("PRODUCED", "COMMITTED")); self.assertEqual(len(self.sink.s), 1)
        self.delivered("B", "z", 0, 21); self.denied("A", "w", 0, 21)
for _n in [n for n in dir(T.B0Wired) if n.startswith("test_")]: setattr(R66, _n, None)
