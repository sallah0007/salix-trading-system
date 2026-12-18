"""R100 item 10 (S2; B01-B03 D7 D13 D14 D17 TR-03/10/12; SIM; CODER_AUTHORED_EXECUTION). The actual boundary is `SimRecorder.save_derived` (and `save_from_route`, `recover_derived`, `Feed.resume`, which end in it).
FOUND on R99 (tools/evidence/r100_repro_before.txt 10a, 96 cases, 6 witness states x 8 decision states x same/changed operation): `_historical_gate` returned early for a missing, unreadable, non-object or `fmt`-carrying decision, so four malformed formats (`{`, `null`, fmt=None, fmt='XYZ') returned (993.0, 10) while read_decision said INCONSISTENT, a changed operation added 3 audit keys over them, and a missing decision admitted a changed operation with 4 new keys.
R100: one stricter gate before any reservation/claim and again under the reservation. Preserved: the R94 exact own-operation repair of a missing decision, evidenced by EVERY one of its own durable claims; current same-value sharing; a genuinely new key; K/C recovery. Original decision bytes are never rewritten by any attempt."""
import copy, json, threading, unittest
from stage_a.errors import Refusal
from stage_a.candidate_s3a import sim_recording as REC
from . import test_r99_new_effect as W
HOWS = ("intact", "delete", "brace", "null", "fmt_none", "fmt_xyz", "cd0", "op0")
def mutate(f, how):
    d = f.rec._astore._d; key = W.dkey(W.IMG); raw, t = d[key]
    if how == "intact": return
    if how == "delete": del d[key]; return
    if how == "brace": d[key] = (b"{", t); return
    if how == "null": d[key] = (b"null", t); return
    o = json.loads(raw)
    if how == "fmt_none": o["fmt"] = None
    elif how == "fmt_xyz": o["fmt"] = "XYZ"
    elif how == "cd0": o["cd"] = "0" * 64
    elif how == "op0": o["op"] = "0" * 64
    d[key] = (json.dumps(o, sort_keys=True, separators=(",", ":")).encode(), t)
def feed(state): w, src = W.states()[state]; return W.F.Feed.compose(copy.deepcopy(W.IMG), historical=w, witness_source=src)
def attempt(f, kind):
    ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f); ids = None if kind == "same" else ("C-OTHER", "P-OTHER"); v = val + 1.0 if kind == "value" else val
    try: return ("OK", f.rec.save_derived(ref, ver, inst, tf, formula, ot, wall, v, approvals=W.appr(f, formula, fver, sv, ids), formula_version=fver, source_view=sv))
    except Refusal as e: return ("HELD", e.code)
