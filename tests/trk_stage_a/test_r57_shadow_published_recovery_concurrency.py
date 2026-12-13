"""R57: PUBLISHED recovery/adoption concurrency, the counterpart of the non-publication path. Deterministic SYNTHETIC witnesses: real threads parked with Events at exact seams over in-memory, thread-UNSAFE doubles (the parked schedule is what constrains them). NOT real provider concurrency, NOT restart
qualification, no lease/schedule/provider bound. Seams: the ORIGINAL worker is parked after its sink effect landed and before `_decide`/local record; the RECOVERING caller is parked right after its sink evidence readback."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.ml.shadow_ledger import ShadowLedger
from .test_r50_shadow_publication import Rig
from .test_r57_shadow_stale_provisional_recovery import second_publisher
from .test_r57_shadow_concurrent_boundary import run, T

EID = "E-k-t4"; PAY = {"p": "t4"}


def attempt(fn, *a):
    try: return fn(*a)
    except BaseException as e: return e


class Harness:
    """`a` = Rig whose t4 verdict is PUBLISH. Original worker thread 'w1' parks in gate.decide (sink effect already landed). Recovering caller thread 'rec' optionally parks right after a non-None sink readback."""
    def __init__(self, fresh=False, same_publisher=False, fail_after=False):
        self.a = a = Rig(verdicts={"t4": ("PUBLISH", PAY)}); a.p.declare_schedule()
        if fail_after: a.sink.fail_after = {EID}                                                                           # the sink write LANDS, the acknowledgement is lost (exception)
        self.at_decide = threading.Event(); self.w1_go = threading.Event(); self.r_read = threading.Event(); self.r_go = threading.Event(); self.park_recovery = False
        real_decide = a.gate.decide
        def decide(gid, tok, out):
            if threading.current_thread().name == "w1": self.at_decide.set(); self.w1_go.wait(T)
            return real_decide(gid, tok, out)
        a.gate.decide = decide
        real_rb = a.sink.readback
        def rb(eid):
            got = real_rb(eid)
            if self.park_recovery and threading.current_thread().name == "rec" and got is not None: self.r_read.set(); self.r_go.wait(T)
            return got
        a.sink.readback = rb
        self.ledger = ShadowLedger() if fresh else a.l
        if same_publisher: self.rp, self.calls = a.p, a.calls
        else:
            self.rp, self.calls = second_publisher(a, {"t4": ("PUBLISH", {"p": "MUST-NOT-RUN"})}, ledger=self.ledger)[0], None
        if fresh and not same_publisher: self.rp.declare_schedule()
        self.box = {}
    def start_original(self):
        self.w1 = threading.Thread(target=lambda: self.box.__setitem__("w1", attempt(self.a.p.trigger, "k", "t4")), name="w1", daemon=True); self.w1.start(); assert self.at_decide.wait(T)
    def start_recovery(self):
        self.rec = threading.Thread(target=lambda: self.box.__setitem__("rec", attempt(self.rp.trigger, "k", "t4")), name="rec", daemon=True); self.rec.start()
    def finish_original(self): self.w1_go.set(); self.w1.join(T)


class PublishedRecovery(unittest.TestCase):
    def check_agreed(self, h, fresh):
        a = h.a
        self.assertEqual((h.box["w1"], h.box["rec"]), ("PUBLISHED", "PUBLISHED"))
        self.assertEqual((a.sink.commits, a.term.commits), ([EID], []))                                                    # exactly-once durable effect, no terminal-store write
        self.assertEqual(a.calls, ["t4"])                                                                                  # the ORIGINAL's single model call; the recovering caller made none (its verdict would be a different payload)
        self.assertEqual(a.sink.store[EID], PAY); self.assertEqual(a.gate.read(_gid()).get("decision"), "PUBLISHED")
        for led in {id(a.l): a.l, id(h.ledger): h.ledger}.values():
            self.assertEqual(led._expected[("k", "t4")], (EID, "PUBLISHED", "")); self.assertEqual((led.counters("k")["PUBLISHED"], led.coverage("k")), (1, (1, 4)))
        for p in {id(a.p): a.p, id(h.rp): h.rp}.values(): self.assertEqual(p.trigger("k", "t4"), "PUBLISHED")                 # later retries agree and add nothing
        self.assertEqual((a.sink.commits, a.calls), ([EID], ["t4"]))

    def scenarios(self):
        for fresh in (False, True):
            for same_pub in (False, True):
                if fresh and same_pub: continue
                for lost_ack in (False, True): yield dict(fresh=fresh, same_publisher=same_pub, fail_after=lost_ack)

    def test_recovery_completes_while_the_original_is_parked_between_its_landed_effect_and_its_decision(self):
        for kw in self.scenarios():
            with self.subTest(**kw):
                h = Harness(**kw); h.start_original(); h.start_recovery(); h.rec.join(T)                                    # recovery runs to completion; the original has NOT decided or recorded
                self.assertEqual(h.box.get("rec"), "PUBLISHED"); self.assertEqual(h.a.gate.read(_gid()).get("decision"), "PUBLISHED")      # the RECOVERY made the shared decision (adoption), the original is still parked before its own
                h.finish_original(); self.check_agreed(h, kw["fresh"])

    def test_recovery_parked_after_its_evidence_readback_agrees_after_the_original_finishes(self):
        for kw in self.scenarios():
            with self.subTest(**kw):
                h = Harness(**kw); h.park_recovery = True; h.start_original(); h.start_recovery(); self.assertTrue(h.r_read.wait(T))
                h.finish_original(); h.r_go.set(); h.rec.join(T); self.check_agreed(h, kw["fresh"])

    def test_unknown_outcome_recovery_is_held_with_no_effect_and_the_original_still_completes(self):
        h = Harness(); h.start_original(); h.a.sink.unreadable = True; h.start_recovery(); h.rec.join(T); h.a.sink.unreadable = False
        self.assertIsInstance(h.box["rec"], Refusal); self.assertEqual(h.box["rec"].code, "SHADOW_PUBLICATION_OUTCOME_UNKNOWN")
        self.assertEqual((h.a.l.slot_state("k", "t4"), h.a.sink.commits), (("PENDING", None), [EID]))                     # nothing recorded by the held recovery
        h.finish_original(); self.assertEqual(h.box["w1"], "PUBLISHED"); self.assertEqual(h.rp.trigger("k", "t4"), "PUBLISHED"); self.assertEqual(h.a.sink.commits, [EID])

    def conflict(self, code, tamper, **kw):
        h = Harness(**kw); h.start_original(); tamper(h); h.start_recovery(); h.rec.join(T)
        self.assertIsInstance(h.box["rec"], Refusal); self.assertEqual(h.box["rec"].code, code)
        self.assertEqual((h.a.sink.commits, h.a.term.commits, h.calls if h.calls is not None else h.a.calls), ([EID], [], ["t4"]))   # the refused recovery added no effect and no model call
        h.finish_original(); return h

    def test_actual_conflicts_are_refused_and_never_adopted(self):
        h = self.conflict("SHADOW_SINK_DIFFERENT_PAYLOAD", lambda h: h.a.sink.store.__setitem__(EID, {"p": "EVIL"}), same_publisher=True)                    # evidence differs from this publisher's own pending payload hash
        self.assertEqual(h.a.sink.store[EID], {"p": "EVIL"})
        self.conflict("SHADOW_TERMINAL_CONFLICT", lambda h: h.a.term.store.__setitem__(EID, ("MODEL_ABSTAINED", "x")))                                           # a DIFFERENT disposition for the same event is durable: two terminals
        def bind_elsewhere(h): h.a.gate.record_slot = lambda e: "k#other"
        self.conflict("SHADOW_EVENT_ID_CONFLICT", bind_elsewhere)                                                                                                 # the shared authority binds the event id to another slot
        def local_other_slot(h): h.a.l.expect("k", "t3"); h.a.l.record("k", "t3", EID, "PUBLISHED", "")
        self.conflict("SHADOW_EVENT_ID_CONFLICT", local_other_slot)                                                                                               # the local ledger already bound the id to another slot

    def test_a_genuine_fence_arriving_after_the_effect_landed_never_rewrites_the_published_evidence(self):
        for kw in ({}, {"fresh": True}):
            with self.subTest(**kw):
                h = Harness(**kw); h.start_original(); h.a.fenced.add("t4"); h.start_recovery(); h.rec.join(T); h.finish_original()
                self.assertEqual((h.box["rec"], h.box["w1"]), ("PUBLISHED", "PUBLISHED")); self.assertEqual((h.a.sink.commits, h.a.term.commits), ([EID], []))        # historical evidence is resolved before the current fence is consulted (R52)


def _gid():
    from stage_a.ml.shadow_publication import _gid as g; return g("k", "t4")


class UnboundEvidence(unittest.TestCase):
    def test_landed_evidence_with_no_original_key_binding_is_held_never_adopted(self):
        a = Rig(verdicts={"t4": ("PUBLISH", PAY)}); a.p.declare_schedule(); a.sink.store[EID] = PAY                         # evidence exists, but no claim/record was ever bound for this slot (foreign / legacy)
        with self.assertRaises(Refusal) as e: a.p.trigger("k", "t4")
        self.assertEqual(e.exception.code, "SHADOW_EVENT_EVIDENCE_NOT_BOUND_HELD")
        self.assertEqual((a.l.slot_state("k", "t4"), a.sink.commits, a.term.commits, a.calls), (("PENDING", None), [], [], []))


class UnexpectedSlot(unittest.TestCase):
    def test_a_trigger_that_was_never_expected_is_refused_before_any_gate_model_sink_or_store_effect(self):
        from stage_a.ml.shadow_publication import _gid as g
        a = Rig(verdicts={"t9": ("PUBLISH", PAY)}); a.p.declare_schedule()
        with self.assertRaises(Refusal) as e: a.p.trigger("k", "t9")
        self.assertEqual(e.exception.code, "SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")
        self.assertEqual((a.gate.read(g("k", "t9")), a.calls, a.sink.commits, a.term.commits, a.l.slot_state("k", "t9")), (None, [], [], [], ("ABSENT", None)))


class SlotStateAccessor(unittest.TestCase):
    def test_distinguishes_absent_pending_terminal_and_is_detached(self):
        l = ShadowLedger(); self.assertEqual(l.slot_state("k", "t"), ("ABSENT", None)); l.expect("k", "t"); self.assertEqual(l.slot_state("k", "t"), ("PENDING", None))
        l.record("k", "t", "E", "MODEL_ABSTAINED", "low"); s = l.slot_state("k", "t"); self.assertEqual(s, ("TERMINAL", ("E", "MODEL_ABSTAINED", "low")))
        self.assertIs(type(s[1]), tuple)
        with self.assertRaises(TypeError): s[1][2:3] = ("x",)                                                                   # immutable
        l._expected[("k", "t")] = ("E", "MODEL_ABSTAINED", "changed"); self.assertEqual(s[1][2], "low")                         # a snapshot is detached from later state

    def test_the_accessor_takes_the_ledger_lock_and_the_publisher_touches_no_ledger_map(self):
        import inspect, stage_a.ml.shadow_publication as sp
        src = inspect.getsource(sp); self.assertNotIn("._l._", src); self.assertNotIn("_l._expected", src)
        l = ShadowLedger(); got = []; l._lk.acquire()
        th = threading.Thread(target=lambda: got.append(l.slot_state("k", "t"))); th.start(); th.join(0.3); self.assertEqual(got, [])                  # blocked while another thread is inside a ledger critical section
        l._lk.release(); th.join(T); self.assertEqual(got, [("ABSENT", None)])
