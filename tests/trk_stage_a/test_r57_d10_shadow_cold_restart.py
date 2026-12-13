"""R57 D10/B23/TR-14 CHARACTERIZATION: FRESH `ShadowLedger`/`ShadowPublisher` OBJECTS over RETAINED TEST STATE. This is NOT a process cold restart and NOT durable-provider or recovery qualification: `cold()` assigns `n.sink = old.sink`, and the imported `Sink` (test_r50_shadow_publication) is an in-memory dict. The ledger is in-memory by design; no reviewed source defines a durable ledger layout, scheduler, PREDICTION_EVENT_ID derivation or fence source, so every slot here is a SYNTHETIC supplied fixture.
A passing test is NOT acceptance. Generic ports now fail closed on missing historical eligibility (ML V1.16 s31.B/s32.A) and persist non-PUBLISHED terminals (s18/s32.C) through SUPPLIED synthetic doubles; the governed resolver, durable store/layout, scheduler and PREDICTION_EVENT_ID derivation are still NOT supplied. See docs/closeout/TRK-STAGE-A-R57-SOURCE-VERIFICATION.md."""
import unittest
from stage_a.ml.shadow_ledger import ShadowLedger
from stage_a.ml.shadow_publication import ShadowPublisher
from stage_a.errors import Refusal
from stage_a.ml.shadow_publication import ResolvedModel
from .test_r50_shadow_publication import BM, Rig, Sink, SCHED, ELIG_OK, TermStore, GEN

def cold(old, fenced=(), verdicts=None):
    """FRESH ledger + publisher OBJECTS over the SAME in-memory test sink/terminal store (retained test state). NOT a process restart and not durable-provider evidence."""
    n = Rig(fenced=fenced, verdicts=verdicts); n.sink = old.sink; n.term = old.term; n.gate = old.gate
    n.p = ShadowPublisher(n.l, schedule=SCHED, fence=lambda k, t: t in n.fenced, event_id=lambda k, t: "E-%s-%s" % (k, t), model_resolver=BM(GEN, n.model), sink=n.sink, historical_eligibility=ELIG_OK, terminal_store=n.term, event_gate=n.gate, worker_id="W1"); n.p.declare_schedule(); return n

