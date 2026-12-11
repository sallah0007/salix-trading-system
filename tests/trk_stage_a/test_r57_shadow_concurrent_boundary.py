"""R57 (Manager review of a179da0a): REAL threaded, deterministic SYNTHETIC witnesses over in-memory doubles; NOT a durable provider, NOT a qualified caller, no lease/schedule bound. Threads are parked with Events at exact seams, so the interleavings are fixed, not timing luck.
(1) the old attempt's cleanup passed the attempt guard and is parked BEFORE it removes the marker; a new worker takes the released slot and reaches its terminal-store effect; the resumed old cleanup must not delete the new marker / token / id-index entry.
(2) a recovering caller read the durable MODEL_ABSTAINED record WITH a nonempty detail and is parked; the original worker finishes its local record; the resumed recovery must agree with the complete evidenced row, and still refuse a genuinely different detail / disposition / key."""
import threading, unittest
from stage_a.errors import Refusal
from stage_a.ml.shadow_ledger import ShadowLedger
from .test_r50_shadow_publication import Rig
from .test_r57_shadow_stale_provisional_recovery import flaky_fence, second_publisher

T = 10


def run(fn, box, key="r"):
    def body():
        try: box[key] = fn()
        except BaseException as e: box[key] = e
    th = threading.Thread(target=body, daemon=True); th.start(); return th


class PausingLedger(ShadowLedger):
    """Parks the FIRST `_drop_provisional` reached through `discard_provisional` (i.e. after the attempt guard passed) and logs every attempt token that wrote a marker."""
    def __init__(self):
        super().__init__(); self.reached = threading.Event(); self.resume = threading.Event(); self.armed = True; self.writers = []
    def provisional_abstain(self, logical_key, trigger_id, prediction_event_id, attempt=None):
        r = super().provisional_abstain(logical_key, trigger_id, prediction_event_id, attempt); self.writers.append(attempt); return r
    def _drop_provisional(self, slot):
        if self.armed and threading.current_thread().name == "old": self.armed = False; self.reached.set(); self.resume.wait(T)
        super()._drop_provisional(slot)