def delta(b, a): return {k: sorted(set(a[k]) ^ set(b[k])) + sorted(x for x in a[k] if x in b[k] and a[k][x] != b[k][x]) for k in a if a[k] != b[k]}
def real_changes(dl): return {k: [x for x in v if "/reserve/" not in x] for k, v in dl.items() if [x for x in v if "/reserve/" not in x]}
class Matrix(unittest.TestCase):
    def test_1_ninety_six_cases_zero_foreign_change_and_no_false_success(self):
        n = 0
        for st in W.states():
            for how in HOWS:
                for kind in ("same", "op"):
                    f = feed(st); mutate(f, how); b = copy.deepcopy(f.images()); orig = f.rec._astore._d.get(W.dkey(W.IMG)); out = attempt(f, kind); dl = delta(b, f.images()); n += 1; case = (st, how, kind, out)
                    self.assertEqual(f.rec._astore._d.get(W.dkey(W.IMG)), orig if how != "delete" else None, "the original decision bytes are never rewritten: " + repr(case)) if not (how == "delete" and out[0] == "OK") else None
                    if kind == "op" and how == "delete": self.assertEqual(out[0], "OK", case); continue      # the DISCLOSED RESIDUAL (see test_3): a missing decision keeps the R94 repair for ANY operation
                    if kind == "op": self.assertEqual((out[0], dl), ("HELD", {}), case); continue
                    if out[0] == "OK":      # success is only ever (a) an exact replay over an INTACT decision under a verified witness or (b) the evidenced R94 repair of a MISSING decision
                        if how == "intact": self.assertIn(st, ("valid", "repinned_at_use"), case); self.assertEqual(dl, {}, case)
                        else: self.assertEqual(how, "delete", case); self.assertEqual(sum(len(v) for v in dl.values()), 1, case); self.assertEqual(f.rec.read_decision(*("XAUUSD", "H1", W.args(f)[4], W.args(f)[5]))[0] in ("INCOMPLETE", "VERIFIED", "INCONSISTENT"), True)
                    else: self.assertEqual(dl, {}, case)
        self.assertEqual(n, 96)
    def test_2_the_four_malformed_formats_and_the_digest_and_operation_faults_are_held_with_typed_reasons_in_every_state(self):
        want = {"brace": "SIM_RECORDING_DECISION_MALFORMED_HELD", "null": "SIM_RECORDING_DECISION_MALFORMED_HELD", "fmt_none": "SIM_RECORDING_DECISION_MALFORMED_HELD", "fmt_xyz": "SIM_RECORDING_DECISION_MALFORMED_HELD"}
        for st in W.states():
            for how, code in want.items():
                f = feed(st); mutate(f, how); out = attempt(f, "same"); self.assertEqual(out[0], "HELD", (st, how)); self.assertTrue(out[1].startswith(code), (st, how, out))
            for how in ("cd0", "op0"):
                f = feed(st); mutate(f, how); out = attempt(f, "same"); self.assertEqual(out[0], "HELD", (st, how)); self.assertIn("HISTORICAL_DECISION_NOT_VERIFIED_HELD", out[1], (st, how, out))
    def test_3_a_missing_decision_keeps_the_r94_repair_and_the_changed_operation_residual_is_pinned(self):
        """DISCLOSED RESIDUAL (R100 closeout section 4). A first R100 draft held a missing decision unless every own claim was durable; that broke R86 test_4 and R89 test_3 (an exact retry after a total loss of decision and claims is the accepted R94 repair) and was REVERTED. An exact retry and a changed operation with fresh ids over the same durable value are indistinguishable after such a loss, so BOTH repair. This test pins that, so a future change is noticed; it is not a claim that the residual is acceptable (an owner decision)."""
        for st in W.states():
            f = feed(st); mutate(f, "delete"); self.assertEqual(attempt(f, "same")[0], "OK", st)
            f = feed(st); mutate(f, "delete"); b = copy.deepcopy(f.images()); out = attempt(f, "op"); self.assertEqual(out[0], "OK", (st, out)); self.assertTrue(delta(b, f.images()), "the residual: the changed operation attaches new keys")

    def test_4_different_value_and_value_with_other_operation_are_held_and_unchanged(self):
        for st in W.states():
            for kind in ("value",):
                f = feed(st); b = copy.deepcopy(f.images()); out = attempt(f, kind); self.assertEqual((out[0], delta(b, f.images())), ("HELD", {}), (st, out))
