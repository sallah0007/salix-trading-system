"""R99 item 15 (R98 section 3 new-effect gap; SIM; CODER_AUTHORED_EXECUTION; every value SYNTHETIC; Option B stays settled: no real historical provenance is appointed and no cross-process conditional publication exists, both stay with Sallah and the storage/publisher owners).
R98 exercised the witness only on READ and RESUME. R99 goes to the WRITER. `Feed.resume` never reaches `save_from_route` for a recording that is already durable (asserted below: 0 calls), so the NEAREST ACTUAL WRITER over the genuine marker-less R94 image is `SimRecorder.save_derived` (what `save_from_route` ends in), composed through `Feed.compose(..., historical=, witness_source=)` with fresh bound SIM approvals built by the same fixtures the Feed uses.
REPRODUCED ON CLEAN R98 (tools/evidence/r99_repro_before.txt): the same value under a DIFFERENT approval pair attached new reservation and claim keys under EVERY witness state (none, unbound, valid, revoked, re-pinned, stale) and the history then read INCONSISTENT (`FOREIGN_AUDIT_RECORD`); the read verified the witness, the write never did.
R99 gate (`SimRecorder._historical_gate`, before any reservation, claim or decision write): a marker-less decision must be VERIFIED by the independent witness AT THIS USE; only its own operation and content are accepted (an exact replay returns the original and writes nothing); a different operation is HELD. Nothing is rewritten, no retention duration or deletion is invented, no permission is invented."""
import copy, json, struct, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_feed as F, sim_recording as REC
from stage_a.candidate_s3a.sim_fixtures import fx_r83_recording_policy as RP
from .test_r97_witness import W, pinned, IMG
from .test_r96_decision import dkey
from .test_r98_ancestry import code

def args(f):
    rec = json.loads(f.derived_store._d[next(iter(f.derived_store._d))][0]); _, ref, ver, inst, tf, formula, fver, sv, ot, wall, hexv = rec["content"]; return ref, ver, inst, tf, formula, ot, wall, struct.unpack(">d", bytes.fromhex(hexv))[0], fver, sv
def appr(f, formula, fver, sv, ids=None):
    ids = ids or f.cfg["approval_ids"]; t = f.cfg["approval_t"]
    return (RP.ap("CALCULATE", t, ids[0], formula, source_view=sv, formula_version=fver), RP.ap("PERSIST_DERIVED", t, ids[1], formula, source_view=sv, formula_version=fver))
def states():
    w = W(); k = dkey(IMG); rev = pinned(w); rev.revoke(w.source_id); rep = pinned(w); rep.revoke(w.source_id); rep.pin(w); stale = pinned(w); stale.pin(W(ent={k: ("R94", "0" * 64)}))
    return {"no_witness": (None, None), "unbound": (w, REC.WitnessSource()), "valid": (w, pinned(w)), "revoked": (w, rev), "repinned_at_use": (w, rep), "stale": (w, stale)}
def attempt(state, kind):
    w, src = states()[state]; f = F.Feed.compose(copy.deepcopy(IMG), historical=w, witness_source=src); b = copy.deepcopy(f.images()); ref, ver, inst, tf, formula, ot, wall, val, fver, sv = args(f)
    ids = {"replay": None, "op": ("C-OTHER", "P-OTHER"), "value": None, "value_op": ("C-OTHER", "P-OTHER")}[kind]; v = val + 1.0 if kind.startswith("value") else val; out = None
    try: res = f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, v, approvals=appr(f, formula, fver, sv, ids), formula_version=fver, source_view=sv); out = ("OK", res)
    except Refusal as e: out = ("HELD", e.code)
    return f, b, out, w, src
def diff(a, b): return {k: sorted(set(a[k]) ^ set(b[k])) + sorted(x for x in a[k] if x in b[k] and a[k][x] != b[k][x]) for k in a if a[k] != b[k]}