class MarkerRemovalIsIndivisible(unittest.TestCase):
    def rig(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); a.p.declare_schedule(); flaky_fence(a, 2)
        led = PausingLedger(); led.__dict__.update({k: v for k, v in a.l.__dict__.items() if k not in ("reached", "resume", "armed", "writers")}); a.l = led; a.p._l = led
        return a

    def test_a_new_worker_reaching_its_terminal_effect_keeps_its_marker_token_and_id_index_when_the_old_cleanup_resumes(self):
        a = self.rig(); box = {}; at_term = threading.Event(); go = threading.Event(); seen = {}
        old = threading.Thread(target=lambda: box.setdefault("old", self.try_(a.p.trigger, "k", "t4")), name="old", daemon=True); old.start()
        self.assertTrue(a.l.reached.wait(T))                                                                              # old cleanup: release took effect, attempt guard PASSED, parked before the removal
        p, calls = second_publisher(a, {"t4": ("ABSTAIN", "again")})
        def hang(eid, out, detail): seen["marker"] = a.l._provisional.get(("k", "t4")); at_term.set(); go.wait(T); raise RuntimeError("terminal store down")
        a.term.commit = hang; a.term.readback = lambda e: None
        new = run(lambda: p.trigger("k", "t4"), box, "new")
        at_term.wait(0.5)                                                                                                 # old code: the new worker gets here immediately; fixed code: its marker write waits for the old critical section
        a.l.resume.set(); old.join(T); self.assertTrue(at_term.wait(T))                                                   # the old cleanup finishes; the new worker then reaches its terminal-store effect
        slot = ("k", "t4"); self.assertEqual(len(a.l.writers), 2); self.assertNotEqual(a.l.writers[0], a.l.writers[1])
        self.assertEqual(a.l._provisional.get(slot), "E-k-t4")                                                            # old code: the resumed old cleanup deleted the new marker
        self.assertEqual(a.l._prov_attempt.get(slot), a.l.writers[1])                                                     # ... and its token
        self.assertEqual(a.l._ids.get("E-k-t4"), ("k", "t4", "PROVISIONAL"))                                              # ... and the id-index entry stays consistent with the marker
        self.assertEqual(seen["marker"], "E-k-t4")
        self.assertTrue(a.l._lk.acquire(timeout=2)); a.l._lk.release()                                                    # no local lock is held across the parked terminal-store call
        self.assertEqual(a.l.coverage("k"), (0, 4)); self.assertEqual(a.term.store, {})                                   # neither fixture effect landed
        go.set(); new.join(T); self.assertIsInstance(box["new"], RuntimeError); self.assertIsInstance(box["old"], RuntimeError)
        self.assertEqual((a.sink.commits, calls), ([], ["t4"]))

    @staticmethod
    def try_(fn, *a):
        try: return fn(*a)
        except BaseException as e: return e

    def test_fresh_ledger_control_is_unaffected_by_the_old_cleanup_and_agrees(self):
        a = self.rig(); box = {}; at_term = threading.Event(); go = threading.Event()
        old = threading.Thread(target=lambda: box.setdefault("old", self.try_(a.p.trigger, "k", "t4")), name="old", daemon=True); old.start()
        self.assertTrue(a.l.reached.wait(T))
        fresh = ShadowLedger(); p, calls = second_publisher(a, {"t4": ("ABSTAIN", "again")}, ledger=fresh); p.declare_schedule()
        def hang(eid, out, detail): at_term.set(); go.wait(T); raise RuntimeError("terminal store down")
        a.term.commit = hang; a.term.readback = lambda e: None
        new = run(lambda: p.trigger("k", "t4"), box, "new"); self.assertTrue(at_term.wait(T))                             # the fresh ledger has its own local state: not blocked by, and not damaged by, the old ledger's cleanup
        a.l.resume.set(); old.join(T)
        self.assertEqual((fresh._provisional.get(("k", "t4")), fresh._ids.get("E-k-t4")), ("E-k-t4", ("k", "t4", "PROVISIONAL")))
        self.assertNotIn(("k", "t4"), a.l._provisional); go.set(); new.join(T)

    def test_a_marker_write_waits_for_a_parked_old_removal_and_is_not_then_deleted_by_it(self):
        l = PausingLedger(); l.expect("k", "t"); l.provisional_abstain("k", "t", "E", "A1"); box = {}
        old = threading.Thread(target=lambda: box.__setitem__("old", self.try_(l.discard_provisional, "k", "t", "E", "A1")), name="old", daemon=True); old.start(); self.assertTrue(l.reached.wait(T))   # old: guard passed, parked before removal
        new = threading.Thread(target=lambda: box.__setitem__("new", self.try_(l.provisional_abstain, "k", "t", "E", "A2"))); new.start(); new.join(0.3)
        l.resume.set(); old.join(T); new.join(T)
        self.assertEqual((box["old"], box["new"]), (True, "PROVISIONAL"))
        self.assertEqual((l._provisional.get(("k", "t")), l._prov_attempt.get(("k", "t")), l._ids.get("E")), ("E", "A2", ("k", "t", "PROVISIONAL")))      # unlocked: the old removal deleted A2's marker, token and index entry

    def test_ledger_level_compare_and_removal_is_atomic_under_many_threads(self):
        l = ShadowLedger(); l.expect("k", "t"); bad = []; errs = []
        def churn(i):
          try:
            for n in range(300):
                tok = "A%d-%d" % (i, n)
                try: l.provisional_abstain("k", "t", "E", tok)
                except Refusal: pass
                l.discard_provisional("k", "t", "E", tok)
                with l._lk:                                                                                               # invariant at every quiescent point: marker, token and id-index agree
                    m, tk, ix = l._provisional.get(("k", "t")), l._prov_attempt.get(("k", "t")), l._ids.get("E")
                    if (m is None) != (tk is None) or (m is None) != (ix is None): bad.append((m, tk, ix))
          except BaseException as e: errs.append(e)
        ths = [threading.Thread(target=churn, args=(i,)) for i in range(4)]; [t.start() for t in ths]; [t.join(T * 3) for t in ths]
        self.assertEqual((bad, errs), ([], []))                                                                          # STRESS (not a deterministic witness): the deterministic witness is the parked-thread test above


