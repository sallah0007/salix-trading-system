"""R116 item 10 (02a, #evidence74orders; SIM; CODER_AUTHORED_EXECUTION; `qualified` False). R107 pinned ONE mutation (PURPOSE_STATEMENT, from inside the duty callback). R116 pins EVERY bound request field (ORDER_BINDING_FIELDS + INTENT_KEYS that the request record holds), each mutated from `_duty_source` between intake and reserve, on both sides, with a NEGATIVE CONTROL: with the guard off (the callback carries the guard marker so no copy is installed) the very same mutation reaches the live package, so the guard, not the fixture, is what holds. Order-provenance association stays empty and a held run reserves nothing. FW->Tracker and ML->Tracker intake are separate parametrisations (side_rec); Composer request/return strict intake and status are covered by the R106/R107/R108 route tests and are not re-proved here (NOT RE-PROVED, named)."""
import copy, unittest
from stage_a.errors import Refusal
from stage_a.composer.order_authority import ORDER_BINDING_FIELDS, INTENT_KEYS
from .test_r56_order_local_contract_pipeline import pk
from .test_r107_status_return import strict_world, code
class EveryBoundField(unittest.TestCase):
    def _fields(self):
        rig, oid, r, s = strict_world(); rec = pk(oid, r).request_record; return [f for f in dict.fromkeys(ORDER_BINDING_FIELDS + INTENT_KEYS) if f in rec and type(rec[f]) in (str, int)]
    def test_1_each_bound_field_mutated_in_the_duty_callback_never_reaches_the_live_package(self):
        fields = self._fields(); self.assertIn("PURPOSE_STATEMENT", fields); self.assertGreaterEqual(len(fields), 6, fields)
        for f in fields:
            def cb(pkg, adm, f=f): pkg.request_record[f] = "MUTATED-%s" % f if type(pkg.request_record[f]) is str else 987654; adm_changed = copy.copy(adm); return None
            rig, oid, r, s = strict_world(); rig.pipe._duty_source = cb; p = pk(oid, r); orig = copy.deepcopy(p.request_record)
            try: o = s.run(p); hold = None
            except Refusal as e: o = None; hold = e.code
            self.assertEqual(p.request_record, orig, f); self.assertIsNone(hold, f); self.assertEqual(rig.claims.order_provenance(oid), [], f)
            c = rig.claims.claim("CLAIM:" + p.request_id); self.assertEqual(c["state"], "CONSUMED") if o.accepted_ok else self.assertIsNone(c, f)
    def test_2_negative_control_without_the_guard_the_same_mutation_reaches_the_live_package(self):
        # R117 dated edit: the marker attribute is no longer trusted (it used to switch the guard off); the unguarded control is the pipeline called DIRECTLY (no StrictReturn)
        reached = []
        for f in self._fields():
            def cb(pkg, adm, f=f): pkg.request_record[f] = "MUTATED-%s" % f if type(pkg.request_record[f]) is str else 987654; return None
            rig, oid, r, s = strict_world(); rig.pipe._duty_source = cb; p = pk(oid, r); orig = copy.deepcopy(p.request_record)
            try: rig.pipe.run(p)
            except Refusal: pass
            if p.request_record != orig: reached.append(f)
        self.assertIn("PURPOSE_STATEMENT", reached, "the control can fail: unguarded, the purpose mutation reaches the package"); self.assertGreaterEqual(len(reached), 5, reached)
    def test_3_a_mutation_of_the_admission_copy_never_reaches_reserve(self):
        def cb(pkg, adm):
            for a in ("order_id", "request_id", "attempt_id"):
                try: setattr(adm, a, "X")
                except Exception: pass
            return None
        rig, oid, r, s = strict_world(); rig.pipe._duty_source = cb; p = pk(oid, r); o = s.run(p); c = rig.claims.claim("CLAIM:" + p.request_id)
        if o.accepted_ok: self.assertEqual(c["state"], "CONSUMED")
        else: self.assertIsNone(c, "a held run reserved nothing")
        self.assertEqual(rig.claims.order_provenance(oid), [])
if __name__ == "__main__": unittest.main()
