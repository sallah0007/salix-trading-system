"""R117 item 4 (02a/b #routes151; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). FOUND on R116 (reproduced on 8fb50586): `StrictReturn.run` installed its copy guard only when the caller's duty callback did NOT carry a `_strict_return_guard` ATTRIBUTE (`hasattr` trusted the marker), so a callback that set the marker set to a boolean ran unguarded: 30/30 mutations (15 bound fields x 2 value types) changed the ORIGINAL package, the claim `CLAIM:<request_id>` was CONSUMED, and only then did the late hold SIM_STRICT_RETURN_PACKAGE_CHANGED_DURING_RUN_HELD fire. WHY R116 missed it: its tests used the MANAGER world (mgr-1: no REQUEST_ORIGIN, no RESEARCH_FAMILY_REFERENCE), where a held run also returned None, so 'None' passed with no successful claim; the negative control used the marker itself. FIX: the guard is skipped only for guards THIS module created (`_OWN` registry); calls over one pipeline are serialised (`_lock_of`) so a temporary callback swap is never shared between overlapping calls. The world here is the REAL FORWARD_WALK / MACHINE_LEARNING intake record (side_rec), the issued order and the accepted build start."""
import copy, threading, unittest
from stage_a.composer import order_authority as OA
from stage_a.composer.build_gate import accept_build_start as abs_
from stage_a.errors import Refusal
from stage_a.tracker import quant_intake_adapter as QA
from stage_a.tracker.quant_intake_adapter import admit
from stage_a.tracker.strict_return import StrictReturn
from .fixtures import package, SIM_CONF, Rig
from .test_r29_intake_order import issue, br
from .test_r106_intake import side_rec
STRICT = QA.PIN_POLICY_STRICT_SIM
SIDES = ("FORWARD_WALK", "MACHINE_LEARNING")
FIELDS = tuple(dict.fromkeys(OA.ORDER_BINDING_FIELDS + OA.INTENT_KEYS))
def world(side):
    rig = Rig(); r = side_rec(side); oid = OA.order_id_for(r["CANDIDATE_IDENTITY"]); p = package(order_id=oid, request_record=copy.deepcopy(r))
    sk = admit(p, accepted_fit_generations=rig.fits, conformance=SIM_CONF).subject_key
    issue(rig.claims, r, subject_key=sk); rig.pipe.use_order_pin_policy(STRICT)
    abs_(rig.claims, oid, dict(br(REQUEST_SCHEMA_VERSION="1"), **{k: r[k] for k in OA.INTENT_KEYS if k in r}), pin_policy=STRICT)
    return rig, oid, r, p
def mutating(orig, f, marker):
    def cb(pkg, adm):
        if f in pkg.request_record: pkg.request_record[f] = "OTHER" if type(pkg.request_record[f]) is str else 987654
        return orig(pkg, adm)
    if marker is not None: cb._strict_return_guard = marker
    return cb
def cr(fn, *a):
    try: return fn(*a), None
    except Exception as e: return None, getattr(e, "code", "CRASH:" + type(e).__name__)
class Control(unittest.TestCase):
    def test_1_the_clean_real_world_accepts_and_consumes_the_claim_on_both_sides(self):
        self.assertEqual(len(FIELDS), 15, FIELDS)
        for side in SIDES:
            rig, oid, r, p = world(side); o = StrictReturn(rig.pipe, rig.claims).run(p); self.assertTrue(o.accepted_ok, (side, o.failures)); self.assertEqual(rig.claims.claim("CLAIM:" + p.request_id)["state"], "CONSUMED", side)
class Marker(unittest.TestCase):
    def test_2_a_callback_carrying_the_marker_false_or_true_or_none_never_changes_the_original_and_no_claim_is_consumed_late(self):
        n = 0
        for side in SIDES:
            for f in FIELDS:
                for marker in (False, True, None):
                    rig, oid, r, p = world(side); before = copy.deepcopy(p.request_record); orig = rig.pipe._duty_source; rig.pipe._duty_source = mutating(orig, f, marker)
                    out, code = cr(StrictReturn(rig.pipe, rig.claims).run, p); c = rig.claims.claim("CLAIM:" + p.request_id)
                    self.assertEqual(p.request_record, before, (side, f, marker)); self.assertEqual(rig.claims.order_provenance(oid), [], (side, f, marker))
                    self.assertNotEqual(code, "SIM_STRICT_RETURN_PACKAGE_CHANGED_DURING_RUN_HELD", (side, f, marker, "the mutation never reached the package"))
                    if out is not None: self.assertTrue(out.accepted_ok, (side, f, marker)); self.assertEqual(c["state"], "CONSUMED", (side, f, marker))
                    else: self.assertIsNotNone(code, (side, f, marker)); self.assertIsNone(c, (side, f, marker, "a refusal before the reserve consumed nothing"))
                    n += 1
        self.assertEqual(n, 90)
    def test_3_negative_control_the_pipeline_called_directly_lets_each_mutation_change_the_original(self):
        changed = []
        for side in SIDES:
            for f in FIELDS:
                rig, oid, r, p = world(side); before = copy.deepcopy(p.request_record); rig.pipe._duty_source = mutating(rig.pipe._duty_source, f, None); cr(rig.pipe.run, p)
                if p.request_record != before: changed.append((side, f))
        self.assertGreaterEqual(len(changed), 20, "the control can fail: unguarded, most bound-field mutations reach the original")
    def test_4_the_old_marker_trust_is_gone_the_registry_not_an_attribute_decides(self):
        from stage_a.tracker import strict_return as SR
        rig, oid, r, p = world("FORWARD_WALK"); cb = mutating(rig.pipe._duty_source, "PURPOSE_STATEMENT", False); self.assertNotIn(cb, SR._OWN); rig.pipe._duty_source = cb
        StrictReturn(rig.pipe, rig.claims).run(p); self.assertEqual(p.request_record["PURPOSE_STATEMENT"], r["PURPOSE_STATEMENT"]); self.assertIs(rig.pipe._duty_source, cb, "the caller's callback is restored after the run")
class Overlap(unittest.TestCase):
    def test_5_two_overlapping_runs_over_one_pipeline_never_see_each_others_temporary_callback(self):
        rig, oid, r, p = world("FORWARD_WALK"); seen = []; orig = rig.pipe._duty_source; gate = threading.Event(); inside = threading.Event()
        def slow(pkg, adm):
            seen.append(threading.current_thread().name); inside.set(); gate.wait(5); return orig(pkg, adm)
        rig.pipe._duty_source = slow; out = {}
        def run(name, pk): out[name] = cr(StrictReturn(rig.pipe, rig.claims).run, pk)[1]
        p2 = package(order_id=oid, request_record=copy.deepcopy(r)); self.assertEqual(p2.request_id, p.request_id, "same request id: the second run is an exact retry and must not be affected by the first run's temporary state")
        t1 = threading.Thread(target=run, args=("a", p), name="A"); t2 = threading.Thread(target=run, args=("b", p2), name="B"); t1.start(); self.assertTrue(inside.wait(5)); t2.start(); gate.set(); t1.join(30); t2.join(30)
        self.assertFalse(t1.is_alive() or t2.is_alive()); self.assertIs(rig.pipe._duty_source, slow, "the original callback is restored after BOTH runs"); self.assertEqual(out, {"a": None, "b": None}); self.assertEqual(sorted(seen), ["A", "B"], "each run called the callback exactly once, serialised")
if __name__ == "__main__": unittest.main()