class CheckThenWriteIsOneCriticalSection(unittest.TestCase):
    def test_two_terminal_records_for_one_slot_cannot_both_win_even_when_one_is_parked_between_its_check_and_its_write(self):
        reached = threading.Event(); resume = threading.Event()
        class L(ShadowLedger):
            def _check_record(self, *a, **k):
                r = super()._check_record(*a, **k)
                if threading.current_thread().name == "rec1": reached.set(); resume.wait(T)
                return r
        l = L(); l.expect("k", "t"); box = {}
        t1 = threading.Thread(target=lambda: box.__setitem__("1", MarkerRemovalIsIndivisible.try_(l.record, "k", "t", "E1", "MODEL_ABSTAINED", "a")), name="rec1", daemon=True); t1.start(); self.assertTrue(reached.wait(T))
        t2 = threading.Thread(target=lambda: box.__setitem__("2", MarkerRemovalIsIndivisible.try_(l.record, "k", "t", "E2", "MODEL_ABSTAINED", "b")), name="rec2", daemon=True); t2.start()
        t2.join(0.3); resume.set(); t1.join(T); t2.join(T)
        won = [k for k, v in box.items() if v == "RECORDED"]; self.assertEqual(len(won), 1, box)                            # without the critical section both pass the check and the second overwrites the first terminal
        self.assertEqual(l._expected[("k", "t")][0], "E" + won[0]); self.assertEqual(l.counters("k")["MODEL_ABSTAINED"], 1)
        lost = box["2" if won == ["1"] else "1"]; self.assertIsInstance(lost, Refusal); self.assertIn(lost.code, ("SHADOW_EVENT_ID_CONFLICT", "SHADOW_TERMINAL_IMMUTABLE"))