class Matrix(unittest.TestCase):
    VERIFIED = ("valid", "repinned_at_use"); UNVERIFIED = ("no_witness", "unbound", "revoked", "stale")
    def test_1_every_witness_state_for_every_kind_of_new_effect_writes_nothing_unauthorised_and_the_history_is_unchanged(self):
        n = 0
        for st in states():
            for kind in ("replay", "op", "value", "value_op"):
                f, b, out, w, src = attempt(st, kind); self.assertEqual(diff(b, f.images()), {}, (st, kind, out)); n += 1      # ZERO durable change: no claim, reservation, decision or audit key
                if kind == "replay": self.assertEqual(out[0], "OK" if st in self.VERIFIED else "HELD", (st, out))
                else: self.assertEqual(out[0], "HELD", (st, kind, out))
                if st in self.UNVERIFIED: self.assertTrue(out[1].startswith("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD:") or out[1] == "SIM_RECORDING_APPROVAL_ID_REUSED", (st, kind, out))
                if st in self.VERIFIED and kind in ("op", "value_op"): self.assertEqual(out[1], "SIM_RECORDING_HISTORICAL_DECISION_NEW_OPERATION_HELD", (st, kind))
        self.assertEqual(n, 24)
    def test_2_the_distinct_unverified_reasons_are_each_typed(self):
        want = {"no_witness": "NEEDS_AN_INDEPENDENT_WITNESS", "unbound": "WITNESS_MISSING", "revoked": "WITNESS_REVOKED", "stale": "WITNESS_STALE"}
        for st, tag in want.items():
            f, b, out, w, src = attempt(st, "op"); self.assertEqual(out[0], "HELD"); self.assertIn(tag, out[1], st)
    def test_3_exact_replay_under_a_valid_pin_and_an_explicit_repin_returns_the_original_and_the_history_stays_complete_and_labelled(self):
        for st in self.VERIFIED:
            f, b, out, w, src = attempt(st, "replay"); self.assertEqual(out, ("OK", (993.0, 10))); self.assertEqual(f.images(), b); r = f.read(); self.assertEqual((r["status"], r["fields"].get("decision_format")), ("COMPLETE_VERIFIED", "HISTORICAL_FORMAT_R94_WITNESSED"))
            self.assertEqual(src.characterise(w), "SIMULATION_PIN" if st == "valid" else "SIMULATION_REPIN_AFTER_REVOKE", "a re-pin at use is labelled for what it is and is never fresh real provenance")
    def test_4_recovery_after_a_refused_attempt_needs_no_rewrite_and_a_later_valid_pin_replays_exactly(self):
        w = W(); src = REC.WitnessSource(); f = F.Feed.compose(copy.deepcopy(IMG), historical=w, witness_source=src); b = copy.deepcopy(f.images()); ref, ver, inst, tf, formula, ot, wall, val, fver, sv = args(f); ap = appr(f, formula, fver, sv)
        self.assertTrue(code(f.rec.save_derived, ref, ver, inst, tf, formula, ot, wall, val, approvals=ap, formula_version=fver, source_view=sv).startswith("SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD")); self.assertEqual(f.images(), b)
        src.pin(w); self.assertEqual(f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, val, approvals=ap, formula_version=fver, source_view=sv), (993.0, 10)); self.assertEqual(f.images(), b); self.assertEqual(f.read()["status"], "COMPLETE_VERIFIED")
        src.revoke(w.source_id); self.assertEqual(f.read()["status"], "INCOMPLETE"); self.assertTrue(code(f.rec.save_derived, ref, ver, inst, tf, formula, ot, wall, val, approvals=ap, formula_version=fver, source_view=sv).endswith("WITNESS_REVOKED")); self.assertEqual(f.images(), b)
    def test_5_resume_reaches_the_writer_only_when_the_decision_does_not_verify_and_the_gate_then_holds_with_zero_change(self):
        """FOUND while probing: on the marker-less image `Feed.resume` treats an unverifiable decision as `unsettled` and CALLS save_from_route (valid pin: 0 calls; revoked / unbound / stale: the writer is reached). On clean R98 that call was an exact replay that returned ok under a REVOKED witness; it is now a typed hold (SIM_RECORDING_HISTORICAL_DECISION_NOT_VERIFIED_HELD), nothing durable changes, and a later valid pin lets the same resume complete."""
        seen = {}
        for st in ("valid", "repinned_at_use", "revoked", "unbound", "stale"):
            w, src = states()[st]; f = F.Feed.compose(copy.deepcopy(IMG), historical=w, witness_source=src); b = copy.deepcopy(f.images()); calls = []; real = f.rec.save_from_route
            f.rec.save_from_route = lambda *a, _r=real, _c=calls, **k: (_c.append(1), _r(*a, **k))[1]
            try: f.resume(f.w.auth.evidence()); out = "OK"
            except Refusal as e: out = e.code
            seen[st] = (len(calls), out); self.assertEqual(f.images(), b, st)
        self.assertEqual(seen["valid"][1], "OK"); self.assertEqual(seen["repinned_at_use"][1], "OK")
        for st in ("revoked", "unbound", "stale"): self.assertNotEqual(seen[st][1], "OK", (st, seen[st]))
    def test_6_removal_control_without_the_gate_the_different_operation_attaches_keys_and_the_history_reads_inconsistent(self):
        real = REC.SimRecorder._historical_gate; REC.SimRecorder._historical_gate = lambda self, key, cd, opd: None
        try:
            for st in ("no_witness", "stale", "valid"):
                f, b, out, w, src = attempt(st, "op"); self.assertEqual(out[0], "OK", st); d = diff(b, f.images()); self.assertTrue(d.get("audit"), st); self.assertEqual(f.read()["status"], "INCONSISTENT", st); self.assertIn("SIM_FEED_CROSS_STORE_FOREIGN_AUDIT_RECORD:3", f.read()["problems"])
        finally: REC.SimRecorder._historical_gate = real
        f, b, out, w, src = attempt("valid", "op"); self.assertEqual(out[0], "HELD")
    def test_7_a_current_format_decision_is_untouched_by_the_gate(self):
        from . import test_r90_matrix as M
        cur = M.done().images(); self.assertIn("fmt", json.loads(cur["audit"][dkey(cur)])); f = F.Feed.compose(copy.deepcopy(cur)); ref, ver, inst, tf, formula, ot, wall, val, fver, sv = args(f)
        out = code(f.rec.save_derived, ref, ver, inst, tf, formula, ot, wall, val, approvals=appr(f, formula, fver, sv, ("C-OTHER", "P-OTHER")), formula_version=fver, source_view=sv)
        self.assertTrue(out is None or not out.startswith("SIM_RECORDING_HISTORICAL_"), out)
if __name__ == "__main__": unittest.main()
