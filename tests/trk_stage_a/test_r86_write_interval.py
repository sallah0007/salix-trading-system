"""R86 item 3 (SIM; CODER_AUTHORED_EXECUTION). Manager baseline (R85, reproduced BEFORE repair on the R85 source, see the R86 document): wrapping the Gateway final store's `_put` so that a key containing '/id/' first revokes the program gave FRESH 993 with five records and complete True, then REPLAY_STALE; wrapping `evaluate` in the recording route revoked between evaluation and save and `save_from_route` wrote 113. `before_commit` is earlier than the durable put.
ONE enforceable SIM serialization order (stated scope: this process, ONE `SimJointAuthority` coordinator and the mutators that use it; independent production authorities are NOT covered): the opt-in conditional effect. The owning final store enters `intent.commit_gate()` immediately around its durable identity put; the gate takes the coordinator every authority mutation takes and re-runs the full live fence inside it. Revocation first -> the fence refuses, nothing durable, identity not held, retry possible. Commit first -> the revocation waits and lands afterwards; the final is retained, is immutable and means 'valid at the commit instant'; later use reports REPLAY_STALE and a new evaluation refuses.
LISTED: a mutation made by the COMMITTING thread inside the critical section (the original wrapper) is the stalled-holder case, not an independent writer, and is re-entrant by construction."""
import threading, time, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_intent as SI
from stage_a.storage import object_store as OS, authority_class as AC
from . import test_r83_strict_route as S, test_r85_recording_race as RR
from .test_r85_route_intent import two, outs, RA, code
from .r83_world import RouteWorld
from . import test_r83_recording_policy as RP
from stage_a.tracker import sim_value_chain as V

def revoke(w, what):
    if what == "program": w.auth.mutate_program(RA, revoked=True)
    elif what == "ceiling": w.auth.mutate_ceiling(S.B79.RC, current=False)
    else: w.auth.serialized(lambda: setattr(w, "rights", lambda key, f, av, asof: V.RightsEvidence("ALLOWED", 0, "rights-syn-2", None, 2)))
def restore(w, what):
    if what == "program": w.auth.mutate_program(RA, revoked=False)
    elif what == "ceiling": w.auth.mutate_ceiling(S.B79.RC, current=True)
    else: w.auth.serialized(lambda: setattr(w, "rights", lambda key, f, av, asof: V.RightsEvidence("ALLOWED", 0, "rights-syn-1", None, 1)))      # the original evidence is restored exactly (the retry is a new operation under the original basis)
WHATS = ("program", "ceiling", "rights")
def finals(w): return len(list(w.o["B"][1].gateway.final_store.outcomes()))