class RecoveryUsesTheCompleteEvidencedRow(unittest.TestCase):
    def park_recovery(self, tamper=None):
        a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); a.p.declare_schedule(); box = {}
        w1_at_decide = threading.Event(); w1_go = threading.Event(); r_read = threading.Event(); r_go = threading.Event()
        real_decide = a.gate.decide
        def decide(gid, tok, out):
            if threading.current_thread().name == "w1": w1_at_decide.set(); w1_go.wait(T)
            return real_decide(gid, tok, out)
        a.gate.decide = decide
        p, calls = second_publisher(a, {"t4": ("PUBLISH", {"p": "SHOULD-NOT-RUN"})}); real_rb = a.term.readback
        def rb(eid):
            got = real_rb(eid)
            if threading.current_thread().name == "rec" and got is not None: r_read.set(); r_go.wait(T)
            return got
        a.term.readback = rb
        w1 = threading.Thread(target=lambda: box.__setitem__("w1", MarkerRemovalIsIndivisible.try_(a.p.trigger, "k", "t4")), name="w1", daemon=True); w1.start()
        self.assertTrue(w1_at_decide.wait(T))                                                                              # original: terminal-store effect LANDED, local record not yet written
        rec = threading.Thread(target=lambda: box.__setitem__("rec", MarkerRemovalIsIndivisible.try_(p.trigger, "k", "t4")), name="rec", daemon=True); rec.start()
        self.assertTrue(r_read.wait(T))                                                                                    # recovery read ("MODEL_ABSTAINED", "low") and is parked
        w1_go.set(); w1.join(T)                                                                                            # original finishes: local record written
        if tamper: tamper(a)
        r_go.set(); rec.join(T)
        return a, box, calls

    def test_post_effect_overlap_recovery_agrees_with_the_original_and_adds_nothing(self):
        a, box, calls = self.park_recovery()
        self.assertEqual(box["w1"], "MODEL_ABSTAINED")
        self.assertEqual(box["rec"], "MODEL_ABSTAINED")                                                                    # old code: Refusal SHADOW_TERMINAL_IMMUTABLE (empty detail vs "low")
        self.assertEqual((a.term.commits, a.sink.commits, calls, a.l.counters("k")["MODEL_ABSTAINED"]), (["E-k-t4"], [], [], 1))
        self.assertEqual(a.l._expected[("k", "t4")], ("E-k-t4", "MODEL_ABSTAINED", "low"))
        self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")                                                       # a later retry agrees too

    def test_a_genuinely_different_detail_or_disposition_or_key_is_still_refused(self):
        for row, code in ((("E-k-t4", "MODEL_ABSTAINED", "other"), "SHADOW_TERMINAL_IMMUTABLE"), (("E-k-t4", "LIFECYCLE_FENCED", "low"), "SHADOW_TERMINAL_IMMUTABLE"), (("E-OTHER", "MODEL_ABSTAINED", "low"), "SHADOW_EVENT_ID_CONFLICT")):
            def tamper(a, row=row): a.l._expected[("k", "t4")] = row
            a, box, calls = self.park_recovery(tamper)
            self.assertIsInstance(box["rec"], Refusal, row); self.assertEqual(box["rec"].code, code, row)

    def test_ledger_row_comparison_uses_the_complete_row(self):
        l = ShadowLedger(); l.expect("k", "t"); l.record("k", "t", "E", "MODEL_ABSTAINED", "low", "A")
        self.assertEqual(l.check_record("k", "t", "E", "MODEL_ABSTAINED", "low", None), "DUPLICATE_NOOP")
        for args, c in ((("E", "MODEL_ABSTAINED", ""), "SHADOW_TERMINAL_IMMUTABLE"), (("E", "MODEL_ABSTAINED", "x"), "SHADOW_TERMINAL_IMMUTABLE"), (("E", "LIFECYCLE_FENCED", "low"), "SHADOW_TERMINAL_IMMUTABLE"), (("E2", "MODEL_ABSTAINED", "low"), "SHADOW_EVENT_ID_CONFLICT")):
            with self.assertRaises(Refusal) as e: l.check_record("k", "t", *args)
            self.assertEqual(e.exception.code, c)

    def test_failed_release_of_the_old_worker_keeps_the_claim_and_marker_and_a_second_caller_cannot_clobber_them(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); a.p.declare_schedule(); flaky_fence(a, 2); a.gate.release = lambda gid, tok: (_ for _ in ()).throw(RuntimeError("gate down"))
        with self.assertRaises(RuntimeError): a.p.trigger("k", "t4")
        before = (dict(a.l._provisional), dict(a.l._prov_attempt), dict(a.l._ids))
        p, calls = second_publisher(a, {"t4": ("ABSTAIN", "again")})
        with self.assertRaises(Refusal) as e: p.trigger("k", "t4")
        self.assertEqual(e.exception.code, "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((dict(a.l._provisional), dict(a.l._prov_attempt), dict(a.l._ids), calls), before + ([],))

    def test_a_recorded_terminal_is_returned_even_when_every_store_readback_is_unreadable(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "low")}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")
        def boom(e): raise RuntimeError("store down")
        a.term.readback = boom; a.sink.readback = boom
        self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")                                                       # a local terminal is final: no store read, no model, no sink (recovery is for a fresh/unrecorded slot)
        self.assertEqual((a.term.commits, a.sink.commits, a.calls), (["E-k-t4"], [], ["t4"]))