class ColdRestart(unittest.TestCase):
    def test_published_events_are_recovered_from_the_sink_with_no_model_or_second_commit(self):
        a = Rig(); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t1"), "PUBLISHED")
        b = cold(a); self.assertEqual(b.p.trigger("k", "t1"), "PUBLISHED"); self.assertEqual((b.calls, a.sink.commits), ([], ["E-k-t1"])); self.assertEqual(b.l.coverage("k"), (1, 4))
    def test_a_fence_is_re_derived_from_the_supplied_fence_source_with_no_model_or_sink_effect(self):
        a = Rig(fenced={"t2"}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t2"), "LIFECYCLE_FENCED")
        b = cold(a, fenced={"t2"}); self.assertEqual(b.p.trigger("k", "t2"), "LIFECYCLE_FENCED"); self.assertEqual((b.calls, a.sink.commits), ([], []))
    def test_a_stored_fence_terminal_wins_after_restart_and_an_unreadable_fence_source_holds_a_fresh_slot(self):
        a = Rig(fenced={"t2"}); a.p.declare_schedule(); a.p.trigger("k", "t2")
        b = cold(a); b.p._fence = lambda k, t: (_ for _ in ()).throw(RuntimeError("fence source down"))
        self.assertEqual(b.p.trigger("k", "t2"), "LIFECYCLE_FENCED"); self.assertEqual((b.calls, a.sink.commits), ([], []))      # the stored terminal is read first; the fence source is not re-consulted
        with self.assertRaises(RuntimeError): b.p.trigger("k", "t3")                                                           # a slot with no terminal: an unreadable fence is never "not fenced"
        self.assertEqual((b.calls, a.sink.commits), ([], []))
    def test_unknown_commit_across_a_restart_resolves_from_readback_to_one_published_event(self):
        a = Rig(); a.sink.fail_after = {"E-k-t3"}; a.p.declare_schedule(); real = a.sink.commit
        def commit_then_go_dark(eid, payload):
            try: real(eid, payload)
            finally: a.sink.unreadable = True      # the write landed, the outcome is unknown and the sink cannot be read back
        a.sink.commit = commit_then_go_dark
        from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as c: a.p.trigger("k", "t3")
        self.assertEqual(c.exception.code, "SHADOW_PUBLICATION_OUTCOME_UNKNOWN"); self.assertEqual(a.l.coverage("k"), (0, 4))      # neither published nor never-published
        a.sink.unreadable = False; b = cold(a); self.assertEqual(b.p.trigger("k", "t3"), "PUBLISHED"); self.assertEqual((b.calls, a.sink.commits), ([], ["E-k-t3"]))
    def test_a_model_abstention_survives_fresh_objects_when_a_terminal_store_is_supplied_and_the_model_is_not_re_asked(self):
        # ML V1.16 s18/s32.C: ONE immutable terminal per logical event. The earlier characterization (abstention -> publication on fresh objects) was a COUNTEREXAMPLE; the generic publisher now commits the terminal to a SUPPLIED idempotent store first.
        # SYNTHETIC in-memory store over retained test state: not a durable provider, not recovery qualification; the governed durable store/layout is still not supplied.
        a = Rig(verdicts={"t4": ("ABSTAIN", "low confidence")}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")
        b = cold(a, verdicts={"t4": ("PUBLISH", {"p": "t4"})}); self.assertEqual(b.p.trigger("k", "t4"), "MODEL_ABSTAINED"); self.assertEqual((b.calls, a.sink.commits, b.l.coverage("k")), ([], [], (0, 4)))
    def test_without_a_terminal_store_an_abstention_or_fence_is_refused_not_recorded_in_memory_only(self):
        for kw in ({"verdicts": {"t1": ("ABSTAIN", "x")}}, {"fenced": {"t1"}}):
            r = Rig(**kw); r.p._term = None; r.p.declare_schedule()
            with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
            self.assertEqual(c.exception.code, "SHADOW_TERMINAL_STORE_HELD"); self.assertEqual((r.l.coverage("k"), r.l.fenced("k")), ((0, 4), []))
    def test_historical_eligibility_must_be_proven_before_the_model_is_called_and_a_miss_records_no_terminal(self):
        class S(str): pass
        bad = {"absent": None, "fresh only": ("PASS", "FAIL", GEN), "slice only": ("FAIL", "PASS", GEN), "short": ("PASS",), "two-tuple (no generation)": ("PASS", "PASS"), "bare str": "PASS", "list": ["PASS", "PASS", GEN], "subclass": (S("PASS"), "PASS", GEN), "unknown": ("PASS", "UNKNOWN", GEN), "stale": ("STALE", "PASS", GEN), "incomplete": ("PASS", "INCOMPLETE", GEN), "revoked": ("REVOKED", "REVOKED", GEN), "empty generation": ("PASS", "PASS", ""), "non-str generation": ("PASS", "PASS", 7), "subclass generation": ("PASS", "PASS", S(GEN))}
        for n, v in bad.items():
            r = Rig(); r.p.declare_schedule(); r.p._hist = (lambda k, t, e, v=v: v)
            with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
            self.assertEqual(c.exception.code, "SHADOW_HISTORICAL_ELIGIBILITY_NOT_AUTHORITATIVE_HELD", n); self.assertEqual((r.calls, r.sink.commits, r.term.commits, r.l.coverage("k")), ([], [], [], (0, 4)), n)
        r = Rig(); r.p.declare_schedule(); r.p._hist = lambda k, t, e: (_ for _ in ()).throw(RuntimeError("ledger down"))
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_HISTORICAL_ELIGIBILITY_NOT_AUTHORITATIVE_HELD"); self.assertEqual(r.calls, [])
        r = Rig(); r.p.declare_schedule(); r.p._hist = None
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_HISTORICAL_ELIGIBILITY_HELD"); self.assertEqual(r.calls, [])
    def test_a_stored_terminal_and_a_published_event_for_the_same_id_is_a_two_terminal_conflict(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "x")}); a.p.declare_schedule(); a.p.trigger("k", "t4"); a.sink.store["E-k-t4"] = {"p": "t4"}; b = cold(a)
        with self.assertRaises(Refusal) as c: b.p.trigger("k", "t4")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_CONFLICT"); self.assertEqual(b.l.coverage("k"), (0, 4))
    def test_an_unreadable_or_malformed_terminal_store_is_unknown_not_no_terminal(self):
        a = Rig(); a.p.declare_schedule(); a.term.readback = lambda e: (_ for _ in ()).throw(RuntimeError("down"))
        with self.assertRaises(Refusal) as c: a.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_OUTCOME_UNKNOWN"); self.assertEqual((a.calls, a.sink.commits), ([], []))
        a.term.readback = lambda e: ("PUBLISHED", "x")
        with self.assertRaises(Refusal) as c: a.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_STORE_MALFORMED")
    def test_a_slot_not_in_the_supplied_schedule_stays_held_after_restart(self):
        a = Rig(); a.p.declare_schedule(); b = Rig(sched=[]); b.sink = a.sink
        from stage_a.errors import Refusal
        with self.assertRaises(Refusal) as c: b.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TRIGGER_NOT_EXPECTED_HELD_UNBOUND")