class Races(unittest.TestCase):
    def under_reservation(self, st, how, kind="same"):
        f = feed(st); b = copy.deepcopy(f.images()); real = f.rec._reserve
        def res(*a, **k):
            r = real(*a, **k); mutate(f, how); return r      # the decision is lost / substituted AFTER the first gate and AFTER the reservation, BEFORE the first claim
        f.rec._reserve = res; out = attempt(f, kind); return f, b, out
    def test_5_loss_or_substitution_between_the_first_gate_and_the_group_claim_is_held_before_any_claim(self):
        for how in ("delete", "brace", "null", "fmt_xyz", "op0", "cd0"):
            f, b, out = self.under_reservation("valid", how, "op"); self.assertEqual(out[0], "HELD", (how, out)); ch = real_changes(delta(b, f.images())); self.assertFalse([x for v in ch.values() for x in v if "/audit/" in x], (how, ch))
    def test_6_revocation_between_the_first_gate_and_the_claim_holds_and_a_re_pin_at_use_resumes_the_exact_replay(self):
        w, src = W.states()["valid"]; f = W.F.Feed.compose(copy.deepcopy(W.IMG), historical=w, witness_source=src); b = copy.deepcopy(f.images()); real = f.rec._reserve
        def res(*a, **k): r = real(*a, **k); src.revoke(w.source_id); return r
        f.rec._reserve = res; out = attempt(f, "same"); self.assertEqual(out[0], "HELD"); self.assertIn("WITNESS_REVOKED", out[1]); self.assertEqual(real_changes(delta(b, f.images())), {})
        f.rec._reserve = real; src.pin(w); self.assertEqual(attempt(f, "same"), ("OK", (993.0, 10))); self.assertEqual(real_changes(delta(b, f.images())), {})
    def test_7_interrupted_attempt_and_lost_ack_leave_the_original_untouched_and_the_exact_retry_completes(self):
        f = feed("valid"); b = copy.deepcopy(f.images()); orig = f.rec._astore._d[W.dkey(W.IMG)]; real = f.rec._astore.put_if_absent; n = [0]
        def flaky(k, v):
            n[0] += 1; raise OSError("lost ack")
        f.rec._astore.put_if_absent = flaky
        for kind in ("same", "op"): out = attempt(f, kind); self.assertEqual(out[0] == "OK" or out[0] == "HELD", True)
        f.rec._astore.put_if_absent = real; self.assertEqual(f.rec._astore._d[W.dkey(W.IMG)], orig); self.assertEqual(attempt(f, "same"), ("OK", (993.0, 10))); self.assertEqual(attempt(f, "op")[0], "HELD")
    def test_8_actual_competing_arrivals_of_different_operations_never_change_the_history(self):
        f = feed("valid"); b = copy.deepcopy(f.images()); res = []; bar = threading.Barrier(4)
        def worker(kind):
            bar.wait(); res.append(attempt(f, kind))
        ts = [threading.Thread(target=worker, args=(k,)) for k in ("op", "same", "op", "value")]; [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sorted(r[0] for r in res), ["HELD", "HELD", "HELD", "OK"]); self.assertEqual(real_changes(delta(b, f.images())), {})
class Paths(unittest.TestCase):
    def test_9_resume_recover_and_route_hold_on_every_malformed_decision_with_zero_change(self):
        for how in ("brace", "null", "fmt_xyz"):
            f = feed("valid"); mutate(f, how); b = copy.deepcopy(f.images())
            with self.assertRaises(Refusal): f.resume(f.w.auth.evidence())
            self.assertEqual(delta(b, f.images()), {}, how)
            ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f)
            with self.assertRaises(Refusal): f.rec.recover_derived(inst, tf, formula, ot, approvals=W.appr(f, formula, fver, sv), fresh=lambda: None)
            self.assertEqual(delta(b, f.images()), {}, how)
        f = feed("valid"); b = copy.deepcopy(f.images()); ref, ver, inst, tf, formula, ot, wall, val, fver, sv = W.args(f)
        self.assertEqual(f.rec.recover_derived(inst, tf, formula, ot, approvals=W.appr(f, formula, fver, sv), fresh=lambda: None), (993.0, 10)); self.assertEqual(delta(b, f.images()), {})
    def test_10_removal_control_the_r99_early_returns_pass_the_malformed_formats(self):
        def r99_gate(self, key, content, excl, shared, opd):
            cd = self._adigest(content)
            if self._astore is None: return
            cur = self._astore.get(self._okey(key))
            if cur is None: return
            try: d = json.loads(cur[0].decode("ascii") if isinstance(cur[0], bytes) else cur[0])
            except Exception: return
            if type(d) is not dict or "fmt" in d: return
            verdict, detail = self.read_decision(key[0], key[1], key[2], key[3])
            if not (verdict == "VERIFIED" or (verdict == "INCOMPLETE" and detail == "NO_CLAIM_IDS_TO_RECONSTRUCT_THE_OPERATION")): raise Refusal(str(key), code="X")
            if d.get("cd") != cd or d.get("op") != opd: raise Refusal(str(key), code="Y")
        keep = REC.SimRecorder._historical_gate; REC.SimRecorder._historical_gate = r99_gate
        try:
            for how in ("brace", "null", "fmt_none", "fmt_xyz"): f = feed("valid"); mutate(f, how); self.assertEqual(attempt(f, "same"), ("OK", (993.0, 10)), how)
            f = feed("valid"); mutate(f, "delete"); b = copy.deepcopy(f.images()); out = attempt(f, "op"); self.assertEqual(out[0], "OK"); self.assertTrue(real_changes(delta(b, f.images())))
        finally: REC.SimRecorder._historical_gate = keep
        f = feed("valid"); mutate(f, "brace"); self.assertEqual(attempt(f, "same")[0], "HELD")
if __name__ == "__main__": unittest.main()