class T(unittest.TestCase):
    def _setup(self, k):
        w, r, rows = two(); d, v, h = rows[1]; return w, r, d, v, h, S.snap(w, 28), w.o["B"][1].gateway.final_store
    def test_1_commit_first_an_independent_revoker_blocks_until_the_put_returns_then_history_is_retained_and_labelled(self):
        for what in WHATS:
            for k in ("FW", "ML"):
                w, r, d, v, h, sn, fs = self._setup(k); orig = fs._put; seen = {}
                def put(key, rec, equal=None, w=w, orig=orig, what=what, seen=seen):
                    if "/id/" in key and "t" not in seen:
                        t = threading.Thread(target=revoke, args=(w, what)); seen["t"] = t; t.start(); time.sleep(0.2)
                        seen["blocked"] = t.is_alive()                                                       # the independent writer is WAITING on the coordinator while the commit is in flight
                    return orig(key, rec, equal)
                fs._put = put; o = r.use(d, v, 1, h, snapshot=sn, kinds=(k,), operation="o"); seen["t"].join(5)
                self.assertTrue(seen["blocked"], (what, k)); self.assertEqual((r.status[k], r.ledger.op_get("o")["legs"][k]["state"], finals(w)), ("FRESH", "DONE", 1), (what, k))
                e = o[k].entry if k == "FW" else o[k].bindings[0].entry; self.assertEqual((e.step_index, e.published_projection_bits), (1, S.struct.pack(">d", v)))
                before = outs(w); self.assertIsNotNone(code(r.evaluate, d), (what, k))                      # the NEXT evaluation sees the revocation
                self.assertEqual(outs(w), before)                                                              # nothing was rewritten
    def test_2_revocation_first_the_gate_refuses_nothing_durable_identity_not_held_and_the_retry_after_restore_is_fresh(self):
        for what in WHATS:
            for k in ("FW", "ML"):
                w, r, d, v, h, sn, fs = self._setup(k); orig = fs.resolve
                def res(rid, ident, evaluate, rc=None, commit_gate=None, w=w, orig=orig, what=what):
                    def ev():
                        out = evaluate(); revoke(w, what); return out                                       # AFTER before_commit, BEFORE the gate: the exact Manager interval, with the revoker landing first
                    return orig(rid, ident, ev, rc, commit_gate=commit_gate)
                fs.resolve = res; c = code(r.use, d, v, 1, h, snapshot=sn, kinds=(k,), operation="o")
                self.assertIsNotNone(c, (what, k)); self.assertEqual((finals(w), r.ledger.op_get("o")["legs"][k]["state"]), (0, "PENDING"), (what, k, c))
                fs.resolve = orig; restore(w, what)
                if what != "rights": self.assertEqual(code(r.use, d, v, 1, h, snapshot=sn, kinds=(k,), operation="o"), "SIM_STRICT_FRESH_EFFECT_HELD:SIM_USE_BASIS_MOVED_HELD", (what, k))      # the old basis token is dead: the joint sequence moved twice
                v, _ = r.evaluate(d); o = r.use(d, v, 1, h, snapshot=sn, kinds=(k,), operation="o2")
                self.assertEqual((r.status[k], finals(w)), ("FRESH", 1), (what, k))                           # not held, no stale-called-fresh: a clean fresh decision under restored authority
    def test_3_the_committing_thread_mutating_inside_the_critical_section_is_rejected_r87(self):
        w, r, d, v, h, sn, fs = self._setup("FW"); orig = fs._put; seen = []
        def put(key, rec, equal=None):
            if "/id/" in key:
                try: w.auth.mutate_program(RA, revoked=True)                                       # same thread inside the irrevocable commit: R87 REJECTS it (R86 accepted it as re-entrant and the commit then read back stale)
                except Exception as e: seen.append(getattr(e, "code", None))
            return orig(key, rec, equal)
        fs._put = put; r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertEqual((r.status["FW"], finals(w), seen), ("FRESH", 1, ["SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD"]))
        fs._put = orig; r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertNotEqual(r.status["FW"], "REPLAY_STALE")      # the rejected mutation did not land
    def test_3b_rights_aba_with_a_reused_version_is_not_detectable_and_is_listed(self):
        w, r, d, v, h, sn, fs = self._setup("FW"); revoke(w, "rights"); w.auth.serialized(lambda: setattr(w, "rights", lambda key, f, av, asof: V.RightsEvidence("ALLOWED", 0, "rights-syn-1", None, 1)))      # 1 -> 2 -> 1: the supplied version is REUSED
        r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertEqual(r.status["FW"], "FRESH")      # LISTED: an unversioned-by-content rights port that reuses a version number cannot be told apart from no change; the monotonic-version requirement is the port's
    def test_4_gate_without_a_coordinator_and_a_plain_store_fail_closed(self):
        i = SI.SimIntent("FW", 1, object(), {k: 1 for k in SI._SEL}, lambda: None)
        self.assertEqual(code(i.commit_gate), "SIM_INTENT_NO_COORDINATOR_HELD")
    def test_5_lost_acknowledgement_and_partial_write_under_the_gate(self):
        w, r, d, v, h, sn, fs = self._setup("FW"); inner = fs._o; real = inner.put_if_absent; n = []
        def lost(key, b):
            ok = real(key, b)
            if "/id/" in key and not n: n.append(1); raise OSError("ack lost")                                # written, acknowledgement lost
            return ok
        inner.put_if_absent = lost; o = r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertEqual((r.status["FW"], finals(w)), ("FRESH", 1)); self.assertEqual(len([k for k in inner._d if "/id/" in k]), 1)
        w, r, d, v, h, sn, fs = self._setup("FW"); inner = fs._o; real = inner.put_if_absent; n = []
        def partial(key, b):
            if "/id/" in key and not n: n.append(1); raise OSError("not written")
            return real(key, b)
        inner.put_if_absent = partial
        with self.assertRaises(OSError): r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o")
        self.assertEqual((finals(w), len([k for k in inner._d if "/id/" in k])), (0, 0))
        r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertEqual((r.status["FW"], finals(w)), ("FRESH", 1))                  # clean pre-commit failure: not held, the retry decides once
    def test_6_two_writers_for_the_same_operation_make_one_durable_final_and_no_repeated_evaluation(self):
        # R92 (INTENTIONAL CHANGE, documented in the R92 closeout): the former assertion `fs.evaluations == single-writer count` mixed two things. Two writers each legitimately make their OWN pending attempt (governed time FIRST) before either decides, so 3 evaluations is a valid interleaving (R91 loaded run: 4 with the shared-clock reset, see test_r92_write_interval). The invariant that mattered is split exactly: SETTLED-phase (OBS) evaluations equal the single-writer count (a settled decision is never evaluated twice) and pending attempts are at most one per writer.
        def counted(fs, w):
            seen = {"p": 0, "s": 0}; orig = fs.resolve
            def res(*a, **k):
                t = w.clock.t; n = fs.evaluations
                try: return orig(*a, **k)
                finally: seen["s" if t >= 62 else "p"] += fs.evaluations - n
            fs.resolve = res; return seen
        w, r, d, v, h, sn, fs = self._setup("FW"); res = []; seen = counted(fs, w)
        def go():
            try: res.append(r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"))
            except Refusal as e: res.append(e.code)
        ts = [threading.Thread(target=go) for _ in range(2)]; [t.start() for t in ts]; [t.join(10) for t in ts]
        w0, r0, d0, v0, h0, sn0, fs0 = self._setup("FW"); seen0 = counted(fs0, w0); r0.use(d0, v0, 1, h0, snapshot=sn0, kinds=("FW",), operation="o")       # the single-writer baseline count
        self.assertEqual(finals(w), 1); self.assertEqual(len(res), 2); self.assertEqual(seen["s"], seen0["s"]); self.assertLessEqual(seen["p"], 2 * seen0["p"])
        n = fs.evaluations; r.use(d, v, 1, h, snapshot=sn, kinds=("FW",), operation="o"); self.assertEqual(fs.evaluations, n)             # a completed final is never evaluated again
    def test_7_recording_evaluate_and_save_are_one_critical_section(self):
        for first in ("revoke_first", "save_first"):
            sw, r, d, w, inner, st, fid, fver, sv, P = RR.route_world(); orig = r.evaluate; seen = {}; ap = P("a")
            def ev(dd, sw=sw, orig=orig, first=first, seen=seen):
                if first == "revoke_first": sw.auth.mutate_program(RA, revoked=True); return orig(dd)                  # before the evaluation: it refuses
                out = orig(dd); t = threading.Thread(target=revoke, args=(sw, "program")); seen["t"] = t; t.start(); time.sleep(0.2); seen["blocked"] = t.is_alive(); return out      # after the evaluation, before the save
            r.evaluate = ev
            if first == "revoke_first":
                self.assertIn("SIM_AUTHORITY_MUTATION_DURING_IRREVOCABLE_COMMIT_HELD", code(w.r.save_from_route, r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=ap) or "")      # R87: the same-thread mutation inside the recording critical section is rejected (R86: applied, then refused by the re-check); self.assertEqual((w.r.derived, len(inner._d)), ({}, 0))
            else:
                self.assertEqual(w.r.save_from_route(r, d, "POLICY-SIM-1", 1, "XAUUSD", "H1", fid, 10, 10, approvals=ap), (113.0, 10)); seen["t"].join(5); self.assertTrue(seen["blocked"])
                r.evaluate = orig; self.assertIn("REVOKED", code(r.evaluate, d) or ""); self.assertEqual(len(inner._d) > 0, True)      # history retained; the next evaluation refuses
if __name__ == "__main__": unittest.main()