if __name__ == "__main__": unittest.main()

class PortWitnesses(unittest.TestCase):
    def _no_store_fresh(self, a):
        n = cold(a, verdicts={"t4": ("PUBLISH", {"p": "t4"})}); n.p._term = None; return n
    def test_W1_an_absent_terminal_store_is_unknown_not_proof_of_no_earlier_terminal(self):
        a = Rig(verdicts={"t4": ("ABSTAIN", "x")}); a.p.declare_schedule(); self.assertEqual(a.p.trigger("k", "t4"), "MODEL_ABSTAINED")
        b = self._no_store_fresh(a)
        with self.assertRaises(Refusal) as c: b.p.trigger("k", "t4")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_STORE_HELD"); self.assertEqual((b.calls, a.sink.commits, a.sink.store, b.l.coverage("k")), ([], [], {}, (0, 4)))
        for kw in ({}, {"fenced": {"t1"}}):                                             # fresh attempt and fenced path with no store: held, no model, no sink write
            r = Rig(**kw); r.p._term = None; r.p.declare_schedule()
            with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
            self.assertEqual(c.exception.code, "SHADOW_TERMINAL_STORE_HELD"); self.assertEqual((r.calls, r.sink.commits), ([], []))
        pub = Rig(); pub.p.declare_schedule(); pub.p.trigger("k", "t1"); f = cold(pub); f.p._term = None      # recovery path: a PUBLISHED event cannot be confirmed single-terminal without a store
        with self.assertRaises(Refusal) as c: f.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_STORE_HELD")
    def test_W2_refused_terminal_paths_leave_the_terminal_store_unchanged_and_a_valid_control_commits(self):
        def snap(r): return (dict(r.term.store), list(r.term.commits))
        # sealed key, initial fenced branch
        r = Rig(fenced={"t1"}); r.p.declare_schedule(); r.l.seal("k"); before = snap(r)
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_RETROACTIVE_BACKFILL_PROHIBITED"); self.assertEqual(snap(r), before); self.assertEqual(r.sink.commits, [])
        # sealed key, abstain branch and fence-after-compute branch
        for kw, fence_late in (({"verdicts": {"t1": ("ABSTAIN", "x")}}, False), ({}, True)):
            r = Rig(**kw); r.p.declare_schedule(); r.l.seal("k"); before = snap(r)
            if fence_late: r.p._mres = BM(GEN, lambda slot, r=r: (r.fenced.add("t1"), ("PUBLISH", {"p": 1}))[1])
            with self.assertRaises(Refusal): r.p.trigger("k", "t1")
            self.assertEqual(snap(r), before); self.assertEqual(r.sink.commits, [])
        # event-id conflict: id already bound to another slot
        r = Rig(fenced={"t2"}); r.p.declare_schedule(); r.p._eid = lambda k, t: "E-same"; r.l.record("k", "t1", "E-same", "MODEL_ABSTAINED"); before = snap(r)
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t2")
        self.assertEqual(c.exception.code, "SHADOW_EVENT_ID_CONFLICT"); self.assertEqual(snap(r), before)
        # valid positive control: store gets exactly one commit
        r = Rig(fenced={"t1"}); r.p.declare_schedule(); self.assertEqual(r.p.trigger("k", "t1"), "LIFECYCLE_FENCED"); self.assertEqual(snap(r), ({"E-k-t1": ("LIFECYCLE_FENCED", "")}, ["E-k-t1"]))
    def test_W3_terminal_commit_failure_readback_cases(self):
        def flaky(r, mode):
            real = r.term.commit
            def commit(eid, out, d):
                if mode == "land": real(eid, out, d)
                raise RuntimeError("commit failed")
            r.term.commit = commit
        r = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r.p.declare_schedule(); flaky(r, "land"); self.assertEqual(r.p.trigger("k", "t1"), "MODEL_ABSTAINED")      # landed: readback equal proceeds
        r = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r.p.declare_schedule(); flaky(r, "no")
        with self.assertRaises(RuntimeError): r.p.trigger("k", "t1")                                                                               # confirmed absent: original failure; slot not terminal
        self.assertEqual(r.l.coverage("k"), (0, 4)); r.term.commit = TermStore.commit.__get__(r.term)
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")                                                                           # absent readback after a commit exception is NOT final non-commit: HELD
        self.assertEqual((c.exception.code, r.term.store), ("SHADOW_EVENT_OWNED_ELSEWHERE", {}))
        # (initial-unreadable, retained) the FIRST recovery read fails: the refusal happens before commit is ever reached
        r = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r.p.declare_schedule(); flaky(r, "no"); r.term.readback = lambda e: (_ for _ in ()).throw(RuntimeError("down"))
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_OUTCOME_UNKNOWN"); self.assertEqual(r.term.commits, [])
        # (post-commit branch) first read = None (no terminal), commit IS reached and raises, the next readback fails
        r = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r.p.declare_schedule(); reads = []; attempts = []
        def commit(eid, out, d): attempts.append((eid, out, d)); raise RuntimeError("commit failed")
        def readback(eid):
            reads.append(eid)
            if len(reads) == 1: return None
            raise RuntimeError("store unreadable")
        r.term.commit, r.term.readback = commit, readback
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_OUTCOME_UNKNOWN")
        self.assertEqual((attempts, len(reads), r.l.coverage("k"), r.sink.commits, r.sink.store, r.term.store), ([("E-k-t1", "MODEL_ABSTAINED", "x")], 2, (0, 4), [], {}, {}))   # commit reached, no terminal recorded, no publication
        # restored visibility: the commit had in fact landed -> recovery adopts it, no second model-driven decision
        r.term.store["E-k-t1"] = ("MODEL_ABSTAINED", "x"); r.term.commit = lambda e, o, d: None; r.term.readback = lambda e: r.term.store.get(e); r.calls.clear()
        r.p._mres = BM(GEN, lambda slot: r.calls.append(slot[1]) or ("PUBLISH", {"p": 1}))
        self.assertEqual(r.p.trigger("k", "t1"), "MODEL_ABSTAINED"); self.assertEqual((r.calls, r.sink.commits), ([], []))
        # restored visibility, commit had NOT landed: retry decides normally and commits once
        r = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r.p.declare_schedule(); reads = []; attempts = []
        r.term.commit, r.term.readback = commit, readback
        with self.assertRaises(Refusal): r.p.trigger("k", "t1")
        r.term.commit = TermStore.commit.__get__(r.term); r.term.readback = TermStore.readback.__get__(r.term)
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")                                                               # unknown attempt stays HELD: absence of evidence is not abandonment, and no takeover rule exists
        self.assertEqual(c.exception.code, "SHADOW_EVENT_OWNED_ELSEWHERE"); self.assertEqual((r.term.store, r.term.commits, r.sink.commits), ({}, [], []))
    def test_W3b_a_different_stored_terminal_after_a_failed_commit_is_a_conflict_not_a_proceed(self):
        r = Rig(verdicts={"t1": ("ABSTAIN", "x")}); r.p.declare_schedule(); reads = []
        def commit(eid, out, d): raise RuntimeError("commit failed")
        def readback(eid):
            reads.append(eid)
            return None if len(reads) == 1 else ("LIFECYCLE_FENCED", "")      # a DIFFERENT terminal became visible after the failed commit
        r.term.commit, r.term.readback = commit, readback
        with self.assertRaises(Refusal) as c: r.p.trigger("k", "t1")
        self.assertEqual(c.exception.code, "SHADOW_TERMINAL_CONFLICT"); self.assertEqual((len(reads), r.l.coverage("k"), r.sink.commits), (2, (0, 4), []))
